from dataclasses import replace
from datetime import date, timedelta

import pytest

from rowing_plan.planning_domain import (
    ComponentAuthority,
    GeneralAerobicModalityCapability,
    PhysicalCategory,
    RaceEvent,
    TrainingAllocation,
    TrainingAllocationSegment,
    TrainingComponentPurpose,
    TrainingDayPlanResult,
    TrainingDayState,
    TrainingModality,
)
from rowing_plan.training_days import (
    AuthoritativeComponentFact,
    CombinedDayPreferences,
    DailyTrainingCapacity,
    component_calendar_planversion_fragment,
    generate_training_days_v3,
    stable_component_identity,
    _apply_recovery_aware_placement,
    ContextualFinding,
    build_recovery_daily_placement_context,
    build_complete_rest_period_accounting,
    build_complete_rest_capacity_proof,
    build_recovery_reconciliation_handoff,
)
from rowing_plan.training_exposure_ledger import project_prospective_candidate_exposure_ledger
from rowing_plan.recovery_demand import build_recovery_demand_context
from rowing_plan.protection_requirements import build_protection_requirements
from rowing_plan.physiological_evidence import build_physiological_evidence_profile


START = date(2026, 1, 5)


def allocation(*, days=1, rowing=0, strength_exposures=0, strength_duration=45,
               general=0, other=0, other_provenance=(), general_capabilities=None):
    end = START + timedelta(days=days - 1)
    strength = strength_exposures * strength_duration
    total = rowing + strength + general + other
    segment = TrainingAllocationSegment(
        START, end, total, rowing, strength, general, other, 0,
        strength_exposures, 0, strength_exposures, strength_duration,
        rationale_codes=("test",), other_provenance=other_provenance,
        general_aerobic_capabilities=(
            (GeneralAerobicModalityCapability(TrainingModality.STAIR_CLIMBER, "regular", "neutral", ("test",)),)
            if general and general_capabilities is None else tuple(general_capabilities or ())
        ),
    )
    return TrainingAllocation(
        START, end, (segment,), total, rowing, strength, general, other,
        strength_exposures, rationale_codes=("test",), confidence="high",
    )


def capacities(*minutes, rest=(), unavailable=()):
    return tuple(
        DailyTrainingCapacity(START + timedelta(days=index), value,
                              available=index not in unavailable,
                              fixed_rest=index in rest)
        for index, value in enumerate(minutes)
    )


def category_minutes(result, category):
    return sum(component.duration_minutes for component in result.components if component.physical_category is category)


def test_strength_only_and_rowing_only_days_are_exact_components():
    strength = generate_training_days_v3(allocation(strength_exposures=1), capacities(45))
    row = generate_training_days_v3(allocation(rowing=50), capacities(50))
    assert strength.success and row.success
    assert [(item.physical_category, item.duration_minutes) for item in strength.components] == [(PhysicalCategory.STRENGTH, 45)]
    assert [(item.physical_category, item.duration_minutes) for item in row.components] == [(PhysicalCategory.ROWING_SPECIFIC, 50)]


def test_combined_strength_general_and_easy_rowing_days_preserve_independent_components():
    general = generate_training_days_v3(allocation(strength_exposures=1, general=15), capacities(60))
    rowing = generate_training_days_v3(allocation(strength_exposures=1, rowing=20), capacities(65))
    assert general.success and rowing.success
    assert [item.physical_category for item in general.days[0].components] == [PhysicalCategory.STRENGTH, PhysicalCategory.GENERAL_AEROBIC]
    assert [item.physical_category for item in rowing.days[0].components] == [PhysicalCategory.STRENGTH, PhysicalCategory.ROWING_SPECIFIC]
    assert general.days[0].combined_day and general.days[0].total_physical_minutes == 60
    assert rowing.days[0].combined_day and rowing.days[0].total_physical_minutes == 65


def test_generated_capacity_overflow_is_deterministic_and_never_overfills_day():
    result = generate_training_days_v3(allocation(strength_exposures=1, rowing=20), capacities(60))
    assert not result.success
    assert any(item.code == "generated_component_capacity_infeasible" for item in result.infeasibilities)
    assert all(day.total_physical_minutes <= day.available_minutes for day in result.days)


def test_authoritative_over_capacity_is_preserved_and_blocks_generated_additions():
    coached = AuthoritativeComponentFact("coached-1", START, 75, modality=TrainingModality.ERG,
                                         purpose=TrainingComponentPurpose.COACHED)
    result = generate_training_days_v3(allocation(rowing=75), capacities(60), (coached,))
    assert result.success
    assert result.days[0].authoritative_capacity_conflict
    assert result.days[0].components[0].duration_minutes == 75
    assert any(item.code == "authoritative_capacity_conflict" for item in result.diagnostics)


def test_combined_day_preferences_and_calendar_week_maximum_are_represented():
    value = allocation(days=3, strength_exposures=1, general=15)
    avoid = generate_training_days_v3(value, capacities(60, 15, 0), preferences=CombinedDayPreferences(combined_days="avoid"))
    preferred = generate_training_days_v3(value, capacities(60, 15, 0), preferences=CombinedDayPreferences(combined_days="preferred"))
    limited = generate_training_days_v3(value, capacities(60, 15, 15), preferences=CombinedDayPreferences(maximum_combined_days_per_week=0))
    assert avoid.success and preferred.success and limited.success
    assert not avoid.days[0].combined_day and avoid.days[1].total_physical_minutes == 15
    assert preferred.days[0].combined_day
    assert all(not day.combined_day for day in limited.days)


def test_fixed_coached_component_consumes_rowing_allocation_once():
    coached = AuthoritativeComponentFact("coach", START, 50, modality=TrainingModality.ON_WATER,
                                         purpose=TrainingComponentPurpose.COACHED)
    result = generate_training_days_v3(allocation(days=2, rowing=75), capacities(70, 70), (coached,))
    assert result.success
    assert category_minutes(result, PhysicalCategory.ROWING_SPECIFIC) == 75
    assert len([item for item in result.components if item.source_lineage_id == "authority:coach"]) == 1


def test_rest_unused_and_unavailable_are_distinct_empty_day_states():
    result = generate_training_days_v3(allocation(days=3), capacities(45, 45, 45, rest=(0,), unavailable=(2,)))
    assert result.success
    assert [day.state for day in result.days] == [TrainingDayState.DESIGNATED_REST, TrainingDayState.UNUSED_AVAILABLE, TrainingDayState.UNAVAILABLE]
    assert not result.components


def test_exact_r3_category_total_and_strength_exposure_conservation():
    result = generate_training_days_v3(allocation(days=7, rowing=90, strength_exposures=3, general=30), capacities(70, 70, 70, 70, 70, 70, 70))
    assert result.success
    assert category_minutes(result, PhysicalCategory.ROWING_SPECIFIC) == 90
    assert category_minutes(result, PhysicalCategory.STRENGTH) == 135
    assert category_minutes(result, PhysicalCategory.GENERAL_AEROBIC) == 30
    strength = [item for item in result.components if item.physical_category is PhysicalCategory.STRENGTH]
    assert len(strength) == 3 and {item.duration_minutes for item in strength} == {45}
    assert sum(day.total_physical_minutes for day in result.days) == 255


def test_component_identity_is_deterministic_move_stable_and_semantic_change_sensitive():
    common = dict(source_lineage_id="lineage:rowing:1", allocation_segment_id="r3:2026-01-05:2026-01-11",
                  physical_category=PhysicalCategory.ROWING_SPECIFIC, purpose=TrainingComponentPurpose.EASY_AEROBIC,
                  authority=ComponentAuthority.GENERATED)
    first = stable_component_identity(duration_minutes=30, **common)
    moved = stable_component_identity(duration_minutes=30, **common)
    replaced = stable_component_identity(duration_minutes=31, **common)
    assert first == moved
    assert first != replaced


def test_unknown_race_never_satisfies_r3_minutes_and_unclassified_authority_is_explicit():
    race = RaceEvent("race", START, None)
    unknown = AuthoritativeComponentFact("unknown", START, 30)
    result = generate_training_days_v3(allocation(rowing=30), capacities(30), (unknown,), race_context=(race,))
    assert result.success
    assert result.race_events == (race,)
    assert category_minutes(result, PhysicalCategory.ROWING_SPECIFIC) == 30
    assert any(item.code == "unresolved_authority_classification" for item in result.diagnostics)


def test_partial_terminal_segment_creates_only_actual_represented_dates():
    value = allocation(days=3, rowing=30)
    result = generate_training_days_v3(value, capacities(30, 0, 0))
    assert result.success
    assert [item.date for item in result.days] == [START, START + timedelta(days=1), START + timedelta(days=2)]


def test_other_can_only_split_when_r3_provenance_explicitly_allows_it():
    blocked = generate_training_days_v3(allocation(days=2, other=30, other_provenance=("explicit_other",)), capacities(15, 15))
    allowed = generate_training_days_v3(allocation(days=2, other=30, other_provenance=("explicit_other", "allow_split")), capacities(15, 15))
    assert not blocked.success
    assert any(item.code == "other_component_split_not_authorized" for item in blocked.infeasibilities)
    assert allowed.success
    assert [item.sequence for item in allowed.components] == [1, 1]


def test_component_calendar_fragment_is_additive_and_does_not_make_fake_legacy_session():
    result = generate_training_days_v3(allocation(strength_exposures=1, general=15), capacities(60))
    fragment = component_calendar_planversion_fragment(result)
    day = fragment["training_days"][0]
    assert fragment["component_calendar_version"] == "training-days-v1"
    assert "sessions" not in fragment
    assert day["total_physical_minutes"] == 60
    assert [item["physical_category"] for item in day["components"]] == ["strength", "general_aerobic"]


def test_recovery_placement_selects_a_provisional_preferred_combination_without_physiology_claim():
    """The move creates complete rest while retaining exact component dose."""
    original = generate_training_days_v3(
        allocation(days=7, rowing=210), capacities(30, 30, 30, 30, 30, 30, 30),
        preferences=CombinedDayPreferences(combined_days="preferred"),
    )
    assert original.success and all(len(day.components) == 1 for day in original.days)
    widened = TrainingDayPlanResult(
        tuple(replace(day, available_minutes=60) for day in original.days),
        original.diagnostics, original.infeasibilities, original.race_events, original.preference_context,
    )
    capacity = {START + timedelta(days=index): DailyTrainingCapacity(START + timedelta(days=index), 60)
                for index in range(7)}
    selected = _apply_recovery_aware_placement(
        widened, capacity_by_date=capacity,
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 1}}},
    )
    placement = selected.preference_context["recovery_placement"]
    assert placement["selection_status"] == "provisional_contextual_preference_selection"
    assert placement["placement_changes"]
    assert placement["candidate_comparisons"]
    assert all("supported_dominance" in item for item in placement["candidate_comparisons"].values())
    assert sum(day.total_physical_minutes for day in selected.days) == 210
    finding = placement["matched_findings"][0]
    assert finding["selected"]["fulfilled_complete_rest_weeks"] == 1
    assert finding["comparison_scope"]["purposeful_combination_is_supported"] is True


def test_recovery_candidate_runtime_allows_generated_strength_relocation_with_exact_conservation():
    result = generate_training_days_v3(
        allocation(days=2, strength_exposures=1), capacities(45, 45),
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}},
    )
    strength = next(item for item in result.components if item.physical_category is PhysicalCategory.STRENGTH)
    original_day = next(day.date for day in result.days if strength in day.components)
    target = next(day.date for day in result.days if day.date != original_day)
    expected_id = f"{strength.component_id}@{target.isoformat()}"
    eligibility = {item["candidate_id"]: item for item in result.preference_context["recovery_placement"]["candidate_eligibility"]}
    assert eligibility[expected_id] == {"candidate_id": expected_id, "eligibility": "eligible", "reason": None, "guard_reasons": ()}
    assert sum(item.duration_minutes for item in result.components if item.physical_category is PhysicalCategory.STRENGTH) == 45
    assert result.preference_context["recovery_placement"]["search"]["r5_r6_called"] is False


def _widened_two_day_strength_easy_calendar(*, maximum_combined_days_per_week=None):
    original = generate_training_days_v3(
        allocation(days=2, rowing=20, strength_exposures=1), capacities(45, 20),
        preferences=CombinedDayPreferences(maximum_combined_days_per_week=maximum_combined_days_per_week),
    )
    widened = TrainingDayPlanResult(
        tuple(replace(day, available_minutes=65) for day in original.days),
        original.diagnostics, original.infeasibilities, original.race_events, original.preference_context,
    )
    capacity = {day.date: DailyTrainingCapacity(day.date, 65) for day in widened.days}
    return widened, capacity


def test_recovery_candidate_permits_existing_easy_rowing_strength_combination():
    original, capacity = _widened_two_day_strength_easy_calendar()
    result = _apply_recovery_aware_placement(
        original, capacity_by_date=capacity,
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}},
    )
    strength = next(item for item in original.components if item.physical_category is PhysicalCategory.STRENGTH)
    easy_day = next(day.date for day in original.days if any(item.purpose is TrainingComponentPurpose.EASY_AEROBIC for item in day.components))
    findings = {item["candidate_id"]: item for item in result.preference_context["recovery_placement"]["candidate_eligibility"]}
    assert findings[f"{strength.component_id}@{easy_day.isoformat()}"]["eligibility"] == "eligible"


def test_recovery_candidate_constructs_stable_relationship_findings_without_claiming_placement_suitability():
    original, capacity = _widened_two_day_strength_easy_calendar()
    strength = next(item for item in original.components if item.physical_category is PhysicalCategory.STRENGTH)
    easy = next(item for item in original.components if item.purpose is TrainingComponentPurpose.EASY_AEROBIC)
    easy_day = next(day.date for day in original.days if easy in day.components)
    result = _apply_recovery_aware_placement(
        original, capacity_by_date=capacity,
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}},
        candidate_paths={"combine": ((strength.component_id, easy_day),)},
    )
    placement = result.preference_context["recovery_placement"]
    candidate_id = f"{strength.component_id}@{easy_day.isoformat()}"
    original_findings = {item["finding_id"]: item for item in placement["candidate_contextual_findings"]["original"]}
    alternative_findings = {item["finding_id"]: item for item in placement["candidate_contextual_findings"][candidate_id]}
    relationship_id = f"relationship:{min(strength.source_lineage_id, easy.source_lineage_id)}:{max(strength.source_lineage_id, easy.source_lineage_id)}:strength_rowing_context"
    assert relationship_id in original_findings and relationship_id in alternative_findings
    assert original_findings[relationship_id]["affected_dates"] != alternative_findings[relationship_id]["affected_dates"]
    assert original_findings[relationship_id]["evidence_status"] == "supported_not_applicable"
    assert alternative_findings[relationship_id]["evidence_status"] == "not_evaluated"
    assert alternative_findings[relationship_id]["applicability"] == "applicable"
    easy_role = alternative_findings[f"component:{easy.source_lineage_id}:developmental_protection"]
    assert easy_role["evidence_status"] == "nonessential_unknown"
    assert easy_role["materiality"] == "nonessential"
    assert "role_identification_is_not_placement_suitability" in easy_role["rationale"]
    assert sum(item.duration_minutes for item in result.components) == sum(item.duration_minutes for item in original.components)
    assert placement["search"]["r5_r6_called"] is False


def test_primary_easy_endurance_role_does_not_establish_favorable_placement():
    original, capacity = _widened_two_day_strength_easy_calendar()
    easy = next(item for item in original.components if item.purpose is TrainingComponentPurpose.EASY_AEROBIC)
    strength = next(item for item in original.components if item.physical_category is PhysicalCategory.STRENGTH)
    role_known = TrainingDayPlanResult(
        tuple(replace(day, components=tuple(
            replace(component, primary=True) if component.component_id in {easy.component_id, strength.component_id} else component
            for component in day.components
        )) for day in original.days),
        original.diagnostics, original.infeasibilities, original.race_events, original.preference_context,
    )
    result = _apply_recovery_aware_placement(
        role_known, capacity_by_date=capacity,
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}},
    )
    findings = result.preference_context["recovery_placement"]["candidate_contextual_findings"]["original"]
    finding = next(item for item in findings if item["finding_id"] == f"component:{easy.source_lineage_id}:developmental_protection")
    assert finding["consideration"] == "primary_easy_endurance_requires_contextual_protection"
    assert finding["evidence_status"] == "not_evaluated"
    assert finding["materiality"] == "material"
    assert "role_identification_is_not_placement_suitability" in finding["rationale"]
    unresolved_primary = next(item for item in findings if item["finding_id"] == f"component:{strength.source_lineage_id}:developmental_protection")
    assert unresolved_primary["evidence_status"] == "material_unknown"
    assert unresolved_primary["materiality"] == "material"


def test_recovery_candidate_rebuilds_protection_inventory_and_matches_removed_same_day_relationship():
    original, capacity = _widened_two_day_strength_easy_calendar()
    strength = next(item for item in original.components if item.physical_category is PhysicalCategory.STRENGTH)
    easy = next(item for item in original.components if item.purpose is TrainingComponentPurpose.EASY_AEROBIC)
    strength_day = next(day.date for day in original.days if strength in day.components)
    easy_day = next(day.date for day in original.days if easy in day.components)
    combined = TrainingDayPlanResult(
        tuple(replace(
            day,
            components=(replace(strength, sequence=1), replace(easy, sequence=2)) if day.date == strength_day else (),
            state=TrainingDayState.PLANNED_TRAINING if day.date == strength_day else TrainingDayState.UNUSED_AVAILABLE,
        ) for day in original.days),
        original.diagnostics, original.infeasibilities, original.race_events, original.preference_context,
    )
    canonical = {"version": "test", "exposures": [
        {"exposure_id": "historical:completed", "source_lineage_id": "history:completed", "date": "2026-01-04", "status": "completed_actual", "physical_category": "rowing_specific", "purpose": "easy_aerobic", "provenance": ["history"]},
        {"exposure_id": "commitment:race", "source_lineage_id": "authority:race", "date": "2026-01-10", "status": "authoritative_commitment", "physical_category": None, "purpose": "race", "provenance": ["authority"]},
        {"exposure_id": "historical:planned", "source_lineage_id": "history:planned", "date": "2026-01-03", "status": "planned_uncompleted", "physical_category": "strength", "purpose": "strength", "provenance": ["history"]},
    ]}
    component_payloads = lambda plan: tuple({
        "component_id": item.component_id, "source_lineage_id": item.source_lineage_id,
        "date": day.date.isoformat(), "authority": item.authority.value,
        "physical_category": item.physical_category.value, "modality": item.modality.value if item.modality else None,
        "purpose": item.purpose.value, "physiological_band": item.physiological_band,
        "duration_minutes": item.duration_minutes, "quality_work_minutes": item.quality_work_minutes,
    } for day in plan.days for item in day.components)
    original_ledger = project_prospective_candidate_exposure_ledger(
        canonical_ledger=canonical, candidate_id="original", components=component_payloads(combined),
    )
    original_demand = build_recovery_demand_context(
        exposure_ledger=original_ledger, evaluation_stage="post_materialization_candidate",
    ).to_dict()
    original_protection = build_protection_requirements(
        recovery_demand=original_demand, recovery_intent={"overall_intent": "maintenance"},
        dated_constraints={}, development_recommendation={}, evaluation_stage="post_materialization_candidate",
    ).to_dict()
    result = _apply_recovery_aware_placement(
        combined, capacity_by_date=capacity,
        recovery_context={
            "dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}},
            "exposure_ledger": canonical, "recovery_demand": original_demand,
            "recovery_intent": {"overall_intent": "maintenance"},
            "protection_requirements": original_protection,
        },
        candidate_paths={"split": ((strength.component_id, easy_day),)},
    )
    placement = result.preference_context["recovery_placement"]
    split_id = f"{strength.component_id}@{easy_day.isoformat()}"
    original_findings = {item["finding_id"]: item for item in placement["candidate_contextual_findings"]["original"]}
    split_findings = {item["finding_id"]: item for item in placement["candidate_contextual_findings"][split_id]}
    interaction = next(item for item in original_findings.values() if item["relationship"] == "same_day_combined_training")
    removed = split_findings[interaction["finding_id"]]
    assert removed["evidence_status"] == "supported_not_applicable"
    assert removed["applicability"] == "not_applicable_after_candidate_evaluation"
    assert interaction["component_lineage"] == removed["component_lineage"]
    assert interaction["affected_dates"] != removed["affected_dates"]
    assert any("history:completed" in item["finding_id"] for item in split_findings.values()), tuple(split_findings)
    assert any("authority:race" in item["finding_id"] for item in split_findings.values())
    race = next(item for item in split_findings.values() if item["relationship"] == "competition_protection")
    assert race["component_lineage"] == ("authority:race",)
    assert race["evidence_status"] == "material_unknown"
    assert not any("history:planned" in item["component_lineage"] and item["relationship"] == "same_day_combined_training" for item in split_findings.values())
    assert placement["search"]["r5_r6_called"] is False
    assert sum(item.duration_minutes for item in result.components) == sum(item.duration_minutes for item in combined.components)


def test_recovery_candidate_rejects_existing_maximum_combined_day_restriction():
    original, capacity = _widened_two_day_strength_easy_calendar(maximum_combined_days_per_week=0)
    result = _apply_recovery_aware_placement(
        original, capacity_by_date=capacity,
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}},
    )
    strength = next(item for item in original.components if item.physical_category is PhysicalCategory.STRENGTH)
    easy_day = next(day.date for day in original.days if any(item.purpose is TrainingComponentPurpose.EASY_AEROBIC for item in day.components))
    findings = {item["candidate_id"]: item for item in result.preference_context["recovery_placement"]["candidate_eligibility"]}
    rejected = findings[f"{strength.component_id}@{easy_day.isoformat()}"]
    assert rejected["eligibility"] == "ineligible"
    assert rejected["reason"] == "maximum_combined_days_per_week"


def test_benchmark_instrumentation_counts_hard_ineligible_and_distinguishes_caps():
    original, capacity = _widened_two_day_strength_easy_calendar(maximum_combined_days_per_week=0)
    context = {"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}}
    rejected = _apply_recovery_aware_placement(
        original, capacity_by_date=capacity, recovery_context=context,
        benchmark_measurement=True,
    ).preference_context["recovery_placement"]
    measurement = rejected["search"]["measurement"]
    assert measurement["hard_ineligible_candidates"] >= 1
    assert rejected["search"]["rejection_counts"]["maximum_combined_days_per_week"] >= 1
    assert all(item["candidate_id"] != next(item["candidate_id"] for item in rejected["candidate_eligibility"] if item["reason"] == "maximum_combined_days_per_week")
               for item in rejected["candidate_projection_summaries"])

    ordinary, ordinary_capacity = _widened_two_day_strength_easy_calendar()
    capped = _apply_recovery_aware_placement(
        ordinary, capacity_by_date=ordinary_capacity, recovery_context=context,
        search_limits={"max_evaluations": 2, "max_first_operation_alternatives": 8,
                       "max_second_operation_alternatives": 4, "max_raw_generation_attempts": 52},
        benchmark_measurement=True,
    ).preference_context["recovery_placement"]
    assert capped["search"]["termination"] == "evaluation_cap"
    assert capped["search"]["evaluations"] == 2
    assert capped["search"]["raw_generation_attempts"] < 52

    raw_result = _apply_recovery_aware_placement(
        ordinary, capacity_by_date=ordinary_capacity, recovery_context=context,
        search_limits={"max_evaluations": 13, "max_first_operation_alternatives": 8,
                       "max_second_operation_alternatives": 4, "max_raw_generation_attempts": 1},
        benchmark_measurement=True,
    )
    raw_capped = raw_result.preference_context["recovery_placement"]
    assert raw_capped["search"]["termination"] == "raw_generation_attempt_cap"
    assert raw_capped["search"]["raw_generation_attempts"] == 1
    assert raw_capped["search"]["evaluations"] < 13
    assert sum(item.duration_minutes for item in raw_result.components) == sum(item.duration_minutes for item in ordinary.components)


def test_benchmark_instrumentation_multi_period_coverage_tracks_only_moved_component_period():
    segments = (
        TrainingAllocationSegment(START, START + timedelta(days=1), 20, 20, 0, 0, 0, 0, 0, 0, 0, 0, rationale_codes=("fixture",)),
        TrainingAllocationSegment(START + timedelta(days=2), START + timedelta(days=3), 20, 0, 20, 0, 0, 0, 1, 0, 1, 20, rationale_codes=("fixture",)),
        TrainingAllocationSegment(START + timedelta(days=4), START + timedelta(days=5), 20, 20, 0, 0, 0, 0, 0, 0, 0, 0, rationale_codes=("fixture",)),
    )
    source = TrainingAllocation(START, START + timedelta(days=5), segments, 60, 40, 20, 0, 0, 1, rationale_codes=("fixture",), confidence="high")
    original = generate_training_days_v3(source, capacities(*([40] * 6)))
    capacity = {day.date: DailyTrainingCapacity(day.date, 40) for day in original.days}
    context = {"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}}
    limits = {"max_evaluations": 2, "max_first_operation_alternatives": 8,
              "max_second_operation_alternatives": 4, "max_raw_generation_attempts": 52}
    first = _apply_recovery_aware_placement(
        original, capacity_by_date=capacity, recovery_context=context,
        search_limits=limits, benchmark_measurement=True,
    )
    second = _apply_recovery_aware_placement(
        original, capacity_by_date=capacity, recovery_context=context,
        search_limits=limits, benchmark_measurement=True,
    )
    placement = first.preference_context["recovery_placement"]
    measurement = placement["search"]["measurement"]
    original_periods = {item.allocation_segment_id for item in original.components}
    selected_periods = {item.allocation_segment_id for item in first.components}
    assert len(original_periods) == 3
    assert selected_periods == original_periods
    assert placement["search"]["evaluations"] == 2
    assert len(measurement["attempted_allocation_period_ids"]) == 1
    assert measurement["attempted_allocation_period_ids"] == measurement["evaluated_allocation_period_ids"]
    moved_period = measurement["attempted_allocation_period_ids"][0]
    assert moved_period in original_periods
    assert measurement["generation_attempts_by_allocation_period"] == {moved_period: placement["search"]["raw_generation_attempts"]}
    assert measurement["distinct_evaluations_by_allocation_period"] == {moved_period: 1}
    assert original_periods - {moved_period}
    assert placement["search"]["termination"] == "evaluation_cap"
    assert placement["search"]["r5_r6_called"] is False
    assert sum(item.duration_minutes for item in first.components) == sum(item.duration_minutes for item in original.components) == 60
    second_placement = second.preference_context["recovery_placement"]
    first_search, second_search = dict(placement["search"]), dict(second_placement["search"])
    first_search.pop("measurement"); second_search.pop("measurement")
    assert placement["selected_candidate_id"] == second_placement["selected_candidate_id"]
    assert placement["placement_changes"] == second_placement["placement_changes"]
    assert placement["candidate_comparisons"] == second_placement["candidate_comparisons"]
    assert placement["selection_status"] == second_placement["selection_status"]
    assert first_search == second_search
    ordinary = _apply_recovery_aware_placement(original, capacity_by_date=capacity, recovery_context=context)
    assert "measurement" not in ordinary.preference_context["recovery_placement"]["search"]


def test_recovery_selection_retains_original_when_eligible_moves_have_no_supported_reason():
    original, capacity = _widened_two_day_strength_easy_calendar()
    result = _apply_recovery_aware_placement(
        original, capacity_by_date=capacity,
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}},
    )
    placement = result.preference_context["recovery_placement"]
    assert placement["candidate_eligibility"]
    assert any(item["eligibility"] == "eligible" for item in placement["candidate_eligibility"])
    assert placement["selected_candidate_id"] == "original"
    assert placement["selection_status"] == "original_candidate_retained"


def test_recovery_runtime_selects_supported_dominator_over_earlier_improving_candidate():
    original, capacity = _widened_two_day_strength_easy_calendar()
    strength, easy = (next(x for x in original.components if x.physical_category is PhysicalCategory.STRENGTH), next(x for x in original.components if x.purpose is TrainingComponentPurpose.EASY_AEROBIC))
    strength_day = next(day.date for day in original.days if strength in day.components)
    easy_day = next(day.date for day in original.days if easy in day.components)
    a_id = f"{strength.component_id}@{easy_day.isoformat()}"
    b_id = "|".join(sorted((f"{strength.component_id}@{easy_day.isoformat()}", f"{easy.component_id}@{strength_day.isoformat()}")))
    def finding(identifier, status):
        return ContextualFinding(identifier, ("controlled_fixture",), (), "controlled_relationship", (), identifier, "applicable", status, "material")
    baseline = (finding("concern:a", "supported_concern"), finding("concern:b", "supported_concern"))
    def supplied(candidate_id, _candidate):
        if candidate_id == "original": return baseline
        if candidate_id == a_id: return (finding("concern:a", "supported_not_applicable"), baseline[1])
        if candidate_id == b_id: return (finding("concern:a", "supported_not_applicable"), finding("concern:b", "supported_not_applicable"))
        return baseline
    result = _apply_recovery_aware_placement(original, capacity_by_date=capacity, recovery_context={"dated_constraints":{"rest_intent":{"flexible_sessions_per_week":0}}, "_test_contextual_findings": supplied}, candidate_paths={"a":((strength.component_id,easy_day),), "b":((strength.component_id,easy_day),(easy.component_id,strength_day))})
    placement = result.preference_context["recovery_placement"]
    assert placement["selected_candidate_id"] == b_id
    assert a_id in placement["dominated_candidate_ids"]
    assert placement["candidate_comparisons"][b_id]["supported_dominance"] is True
    assert sum(x.duration_minutes for x in result.components) == sum(x.duration_minutes for x in original.components)
    assert placement["search"]["r5_r6_called"] is False


def test_r4_selects_naturally_supported_explosive_strength_peak_power_separation():
    """F.6.0 evidence drives a real C.2 finding; no finding-builder substitution."""
    generated = generate_training_days_v3(
        allocation(days=3, rowing=20, strength_exposures=1), capacities(65, 45, 45),
    )
    strength = next(item for item in generated.components if item.physical_category is PhysicalCategory.STRENGTH)
    rowing = next(item for item in generated.components if item.physical_category is PhysicalCategory.ROWING_SPECIFIC)
    original = TrainingDayPlanResult(tuple(
        replace(day, available_minutes=65, components=tuple(
            replace(item, purpose=TrainingComponentPurpose.POWER, physiological_band="PP",
                    quality_work_minutes=20, quality_requirement_id="fixture-pp", quality_exposure_id="fixture-pp")
            if item.component_id == rowing.component_id else item
            for item in day.components
        )) for day in generated.days
    ), generated.diagnostics, generated.infeasibilities, generated.race_events, generated.preference_context)
    target = original.days[2].date
    supplied = {
        strength.source_lineage_id: {
            "strength_purpose_subtype": "explosive_strength", "explosive_strength": True,
            "neuromuscular_demand_qualification": "known", "evidence_provenance": ["coach_fixture"],
            "uncertainty": ["within_day_timing_unknown"],
        },
    }

    def payloads(plan):
        return [{
            "component_id": item.component_id, "source_lineage_id": item.source_lineage_id,
            "date": day.date.isoformat(), "physical_category": item.physical_category.value,
            "modality": item.modality.value if item.modality else None, "purpose": item.purpose.value,
            "physiological_band": item.physiological_band, "duration_minutes": item.duration_minutes,
            "quality_work_minutes": item.quality_work_minutes,
            "developmental_demand_evidence": supplied.get(item.source_lineage_id, {}),
        } for day in plan.days for item in day.components]

    canonical = {"version": "fixture", "exposures": ()}
    original_ledger = project_prospective_candidate_exposure_ledger(
        canonical_ledger=canonical, candidate_id="fixture-original", components=payloads(original),
    )
    original_demand = build_recovery_demand_context(
        exposure_ledger=original_ledger, evaluation_stage="post_materialization_candidate",
    ).to_dict()
    original_protection = build_protection_requirements(
        recovery_demand=original_demand, recovery_intent={}, dated_constraints={}, development_recommendation={},
        evaluation_stage="post_materialization_candidate",
    ).to_dict()
    assert original_protection["interaction_findings"][0]["consideration"] == "peak_power_with_explosive_strength_neuromuscular_overlap"
    assert original_protection["interaction_findings"][0]["status"] == "protect_key_stimulus_and_review_order"

    runtime_context = {
        # The aggregate rest proof is intentionally diagnostic: even a proven
        # shortfall cannot suppress this separately supported placement move.
        "dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 3}},
        "prospective_developmental_demand_evidence": supplied,
        "exposure_ledger": canonical, "recovery_demand": original_demand,
        "protection_requirements": original_protection,
    }
    runtime_args = {
        "capacity_by_date": {day.date: DailyTrainingCapacity(day.date, 65) for day in original.days},
        "recovery_context": runtime_context,
        "candidate_paths": {"separate_explosive_strength": ((strength.component_id, target),)},
    }
    result = _apply_recovery_aware_placement(original, **runtime_args)
    repeat = _apply_recovery_aware_placement(original, **runtime_args)
    placement = result.preference_context["recovery_placement"]
    selected_strength_day = next(day.date for day in result.days if any(item.component_id == strength.component_id for item in day.components))
    candidate_id = f"{strength.component_id}@{target.isoformat()}"
    original_findings = {item["finding_id"]: item for item in placement["candidate_contextual_findings"]["original"]}
    selected_findings = {item["finding_id"]: item for item in placement["candidate_contextual_findings"][candidate_id]}
    interaction_id = next(key for key, value in original_findings.items() if value["consideration"] == "peak_power_with_explosive_strength_neuromuscular_overlap")
    assert selected_strength_day == target
    assert placement["selected_candidate_id"] == candidate_id
    assert placement["selection_status"] == "supported_dominance_selection"
    rest_proof = placement["complete_rest_capacity_proof"]["periods"][0]
    assert rest_proof["classification"] == "unresolved_capacity_or_rest_preference_evidence"
    assert rest_proof["calendar_week_coverage"] == "partial_calendar_week"
    assert rest_proof["flexible_rest_applicability"] == "unresolved_partial_calendar_week_remaining_obligation"
    assert selected_findings[interaction_id]["finding_id"] == interaction_id
    assert selected_findings[interaction_id]["evidence_status"] == "supported_not_applicable"
    assert selected_findings[interaction_id]["applicability"] == "not_applicable_after_candidate_evaluation"
    assert original_findings[interaction_id]["provenance"] == selected_findings[interaction_id]["provenance"]
    assert "coach_fixture" in selected_findings[interaction_id]["provenance"]
    selected_demand = build_recovery_demand_context(
        exposure_ledger=project_prospective_candidate_exposure_ledger(
            canonical_ledger=canonical, candidate_id="fixture-selected", components=payloads(result),
        ), evaluation_stage="post_materialization_candidate",
    ).to_dict()
    selected_strength = next(item for item in selected_demand["exposure_characteristics"] if item["source_lineage_id"] == strength.source_lineage_id)
    assert selected_strength["evidence_provenance"] == ["coach_fixture"]
    assert selected_strength["uncertainty"] == ["within_day_timing_unknown"]
    assert placement["candidate_comparisons"][candidate_id]["supported_dominance"] is True
    assert strength.source_lineage_id in selected_findings[interaction_id]["component_lineage"]
    assert sum(item.duration_minutes for item in result.components) == sum(item.duration_minutes for item in original.components)
    assert {(item.component_id, item.physical_category, item.modality, item.allocation_segment_id) for item in result.components} == {(item.component_id, item.physical_category, item.modality, item.allocation_segment_id) for item in original.components}
    assert placement["search"]["max_evaluations"] == 37
    assert placement["search"]["max_depth"] == 2
    assert placement["search"]["r5_r6_called"] is False
    context = placement["daily_placement_context"]
    assert context["candidate_id"] == candidate_id
    assert all("active_physical_minutes" in day and "historical_uncompleted_exposure_ids" in day for day in context["days"])
    repeated = repeat.preference_context["recovery_placement"]
    assert repeated["selected_candidate_id"] == placement["selected_candidate_id"]
    assert repeated["candidate_comparisons"] == placement["candidate_comparisons"]


def test_r4_selects_naturally_supported_quality_rowing_peak_power_separation():
    """The PP rowing component, not fixed explosive strength, is relocated."""
    generated = generate_training_days_v3(
        allocation(days=3, rowing=20, strength_exposures=1), capacities(65, 45, 45),
    )
    strength = next(item for item in generated.components if item.physical_category is PhysicalCategory.STRENGTH)
    rowing = next(item for item in generated.components if item.physical_category is PhysicalCategory.ROWING_SPECIFIC)
    original = TrainingDayPlanResult(tuple(
        replace(day, available_minutes=65, components=tuple(
            replace(item, authority=ComponentAuthority.AUTHORITATIVE)
            if item.component_id == strength.component_id else
            replace(item, purpose=TrainingComponentPurpose.POWER, physiological_band="PP",
                    quality_work_minutes=20, quality_requirement_id="fixture-pp", quality_exposure_id="fixture-pp")
            if item.component_id == rowing.component_id else item
            for item in day.components
        )) for day in generated.days
    ), generated.diagnostics, generated.infeasibilities, generated.race_events, generated.preference_context)
    target = original.days[2].date
    supplied = {strength.source_lineage_id: {
        "strength_purpose_subtype": "explosive_strength", "explosive_strength": True,
        "neuromuscular_demand_qualification": "known", "evidence_provenance": ["coach_fixture"],
        "uncertainty": ["within_day_timing_unknown"],
    }}
    def payloads(plan):
        return [{
            "component_id": item.component_id, "source_lineage_id": item.source_lineage_id,
            "date": day.date.isoformat(), "authority": item.authority.value,
            "physical_category": item.physical_category.value, "modality": item.modality.value if item.modality else None,
            "purpose": item.purpose.value, "physiological_band": item.physiological_band,
            "duration_minutes": item.duration_minutes, "quality_work_minutes": item.quality_work_minutes,
            "developmental_demand_evidence": supplied.get(item.source_lineage_id, {}),
        } for day in plan.days for item in day.components]
    canonical = {"version": "fixture", "exposures": ()}
    initial_ledger = project_prospective_candidate_exposure_ledger(
        canonical_ledger=canonical, candidate_id="fixture-original", components=payloads(original),
    )
    initial_demand = build_recovery_demand_context(exposure_ledger=initial_ledger, evaluation_stage="post_materialization_candidate").to_dict()
    initial_protection = build_protection_requirements(
        recovery_demand=initial_demand, recovery_intent={}, dated_constraints={}, development_recommendation={},
        evaluation_stage="post_materialization_candidate",
    ).to_dict()
    assert initial_protection["interaction_findings"][0]["consideration"] == "peak_power_with_explosive_strength_neuromuscular_overlap"
    result = _apply_recovery_aware_placement(
        original, capacity_by_date={day.date: DailyTrainingCapacity(day.date, 65) for day in original.days},
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}},
                          "prospective_developmental_demand_evidence": supplied, "exposure_ledger": canonical,
                          "recovery_demand": initial_demand, "protection_requirements": initial_protection},
        candidate_paths={"move_quality_rowing": ((rowing.component_id, target),)},
    )
    placement = result.preference_context["recovery_placement"]
    candidate_id = f"{rowing.component_id}@{target.isoformat()}"
    original_findings = {item["finding_id"]: item for item in placement["candidate_contextual_findings"]["original"]}
    selected_findings = {item["finding_id"]: item for item in placement["candidate_contextual_findings"][candidate_id]}
    interaction_id = next(key for key, value in original_findings.items() if value["consideration"] == "peak_power_with_explosive_strength_neuromuscular_overlap")
    assert next(day.date for day in result.days if any(item.component_id == rowing.component_id for item in day.components)) == target
    assert placement["selected_candidate_id"] == candidate_id
    assert placement["selection_status"] == "supported_dominance_selection"
    assert original_findings[interaction_id]["evidence_status"] == "supported_concern"
    assert selected_findings[interaction_id]["evidence_status"] == "supported_not_applicable"
    assert selected_findings[interaction_id]["applicability"] == "not_applicable_after_candidate_evaluation"
    assert "coach_fixture" in selected_findings[interaction_id]["provenance"]
    assert placement["candidate_comparisons"][candidate_id]["supported_dominance"] is True
    assert sum(item.duration_minutes for item in result.components) == sum(item.duration_minutes for item in original.components)
    assert placement["search"]["r5_r6_called"] is False


def test_r4_primary_easy_endurance_is_material_but_has_no_unsupported_directional_selection():
    generated = generate_training_days_v3(
        allocation(days=3, rowing=20, strength_exposures=1), capacities(65, 45, 45),
    )
    easy = next(item for item in generated.components if item.physical_category is PhysicalCategory.ROWING_SPECIFIC)
    strength = next(item for item in generated.components if item.physical_category is PhysicalCategory.STRENGTH)
    assert easy.purpose is TrainingComponentPurpose.EASY_AEROBIC
    assert easy.purpose is not TrainingComponentPurpose.RECOVERY
    original = TrainingDayPlanResult(tuple(
        replace(day, available_minutes=65, components=tuple(
            replace(item, primary=True, physiological_band="UT2") if item.component_id == easy.component_id else item
            for item in day.components
        )) for day in generated.days
    ), generated.diagnostics, generated.infeasibilities, generated.race_events, generated.preference_context)
    canonical = {"version": "fixture", "exposures": ()}
    payloads = [{
        "component_id": item.component_id, "source_lineage_id": item.source_lineage_id,
        "date": day.date.isoformat(), "physical_category": item.physical_category.value,
        "modality": item.modality.value if item.modality else None, "purpose": item.purpose.value,
        "physiological_band": item.physiological_band, "duration_minutes": item.duration_minutes,
    } for day in original.days for item in day.components]
    ledger = project_prospective_candidate_exposure_ledger(canonical_ledger=canonical, candidate_id="primary-easy", components=payloads)
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    roles = {f"component:{easy.component_id}": "primary_developmental"}
    protection = build_protection_requirements(
        recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={},
        developmental_roles=roles, evaluation_stage="post_materialization_candidate",
    ).to_dict()
    assert protection["interaction_findings"][0]["relationship"] == "same_day_combined_training"
    assert protection["interaction_findings"][0]["status"] == "unresolved_evidence"
    result = _apply_recovery_aware_placement(
        original, capacity_by_date={day.date: DailyTrainingCapacity(day.date, 65) for day in original.days},
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}},
                          "exposure_ledger": canonical, "recovery_demand": demand,
                          "protection_requirements": protection},
        candidate_paths={"separate_strength": ((strength.component_id, original.days[2].date),)},
    )
    placement = result.preference_context["recovery_placement"]
    primary = next(item for item in placement["candidate_contextual_findings"]["original"]
                   if item["finding_id"] == f"protection:developmental:{easy.source_lineage_id}:protect_key_developmental_stimulus")
    assert primary["evidence_status"] == "not_evaluated"
    assert primary["materiality"] == "material"
    assert placement["selected_candidate_id"] == "original"
    assert placement["selection_status"] == "original_candidate_retained"
    alternative_id = f"{strength.component_id}@{original.days[2].date.isoformat()}"
    assert placement["candidate_comparisons"][alternative_id]["supported_dominance"] is False
    assert placement["candidate_comparisons"][alternative_id]["incomparable"]
    assert sum(item.duration_minutes for item in result.components) == sum(item.duration_minutes for item in original.components)
    assert placement["search"]["r5_r6_called"] is False


def test_r4_preserves_fixed_competition_and_assessment_protection_without_inventing_direction():
    generated = generate_training_days_v3(allocation(days=3, rowing=20, strength_exposures=1), capacities(65, 45, 45))
    original = TrainingDayPlanResult(tuple(replace(day, available_minutes=65) for day in generated.days), generated.diagnostics,
                                     generated.infeasibilities, generated.race_events, generated.preference_context)
    strength = next(item for item in original.components if item.physical_category is PhysicalCategory.STRENGTH)
    evidence = build_physiological_evidence_profile(
        {"tests": {"testing_blocks": [{"id": "fixture", "performance_tests": [{
            "id": "two-k", "protocol": "two_k", "test_date": "2026-01-06", "time_seconds": 480,
            "valid_for_profile": True,
        }]}]}}, as_of=START,
    )
    canonical = {"version": "fixture", "exposures": (
        {"exposure_id": "commitment:race", "source_lineage_id": "authority:race", "date": "2026-01-06",
         "status": "authoritative_commitment", "physical_category": "rowing_specific", "purpose": "race",
         "race_exposure": True, "assessment_exposure": False, "physical_duration_minutes": None,
         "provenance": ["race_profile"], "limitations": ["event_demand_not_supplied"]},
        {"exposure_id": "assessment:two-k", "source_lineage_id": "two-k", "date": "2026-01-06",
         "status": "authoritative_commitment", "physical_category": "rowing_specific", "purpose": "assessment",
         "race_exposure": False, "assessment_exposure": True, "physical_duration_minutes": None,
         "provenance": ["assessment_profile"], "limitations": ["complete_assessment_session_duration_unknown"]},
    )}
    payloads = [{"component_id": item.component_id, "source_lineage_id": item.source_lineage_id,
                 "date": day.date.isoformat(), "physical_category": item.physical_category.value,
                 "modality": item.modality.value if item.modality else None, "purpose": item.purpose.value,
                 "physiological_band": item.physiological_band, "duration_minutes": item.duration_minutes}
                for day in original.days for item in day.components]
    ledger = project_prospective_candidate_exposure_ledger(canonical_ledger=canonical, candidate_id="original", components=payloads)
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate", physiological_evidence=evidence).to_dict()
    protection = build_protection_requirements(recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={}, evaluation_stage="post_materialization_candidate").to_dict()
    result = _apply_recovery_aware_placement(
        original, capacity_by_date={day.date: DailyTrainingCapacity(day.date, 65) for day in original.days},
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}},
                          "exposure_ledger": canonical, "recovery_demand": demand,
                          "protection_requirements": protection, "physiological_evidence": evidence},
        candidate_paths={"move_strength": ((strength.component_id, original.days[2].date),)},
    )
    placement = result.preference_context["recovery_placement"]
    original_findings = placement["candidate_contextual_findings"]["original"]
    alternative_id = f"{strength.component_id}@{original.days[2].date.isoformat()}"
    alternative_findings = placement["candidate_contextual_findings"][alternative_id]
    assert any(item["relationship"] == "competition_protection" and item["evidence_status"] == "material_unknown" for item in original_findings)
    assert any(item["relationship"] == "assessment_protection" and item["evidence_status"] == "material_unknown" for item in original_findings)
    assert any(item["relationship"] == "competition_protection" for item in alternative_findings)
    assert any(item["relationship"] == "assessment_protection" for item in alternative_findings)
    original_assessment = next(item for item in original_findings if item["relationship"] == "assessment_protection")
    alternative_assessment = next(item for item in alternative_findings if item["relationship"] == "assessment_protection")
    assert original_assessment["finding_id"] == alternative_assessment["finding_id"]
    assert original_assessment["evidence_status"] == alternative_assessment["evidence_status"] == "material_unknown"
    assert placement["selected_candidate_id"] == "original"
    assert placement["selection_status"] == "original_candidate_retained"
    assert placement["search"]["r5_r6_called"] is False


def test_daily_context_gross_net_unknown_and_over_capacity_accounting():
    day = START
    def context(capacity, rows, accounting):
        return build_recovery_daily_placement_context(
            candidate_id="fixture", exposure_ledger={"exposures": rows}, recovery_demand={},
            capacity_by_date={day: capacity}, dated_constraints={"daily_capacity_accounting": {day.isoformat(): accounting}},
        ).to_dict()["days"][0]
    known = [
        {"exposure_id":"fixed", "date":day.isoformat(), "status":"authoritative_commitment", "physical_duration_minutes":30},
        {"exposure_id":"generated", "date":day.isoformat(), "status":"generated_future", "physical_duration_minutes":45},
    ]
    gross = context(DailyTrainingCapacity(day, 90), known, {"semantics":"gross_available_before_candidate_accounting"})
    net = context(DailyTrainingCapacity(day, 60), known, {"semantics":"net_after_fixed_commitments"})
    assert gross["active_physical_minutes"] == net["active_physical_minutes"] == 75
    assert (gross["fixed_commitment_physical_minutes"], gross["generated_prospective_physical_minutes"], gross["unallocated_capacity_minutes"]) == (30, 45, 15)
    assert (net["fixed_commitment_physical_minutes"], net["generated_prospective_physical_minutes"], net["unallocated_capacity_minutes"]) == (30, 45, 15)
    unknown = [{"exposure_id":"fixed", "date":day.isoformat(), "status":"authoritative_commitment", "physical_duration_minutes":None}]
    unknown_gross = context(DailyTrainingCapacity(day, 90), unknown, {"semantics":"gross_available_before_candidate_accounting"})
    unknown_net = context(DailyTrainingCapacity(day, 60), unknown, {"semantics":"net_after_fixed_commitments"})
    assert unknown_gross["unknown_duration_physical_occurrence"] and unknown_gross["unallocated_capacity_minutes"] is None
    assert unknown_gross["active_physical_minutes"] == 0
    assert unknown_gross["active_physical_minutes_complete"] is False
    assert unknown_gross["fixed_complete_rest"] is False
    assert unknown_gross["active_exposure_ids"] == ("fixed",)
    assert unknown_net["unknown_duration_physical_occurrence"] and unknown_net["unallocated_capacity_minutes"] == 60
    assert unknown_net["active_physical_minutes_complete"] is False
    assert context(DailyTrainingCapacity(day, 90), known, {"semantics":"unresolved"})["unallocated_capacity_minutes"] is None
    over = context(DailyTrainingCapacity(day, 60), known, {"semantics":"gross_available_before_candidate_accounting"})
    assert over["unallocated_capacity_minutes"] == -15


def test_daily_context_distinguishes_rest_availability_purpose_and_historical_audit_evidence():
    days = tuple(START + timedelta(days=index) for index in range(9))
    capacities_by_day = {
        days[0]: DailyTrainingCapacity(days[0], 60, fixed_rest=True),
        days[1]: DailyTrainingCapacity(days[1], 60),
        days[2]: DailyTrainingCapacity(days[2], 60, available=False),
        days[3]: DailyTrainingCapacity(days[3], 60),
        days[4]: DailyTrainingCapacity(days[4], 60),
        days[5]: DailyTrainingCapacity(days[5], 60),
        days[6]: DailyTrainingCapacity(days[6], 60),
        days[7]: DailyTrainingCapacity(days[7], 60),
        days[8]: DailyTrainingCapacity(days[8], 60),
    }
    rows = [
        {"exposure_id": "recovery", "date": days[3].isoformat(), "status": "generated_future", "purpose": "recovery", "physical_duration_minutes": 20},
        {"exposure_id": "easy", "date": days[4].isoformat(), "status": "generated_future", "purpose": "easy_aerobic", "physical_duration_minutes": 30, "developmental_role": "primary_developmental"},
        {"exposure_id": "authority-unknown", "date": days[6].isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": None},
        {"exposure_id": "historical-plan", "date": days[7].isoformat(), "status": "planned_uncompleted", "purpose": "strength", "physical_duration_minutes": 45},
    ]
    daily = build_recovery_daily_placement_context(
        candidate_id="daily-state", exposure_ledger={"exposures": rows},
        recovery_demand={"exposure_characteristics": rows},
        capacity_by_date=capacities_by_day,
        dated_constraints={"rest_intent": {"flexible_sessions_per_week": 1},
                           "daily_capacity_accounting": {day.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for day in days}},
    ).to_dict()["days"]
    by_day = {item["date"]: item for item in daily}
    assert by_day[days[0].isoformat()]["fixed_complete_rest"] is True
    assert by_day[days[0].isoformat()]["active_anticipated_exposure_count"] == 0
    assert by_day[days[1].isoformat()]["flexible_complete_rest_preference"] == 1
    assert by_day[days[1].isoformat()]["unallocated_capacity_minutes"] == 60
    assert by_day[days[2].isoformat()]["unavailable"] is True
    assert by_day[days[2].isoformat()]["fixed_complete_rest"] is False
    assert by_day[days[3].isoformat()]["active_recovery_purpose_ids"] == ("recovery",)
    assert by_day[days[4].isoformat()]["active_recovery_purpose_ids"] == ()
    assert by_day[days[4].isoformat()]["active_physical_minutes"] == 30
    assert by_day[days[4].isoformat()]["active_role_inventory"] == ("primary_developmental",)
    assert by_day[days[5].isoformat()]["unallocated_capacity_minutes"] == 60
    assert by_day[days[6].isoformat()]["unknown_duration_physical_occurrence"] is True
    assert by_day[days[6].isoformat()]["active_physical_minutes_complete"] is False
    assert by_day[days[7].isoformat()]["active_anticipated_exposure_count"] == 0
    assert by_day[days[7].isoformat()]["historical_uncompleted_exposure_ids"] == ("historical-plan",)
    assert by_day[days[8].isoformat()]["historical_uncompleted_exposure_ids"] == ()
    assert by_day[days[8].isoformat()]["fixed_complete_rest"] is False


def test_daily_context_is_recursively_immutable_and_deterministic():
    value = build_recovery_daily_placement_context(
        candidate_id="immutable", exposure_ledger={"exposures": [{
            "exposure_id": "active", "date": START.isoformat(), "status": "generated_future", "physical_duration_minutes": 20,
        }]}, recovery_demand={}, capacity_by_date={START: DailyTrainingCapacity(START, 60)}, dated_constraints={},
    )
    repeated = build_recovery_daily_placement_context(
        candidate_id="immutable", exposure_ledger={"exposures": [{
            "exposure_id": "active", "date": START.isoformat(), "status": "generated_future", "physical_duration_minutes": 20,
        }]}, recovery_demand={}, capacity_by_date={START: DailyTrainingCapacity(START, 60)}, dated_constraints={},
    )
    with pytest.raises(TypeError):
        value.days[0]["active_physical_minutes"] = 0
    assert value.days[0]["active_exposure_ids"] == ("active",)
    assert value.to_dict() == repeated.to_dict()


def test_mixed_status_daily_context_and_recovery_demand_exclude_historical_uncompleted_from_active_reporting():
    day = START
    rows = [
        {"exposure_id": "completed-training", "source_lineage_id": "history-training", "date": day.isoformat(), "status": "completed_actual", "physical_duration_minutes": 40, "developmental_role": "primary_developmental"},
        {"exposure_id": "completed-assessment", "source_lineage_id": "assessment-two-k", "date": day.isoformat(), "status": "completed_actual", "assessment_exposure": True, "physical_duration_minutes": None},
        {"exposure_id": "authoritative", "source_lineage_id": "authority", "date": day.isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": 30, "developmental_role": "primary_developmental"},
        {"exposure_id": "generated", "source_lineage_id": "component", "date": day.isoformat(), "status": "generated_future", "physical_duration_minutes": 45, "developmental_role": "maintenance"},
        {"exposure_id": "authority-unknown", "source_lineage_id": "authority-unknown", "date": day.isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": None},
        {"exposure_id": "historical-plan", "source_lineage_id": "history-plan", "date": day.isoformat(), "status": "planned_uncompleted", "physical_duration_minutes": 20, "developmental_role": "historical_only"},
    ]
    demand = build_recovery_demand_context(exposure_ledger={"version": "fixture", "exposures": rows}, evaluation_stage="post_materialization_candidate").to_dict()
    daily = build_recovery_daily_placement_context(
        candidate_id="mixed", exposure_ledger={"exposures": rows}, recovery_demand=demand,
        capacity_by_date={day: DailyTrainingCapacity(day, 120)},
        dated_constraints={"daily_capacity_accounting": {day.isoformat(): {"semantics": "gross_available_before_candidate_accounting"}}},
    ).to_dict()["days"][0]
    assert demand["coverage"]["anticipated_exposure_count"] == 3
    assert demand["coverage"]["historical_uncompleted_audit_count"] == 1
    assert daily["active_anticipated_exposure_count"] == 3
    assert daily["active_physical_minutes"] == 75
    assert daily["active_physical_minutes_complete"] is False
    assert daily["active_role_inventory"] == ("maintenance", "primary_developmental", "unknown")
    assert daily["historical_uncompleted_exposure_ids"] == ("historical-plan",)
    assert next(item for item in demand["exposure_characteristics"] if item["exposure_id"] == "historical-plan")["developmental_role"] == "historical_only"
    assert "historical_only" not in daily["active_role_inventory"]


def test_r4_candidate_daily_contexts_are_isolated_and_preserve_canonical_evidence():
    generated = generate_training_days_v3(
        allocation(days=3, rowing=20, strength_exposures=1), capacities(65, 45, 65),
    )
    original = TrainingDayPlanResult(tuple(
        replace(day, available_minutes=65) for day in generated.days
    ), generated.diagnostics, generated.infeasibilities, generated.race_events, generated.preference_context)
    strength = next(item for item in original.components if item.physical_category is PhysicalCategory.STRENGTH)
    target = original.days[2].date
    supplied = {strength.source_lineage_id: {
        "strength_purpose_subtype": "explosive_strength", "explosive_strength": True,
        "neuromuscular_demand_qualification": "known", "evidence_provenance": ["coach-fixture"],
        "uncertainty": ["within_day_timing_unknown"],
    }}
    canonical = {"version": "fixture", "exposures": (
        {"exposure_id": "fixed-authority", "source_lineage_id": "authority:fixed", "date": original.days[1].date.isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": 30, "purpose": "coached"},
        {"exposure_id": "unknown-authority", "source_lineage_id": "authority:unknown", "date": target.isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": None, "purpose": "coached"},
        {"exposure_id": "historical-completed", "source_lineage_id": "history:completed", "date": (START - timedelta(days=1)).isoformat(), "status": "completed_actual", "physical_duration_minutes": 40},
        {"exposure_id": "historical-plan", "source_lineage_id": "history:planned", "date": (START - timedelta(days=2)).isoformat(), "status": "planned_uncompleted", "physical_duration_minutes": 20, "developmental_role": "historical_only"},
        {"exposure_id": "assessment:two-k", "source_lineage_id": "two-k", "date": (START - timedelta(days=1)).isoformat(), "status": "completed_actual", "assessment_exposure": True, "physical_duration_minutes": None},
    )}
    evidence = build_physiological_evidence_profile({"tests": {"testing_blocks": [{"id": "fixture", "performance_tests": [{
        "id": "two-k", "protocol": "two_k", "test_date": (START - timedelta(days=1)).isoformat(),
        "time_seconds": 480, "valid_for_profile": True,
    }]}]}}, as_of=START)
    payloads = lambda plan: [{
        "component_id": item.component_id, "source_lineage_id": item.source_lineage_id,
        "date": day.date.isoformat(), "authority": item.authority.value,
        "physical_category": item.physical_category.value, "modality": item.modality.value if item.modality else None,
        "purpose": item.purpose.value, "physiological_band": item.physiological_band,
        "duration_minutes": item.duration_minutes, "quality_work_minutes": item.quality_work_minutes,
        "developmental_demand_evidence": supplied.get(item.source_lineage_id, {}),
    } for day in plan.days for item in day.components]
    original_ledger = project_prospective_candidate_exposure_ledger(
        canonical_ledger=canonical, candidate_id="original", components=payloads(original),
    )
    original_demand = build_recovery_demand_context(
        exposure_ledger=original_ledger, evaluation_stage="post_materialization_candidate", physiological_evidence=evidence,
    ).to_dict()
    original_protection = build_protection_requirements(
        recovery_demand=original_demand, recovery_intent={}, dated_constraints={}, development_recommendation={},
        evaluation_stage="post_materialization_candidate",
    ).to_dict()
    accounting = {day.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for day in original.days}
    args = {
        "capacity_by_date": {day.date: DailyTrainingCapacity(day.date, 65) for day in original.days},
        "recovery_context": {"dated_constraints": {"daily_capacity_accounting": accounting, "rest_intent": {"flexible_sessions_per_week": 0}},
                             "exposure_ledger": canonical, "recovery_demand": original_demand,
                             "protection_requirements": original_protection, "physiological_evidence": evidence,
                             "prospective_developmental_demand_evidence": supplied},
        "candidate_paths": {"move-strength": ((strength.component_id, target),)},
    }
    result = _apply_recovery_aware_placement(original, **args)
    repeat = _apply_recovery_aware_placement(original, **args)
    placement = result.preference_context["recovery_placement"]
    candidate_id = f"{strength.component_id}@{target.isoformat()}"
    contexts = placement["daily_placement_context_by_candidate"]
    assert {"original", candidate_id} <= set(contexts)
    rest_by_candidate = placement["complete_rest_accounting_by_candidate"]
    assert {"original", candidate_id} <= set(rest_by_candidate)
    assert rest_by_candidate == repeat.preference_context["recovery_placement"]["complete_rest_accounting_by_candidate"]
    original_context = contexts["original"]
    alternative_context = contexts[candidate_id]
    assert original_context != alternative_context
    assert contexts == repeat.preference_context["recovery_placement"]["daily_placement_context_by_candidate"]
    assert original_context["candidate_id"] == "original" and alternative_context["candidate_id"] == candidate_id
    original_days = {item["date"]: item for item in original_context["days"]}
    alternative_days = {item["date"]: item for item in alternative_context["days"]}
    assert "fixed-authority" in original_days[original.days[1].date.isoformat()]["active_exposure_ids"]
    assert "fixed-authority" in alternative_days[original.days[1].date.isoformat()]["active_exposure_ids"]
    assert original_days[original.days[1].date.isoformat()]["fixed_commitment_physical_minutes"] == 30
    assert alternative_days[original.days[1].date.isoformat()]["fixed_commitment_physical_minutes"] == 30
    assert alternative_days[target.isoformat()]["unknown_duration_physical_occurrence"] is True
    assert alternative_days[target.isoformat()]["active_physical_minutes_complete"] is False
    assert sum(item["generated_prospective_physical_minutes"] for item in original_context["days"]) == sum(item.duration_minutes for item in original.components)
    assert sum(item["generated_prospective_physical_minutes"] for item in alternative_context["days"]) == sum(item.duration_minutes for item in original.components)
    assert all("historical-plan" not in item["active_exposure_ids"] for item in alternative_context["days"])
    assert any(item["relationship"] == "assessment_protection" for item in placement["candidate_contextual_findings"]["original"])
    assert any(item["relationship"] == "assessment_protection" for item in placement["candidate_contextual_findings"][candidate_id])
    moved = next(item for day in result.days for item in day.components if item.component_id == strength.component_id)
    assert moved.source_lineage_id == strength.source_lineage_id and moved.duration_minutes == strength.duration_minutes
    assert (moved.physical_category, moved.modality, moved.allocation_segment_id) == (strength.physical_category, strength.modality, strength.allocation_segment_id)
    assert placement["search"]["r5_r6_called"] is False
    assert sum(item.duration_minutes for item in result.components) == sum(item.duration_minutes for item in original.components)


def test_complete_rest_accounting_classifies_dates_without_allocating_rest_or_prorating():
    candidate = generate_training_days_v3(
        allocation(days=8, rowing=20, strength_exposures=1), capacities(*([65] * 8)),
    )
    days = [item.date for item in candidate.days]
    capacities_by_day = {day: DailyTrainingCapacity(day, 60, available=day != days[6]) for day in days}
    rows = [
        {"exposure_id": "recovery", "date": days[2].isoformat(), "status": "generated_future", "purpose": "recovery", "physical_duration_minutes": 20},
        {"exposure_id": "easy", "date": days[3].isoformat(), "status": "generated_future", "purpose": "easy_aerobic", "physical_duration_minutes": 30, "developmental_role": "primary_developmental"},
        {"exposure_id": "fixed", "date": days[4].isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": 30},
        {"exposure_id": "unknown", "date": days[5].isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": None},
        {"exposure_id": "audit", "date": days[7].isoformat(), "status": "planned_uncompleted", "physical_duration_minutes": 20},
    ]
    constraints = {"rest_intent": {"flexible_sessions_per_week": 1, "fixed_rest_counts_toward_flexible": False},
                   "planned_complete_rest_dates": [days[1].isoformat()],
                   "daily_capacity_accounting": {days[1].isoformat(): {"semantics": "gross_available_before_candidate_accounting"}, days[7].isoformat(): {"semantics": "net_after_fixed_commitments"}}}
    daily = build_recovery_daily_placement_context(
        candidate_id="rest", exposure_ledger={"exposures": rows}, recovery_demand={"exposure_characteristics": rows},
        capacity_by_date=capacities_by_day, dated_constraints=constraints,
    ).to_dict()
    accounting = build_complete_rest_period_accounting(
        candidate_id="rest", candidate=candidate, daily_context=daily, dated_constraints=constraints,
    )
    period = accounting.to_dict()["periods"][0]
    classifications = {item["date"]: item["classification"] for item in period["date_classifications"]}
    assert period["flexible_rest_status"] == "satisfied_by_supported_opportunity"
    assert period["planned_complete_rest_dates"] == (days[1].isoformat(),)
    assert days[1].isoformat() in period["eligible_flexible_rest_dates"]
    assert classifications[days[2].isoformat()] == "active_recovery_is_physical_not_complete_rest"
    assert classifications[days[3].isoformat()] == "easy_endurance_is_physical_not_complete_rest"
    assert classifications[days[4].isoformat()] == "authoritative_physical_commitment"
    assert classifications[days[5].isoformat()] == "authoritative_physical_occurrence_unknown_duration"
    assert classifications[days[6].isoformat()] == "unavailable_not_established_rest"
    assert days[7].isoformat() in period["eligible_flexible_rest_dates"]
    assert period["capacity_evidence"][-1]["capacity_semantics"] == "net_after_fixed_commitments"
    assert period["date_classifications"][-1]["historical_uncompleted_audit_ids"] == ("audit",)
    with pytest.raises(TypeError):
        accounting.periods[0]["eligible_flexible_rest_dates"] = ()
    extra = build_complete_rest_period_accounting(
        candidate_id="rest", candidate=candidate, daily_context=daily,
        dated_constraints={**constraints, "rest_intent": {"flexible_sessions_per_week": 2}},
    ).to_dict()["periods"][0]
    assert extra["additional_flexible_rest_requested"] == 1
    partial = build_complete_rest_period_accounting(
        candidate_id="partial", candidate=candidate,
        daily_context=build_recovery_daily_placement_context(candidate_id="partial", exposure_ledger={"exposures": rows}, recovery_demand={}, capacity_by_date={day: capacities_by_day[day] for day in days[:-1]}, dated_constraints=constraints).to_dict(),
        dated_constraints=constraints,
    ).to_dict()["periods"][0]
    assert partial["period_coverage"] == "partial"
    assert "partial_period_preference_not_prorated" in partial["limitations"]
    fixed_day = days[0]
    clean_fixed = build_complete_rest_period_accounting(
        candidate_id="fixed", candidate=candidate,
        daily_context=build_recovery_daily_placement_context(candidate_id="fixed", exposure_ledger={"exposures": ()}, recovery_demand={}, capacity_by_date={**capacities_by_day, fixed_day: DailyTrainingCapacity(fixed_day, 0, fixed_rest=True)}, dated_constraints={}).to_dict(), dated_constraints={},
    ).to_dict()["periods"][0]
    assert fixed_day.isoformat() in clean_fixed["fixed_complete_rest_dates"]
    conflict = build_complete_rest_period_accounting(
        candidate_id="conflict", candidate=candidate,
        daily_context=build_recovery_daily_placement_context(candidate_id="conflict", exposure_ledger={"exposures": [{"exposure_id": "conflict", "date": fixed_day.isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": 10}]}, recovery_demand={}, capacity_by_date={**capacities_by_day, fixed_day: DailyTrainingCapacity(fixed_day, 0, fixed_rest=True)}, dated_constraints={}).to_dict(), dated_constraints={},
    ).to_dict()["periods"][0]
    assert conflict["date_classifications"][0]["classification"] == "fixed_rest_conflicts_with_physical_exposure"


def test_complete_rest_capacity_proof_reference_bounds_and_evidence_limits():
    """Synthetic mathematical cases, not generated athlete prescriptions."""
    candidate = generate_training_days_v3(allocation(days=7, rowing=20), capacities(*([100] * 7)))
    dates = [day.date for day in candidate.days]
    capacities_by_day = {day: DailyTrainingCapacity(day, minutes) for day, minutes in zip(dates, (70, 70, 70, 70, 70, 90, 90))}
    constraints = {"rest_intent": {"flexible_sessions_per_week": 1}, "daily_capacity_accounting": {day.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for day in dates}}
    daily = build_recovery_daily_placement_context(candidate_id="proof", exposure_ledger={"exposures": ()}, recovery_demand={}, capacity_by_date=capacities_by_day, dated_constraints=constraints).to_dict()
    accounting = build_complete_rest_period_accounting(candidate_id="proof", candidate=candidate, daily_context=daily, dated_constraints=constraints).to_dict()
    period_id = accounting["periods"][0]["allocation_period_id"]
    def proof(workload, rest=accounting, **kwargs):
        return build_complete_rest_capacity_proof(candidate_id="proof", candidate=candidate, daily_context=daily, rest_accounting=rest, authorized_workload_by_period={period_id: workload}, **kwargs).to_dict()["periods"][0]
    case1 = proof(501)
    assert (case1["remaining_capacity_upper_bound_minutes"], case1["proven_shortfall_minutes"], case1["classification"]) == (460, 41, "proven_aggregate_capacity_shortfall")
    weekend_only = {"periods": ({**accounting["periods"][0], "eligible_flexible_rest_dates": tuple(day.isoformat() for day in dates[-2:]), "movable_generated_training_dates": ()},)}
    case2 = proof(501, weekend_only)
    assert (case2["remaining_capacity_upper_bound_minutes"], case2["proven_shortfall_minutes"]) == (440, 61)
    case3 = proof(450)
    assert case3["remaining_capacity_upper_bound_minutes"] == 460
    assert case3["classification"] == "aggregate_capacity_sufficient_placement_unproven"
    multiple = {"periods": ({**accounting["periods"][0], "additional_flexible_rest_requested": 2},)}
    assert proof(391, multiple)["proven_shortfall_minutes"] == 1
    insufficient = {"periods": ({**accounting["periods"][0], "additional_flexible_rest_requested": 2, "eligible_flexible_rest_dates": (dates[0].isoformat(),), "movable_generated_training_dates": ()},)}
    assert proof(1, insufficient)["classification"] == "insufficient_eligible_rest_dates"
    movable = {"periods": ({**accounting["periods"][0], "eligible_flexible_rest_dates": (), "movable_generated_training_dates": (dates[0].isoformat(),)},)}
    assert proof(1, movable)["eligible_rest_dates"] == (dates[0].isoformat(),)
    partial = {"periods": ({**accounting["periods"][0], "period_coverage": "partial", "limitations": ("partial_period_preference_not_prorated",)},)}
    assert proof(999, partial)["classification"] == "unresolved_capacity_or_rest_preference_evidence"
    independent = proof(501, partial, independent_upper_bounds={period_id: 460})
    assert independent["classification"] == "proven_aggregate_capacity_shortfall"
    fixed_unknown = {"periods": ({**accounting["periods"][0], "limitations": ("fixed_rest_counting_semantics_unresolved",)},)}
    assert proof(1, fixed_unknown)["classification"] == "unresolved_capacity_or_rest_preference_evidence"
    fixed_capacities = {day: DailyTrainingCapacity(day, minutes, fixed_rest=day == dates[0]) for day, minutes in zip(dates, (70, 70, 70, 70, 70, 90, 90))}
    fixed_daily = build_recovery_daily_placement_context(candidate_id="fixed", exposure_ledger={"exposures": ()}, recovery_demand={}, capacity_by_date=fixed_capacities, dated_constraints=constraints).to_dict()
    fixed_accounting = build_complete_rest_period_accounting(candidate_id="fixed", candidate=candidate, daily_context=fixed_daily, dated_constraints=constraints).to_dict()
    fixed_proof = build_complete_rest_capacity_proof(candidate_id="fixed", candidate=candidate, daily_context=fixed_daily, rest_accounting=fixed_accounting, authorized_workload_by_period={period_id: 391}).to_dict()["periods"][0]
    assert (fixed_proof["aggregate_capacity_before_additional_rest_minutes"], fixed_proof["remaining_capacity_upper_bound_minutes"], fixed_proof["proven_shortfall_minutes"]) == (460, 390, 1)
    assert proof(501) == proof(501)
    with pytest.raises(TypeError):
        build_complete_rest_capacity_proof(candidate_id="proof", candidate=candidate, daily_context=daily, rest_accounting=accounting, authorized_workload_by_period={period_id: 501}).periods[0]["classification"] = "changed"


def test_complete_rest_proof_distinguishes_calendar_week_applicability_from_daily_context_coverage():
    """A complete segment is not necessarily a complete weekly-rest period."""
    def runtime_case(start, capacity_values, workload, *, fixed_rest_index=None, fixed_counts=None):
        end = start + timedelta(days=len(capacity_values) - 1)
        segment = TrainingAllocationSegment(
            start, end, workload, workload, 0, 0, 0, 0, 0, 0, 0, 45,
            rationale_codes=("partial-week-fixture",),
        )
        allocation_value = TrainingAllocation(
            start, end, (segment,), workload, workload, 0, 0, 0, 0,
            rationale_codes=("partial-week-fixture",), confidence="high",
        )
        capacity_values_by_date = tuple(
            DailyTrainingCapacity(start + timedelta(days=index), minutes, fixed_rest=index == fixed_rest_index)
            for index, minutes in enumerate(capacity_values)
        )
        rest_intent = {"flexible_sessions_per_week": 1}
        if fixed_counts is not None:
            rest_intent["fixed_rest_counts_toward_flexible"] = fixed_counts
        constraints = {
            "rest_intent": rest_intent,
            "daily_capacity_accounting": {
                item.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"}
                for item in capacity_values_by_date
            },
        }
        result = generate_training_days_v3(
            allocation_value, capacity_values_by_date,
            recovery_context={"dated_constraints": constraints, "exposure_ledger": {"version": "partial-week-fixture", "exposures": ()}},
        )
        placement = result.preference_context["recovery_placement"]
        return result, placement, constraints, capacity_values_by_date

    five_result, five, five_constraints, five_capacity = runtime_case(
        date(2026, 12, 2), (70, 70, 70, 90, 90), 372,
    )
    four_result, four, _four_constraints, _four_capacity = runtime_case(
        date(2026, 12, 28), (70, 70, 70, 70), 265,
    )
    complete_result, complete, _complete_constraints, _complete_capacity = runtime_case(
        date(2026, 12, 7), (70, 70, 70, 70, 70, 90, 90), 502,
    )
    for result, placement, workload in ((five_result, five, 372), (four_result, four, 265)):
        accounting = placement["complete_rest_accounting"]["periods"][0]
        proof = placement["complete_rest_capacity_proof"]["periods"][0]
        assert result.success
        assert accounting["period_coverage"] == "complete"
        assert accounting["calendar_week_coverage"] == "partial_calendar_week"
        assert accounting["flexible_rest_applicability"] == "unresolved_partial_calendar_week_remaining_obligation"
        assert accounting["additional_flexible_rest_requested"] is None
        assert proof["classification"] == "unresolved_capacity_or_rest_preference_evidence"
        assert proof["authorized_generated_workload_minutes"] == workload
        assert proof["optimistic_reserved_rest_dates"] == ()
        assert not any(item["kind"] == "proven_aggregate_capacity_shortfall" for item in placement["recovery_reconciliation_evidence"])
        assert not any(item["downstream_owner"] == "F5d_authorized_upstream_prescription_reconsideration" for item in placement["recovery_reconciliation_handoff"]["records"])
    complete_proof = complete["complete_rest_capacity_proof"]["periods"][0]
    assert complete_result.success
    assert complete["complete_rest_accounting"]["periods"][0]["calendar_week_coverage"] == "contains_complete_calendar_week"
    assert (complete_proof["remaining_capacity_upper_bound_minutes"], complete_proof["proven_shortfall_minutes"], complete_proof["classification"]) == (460, 42, "proven_aggregate_capacity_shortfall")
    assert any(item["downstream_owner"] == "F5d_authorized_upstream_prescription_reconsideration" for item in complete["recovery_reconciliation_handoff"]["records"])

    five_candidate = generate_training_days_v3(
        TrainingAllocation(
            date(2026, 12, 2), date(2026, 12, 6), (
                TrainingAllocationSegment(date(2026, 12, 2), date(2026, 12, 6), 372, 372, 0, 0, 0, 0, 0, 0, 0, 45, rationale_codes=("partial-week-fixture",)),
            ), 372, 372, 0, 0, 0, 0, rationale_codes=("partial-week-fixture",), confidence="high",
        ), five_capacity,
    )
    period_id = five_candidate.components[0].allocation_segment_id
    incomplete_daily = build_recovery_daily_placement_context(
        candidate_id="incomplete", exposure_ledger={"exposures": ()}, recovery_demand={},
        capacity_by_date={item.date: item for item in five_capacity[:-1]}, dated_constraints=five_constraints,
    ).to_dict()
    incomplete_accounting = build_complete_rest_period_accounting(
        candidate_id="incomplete", candidate=five_candidate, daily_context=incomplete_daily,
        dated_constraints=five_constraints,
    ).to_dict()
    incomplete_proof = build_complete_rest_capacity_proof(
        candidate_id="incomplete", candidate=five_candidate, daily_context=incomplete_daily,
        rest_accounting=incomplete_accounting, authorized_workload_by_period={period_id: 372},
    ).to_dict()["periods"][0]
    independent_proof = build_complete_rest_capacity_proof(
        candidate_id="independent", candidate=five_candidate, daily_context=incomplete_daily,
        rest_accounting=incomplete_accounting, authorized_workload_by_period={period_id: 372},
        independent_upper_bounds={period_id: 320},
    ).to_dict()["periods"][0]
    assert incomplete_accounting["periods"][0]["period_coverage"] == "partial"
    assert incomplete_proof["classification"] == "unresolved_capacity_or_rest_preference_evidence"
    assert independent_proof["classification"] == "proven_aggregate_capacity_shortfall"
    assert independent_proof["accounting_basis"] == "independent_supported_optimistic_upper_bound"

    fixed_result, fixed, _fixed_constraints, _fixed_capacity = runtime_case(
        date(2026, 12, 2), (70, 70, 70, 90, 90), 300, fixed_rest_index=4, fixed_counts=True,
    )
    fixed_accounting = fixed["complete_rest_accounting"]["periods"][0]
    assert fixed_result.success
    assert fixed_accounting["fixed_complete_rest_dates"] == ("2026-12-06",)
    assert fixed_accounting["flexible_rest_status"] == "satisfied_by_supported_opportunity"
    assert fixed["complete_rest_capacity_proof"]["periods"][0]["classification"] == "supported_rest_preference_satisfied"


def test_complete_rest_capacity_proof_gross_net_equivalence_and_unknown_duration_behavior():
    candidate = generate_training_days_v3(allocation(days=7, rowing=20), capacities(*([100] * 7)))
    dates = [day.date for day in candidate.days]
    period_id = candidate.components[0].allocation_segment_id
    rows = [{"exposure_id": "fixed", "date": dates[0].isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": 30}]
    def result(capacity_values, semantics, evidence_rows=rows):
        constraints = {"rest_intent": {"flexible_sessions_per_week": 1}, "daily_capacity_accounting": {day.isoformat(): {"semantics": semantics} for day in dates}}
        daily = build_recovery_daily_placement_context(candidate_id=semantics, exposure_ledger={"exposures": evidence_rows}, recovery_demand={}, capacity_by_date={day: DailyTrainingCapacity(day, minutes) for day, minutes in zip(dates, capacity_values)}, dated_constraints=constraints).to_dict()
        accounting = build_complete_rest_period_accounting(candidate_id=semantics, candidate=candidate, daily_context=daily, dated_constraints=constraints).to_dict()
        return build_complete_rest_capacity_proof(candidate_id=semantics, candidate=candidate, daily_context=daily, rest_accounting=accounting, authorized_workload_by_period={period_id: 520}).to_dict()["periods"][0]
    gross, net = result([90] * 7, "gross_available_before_candidate_accounting"), result([60, *([90] * 6)], "net_after_fixed_commitments")
    assert (gross["aggregate_capacity_before_additional_rest_minutes"], gross["remaining_capacity_upper_bound_minutes"], gross["classification"]) == (600, 510, "proven_aggregate_capacity_shortfall")
    assert (net["aggregate_capacity_before_additional_rest_minutes"], net["remaining_capacity_upper_bound_minutes"], net["classification"]) == (600, 510, "proven_aggregate_capacity_shortfall")
    unknown_rows = [{"exposure_id": "unknown", "date": dates[0].isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": None}]
    assert result([90] * 7, "gross_available_before_candidate_accounting", unknown_rows)["classification"] == "unresolved_capacity_or_rest_preference_evidence"
    assert result([60, *([90] * 6)], "net_after_fixed_commitments", unknown_rows)["classification"] == "proven_aggregate_capacity_shortfall"


def test_r4_runtime_complete_rest_proof_is_conserved_candidate_independent_and_nonselecting():
    days = 7
    capacity = capacities(70, 70, 70, 70, 70, 90, 90)
    dated = {"rest_intent": {"flexible_sessions_per_week": 1},
             "daily_capacity_accounting": {(START + timedelta(days=index)).isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for index in range(days)}}
    shortfall = generate_training_days_v3(
        allocation(days=days, rowing=501), capacity,
        recovery_context={"dated_constraints": dated, "exposure_ledger": {"version": "runtime", "exposures": ()}},
    )
    shortfall_placement = shortfall.preference_context["recovery_placement"]
    shortfall_proof = shortfall_placement["complete_rest_capacity_proof"]["periods"][0]
    assert shortfall_proof["authorized_generated_workload_minutes"] == 501
    assert shortfall_proof["remaining_capacity_upper_bound_minutes"] == 460
    assert shortfall_proof["proven_shortfall_minutes"] == 41
    assert shortfall_proof["classification"] == "proven_aggregate_capacity_shortfall"
    assert shortfall_placement["search"]["r5_r6_called"] is False
    assert sum(item.duration_minutes for item in shortfall.components) == 501
    result_contract = shortfall_placement["recovery_placement_result"]
    assert result_contract["original_candidate_id"] == result_contract["selected_candidate_id"] == "original"
    assert result_contract["conservation"]["physical_minutes_original"] == result_contract["conservation"]["physical_minutes_selected"] == 501
    assert shortfall_placement["recovery_reconciliation_evidence"][0]["kind"] == "proven_aggregate_capacity_shortfall"
    assert shortfall_placement["recovery_reconciliation_evidence"][0]["authority_status"] == "diagnostic_only_reconciliation_not_started"
    handoff = shortfall_placement["recovery_reconciliation_handoff"]
    assert handoff["original_candidate_id"] == handoff["selected_candidate_id"] == "original"
    shortfall_record = next(item for item in handoff["records"] if item["classification"] == "proven_aggregate_capacity_shortfall")
    assert shortfall_record["problem_id"] == f"recovery_reconciliation:capacity_shortfall:{shortfall_proof['allocation_period_id']}"
    assert shortfall_record["downstream_owner"] == "F5d_authorized_upstream_prescription_reconsideration"
    assert shortfall_record["authority_status"] == "diagnostic_only_reconciliation_not_started"
    sufficient = generate_training_days_v3(
        allocation(days=days, rowing=450), capacity,
        recovery_context={"dated_constraints": dated, "exposure_ledger": {"version": "runtime", "exposures": ()}},
    )
    sufficient_proof = sufficient.preference_context["recovery_placement"]["complete_rest_capacity_proof"]["periods"][0]
    assert sufficient_proof["classification"] == "aggregate_capacity_sufficient_placement_unproven"
    assert sufficient_proof["remaining_capacity_upper_bound_minutes"] == 460
    original, widened = _widened_two_day_strength_easy_calendar()
    strength = next(item for item in original.components if item.physical_category is PhysicalCategory.STRENGTH)
    target = original.days[1].date
    result = _apply_recovery_aware_placement(
        original, capacity_by_date=widened,
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 1},
                                                "daily_capacity_accounting": {day.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for day in original.days}},
                          "exposure_ledger": {"version": "runtime", "exposures": ()}},
        candidate_paths={"move": ((strength.component_id, target),)},
    )
    placement = result.preference_context["recovery_placement"]
    proofs = placement["complete_rest_capacity_proof_by_candidate"]
    candidate_id = f"{strength.component_id}@{target.isoformat()}"
    assert proofs["original"]["periods"][0]["authorized_generated_workload_minutes"] == proofs[candidate_id]["periods"][0]["authorized_generated_workload_minutes"]
    assert proofs["original"]["periods"][0]["remaining_capacity_upper_bound_minutes"] == proofs[candidate_id]["periods"][0]["remaining_capacity_upper_bound_minutes"]
    assert placement["search"]["r5_r6_called"] is False


def test_recovery_reconciliation_handoff_is_immutable_deterministic_and_deduplicated():
    placement = {
        "original_candidate_id": "original", "selected_candidate_id": "selected",
        "complete_rest_capacity_proof": {"periods": (
            {"allocation_period_id": "period", "classification": "proven_aggregate_capacity_shortfall", "limitations": ("evidence",)},
            {"allocation_period_id": "period", "classification": "proven_aggregate_capacity_shortfall", "limitations": ("evidence",)},
        )},
        "candidate_comparisons": {"selected": {"material_unknowns": ("finding",), "unmatched_material": (), "incomparable": ()}},
        "candidate_contextual_findings": {"selected": ({"finding_id": "optional", "evidence_status": "nonessential_unknown", "provenance": ("fixture",)},)},
        "search": {"termination": "evaluation_cap"},
    }
    handoff = build_recovery_reconciliation_handoff(placement=placement)
    assert handoff == build_recovery_reconciliation_handoff(placement=placement)
    assert [item["problem_id"] for item in handoff.records] == [
        "recovery_reconciliation:bounded_search",
        "recovery_reconciliation:capacity_shortfall:period",
        "recovery_reconciliation:comparative:finding",
        "recovery_reconciliation:nonessential:optional",
    ]
    with pytest.raises(TypeError):
        handoff.records[0]["classification"] = "changed"


def test_r4_constructs_candidate_specific_recovery_contextual_findings():
    """D.B.3c.1 uses production projection/accounting, not supplied findings."""
    original = generate_training_days_v3(allocation(days=7, rowing=20), capacities(*([60] * 7)))
    component = original.components[0]
    original_day = next(day.date for day in original.days if component in day.components)
    target = next(day.date for day in original.days if day.date != original_day)
    period_id = component.allocation_segment_id
    constraints = {
        "rest_intent": {"flexible_sessions_per_week": 1},
        "planned_complete_rest_dates": (original_day.isoformat(),),
        "daily_capacity_accounting": {
            day.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"}
            for day in original.days
        },
    }
    result = _apply_recovery_aware_placement(
        original,
        capacity_by_date={day.date: DailyTrainingCapacity(day.date, 60) for day in original.days},
        recovery_context={"dated_constraints": constraints, "exposure_ledger": {"version": "fixture", "exposures": ()}},
        candidate_paths={"free_planned_rest": ((component.component_id, target),)},
    )
    placement = result.preference_context["recovery_placement"]
    candidate_id = f"{component.component_id}@{target.isoformat()}"
    original_findings = {item["finding_id"]: item for item in placement["candidate_contextual_findings"]["original"]}
    alternative_findings = {item["finding_id"]: item for item in placement["candidate_contextual_findings"][candidate_id]}
    preference_id = f"recovery:flexible_complete_rest:{period_id}"
    planned_id = f"recovery:planned_complete_rest:{period_id}:{original_day.isoformat()}"
    assert original_findings[preference_id]["evidence_status"] == "supported_concern"
    assert original_findings[planned_id]["evidence_status"] == "supported_concern"
    assert alternative_findings[preference_id]["evidence_status"] == "supported_favorable"
    assert alternative_findings[planned_id]["evidence_status"] == "supported_favorable"
    assert alternative_findings[preference_id]["provenance"] == ("complete_rest_period_accounting", "recovery_intent")
    comparison = placement["candidate_comparisons"][candidate_id]
    assert preference_id in comparison["supported_improvements"]
    assert comparison["supported_dominance"] is True
    assert placement["selected_candidate_id"] == candidate_id
    assert sum(item.duration_minutes for item in result.components) == sum(item.duration_minutes for item in original.components)
    assert placement["search"]["r5_r6_called"] is False


def test_r4_does_not_select_additional_rest_beyond_supported_preference():
    original = generate_training_days_v3(allocation(days=7, rowing=20), capacities(*([60] * 7)))
    component = original.components[0]
    original_day = next(day.date for day in original.days if component in day.components)
    target = next(day.date for day in original.days if day.date != original_day)
    planned = original.days[-1].date
    result = _apply_recovery_aware_placement(
        original,
        capacity_by_date={day.date: DailyTrainingCapacity(day.date, 60) for day in original.days},
        recovery_context={
            "dated_constraints": {
                "rest_intent": {"flexible_sessions_per_week": 1},
                "planned_complete_rest_dates": (planned.isoformat(),),
                "daily_capacity_accounting": {day.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for day in original.days},
            },
            "exposure_ledger": {"version": "fixture", "exposures": ()},
        },
        candidate_paths={"additional_empty_date": ((component.component_id, target),)},
    )
    placement = result.preference_context["recovery_placement"]
    candidate_id = f"{component.component_id}@{target.isoformat()}"
    comparison = placement["candidate_comparisons"][candidate_id]
    period_id = component.allocation_segment_id
    preference_id = f"recovery:flexible_complete_rest:{period_id}"
    findings = {item["finding_id"]: item for item in placement["candidate_contextual_findings"][candidate_id]}
    assert findings[preference_id]["evidence_status"] == "supported_favorable"
    assert comparison["supported_improvements"] == ()
    assert comparison["supported_dominance"] is False
    assert placement["selected_candidate_id"] == "original"
    assert placement["search"]["r5_r6_called"] is False


def test_r4_keeps_competing_rest_benefit_and_new_primary_easy_uncertainty_visible():
    generated = generate_training_days_v3(allocation(days=3, rowing=20, strength_exposures=1), capacities(65, 65, 65))
    easy = next(item for item in generated.components if item.physical_category is PhysicalCategory.ROWING_SPECIFIC)
    strength = next(item for item in generated.components if item.physical_category is PhysicalCategory.STRENGTH)
    original = TrainingDayPlanResult(tuple(
        replace(day, available_minutes=65, state=TrainingDayState.PLANNED_TRAINING if index in {0, 1} else TrainingDayState.UNUSED_AVAILABLE,
                components=(replace(easy, primary=True, physiological_band="UT2"),) if index == 0 else (strength,) if index == 1 else ())
        for index, day in enumerate(generated.days)
    ), generated.diagnostics, generated.infeasibilities, generated.race_events, generated.preference_context)
    canonical = {"version": "fixture", "exposures": ()}
    payloads = [{
        "component_id": item.component_id, "source_lineage_id": item.source_lineage_id,
        "date": day.date.isoformat(), "physical_category": item.physical_category.value,
        "modality": item.modality.value if item.modality else None, "purpose": item.purpose.value,
        "physiological_band": item.physiological_band, "duration_minutes": item.duration_minutes,
    } for day in original.days for item in day.components]
    ledger = project_prospective_candidate_exposure_ledger(canonical_ledger=canonical, candidate_id="original", components=payloads)
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    protection = build_protection_requirements(
        recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={},
        developmental_roles={f"component:{easy.component_id}": "primary_developmental"},
        evaluation_stage="post_materialization_candidate",
    ).to_dict()
    planned = original.days[1].date
    result = _apply_recovery_aware_placement(
        original, capacity_by_date={day.date: DailyTrainingCapacity(day.date, 65) for day in original.days},
        recovery_context={
            "dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 1}, "planned_complete_rest_dates": (planned.isoformat(),),
                                  "daily_capacity_accounting": {day.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for day in original.days}},
            "exposure_ledger": canonical, "recovery_demand": demand, "protection_requirements": protection,
        }, candidate_paths={"combine_on_primary_easy": ((strength.component_id, original.days[0].date),)},
    )
    placement = result.preference_context["recovery_placement"]
    candidate_id = f"{strength.component_id}@{original.days[0].date.isoformat()}"
    comparison = placement["candidate_comparisons"][candidate_id]
    period_id = strength.allocation_segment_id
    assert f"recovery:flexible_complete_rest:{period_id}" not in comparison["supported_improvements"]
    assert f"recovery:planned_complete_rest:{period_id}:{planned.isoformat()}" in comparison["supported_improvements"]
    assert comparison["supported_dominance"] is False
    assert comparison["unmatched_material"] or comparison["material_unknowns"] or comparison["incomparable"]
    assert placement["selected_candidate_id"] != candidate_id
    assert sum(item.duration_minutes for item in result.components) == sum(item.duration_minutes for item in original.components)
    assert placement["search"]["r5_r6_called"] is False


def test_recovery_candidate_two_operation_paths_have_canonical_order_invariance():
    original, capacity = _widened_two_day_strength_easy_calendar()
    strength = next(item for item in original.components if item.physical_category is PhysicalCategory.STRENGTH)
    easy = next(item for item in original.components if item.purpose is TrainingComponentPurpose.EASY_AEROBIC)
    strength_day = next(day.date for day in original.days if strength in day.components)
    easy_day = next(day.date for day in original.days if easy in day.components)
    result = _apply_recovery_aware_placement(
        original, capacity_by_date=capacity,
        recovery_context={"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}},
        candidate_paths={
            "strength_then_easy": ((strength.component_id, easy_day), (easy.component_id, strength_day)),
            "easy_then_strength": ((easy.component_id, strength_day), (strength.component_id, easy_day)),
        },
    )
    placement = result.preference_context["recovery_placement"]
    paths = {item["path"]: item for item in placement["candidate_path_observations"]}
    first, second = paths["strength_then_easy"], paths["easy_then_strength"]
    assert first["candidate_id"] == second["candidate_id"]
    assert first["eligibility"] == second["eligibility"] == "eligible"
    assert first["guard_reasons"] == second["guard_reasons"] == ()
    assert paths["strength_then_easy"]["deduplicated"] is True
    canonical = first["candidate_id"]
    eligibility = {item["candidate_id"]: item for item in placement["candidate_eligibility"]}
    assert eligibility[canonical]["eligibility"] == "eligible"
    assert sum(item.duration_minutes for item in original.components) == sum(item.duration_minutes for item in result.components) == 65
    assert {item.component_id for item in original.components} == {item.component_id for item in result.components}


@pytest.mark.parametrize("limits", (
    {"max_evaluations": 13, "max_first_operation_alternatives": 8,
     "max_second_operation_alternatives": 4, "max_raw_generation_attempts": 52},
    {"max_evaluations": 37, "max_first_operation_alternatives": 24,
     "max_second_operation_alternatives": 12, "max_raw_generation_attempts": 240},
    {"max_evaluations": 73, "max_first_operation_alternatives": 48,
     "max_second_operation_alternatives": 24, "max_raw_generation_attempts": 292},
    {"max_evaluations": 145, "max_first_operation_alternatives": 96,
     "max_second_operation_alternatives": 48, "max_raw_generation_attempts": 580},
))
def test_private_benchmark_search_limits_are_deterministic_and_do_not_change_default(limits):
    original, capacity = _widened_two_day_strength_easy_calendar()
    context = {"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}}
    experimental = _apply_recovery_aware_placement(
        original, capacity_by_date=capacity, recovery_context=context, search_limits=limits,
        benchmark_measurement=True,
    )
    repeated = _apply_recovery_aware_placement(
        original, capacity_by_date=capacity, recovery_context=context, search_limits=limits,
    )
    baseline = _apply_recovery_aware_placement(
        original, capacity_by_date=capacity, recovery_context=context,
    )
    search = experimental.preference_context["recovery_placement"]["search"]
    assert {key: search[key] for key in limits} == limits
    assert search["evaluations"] <= limits["max_evaluations"]
    assert search["raw_generation_attempts"] <= limits["max_raw_generation_attempts"]
    assert search["r5_r6_called"] is False
    measurement = search["measurement"]
    assert measurement["original_candidate_evaluations"] == 1
    assert measurement["distinct_evaluated_candidates"] == search["evaluations"]
    assert measurement["eligible_evaluated_candidates"] == search["evaluations"]
    assert measurement["first_operation_evaluations"] + measurement["second_operation_evaluations"] + 1 == search["evaluations"]
    assert measurement["elapsed_search_ms"] >= 0
    assert measurement["attempted_allocation_period_ids"] == measurement["evaluated_allocation_period_ids"]
    assert len(measurement["attempted_allocation_period_ids"]) == 1
    experimental_payload = experimental.preference_context["recovery_placement"]
    repeated_payload = repeated.preference_context["recovery_placement"]
    experimental_search = dict(experimental_payload["search"])
    repeated_search = dict(repeated_payload["search"])
    experimental_search.pop("measurement")
    assert experimental_payload["selected_candidate_id"] == repeated_payload["selected_candidate_id"]
    assert experimental_payload["placement_changes"] == repeated_payload["placement_changes"]
    assert experimental_payload["candidate_comparisons"] == repeated_payload["candidate_comparisons"]
    assert experimental_payload["selection_status"] == repeated_payload["selection_status"]
    assert experimental_search == repeated_search
    assert baseline.preference_context["recovery_placement"]["search"]["max_evaluations"] == 37
    assert baseline.preference_context["recovery_placement"]["search"]["max_raw_generation_attempts"] == 240
    assert "measurement" not in baseline.preference_context["recovery_placement"]["search"]
    assert sum(item.duration_minutes for item in experimental.components) == sum(item.duration_minutes for item in original.components)


def test_explicit_benchmark_paths_are_counted_and_deduplicated_without_changing_automatic_semantics():
    original = generate_training_days_v3(allocation(days=3, rowing=20), capacities(60, 60, 60))
    component = original.components[0]
    target = original.days[1].date
    common = {
        "capacity_by_date": {day.date: DailyTrainingCapacity(day.date, 60) for day in original.days},
        "recovery_context": {"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}},
        "benchmark_measurement": True,
    }
    automatic = _apply_recovery_aware_placement(original, **common)
    explicit = _apply_recovery_aware_placement(
        original, **common, candidate_paths={"path": ((component.component_id, target),)},
    )
    automatic_search = automatic.preference_context["recovery_placement"]["search"]
    search = explicit.preference_context["recovery_placement"]["search"]
    measurement = search["measurement"]
    assert search["raw_generation_attempts"] == 3
    assert search["evaluations"] == 3
    assert measurement["original_candidate_evaluations"] == 1
    assert measurement["first_operation_evaluations"] == 2
    assert measurement["second_operation_evaluations"] == 0
    assert measurement["duplicate_generation_attempts"] == 1
    assert measurement["hard_ineligible_candidates"] == 0
    assert measurement["first_operation_evaluations"] + measurement["second_operation_evaluations"] + 1 == search["evaluations"]
    assert sum(measurement["operation_types_attempted"].values()) == search["raw_generation_attempts"]
    assert automatic_search["raw_generation_attempts"] == 2
    assert automatic_search["evaluations"] == 3
    fixed_rest = _apply_recovery_aware_placement(
        original,
        capacity_by_date={
            day.date: DailyTrainingCapacity(day.date, 60, fixed_rest=day.date == target)
            for day in original.days
        },
        recovery_context=common["recovery_context"],
        candidate_paths={"ineligible": ((component.component_id, target),)},
        benchmark_measurement=True,
    ).preference_context["recovery_placement"]["search"]
    assert fixed_rest["raw_generation_attempts"] == 2
    assert fixed_rest["measurement"]["hard_ineligible_candidates"] == 1
    assert fixed_rest["rejection_counts"] == {"daily_capacity_or_fixed_rest": 1}
