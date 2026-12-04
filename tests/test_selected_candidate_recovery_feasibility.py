"""Focused E.B selected-candidate recovery-feasibility foundation coverage."""
from dataclasses import replace
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from rowing_plan.dated_constraints import evaluate_controlled_dated_constraints
from rowing_plan.materialization_v3 import materialize_training_days_v3
from rowing_plan.planning_domain import (
    PhysicalCategory,
    TrainingAllocation,
    TrainingAllocationSegment,
    TrainingComponentPurpose,
    TrainingDay,
    TrainingDayPlanResult,
    TrainingDayState,
)
from rowing_plan.performance_profile import build_athlete_performance_profile, derive_performance_limiter, derive_training_focus
from rowing_plan.prescription_acceptance import build_prescription_acceptance_decision
from rowing_plan.recovery_feasibility import (
    SelectedCandidateEvaluationInput,
    evaluate_selected_candidate_recovery_feasibility,
)
from rowing_plan.recovery_intent import build_recovery_intent
from rowing_plan.protection_requirements import build_protection_requirements
from rowing_plan.recovery_demand import build_recovery_demand_context
from rowing_plan.training_exposure_ledger import project_prospective_candidate_exposure_ledger
from rowing_plan.training_days import normalize_prospective_developmental_demand_evidence
from rowing_plan.rowing_quality_v3 import RowingQualityPlanningContext, generate_rowing_quality_plan
from rowing_plan.training_days import (
    DailyTrainingCapacity,
    _apply_recovery_aware_placement,
    build_complete_rest_capacity_proof,
    build_complete_rest_period_accounting,
    build_recovery_daily_placement_context,
    generate_training_days_v3,
)


DAY = date(2026, 12, 7)


def _allocation(minutes=45):
    segment = TrainingAllocationSegment(DAY, DAY, minutes, minutes, 0, 0, 0, 0, 0, 0, 0, 45, rationale_codes=("fixture",))
    return TrainingAllocation(DAY, DAY, (segment,), minutes, minutes, 0, 0, 0, 0, rationale_codes=("fixture",), confidence="high")


def _artifacts(minutes=45):
    allocation = _allocation(minutes)
    plan = generate_training_days_v3(allocation, (DailyTrainingCapacity(DAY, minutes + 15),))
    assert plan.success
    plan = replace(plan, preference_context={"recovery_placement": {"selected_candidate_id": "original"}})
    materialization = materialize_training_days_v3(plan, allocation=allocation)
    dated = evaluate_controlled_dated_constraints({}, calendar=tuple(
        {"date": item.date.isoformat(), "components": tuple({"category": component.physical_category.value, "modality": component.modality.value if component.modality else None, "purpose": component.purpose.value} for component in item.components)}
        for item in plan.days
    ))
    return allocation, plan, materialization, dated


def _evaluate(**overrides):
    allocation, plan, materialization, dated = _artifacts()
    values = dict(
        authorized_prescription=allocation, authorized_prescription_fingerprint="r2-r5:fixture",
        selected_candidate_id="original", selected_calendar=plan, materialization=materialization,
        structural_validation={"passed": True}, conservation_validation={"passed": True},
        dated_constraint_validation=dated,
    )
    values.update(overrides)
    return evaluate_selected_candidate_recovery_feasibility(SelectedCandidateEvaluationInput(**values))


def _finding(result, identifier):
    return next(item for item in result.findings if item.finding_id == identifier)


def _cycle_intent(source, *, profile=None, cycle=None, reference_minutes=None):
    sustainable = {} if reference_minutes is None else {
        "selected_working_baseline": {"weekly_physical_minutes": reference_minutes, "source": "established_history", "confidence": "high"},
    }
    return build_recovery_intent(
        recovery_demand=source.recovery_demand, baseline={}, tolerance={}, development_recommendation={},
        sustainable_dose=sustainable, category_progression={}, profile=profile or {},
        authoritative_cycle_context=cycle,
    ).to_dict()


def _competition_source(*race_records, next_race_context=None):
    """Small canonical-ledger → demand → protection → E competition path."""
    allocation, plan, materialization, dated = _artifacts()
    payloads = tuple({
        "component_id": component.component_id, "source_lineage_id": component.source_lineage_id,
        "date": day.date.isoformat(), "physical_category": component.physical_category.value,
        "modality": component.modality.value if component.modality else None,
        "purpose": component.purpose.value, "physiological_band": component.physiological_band,
        "duration_minutes": component.duration_minutes,
    } for day in plan.days for component in day.components)
    ledger = project_prospective_candidate_exposure_ledger(
        canonical_ledger={"version": "e-c3b-competition", "exposures": race_records},
        candidate_id="original", components=payloads,
    )
    demand = build_recovery_demand_context(
        exposure_ledger=ledger, evaluation_stage="post_materialization_candidate",
    ).to_dict()
    intent = build_recovery_intent(
        recovery_demand=demand, baseline={}, tolerance={}, development_recommendation={},
        sustainable_dose={}, category_progression={}, profile={}, next_race_context=next_race_context,
    ).to_dict()
    protection = build_protection_requirements(
        recovery_demand=demand, recovery_intent=intent, dated_constraints={},
        development_recommendation={}, evaluation_stage="post_materialization_candidate",
    ).to_dict()
    source = SelectedCandidateEvaluationInput(
        allocation, "r2-r5:e-c3b-competition", "original", plan, materialization,
        structural_validation={"passed": True}, conservation_validation={"passed": True},
        dated_constraint_validation=dated, exposure_ledger=ledger, recovery_demand=demand,
        recovery_intent=intent, protection_requirements=protection,
    )
    return source, demand, intent, protection


def _race_record(identifier, current, *, status="generated_future", duration=45, demand=None, episode_id=None):
    return {
        "exposure_id": identifier, "source_lineage_id": identifier, "date": current.isoformat(),
        "status": status, "source": "fixture", "provenance": ["e-c3b-competition-fixture"],
        "physical_category": "rowing_specific", "purpose": "race", "physiological_band": "RACE",
        "physical_duration_minutes": duration, "known_work_duration_minutes": duration,
        "race_exposure": True, "episode_id": episode_id,
        "race_demand": demand, "data_completeness": "known_duration" if duration is not None else "partial",
        "uncertainty": [] if duration is not None else ["race_physical_duration_unknown"], "limitations": [],
    }


def _assessment_source(records, measurements):
    allocation, plan, materialization, dated = _artifacts()
    payloads = tuple({
        "component_id": component.component_id, "source_lineage_id": component.source_lineage_id,
        "date": day.date.isoformat(), "physical_category": component.physical_category.value,
        "modality": component.modality.value if component.modality else None,
        "purpose": component.purpose.value, "physiological_band": component.physiological_band,
        "duration_minutes": component.duration_minutes,
    } for day in plan.days for component in day.components)
    ledger = project_prospective_candidate_exposure_ledger(
        canonical_ledger={"version": "e-c3b-assessment", "exposures": records}, candidate_id="original", components=payloads,
    )
    evidence = SimpleNamespace(measurements=tuple(measurements))
    demand = build_recovery_demand_context(
        exposure_ledger=ledger, evaluation_stage="post_materialization_candidate", physiological_evidence=evidence,
    ).to_dict()
    protection = build_protection_requirements(
        recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={},
        evaluation_stage="post_materialization_candidate",
    ).to_dict()
    source = SelectedCandidateEvaluationInput(
        allocation, "r2-r5:e-c3b-assessment", "original", plan, materialization,
        structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation=dated,
        exposure_ledger=ledger, recovery_demand=demand, protection_requirements=protection,
    )
    return source, demand, protection


def _assessment_record(identifier, current, *, status="assessment_evidence", lineage=None, duration=None):
    return {
        "exposure_id": identifier, "source_lineage_id": lineage or identifier.removeprefix("assessment:"),
        "date": current.isoformat(), "status": status, "source": "assessment_evidence",
        "provenance": ["e-c3b-assessment-fixture"], "physical_category": None, "modality": "erg",
        "purpose": "assessment", "physiological_band": None, "physical_duration_minutes": duration,
        "known_work_duration_minutes": None, "race_exposure": False, "assessment_exposure": True,
        "recovery_or_technical_purpose": False, "data_completeness": "partial", "uncertainty": [], "limitations": [],
    }


def _restoration_source(*, profile, sustainable, records=()):
    allocation, plan, materialization, dated = _artifacts()
    demand = build_recovery_demand_context(
        exposure_ledger={"version": "e-c3c-restoration", "exposures": records},
        evaluation_stage="post_materialization_candidate",
    ).to_dict()
    intent = build_recovery_intent(
        recovery_demand=demand, baseline={}, tolerance={}, development_recommendation={},
        sustainable_dose=sustainable, category_progression={}, profile=profile,
    ).to_dict()
    source = SelectedCandidateEvaluationInput(
        allocation, "r2-r5:e-c3c-restoration", "original", plan, materialization,
        structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation=dated,
        exposure_ledger={"version": "e-c3c-restoration", "exposures": records}, recovery_demand=demand, recovery_intent=intent,
    )
    return source, demand, intent


def test_selected_candidate_foundation_closes_its_declared_scope_without_claiming_comprehensive_recovery():
    result = _evaluate()
    assert _finding(result, "recovery-feasibility:selected-candidate-identity").disposition == "supported_feasible_opportunity"
    assert _finding(result, "recovery-feasibility:materialization-completeness").disposition == "supported_feasible_opportunity"
    assert _finding(result, "recovery-feasibility:dated-hard-constraints").disposition == "supported_feasible_opportunity"
    assert result.coverage.coverage_complete is True
    assert result.aggregate.disposition == "supported_feasible_opportunity"
    assert "required:contextual-recovery-relationships" not in result.coverage.required_requirement_ids
    assert not any(item.relationship == "selected_candidate_recovery_feasibility" for item in result.findings)


def test_competition_taper_context_preserves_priority_demand_separation_without_readiness_claim():
    race = _race_record(
        "race:upcoming-a", DAY + timedelta(days=3),
        demand={"event_type": "head", "effort_intent": "maximal", "event_count": 1, "priority": "A"},
    )
    source, demand, intent, protection = _competition_source(race, next_race_context={"days_to_race": 3, "priority": "A"})
    result = evaluate_selected_candidate_recovery_feasibility(source)
    characteristic = next(item for item in demand["exposure_characteristics"] if item["exposure_id"] == "race:upcoming-a")
    finding = _finding(result, "recovery-feasibility:competition:race:race:upcoming-a")
    taper = _finding(result, "recovery-feasibility:competition:taper-intent")
    assert characteristic["race_demand"]["priority"] == "A"
    assert intent["overall_intent"] == "taper"
    assert protection["race_shadow_guidance"][0]["classification"] == "single_maximal_head_race"
    assert (finding.requirement_authority, finding.disposition) == ("advisory", "supported_developmental_concern")
    assert finding.affected_dates == (DAY + timedelta(days=3),)
    assert taper.disposition == "not_evaluated"
    assert "reduced_minutes_do_not_establish_readiness" in taper.limitations


def test_connected_competition_episode_preserves_each_event_once_without_stacking_recovery():
    first = _race_record(
        "race:episode-one", DAY + timedelta(days=1), status="completed_actual", duration=60, episode_id="episode:championship",
        demand={"event_type": "sprint", "effort_intent": "maximal", "event_count": 1, "priority": "B"},
    )
    second = _race_record(
        "race:episode-two", DAY + timedelta(days=4), duration=None, episode_id="episode:championship",
        demand={"event_type": "head", "effort_intent": "maximal", "event_count": 1, "priority": "B"},
    )
    source, demand, _intent, protection = _competition_source(first, second)
    result = evaluate_selected_candidate_recovery_feasibility(source)
    episode = _finding(result, "recovery-feasibility:competition:episode:connected_competition:1")
    record = {item["exposure_id"]: item for item in demand["exposure_characteristics"]}
    assert protection["competition_context"][0]["event_ids"] == ["race:episode-one", "race:episode-two"]
    assert protection["competition_context"][0]["episode_ids"] == ["episode:championship"]
    assert record["race:episode-one"]["status"] == "completed_actual"
    assert record["race:episode-two"]["status"] == "generated_future"
    assert record["race:episode-two"]["physical_duration_minutes"] is None
    assert episode.exposure_ids == ("race:episode-one", "race:episode-two")
    assert episode.affected_dates == (DAY + timedelta(days=1), DAY + timedelta(days=4))
    assert episode.disposition == "not_evaluated"
    assert "connected_competition_event_load_not_duplicated" in episode.limitations
    assert "no_stacked_recovery_or_taper" in episode.limitations
    duration = _finding(result, "recovery-feasibility:competition:duration:race:episode-two")
    assert (duration.applicability, duration.disposition) == ("unknown", "material_unresolved_feasibility")
    assert "competition_physical_duration_unknown" in duration.uncertainty


def test_insufficient_competition_demand_remains_unresolved_without_positive_feasibility():
    unknown = _race_record("race:unknown", DAY + timedelta(days=2), duration=None, demand=None)
    unrelated = _race_record(
        "race:unrelated", DAY + timedelta(days=12),
        demand={"event_type": "head", "effort_intent": "maximal", "event_count": 1, "priority": "C"},
    )
    source, _demand, _intent, protection = _competition_source(unknown, unrelated)
    result = evaluate_selected_candidate_recovery_feasibility(source)
    unknown_finding = _finding(result, "recovery-feasibility:competition:race:race:unknown")
    assert next(item for item in protection["race_shadow_guidance"] if item["exposure_id"] == "race:unknown")["status"] == "insufficient_evidence_to_classify_op18_envelope"
    assert unknown_finding.disposition == "material_unresolved_feasibility"
    assert unknown_finding.evidence_sufficiency == "insufficient"
    assert unknown_finding.requirement_authority == "advisory"
    assert "competition_event_demand_or_duration_insufficient" in unknown_finding.uncertainty


def test_existing_applied_post_competition_guard_remains_hard_without_creating_clearance():
    race = _race_record(
        "race:completed", DAY, status="completed_actual",
        demand={"event_type": "sprint", "effort_intent": "maximal", "event_count": 1, "priority": "B"},
    )
    source, _demand, _intent, _protection = _competition_source(race)
    source = replace(source, dated_constraint_validation={
        "known_feasible": False,
        "hard_restriction_violations": ({"code": "projected_race_hard_recovery:race:completed", "date": (DAY + timedelta(days=1)).isoformat()},),
    })
    result = evaluate_selected_candidate_recovery_feasibility(source)
    finding = _finding(result, "recovery-feasibility:competition:applied-guard:projected_race_hard_recovery:race:completed:2026-12-08")
    assert (finding.requirement_authority, finding.disposition) == ("hard", "established_applicable_infeasibility")
    assert "guard_expiry_does_not_establish_recovery_clearance" in finding.limitations


def test_completed_maximal_assessment_protocol_reaches_e_with_unknown_total_session_duration():
    record = _assessment_record("assessment:two-k", DAY)
    measurement = SimpleNamespace(measurement_id="two-k", protocol="two_k", effort_intent="maximal", duration_seconds=480)
    source, demand, protection = _assessment_source((record,), (measurement,))
    result = evaluate_selected_candidate_recovery_feasibility(source)
    characteristic = next(item for item in demand["exposure_characteristics"] if item["exposure_id"] == "assessment:two-k")
    assessment = next(item for item in protection["assessment_considerations"] if item["exposure_id"] == "assessment:two-k")
    finding = _finding(result, "recovery-feasibility:assessment:assessment:two-k")
    duration = _finding(result, "recovery-feasibility:assessment:duration:assessment:two-k")
    assert characteristic["assessment"] == {"measurement_id": "two-k", "protocol": "two_k", "effort_intent": "maximal", "duration_seconds": 480, "rate_capped": False}
    assert assessment["full_session_duration_status"] == "unknown_not_invented"
    assert (finding.requirement_authority, finding.applicability, finding.disposition) == ("advisory", "applicable", "supported_developmental_concern")
    assert (duration.applicability, duration.disposition) == ("unknown", "material_unresolved_feasibility")
    assert "assessment_total_duration_not_invented" in duration.limitations


@pytest.mark.parametrize(("effort", "expected"), (("submaximal", "supported_developmental_concern"), (None, "material_unresolved_feasibility")))
def test_assessment_effort_distinctions_remain_scoped(effort, expected):
    record = _assessment_record("assessment:steady", DAY)
    measurement = SimpleNamespace(measurement_id="steady", protocol="steady_state", effort_intent=effort, duration_seconds=1200)
    source, demand, _protection = _assessment_source((record,), (measurement,))
    result = evaluate_selected_candidate_recovery_feasibility(source)
    characteristic = next(item for item in demand["exposure_characteristics"] if item["exposure_id"] == "assessment:steady")
    finding = _finding(result, "recovery-feasibility:assessment:assessment:steady")
    assert characteristic["assessment"]["effort_intent"] == effort
    assert finding.disposition == expected
    assert finding.requirement_authority == "advisory"


def test_shared_assessment_lineage_and_uncompleted_assessment_do_not_duplicate_completed_physical_demand():
    physical = {
        "exposure_id": "historical:assessment-session", "source_lineage_id": "two-k", "date": DAY.isoformat(),
        "status": "completed_actual", "source": "completed_history", "provenance": ["e-c3b-assessment-fixture"],
        "physical_category": "rowing_specific", "modality": "erg", "purpose": "easy_aerobic", "physical_duration_minutes": 40,
        "known_work_duration_minutes": None, "race_exposure": False, "assessment_exposure": False,
        "recovery_or_technical_purpose": False, "data_completeness": "known_duration", "uncertainty": [], "limitations": [],
    }
    duplicate_one = _assessment_record("assessment:two-k-one", DAY, lineage="two-k")
    duplicate_two = _assessment_record("assessment:two-k-two", DAY, lineage="two-k")
    uncompleted = _assessment_record("assessment:planned", DAY + timedelta(days=1), status="planned_uncompleted")
    measurements = (
        SimpleNamespace(measurement_id="two-k", protocol="two_k", effort_intent="maximal", duration_seconds=480),
        SimpleNamespace(measurement_id="planned", protocol="two_k", effort_intent="maximal", duration_seconds=480),
    )
    source, demand, _protection = _assessment_source((physical, duplicate_one, duplicate_two, uncompleted), measurements)
    result = evaluate_selected_candidate_recovery_feasibility(source)
    shared = _finding(result, "recovery-feasibility:assessment:shared-lineage:two-k")
    planned = _finding(result, "recovery-feasibility:assessment:assessment:planned")
    records = {item["exposure_id"]: item for item in demand["exposure_characteristics"]}
    assert records["historical:assessment-session"]["physical_duration_minutes"] == 40
    assert records["assessment:planned"]["observation_kind"] == "historical_uncompleted_prescription"
    assert shared.exposure_ids == ("assessment:two-k-one", "assessment:two-k-two")
    assert shared.disposition == "material_unresolved_feasibility"
    assert (planned.applicability, planned.disposition) == ("not_applicable", "supported_not_applicable")
    assert "planned_uncompleted_assessment_is_audit_evidence_not_completed_physical_demand" in planned.limitations


def test_documented_ordinary_interruption_preserves_scoped_restoration_and_comparative_reference():
    source, _demand, intent = _restoration_source(
        profile={"training_context": {"documented_training_interruption": True}},
        sustainable={"selected_working_baseline": {"weekly_physical_minutes": 100, "source": "actual", "confidence": "high"}},
    )
    result = evaluate_selected_candidate_recovery_feasibility(source)
    context = _finding(result, "recovery-feasibility:interruption:documented-restoration")
    comparative = _finding(result, "recovery-feasibility:interruption:comparative-restoration")
    assert intent["overall_intent"] == "restoration"
    assert intent["resumption_restoration_progression"]["restoration"] == "toward_previously_tolerated_dose_only_when_established"
    assert context.disposition == "supported_feasible_opportunity"
    assert comparative.disposition == "supported_feasible_opportunity"
    assert "supported_relative_restoration_evidence_not_recovery_suitability_or_dose_authority" in comparative.limitations


def test_missing_history_and_health_return_remain_distinct_unresolved_contexts():
    sparse, _demand, sparse_intent = _restoration_source(profile={}, sustainable={})
    health, _health_demand, health_intent = _restoration_source(
        profile={"training_context": {"health_return_state": "restricted_participation"}}, sustainable={},
    )
    health = replace(health, dated_constraint_validation={
        "known_feasible": False,
        "hard_restriction_violations": ({"code": "health_restriction_authoritative", "date": DAY.isoformat()},),
    })
    sparse_result = evaluate_selected_candidate_recovery_feasibility(sparse)
    health_result = evaluate_selected_candidate_recovery_feasibility(health)
    history = _finding(sparse_result, "recovery-feasibility:interruption:history-coverage")
    restriction = _finding(health_result, "recovery-feasibility:interruption:health-return-context")
    assert sparse_intent["overall_intent"] == "maintenance"
    assert health_intent["overall_intent"] == "unresolved"
    assert "missing_or_incomplete_history_does_not_establish_inactivity_or_interruption" in history.limitations
    assert restriction.disposition == "material_unresolved_feasibility"
    assert "restriction_expiry_does_not_establish_clearance" in restriction.limitations
    assert _finding(health_result, "recovery-feasibility:dated-hard-constraints").disposition == "established_applicable_infeasibility"


def test_planned_uncompleted_training_remains_audit_only_without_catch_up_obligation():
    planned = {
        "exposure_id": "historical:planned", "source_lineage_id": "planned", "date": DAY.isoformat(),
        "status": "planned_uncompleted", "source": "completed_history", "provenance": ["e-c3c-restoration-fixture"],
        "physical_category": "rowing_specific", "purpose": "easy_aerobic", "physical_duration_minutes": 60,
        "strength_exposure": False, "race_exposure": False, "assessment_exposure": False,
        "recovery_or_technical_purpose": False, "uncertainty": [], "limitations": [],
    }
    source, demand, _intent = _restoration_source(profile={}, sustainable={}, records=(planned,))
    result = evaluate_selected_candidate_recovery_feasibility(source)
    finding = _finding(result, "recovery-feasibility:interruption:uncompleted:historical:planned")
    record = next(item for item in demand["exposure_characteristics"] if item["exposure_id"] == "historical:planned")
    assert record["active_demand_eligible"] is False
    assert (finding.applicability, finding.disposition) == ("not_applicable", "supported_not_applicable")
    assert "no_catch_up_or_training_debt_obligation" in finding.limitations


def test_structural_failure_does_not_erase_independent_complete_rest_shortfall_evidence():
    result = _evaluate(
        structural_validation={"passed": False},
        complete_rest_capacity_proof={"periods": ({"allocation_period_id": "r3:2026-12-07:2026-12-07", "classification": "proven_aggregate_capacity_shortfall", "accounting_basis": "gross"},)},
        reconciliation_handoff={"records": ({"problem_id": "recovery_reconciliation:capacity_shortfall:r3:2026-12-07:2026-12-07", "allocation_period_id": "r3:2026-12-07:2026-12-07"},)},
    )
    assert result.aggregate.disposition == "structural_failure_prevents_meaningful_evaluation"
    rest = _finding(result, "recovery-feasibility:rest-proof:r3:2026-12-07:2026-12-07")
    assert rest.requirement_authority == "preference"
    assert rest.disposition == "established_applicable_infeasibility"
    assert rest.downstream_owner == "F5d_authorized_upstream_prescription_reconsideration"
    assert "reconciliation_handoff:recovery_reconciliation:capacity_shortfall:r3:2026-12-07:2026-12-07" in rest.evidence_references
    records = result.reconciliation_handoff.to_dict()["records"]
    assert len(records) == 1
    assert records[0]["problem_id"] == "recovery_reconciliation:capacity_shortfall:r3:2026-12-07:2026-12-07"
    assert records[0]["recovery_feasibility_finding_ids"] == (rest.finding_id,)


def test_lineage_mismatch_and_hard_dated_violation_cannot_be_covered_as_positive():
    allocation, plan, materialization, _dated = _artifacts()
    constraints = {"effective_dates": ({"date": DAY.isoformat(), "fixed_rest": True},), "rest_intent": {}, "combined_session": {}}
    hard_dated = evaluate_controlled_dated_constraints(constraints, calendar=({"date": DAY.isoformat(), "components": ({"category": "rowing_specific", "modality": "erg", "purpose": "easy_aerobic"},)},))
    result = evaluate_selected_candidate_recovery_feasibility(SelectedCandidateEvaluationInput(
        allocation, "r2-r5:fixture", "different-selected-id", plan, materialization,
        structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation=hard_dated,
    ))
    assert _finding(result, "recovery-feasibility:selected-candidate-identity").disposition == "material_unresolved_feasibility"
    assert _finding(result, "recovery-feasibility:dated-hard-constraints").disposition == "established_applicable_infeasibility"
    assert result.aggregate.disposition == "established_applicable_infeasibility"


def test_authoritative_exposure_lineage_is_preserved_and_overlap_is_not_silently_positive():
    stable = _evaluate(exposure_ledger={"exposures": ({"exposure_id": "authority:one", "authority": "authoritative", "source_lineage_id": "authority:one", "component_id": "fixed", "physical_duration_minutes": 30},)})
    assert _finding(stable, "recovery-feasibility:authoritative-exposure:authority:one").disposition == "supported_feasible_opportunity"
    overlap = _evaluate(exposure_ledger={"exposures": (
        {"exposure_id": "authority:one", "authority": "authoritative", "source_lineage_id": "shared"},
        {"exposure_id": "generated:one", "authority": "generated", "source_lineage_id": "shared"},
    )})
    assert _finding(overlap, "recovery-feasibility:authoritative-exposure:authority:one").disposition == "material_unresolved_feasibility"


def test_partial_week_and_search_cap_remain_explicitly_limited_not_global_infeasibility_proofs():
    result = _evaluate(
        complete_rest_accounting={"periods": ({"allocation_period_id": "r3:2026-12-07:2026-12-07", "flexible_rest_applicability": "unresolved_partial_calendar_week_remaining_obligation"},)},
        search_evidence={"termination": "evaluation_cap"},
    )
    assert _finding(result, "recovery-feasibility:partial-week:r3:2026-12-07:2026-12-07").disposition == "material_unresolved_feasibility"
    assert _finding(result, "recovery-feasibility:bounded-search").disposition == "nonessential_uncertainty"
    assert result.aggregate.disposition != "established_applicable_infeasibility"
    assert not result.reconciliation_handoff.to_dict()["records"]


def test_existing_r6_composition_envelope_results_are_consumed_with_their_limited_scope():
    allocation, plan, materialization, dated = _artifacts(200)
    profile = build_athlete_performance_profile({"tests": {"testing_blocks": []}}, as_of=DAY)
    limiter = derive_performance_limiter(profile)
    focus = derive_training_focus(limiter, phase="general_preparation", race_type=None, days_to_race=None, recovery_active=False)
    context = RowingQualityPlanningContext(DAY, phase_id="general_preparation")
    segment = allocation.segments[0]
    feasible = generate_rowing_quality_plan(segment, allocation_segment_id="r3:2026-12-07:2026-12-07", performance=profile, limiter=limiter, focus=focus, context=context)
    infeasible_segment = TrainingAllocationSegment(DAY, DAY, 15, 15, 0, 0, 0, 0, 0, 0, 0, 45, rationale_codes=("fixture",))
    infeasible = generate_rowing_quality_plan(infeasible_segment, allocation_segment_id="r3:2026-12-07:2026-12-07", performance=profile, limiter=limiter, focus=focus, context=context)
    for r6, expected in ((feasible, "supported_feasible_opportunity"), (infeasible, "established_applicable_infeasibility")):
        result = evaluate_selected_candidate_recovery_feasibility(SelectedCandidateEvaluationInput(
            allocation, "r2-r5:fixture", "original", plan, materialization, r6_results=(r6,),
            structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation=dated,
        ))
        finding = _finding(result, "recovery-feasibility:r6:r3:2026-12-07:2026-12-07")
        assert finding.disposition == expected
        assert finding.limitations == ("r6_scope_is_quality_composition_envelope_not_comprehensive_recovery_feasibility",)


def test_identical_inputs_are_deterministic_and_do_not_mutate_typed_source_artifacts():
    allocation, plan, materialization, dated = _artifacts()
    source = SelectedCandidateEvaluationInput(
        allocation, "r2-r5:fixture", "original", plan, materialization,
        structural_validation={"passed": True, "nested": {"source": "r4"}},
        conservation_validation={"passed": True}, dated_constraint_validation=dated,
    )
    first = evaluate_selected_candidate_recovery_feasibility(source)
    second = evaluate_selected_candidate_recovery_feasibility(source)
    assert first.to_dict() == second.to_dict()
    assert source.selected_calendar is plan and source.materialization is materialization
    try:
        source.structural_validation["nested"]["source"] = "changed"
    except TypeError:
        pass
    else:
        raise AssertionError("selected evaluation source evidence must be immutable")


def _partial_complete_partial_artifacts():
    windows = ((date(2026, 12, 2), 5, 372), (date(2026, 12, 7), 7, 502), (date(2026, 12, 14), 4, 265))
    segments = tuple(
        TrainingAllocationSegment(start, start + timedelta(days=days - 1), workload, workload, 0, 0, 0, 0, 0, 0, 0, 45, rationale_codes=("e-b-multi-period",))
        for start, days, workload in windows
    )
    allocation = TrainingAllocation(windows[0][0], windows[-1][0] + timedelta(days=3), segments, 1139, 1139, 0, 0, 0, 0, rationale_codes=("e-b-multi-period",), confidence="high")
    capacities = tuple(
        DailyTrainingCapacity(day, 90 if day.weekday() >= 5 else 70)
        for offset in range(16) for day in (allocation.planning_start + timedelta(days=offset),)
    )
    constraints = {"rest_intent": {"flexible_sessions_per_week": 1}, "daily_capacity_accounting": {
        item.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for item in capacities
    }}
    plan = generate_training_days_v3(allocation, capacities, recovery_context={"dated_constraints": constraints, "exposure_ledger": {"version": "e-b", "exposures": ()}})
    assert plan.success
    placement = plan.preference_context["recovery_placement"]
    plan = replace(plan, preference_context={**plan.preference_context, "recovery_placement": {**placement, "selected_candidate_id": "original"}})
    materialization = materialize_training_days_v3(plan, allocation=allocation)
    dated = evaluate_controlled_dated_constraints({}, calendar=())
    return allocation, plan, materialization, dated, placement


def _complete_rest_opportunity_source(*, planned=True, fixed=False, move_generated_purpose=None, authority=None, recovery_intent=None,
                                      remove_generated_demand_evidence=False, generated_physiological_band=None):
    """Small actual daily-context/accounting/proof path for E.C.2a controls."""
    start = DAY
    target = start + timedelta(days=1)
    segment = TrainingAllocationSegment(
        start, start + timedelta(days=6), 45, 45, 0, 0, 0, 0, 0, 0, 0, 45,
        rationale_codes=("e-c2-rest",),
    )
    allocation = TrainingAllocation(start, start + timedelta(days=6), (segment,), 45, 45, 0, 0, 0, 0,
                                    rationale_codes=("e-c2-rest",), confidence="high")
    capacities = {start + timedelta(days=index): DailyTrainingCapacity(start + timedelta(days=index), 60, fixed_rest=fixed and index == 1)
                  for index in range(7)}
    constraints = {
        "rest_intent": {"flexible_sessions_per_week": 1},
        "planned_complete_rest_dates": (target.isoformat(),) if planned else (),
        "daily_capacity_accounting": {item.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for item in capacities},
    }
    plan = generate_training_days_v3(allocation, tuple(capacities.values()), recovery_context={"dated_constraints": constraints, "exposure_ledger": {"exposures": ()}})
    assert plan.success
    if move_generated_purpose:
        rowing = next(item for item in plan.components if item.physical_category is PhysicalCategory.ROWING_SPECIFIC)
        plan = TrainingDayPlanResult(tuple(
            replace(day, components=(components := (tuple(
                replace(item, purpose=TrainingComponentPurpose(move_generated_purpose),
                        physiological_band=None if remove_generated_demand_evidence else (generated_physiological_band or item.physiological_band))
                if item.component_id == rowing.component_id else item
                for item in day.components if item.component_id != rowing.component_id
            ) + ((replace(rowing, purpose=TrainingComponentPurpose(move_generated_purpose),
                           physiological_band=None if remove_generated_demand_evidence else (generated_physiological_band or rowing.physiological_band)),)
                 if day.date == target else ()))),
            state=TrainingDayState.PLANNED_TRAINING if components else TrainingDayState.UNUSED_AVAILABLE)
            for day in plan.days
        ), plan.diagnostics, plan.infeasibilities, plan.race_events, plan.preference_context)
    plan = replace(plan, preference_context={**plan.preference_context, "recovery_placement": {**plan.preference_context.get("recovery_placement", {}), "selected_candidate_id": "original"}})
    payloads = tuple({
        "component_id": item.component_id, "source_lineage_id": item.source_lineage_id, "date": day.date.isoformat(),
        "physical_category": item.physical_category.value, "modality": item.modality.value if item.modality else None,
        "purpose": item.purpose.value, "physiological_band": item.physiological_band, "duration_minutes": item.duration_minutes,
    } for day in plan.days for item in day.components)
    canonical = {"version": "e-c2-rest", "exposures": (() if authority is None else authority if isinstance(authority, tuple) else (authority,))}
    ledger = project_prospective_candidate_exposure_ledger(canonical_ledger=canonical, candidate_id="original", components=payloads)
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    daily = build_recovery_daily_placement_context(candidate_id="original", exposure_ledger=ledger, recovery_demand=demand,
                                                   capacity_by_date=capacities, dated_constraints=constraints).to_dict()
    accounting = build_complete_rest_period_accounting(candidate_id="original", candidate=plan, daily_context=daily,
                                                       dated_constraints=constraints).to_dict()
    proof = build_complete_rest_capacity_proof(candidate_id="original", candidate=plan, daily_context=daily,
                                               rest_accounting=accounting).to_dict()
    source = SelectedCandidateEvaluationInput(
        allocation, "r2-r5:e-c2-rest", "original", plan, None,
        structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation={"known_feasible": True},
        dated_constraints=constraints, exposure_ledger=ledger, recovery_demand=demand, recovery_intent=recovery_intent or {},
        complete_rest_accounting=accounting, complete_rest_capacity_proof=proof,
        search_evidence={"daily_placement_context": daily},
    )
    period_id = f"r3:{start.isoformat()}:{(start + timedelta(days=6)).isoformat()}"
    return source, target, period_id, accounting, proof


def test_supported_planned_complete_rest_opportunity_uses_actual_daily_accounting_evidence():
    source, target, period_id, accounting, proof = _complete_rest_opportunity_source()
    result = evaluate_selected_candidate_recovery_feasibility(source)
    finding = _finding(result, f"recovery-feasibility:rest-opportunity:{period_id}:{target.isoformat()}")
    assert accounting["periods"][0]["planned_complete_rest_dates"] == (target.isoformat(),)
    assert proof["periods"][0]["classification"] == "supported_rest_preference_satisfied"
    assert (finding.requirement_authority, finding.applicability, finding.disposition) == ("preference", "applicable", "supported_feasible_opportunity")
    assert "planned_complete_rest_opportunity_not_demonstrated_physiological_recovery" in finding.limitations
    assert finding.acceptance_requirement is None


def test_unknown_or_active_physical_evidence_cannot_establish_complete_rest():
    unknown = {
        "exposure_id": "authority:e-c2-unknown", "source_lineage_id": "authority:e-c2-unknown", "date": (DAY + timedelta(days=1)).isoformat(),
        "status": "authoritative_commitment", "authority": "authoritative", "physical_category": "strength", "purpose": "strength",
        "physical_duration_minutes": None,
    }
    source, target, period_id, _accounting, _proof = _complete_rest_opportunity_source(authority=unknown)
    unknown_finding = _finding(evaluate_selected_candidate_recovery_feasibility(source), f"recovery-feasibility:rest-opportunity:{period_id}:{target.isoformat()}")
    assert (unknown_finding.applicability, unknown_finding.disposition) == ("unknown", "material_unresolved_feasibility")
    assert "physical_duration_not_invented" in unknown_finding.limitations
    for purpose in ("recovery", "easy_aerobic"):
        source, target, period_id, _accounting, _proof = _complete_rest_opportunity_source(move_generated_purpose=purpose)
        finding = _finding(evaluate_selected_candidate_recovery_feasibility(source), f"recovery-feasibility:rest-opportunity:{period_id}:{target.isoformat()}")
        assert (finding.applicability, finding.disposition) == ("not_applicable", "supported_not_applicable")
        assert "physical_training_or_unavailability_is_not_complete_rest" in finding.limitations


def test_fixed_complete_rest_conflict_remains_hard_while_flexible_shortfall_stays_preference():
    authority = {
        "exposure_id": "authority:e-c2-fixed", "source_lineage_id": "authority:e-c2-fixed", "date": (DAY + timedelta(days=1)).isoformat(),
        "status": "authoritative_commitment", "authority": "authoritative", "physical_category": "strength", "purpose": "strength",
        "physical_duration_minutes": 30,
    }
    source, target, period_id, _accounting, _proof = _complete_rest_opportunity_source(fixed=True, authority=authority)
    conflict = _finding(evaluate_selected_candidate_recovery_feasibility(source), f"recovery-feasibility:rest-opportunity:{period_id}:{target.isoformat()}")
    assert (conflict.requirement_authority, conflict.applicability, conflict.disposition) == ("hard", "applicable", "established_applicable_infeasibility")
    allocation, plan, materialization, dated, placement = _partial_complete_partial_artifacts()
    result = evaluate_selected_candidate_recovery_feasibility(SelectedCandidateEvaluationInput(
        allocation, "r2-r5:multi-period-rest", "original", plan, materialization,
        structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation=dated,
        complete_rest_accounting=placement["complete_rest_accounting"], complete_rest_capacity_proof=placement["complete_rest_capacity_proof"],
        reconciliation_handoff=placement["recovery_reconciliation_handoff"], search_evidence=placement,
    ))
    shortfall = next(item for item in result.findings if item.relationship == "complete_rest_mathematical_capacity" and item.disposition == "established_applicable_infeasibility")
    assert (shortfall.requirement_authority, shortfall.downstream_owner) == ("preference", "F5d_authorized_upstream_prescription_reconsideration")


def test_explicit_active_recovery_is_a_scoped_opportunity_not_inferred_recovery():
    source, target, _period_id, _accounting, _proof = _complete_rest_opportunity_source(
        planned=False, move_generated_purpose="recovery", recovery_intent={"overall_intent": "more_substantial_recovery"},
    )
    result = evaluate_selected_candidate_recovery_feasibility(source)
    exposure = next(item for item in source.recovery_demand["exposure_characteristics"] if item["date"] == target.isoformat())
    finding = _finding(result, f"recovery-feasibility:active-recovery:{exposure['exposure_id']}")
    assert (exposure["purpose"], exposure["physical_duration_minutes"]) == ("recovery", 45)
    assert (finding.requirement_authority, finding.applicability, finding.disposition) == ("advisory", "applicable", "supported_feasible_opportunity")
    assert finding.relationship == "explicit_recovery_oriented_activity_documentation"
    assert "does_not_establish_actual_physiological_recovery" in finding.limitations
    suitability = _finding(result, f"recovery-feasibility:active-recovery-suitability:{exposure['exposure_id']}")
    assert (suitability.applicability, suitability.disposition) == ("unknown", "material_unresolved_feasibility")
    assert "explicit_recovery_purpose_and_known_duration_do_not_establish_contextual_suitability" in suitability.limitations
    assert finding.acceptance_requirement is None
    assert not any(item.relationship == finding.relationship and item.disposition == "supported_developmental_concern" for item in result.findings)


def test_missing_active_recovery_demand_preserves_purpose_but_not_contextual_suitability():
    evidence = {"overall_intent": "more_substantial_recovery"}
    known_source, target, _period_id, _accounting, _proof = _complete_rest_opportunity_source(
        planned=False, move_generated_purpose="recovery", recovery_intent=evidence, generated_physiological_band="UT2",
    )
    missing_source, _target, _period_id, _accounting, _proof = _complete_rest_opportunity_source(
        planned=False, move_generated_purpose="recovery", recovery_intent=evidence,
        remove_generated_demand_evidence=True, generated_physiological_band="UT2",
    )
    known_exposure = next(item for item in known_source.recovery_demand["exposure_characteristics"] if item["date"] == target.isoformat())
    missing_exposure = next(item for item in missing_source.recovery_demand["exposure_characteristics"] if item["date"] == target.isoformat())
    assert (known_exposure["purpose"], known_exposure["physical_duration_minutes"]) == ("recovery", 45)
    assert (missing_exposure["purpose"], missing_exposure["physical_duration_minutes"]) == ("recovery", 45)
    assert known_exposure["dimensions"]["cardiovascular"]["status"] == "known"
    assert missing_exposure["dimensions"]["cardiovascular"]["status"] == "unknown"
    for source, exposure in ((known_source, known_exposure), (missing_source, missing_exposure)):
        result = evaluate_selected_candidate_recovery_feasibility(source)
        documented = _finding(result, f"recovery-feasibility:active-recovery:{exposure['exposure_id']}")
        suitability = _finding(result, f"recovery-feasibility:active-recovery-suitability:{exposure['exposure_id']}")
        assert documented.disposition == "supported_feasible_opportunity"
        assert suitability.disposition == "material_unresolved_feasibility"
        assert suitability.evidence_sufficiency == "insufficient"
        assert not any(item.relationship == "active_recovery_contextual_suitability" and item.disposition == "supported_feasible_opportunity"
                       for item in result.findings)


def test_easy_primary_developmental_training_is_not_reclassified_as_active_recovery():
    _allocation, _plan, _ledger, demand, _protection, result, easy, _strength = _primary_easy_aerobic_artifacts(
        strength_evidence={"strength_purpose_subtype": "maintenance_strength", "strength_familiar": True, "evidence_provenance": ("coach",)},
    )
    exposure = next(item for item in demand["exposure_characteristics"] if item["exposure_id"] == f"component:{easy.component_id}")
    finding = _finding(result, f"recovery-feasibility:active-recovery:{exposure['exposure_id']}")
    assert (exposure["purpose"], exposure["developmental_role"]) == ("easy_aerobic", "primary_developmental")
    assert (finding.applicability, finding.disposition) == ("not_applicable", "supported_not_applicable")
    assert "easy_intensity_or_aerobic_purpose_does_not_establish_active_recovery" in finding.limitations


def test_unknown_recovery_demand_and_fixed_rest_conflict_remain_nonpositive():
    unknown = {
        "exposure_id": "authority:e-c2-recovery-unknown", "source_lineage_id": "authority:e-c2-recovery-unknown", "date": (DAY + timedelta(days=1)).isoformat(),
        "status": "authoritative_commitment", "authority": "authoritative", "physical_category": "rowing_specific", "purpose": "recovery",
        "physical_duration_minutes": None,
    }
    source, target, _period_id, _accounting, _proof = _complete_rest_opportunity_source(authority=unknown)
    unknown_finding = _finding(evaluate_selected_candidate_recovery_feasibility(source), "recovery-feasibility:active-recovery:authority:e-c2-recovery-unknown")
    assert (unknown_finding.applicability, unknown_finding.disposition) == ("unknown", "material_unresolved_feasibility")
    fixed = {**unknown, "exposure_id": "authority:e-c2-recovery-fixed", "source_lineage_id": "authority:e-c2-recovery-fixed", "physical_duration_minutes": 20}
    source, target, _period_id, _accounting, _proof = _complete_rest_opportunity_source(fixed=True, authority=fixed)
    conflict = _finding(evaluate_selected_candidate_recovery_feasibility(source), "recovery-feasibility:active-recovery:authority:e-c2-recovery-fixed")
    assert (conflict.requirement_authority, conflict.applicability, conflict.disposition) == ("hard", "applicable", "established_applicable_infeasibility")


def test_multi_period_runtime_preserves_individual_proofs_without_turning_preference_limits_into_required_failure():
    allocation, plan, materialization, dated, placement = _partial_complete_partial_artifacts()
    source = SelectedCandidateEvaluationInput(
        allocation, "r2-r5:multi-period", "original", plan, materialization,
        structural_validation={"passed": plan.success}, conservation_validation={"passed": materialization.success},
        dated_constraint_validation=dated, complete_rest_accounting=placement["complete_rest_accounting"],
        complete_rest_capacity_proof=placement["complete_rest_capacity_proof"],
        reconciliation_handoff=placement["recovery_reconciliation_handoff"], search_evidence=placement,
    )
    result = evaluate_selected_candidate_recovery_feasibility(source)
    proofs = placement["complete_rest_capacity_proof"]["periods"]
    assert len({item["allocation_period_id"] for item in proofs}) == 3
    assert [item["classification"] for item in proofs] == [
        "unresolved_capacity_or_rest_preference_evidence", "proven_aggregate_capacity_shortfall",
        "unresolved_capacity_or_rest_preference_evidence",
    ]
    assert result.to_dict() == evaluate_selected_candidate_recovery_feasibility(source).to_dict()
    assert result.aggregate.disposition == "supported_feasible_opportunity"
    assert any(item.disposition == "established_applicable_infeasibility" and item.requirement_authority == "preference" for item in result.findings)
    assert sum(component.duration_minutes for component in plan.components) == allocation.recommended_physical_minutes


def test_multi_period_selected_contextual_evaluation_preserves_proofs_conservation_and_identity():
    allocation, plan, materialization, dated, placement = _partial_complete_partial_artifacts()
    primary = next(item for item in plan.components if item.physical_category.value == "rowing_specific")
    attachment = normalize_prospective_developmental_demand_evidence(
        {primary.source_lineage_id: {"developmental_role": "primary_developmental", "evidence_provenance": ("coach_fixture",)}},
        lineages=tuple(item.source_lineage_id for item in plan.components),
    )
    ledger = project_prospective_candidate_exposure_ledger(canonical_ledger={"version": "e-b-multi-period", "exposures": ()}, candidate_id="original", components=tuple(
        {"component_id": item.component_id, "source_lineage_id": item.source_lineage_id, "date": day.date.isoformat(), "physical_category": item.physical_category.value, "modality": item.modality.value if item.modality else None, "purpose": item.purpose.value, "physiological_band": item.physiological_band, "duration_minutes": item.duration_minutes, "developmental_demand_evidence": dict(attachment.get(item.source_lineage_id, {}))}
        for day in plan.days for item in day.components
    ))
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    protection = build_protection_requirements(recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={}, evaluation_stage="post_materialization_candidate").to_dict()
    source = SelectedCandidateEvaluationInput(
        allocation, "r2-r5:multi-period", "original", plan, materialization,
        structural_validation={"passed": plan.success}, conservation_validation={"passed": materialization.success}, dated_constraint_validation=dated,
        exposure_ledger=ledger, recovery_demand=demand, protection_requirements=protection,
        complete_rest_accounting=placement["complete_rest_accounting"], complete_rest_capacity_proof=placement["complete_rest_capacity_proof"],
        reconciliation_handoff=placement["recovery_reconciliation_handoff"], search_evidence=placement,
    )
    first = evaluate_selected_candidate_recovery_feasibility(source)
    second = evaluate_selected_candidate_recovery_feasibility(source)
    primary_finding = _finding(first, f"recovery-feasibility:contextual:developmental:component:{primary.component_id}:primary-stimulus-protection")
    proofs = placement["complete_rest_capacity_proof"]["periods"]
    periods = {item.allocation_segment_id for item in plan.components}
    assert sum(component.duration_minutes for component in plan.components) == allocation.recommended_physical_minutes == 1139
    assert periods == {item["allocation_period_id"] for item in proofs}
    assert len(periods) == 3
    assert {item["exposure_id"].removeprefix("component:") for item in ledger["exposures"]} == {item.component_id for item in plan.components}
    assert primary_finding.disposition == "supported_developmental_concern" and primary_finding.requirement_authority == "advisory"
    assert not any(item.finding_id.startswith("recovery-feasibility:expected-contextual:") for item in first.findings)
    assert [(item["classification"], item.get("proven_shortfall_minutes")) for item in proofs] == [
        ("unresolved_capacity_or_rest_preference_evidence", 0),
        ("proven_aggregate_capacity_shortfall", 42),
        ("unresolved_capacity_or_rest_preference_evidence", 0),
    ]
    shortfall = next(item for item in first.findings if item.finding_id.startswith("recovery-feasibility:rest-proof:") and item.disposition == "established_applicable_infeasibility")
    assert shortfall.requirement_authority == "preference" and shortfall.downstream_owner == "F5d_authorized_upstream_prescription_reconsideration"
    assert sum(item.disposition == "material_unresolved_feasibility" for item in first.findings if item.relationship == "complete_rest_calendar_week_applicability") == 2
    continuous = [item for item in first.findings if item.relationship == "continuous_cumulative_physical_demand_context"]
    sequences = [item for item in first.findings if item.relationship == "contextual_recovery_sequence_evidence"]
    canonical_ids = {item["exposure_id"] for item in ledger["exposures"]}
    assert continuous and sequences
    assert all(item.disposition == "material_unresolved_feasibility" and item.acceptance_requirement is None for item in continuous + sequences)
    assert any(len(item.allocation_period_ids) == 2 for item in continuous + sequences)
    assert all(set(item.exposure_ids).issubset(canonical_ids) for item in continuous + sequences)
    # Contextual primary-stimulus protection is advisory, but leaves overall
    # recovery feasibility unresolved until E.C.2/E.C.3 evaluate its scope.
    assert first.aggregate.disposition == "material_unresolved_feasibility"
    assert first.to_dict() == second.to_dict()
    assert source.selected_calendar is plan and source.recovery_demand["exposure_characteristics"][0]["exposure_id"] in {item["exposure_id"] for item in ledger["exposures"]}


def test_integrated_e_c3_multi_period_context_preserves_cycle_rest_and_protection_scopes():
    allocation, plan, materialization, dated, placement = _partial_complete_partial_artifacts()
    primary = next(item for item in plan.components if item.physical_category.value == "rowing_specific")
    attachment = normalize_prospective_developmental_demand_evidence(
        {primary.source_lineage_id: {"developmental_role": "primary_developmental", "evidence_provenance": ("e-c3d-fixture",)}},
        lineages=tuple(item.source_lineage_id for item in plan.components),
    )
    ledger = project_prospective_candidate_exposure_ledger(
        canonical_ledger={"version": "e-c3d-integrated", "exposures": ()}, candidate_id="original",
        components=tuple({
            "component_id": item.component_id, "source_lineage_id": item.source_lineage_id, "date": day.date.isoformat(),
            "physical_category": item.physical_category.value, "modality": item.modality.value if item.modality else None,
            "purpose": item.purpose.value, "physiological_band": item.physiological_band, "duration_minutes": item.duration_minutes,
            "developmental_demand_evidence": dict(attachment.get(item.source_lineage_id, {})),
        } for day in plan.days for item in day.components),
    )
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    provisional = SelectedCandidateEvaluationInput(
        allocation, "r2-r5:e-c3d-integrated", "original", plan, materialization,
        structural_validation={"passed": plan.success}, conservation_validation={"passed": materialization.success}, dated_constraint_validation=dated,
        exposure_ledger=ledger, recovery_demand=demand, complete_rest_accounting=placement["complete_rest_accounting"],
        complete_rest_capacity_proof=placement["complete_rest_capacity_proof"], reconciliation_handoff=placement["recovery_reconciliation_handoff"], search_evidence=placement,
    )
    intent = _cycle_intent(provisional, profile={"training_context": {"planned_consolidation": True}}, reference_minutes=1200)
    protection = build_protection_requirements(
        recovery_demand=demand, recovery_intent=intent, dated_constraints={}, development_recommendation={},
        evaluation_stage="post_materialization_candidate",
    ).to_dict()
    source = replace(provisional, recovery_intent=intent, protection_requirements=protection)
    source_before = repr(source)
    placement_before = repr(placement)
    first = evaluate_selected_candidate_recovery_feasibility(source)
    second = evaluate_selected_candidate_recovery_feasibility(source)
    proofs = placement["complete_rest_capacity_proof"]["periods"]
    shortfall = next(item for item in first.findings if item.finding_id.startswith("recovery-feasibility:rest-proof:") and item.disposition == "established_applicable_infeasibility")
    primary_finding = _finding(first, f"recovery-feasibility:contextual:developmental:component:{primary.component_id}:primary-stimulus-protection")
    consolidation = _finding(first, "recovery-feasibility:developmental-cycle:intent")
    reduction = _finding(first, "recovery-feasibility:developmental-cycle:comparable-reduction")
    periods = {component.allocation_segment_id for component in plan.components}
    assert (allocation.recommended_physical_minutes, sum(item.duration_minutes for item in plan.components)) == (1139, 1139)
    assert len(periods) == 3 and periods == {item["allocation_period_id"] for item in proofs}
    assert [(item["aggregate_capacity_before_additional_rest_minutes"], item["remaining_capacity_upper_bound_minutes"], item["proven_shortfall_minutes"]) for item in proofs][1] == (530, 460, 42)
    assert shortfall.requirement_authority == "preference" and shortfall.downstream_owner == "F5d_authorized_upstream_prescription_reconsideration"
    assert sum(item.relationship == "complete_rest_calendar_week_applicability" and item.disposition == "material_unresolved_feasibility" for item in first.findings) == 2
    assert (primary_finding.requirement_authority, primary_finding.disposition) == ("advisory", "supported_developmental_concern")
    assert (consolidation.disposition, reduction.disposition) == ("supported_feasible_opportunity", "supported_feasible_opportunity")
    assert "supported_relative_physical_dose_reduction_not_consolidation_suitability" in reduction.limitations
    # E.D.1 intentionally aggregates the actual required relationship scope:
    # the two unresolved partial-period obligations therefore remain material,
    # while the 42-minute preference shortfall and advisory protection evidence
    # remain visible without becoming acceptance requirements or duplicates.
    assert first.aggregate.disposition == "material_unresolved_feasibility"
    assert shortfall.finding_id in first.aggregate.preference_or_advisory_limitation_ids
    records = first.reconciliation_handoff.to_dict()["records"]
    capacity_problem_id = f"recovery_reconciliation:capacity_shortfall:{proofs[1]['allocation_period_id']}"
    capacity_records = [item for item in records if item["problem_id"] == capacity_problem_id]
    assert len(capacity_records) == 1
    capacity_record = capacity_records[0]
    assert capacity_record["downstream_owner"] == "F5d_authorized_upstream_prescription_reconsideration"
    assert capacity_record["acceptance_requirement"] is None
    assert capacity_record["recovery_feasibility_finding_ids"] == (shortfall.finding_id,)
    associated = {
        finding_id
        for record in records
        for finding_id in record.get("recovery_feasibility_finding_ids", ())
    }
    assert primary_finding.finding_id not in associated
    assert consolidation.finding_id not in associated and reduction.finding_id not in associated
    assert first.to_dict() == second.to_dict() and repr(source) == source_before and repr(placement) == placement_before


def test_integrated_e_c2_opportunities_remain_scoped_and_deterministic():
    rest_source, target, period_id, _accounting, _proof = _complete_rest_opportunity_source()
    rest_before = repr(rest_source)
    rest_first = evaluate_selected_candidate_recovery_feasibility(rest_source)
    rest_second = evaluate_selected_candidate_recovery_feasibility(rest_source)
    rest = _finding(rest_first, f"recovery-feasibility:rest-opportunity:{period_id}:{target.isoformat()}")
    assert (rest.requirement_authority, rest.applicability, rest.disposition) == (
        "preference", "applicable", "supported_feasible_opportunity",
    )
    assert "planned_complete_rest_opportunity_not_demonstrated_physiological_recovery" in rest.limitations
    assert rest_first.to_dict() == rest_second.to_dict() and repr(rest_source) == rest_before

    recovery_source, recovery_date, _period_id, _accounting, _proof = _complete_rest_opportunity_source(
        planned=False, move_generated_purpose="recovery", generated_physiological_band="UT2",
        recovery_intent={"overall_intent": "more_substantial_recovery"},
    )
    recovery_result = evaluate_selected_candidate_recovery_feasibility(recovery_source)
    exposure = next(item for item in recovery_source.recovery_demand["exposure_characteristics"] if item["date"] == recovery_date.isoformat())
    documented = _finding(recovery_result, f"recovery-feasibility:active-recovery:{exposure['exposure_id']}")
    suitability = _finding(recovery_result, f"recovery-feasibility:active-recovery-suitability:{exposure['exposure_id']}")
    assert documented.disposition == "supported_feasible_opportunity"
    assert suitability.disposition == "material_unresolved_feasibility"

    easy_source, easy_date, _period_id, _accounting, _proof = _complete_rest_opportunity_source(
        planned=False, move_generated_purpose="easy_aerobic", generated_physiological_band="UT2",
    )
    easy_result = evaluate_selected_candidate_recovery_feasibility(easy_source)
    easy_exposure = next(item for item in easy_source.recovery_demand["exposure_characteristics"] if item["date"] == easy_date.isoformat())
    easy = _finding(easy_result, f"recovery-feasibility:active-recovery:{easy_exposure['exposure_id']}")
    assert easy.disposition == "supported_not_applicable"


def test_developmental_accumulation_intent_preserves_authoritative_cycle_context():
    source, _target, _period_id, _accounting, _proof = _complete_rest_opportunity_source(planned=False)
    intent = _cycle_intent(source, cycle={"identity": "winter-base", "intended_phase": "development_loading", "intended_position": "week_2"})
    result = evaluate_selected_candidate_recovery_feasibility(replace(source, recovery_intent=intent))
    accumulation = _finding(result, "recovery-feasibility:developmental-cycle:intent")
    position = _finding(result, "recovery-feasibility:developmental-cycle:position")
    assert intent["overall_intent"] == "development_loading"
    assert intent["cycle_context"]["status"] == "authoritative"
    assert accumulation.disposition == "supported_feasible_opportunity"
    assert position.disposition == "supported_feasible_opportunity"
    assert "does_not_establish_adaptation_or_readiness" in accumulation.limitations


def test_provisional_cycle_position_remains_unresolved_without_reclassifying_accumulation_as_infeasible():
    source, _target, _period_id, _accounting, _proof = _complete_rest_opportunity_source(planned=False)
    intent = _cycle_intent(source)
    result = evaluate_selected_candidate_recovery_feasibility(replace(source, recovery_intent=intent))
    position = _finding(result, "recovery-feasibility:developmental-cycle:position")
    assert intent["cycle_context"]["status"] == "unknown_historical_cycle_context"
    assert (position.applicability, position.disposition) == ("unknown", "material_unresolved_feasibility")
    assert not any(item.relationship == "developmental_accumulation_intent" and item.disposition == "established_applicable_infeasibility" for item in result.findings)


def test_consolidation_comparable_reduction_is_scoped_and_missing_reference_remains_unresolved():
    source, _target, _period_id, _accounting, _proof = _complete_rest_opportunity_source(planned=False)
    established = _cycle_intent(source, profile={"training_context": {"planned_consolidation": True}}, reference_minutes=90)
    established_result = evaluate_selected_candidate_recovery_feasibility(replace(source, recovery_intent=established))
    intent_finding = _finding(established_result, "recovery-feasibility:developmental-cycle:intent")
    reduction = _finding(established_result, "recovery-feasibility:developmental-cycle:comparable-reduction")
    assert established["overall_intent"] == "ordinary_consolidation"
    assert (intent_finding.disposition, reduction.disposition) == ("supported_feasible_opportunity", "supported_feasible_opportunity")
    assert "supported_relative_physical_dose_reduction_not_consolidation_suitability" in reduction.limitations
    missing = _cycle_intent(source, profile={"training_context": {"planned_consolidation": True}})
    missing_result = evaluate_selected_candidate_recovery_feasibility(replace(source, recovery_intent=missing))
    missing_reduction = _finding(missing_result, "recovery-feasibility:developmental-cycle:comparable-reduction")
    assert (missing_reduction.applicability, missing_reduction.disposition) == ("unknown", "material_unresolved_feasibility")


def test_demand_specific_consolidation_does_not_require_reduction_of_unrelated_demands():
    source, _target, _period_id, _accounting, _proof = _complete_rest_opportunity_source(planned=False)
    intent = _cycle_intent(source, profile={"training_context": {"planned_consolidation": True}}, reference_minutes=90)
    intent["demand_trajectories"].append({"dimension": "rowing_quality_or_demanding_work", "trajectory": "consolidate", "basis": "explicit_fixture_evidence"})
    intent["demand_trajectories"].append({"dimension": "technical_development", "trajectory": "maintain", "basis": "separate_demand"})
    result = evaluate_selected_candidate_recovery_feasibility(replace(source, recovery_intent=intent))
    specific = _finding(result, "recovery-feasibility:developmental-cycle:demand-specific:rowing_quality_or_demanding_work")
    assert specific.disposition == "supported_feasible_opportunity"
    assert "demand_specific_consolidation_does_not_require_reduction_of_unrelated_dimensions" in specific.limitations
    assert not any(item.finding_id.endswith("demand-specific:technical_development") for item in result.findings)


def test_actual_r4_supported_relocation_remains_independent_of_absolute_e_feasibility():
    """E consumes R4's selected evidence; it neither searches nor adopts its rank."""
    start = DAY
    allocation = TrainingAllocation(
        start, start + timedelta(days=2), (
            TrainingAllocationSegment(
                start, start + timedelta(days=2), 65, 20, 45, 0, 0, 0, 1, 0, 1, 45,
                rationale_codes=("e-r4-independence",),
            ),
        ), 65, 20, 45, 0, 0, 1, rationale_codes=("e-r4-independence",), confidence="high",
    )
    generated = generate_training_days_v3(
        allocation,
        tuple(DailyTrainingCapacity(start + timedelta(days=index), minutes) for index, minutes in enumerate((65, 45, 45))),
    )
    strength = next(item for item in generated.components if item.physical_category is PhysicalCategory.STRENGTH)
    rowing = next(item for item in generated.components if item.physical_category is PhysicalCategory.ROWING_SPECIFIC)
    original = TrainingDayPlanResult(
        tuple(replace(day, available_minutes=65, components=tuple(
            replace(item, purpose=TrainingComponentPurpose.POWER, physiological_band="PP", quality_work_minutes=20,
                    quality_requirement_id="e-r4-pp", quality_exposure_id="e-r4-pp")
            if item.component_id == rowing.component_id else item
            for item in day.components
        )) for day in generated.days),
        generated.diagnostics, generated.infeasibilities, generated.race_events, generated.preference_context,
    )
    supplied = {strength.source_lineage_id: {
        "strength_purpose_subtype": "explosive_strength", "explosive_strength": True,
        "neuromuscular_demand_qualification": "known", "evidence_provenance": ("coach_fixture",),
        "uncertainty": ("within_day_timing_unknown",),
    }}

    def payloads(plan):
        return tuple({
            "component_id": item.component_id, "source_lineage_id": item.source_lineage_id,
            "date": day.date.isoformat(), "physical_category": item.physical_category.value,
            "modality": item.modality.value if item.modality else None, "purpose": item.purpose.value,
            "physiological_band": item.physiological_band, "duration_minutes": item.duration_minutes,
            "quality_work_minutes": item.quality_work_minutes,
            "developmental_demand_evidence": supplied.get(item.source_lineage_id, {}),
        } for day in plan.days for item in day.components)

    canonical = {"version": "e-r4-independence", "exposures": ()}
    original_ledger = project_prospective_candidate_exposure_ledger(
        canonical_ledger=canonical, candidate_id="original", components=payloads(original),
    )
    original_demand = build_recovery_demand_context(
        exposure_ledger=original_ledger, evaluation_stage="post_materialization_candidate",
    ).to_dict()
    original_protection = build_protection_requirements(
        recovery_demand=original_demand, recovery_intent={}, dated_constraints={}, development_recommendation={},
        evaluation_stage="post_materialization_candidate",
    ).to_dict()
    assert original_protection["interaction_findings"][0]["consideration"] == "peak_power_with_explosive_strength_neuromuscular_overlap"
    target = original.days[2].date
    selected = _apply_recovery_aware_placement(
        original,
        capacity_by_date={day.date: DailyTrainingCapacity(day.date, 65) for day in original.days},
        recovery_context={
            "dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 3}},
            "prospective_developmental_demand_evidence": supplied,
            "exposure_ledger": canonical, "recovery_demand": original_demand,
            "protection_requirements": original_protection,
        },
        candidate_paths={"separate_explosive_strength": ((strength.component_id, target),)},
    )
    placement = selected.preference_context["recovery_placement"]
    candidate_id = placement["selected_candidate_id"]
    assert candidate_id.endswith(f"@{target.isoformat()}")
    assert placement["selection_status"] == "supported_dominance_selection"
    assert placement["candidate_comparisons"][candidate_id]["supported_dominance"] is True
    selected_ledger = project_prospective_candidate_exposure_ledger(
        canonical_ledger=canonical, candidate_id=candidate_id, components=payloads(selected),
    )
    selected_demand = build_recovery_demand_context(
        exposure_ledger=selected_ledger, evaluation_stage="post_materialization_candidate",
    ).to_dict()
    selected_protection = build_protection_requirements(
        recovery_demand=selected_demand, recovery_intent={}, dated_constraints={}, development_recommendation={},
        evaluation_stage="post_materialization_candidate",
    ).to_dict()
    placement_before_e = repr(placement)
    result = evaluate_selected_candidate_recovery_feasibility(SelectedCandidateEvaluationInput(
        allocation, "r2-r5:e-r4-independence", candidate_id, selected, None,
        structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation={},
        exposure_ledger=selected_ledger, recovery_demand=selected_demand, protection_requirements=selected_protection,
        complete_rest_accounting=placement["complete_rest_accounting"],
        complete_rest_capacity_proof=placement["complete_rest_capacity_proof"],
        reconciliation_handoff=placement["recovery_reconciliation_handoff"], search_evidence=placement,
    ))
    assert next(day.date for day in selected.days if any(item.source_lineage_id == rowing.source_lineage_id for item in day.components)) == target
    assert sum(item.duration_minutes for item in selected.components) == allocation.recommended_physical_minutes
    assert {item["exposure_id"].removeprefix("component:") for item in selected_ledger["exposures"]} == {item.component_id for item in selected.components}
    assert result.aggregate.disposition == "material_unresolved_feasibility"
    assert "required:contextual-recovery-relationships" not in result.coverage.required_requirement_ids
    assert placement["search"]["r5_r6_called"] is False
    assert repr(placement) == placement_before_e


def test_exact_complete_week_proof_is_consumed_without_recomputing_or_promoting_authority():
    start = date(2026, 12, 7)
    allocation = TrainingAllocation(start, start + timedelta(days=6), (
        TrainingAllocationSegment(start, start + timedelta(days=6), 502, 502, 0, 0, 0, 0, 0, 0, 0, 45, rationale_codes=("proof",)),
    ), 502, 502, 0, 0, 0, 0, rationale_codes=("proof",), confidence="high")
    capacities = tuple(DailyTrainingCapacity(start + timedelta(days=index), minutes) for index, minutes in enumerate((70, 70, 70, 70, 70, 90, 90)))
    constraints = {"rest_intent": {"flexible_sessions_per_week": 1}, "daily_capacity_accounting": {item.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for item in capacities}}
    plan = generate_training_days_v3(allocation, capacities, recovery_context={"dated_constraints": constraints, "exposure_ledger": {"exposures": ()}})
    placement = plan.preference_context["recovery_placement"]
    proof = placement["complete_rest_capacity_proof"]["periods"][0]
    assert (proof["aggregate_capacity_before_additional_rest_minutes"], proof["remaining_capacity_upper_bound_minutes"], proof["proven_shortfall_minutes"], proof["classification"]) == (530, 460, 42, "proven_aggregate_capacity_shortfall")
    plan = replace(plan, preference_context={**plan.preference_context, "recovery_placement": {**placement, "selected_candidate_id": "original"}})
    result = evaluate_selected_candidate_recovery_feasibility(SelectedCandidateEvaluationInput(
        allocation, "r2-r5:502", "original", plan, materialize_training_days_v3(plan, allocation=allocation),
        structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation={},
        complete_rest_accounting=placement["complete_rest_accounting"], complete_rest_capacity_proof=placement["complete_rest_capacity_proof"], reconciliation_handoff=placement["recovery_reconciliation_handoff"],
    ))
    finding = _finding(result, f"recovery-feasibility:rest-proof:{proof['allocation_period_id']}")
    assert finding.requirement_authority == "preference" and finding.downstream_owner == "F5d_authorized_upstream_prescription_reconsideration"
    assert result.aggregate.disposition == "not_evaluated"
    records = result.reconciliation_handoff.to_dict()["records"]
    shortfall = next(item for item in records if item["problem_id"] == f"recovery_reconciliation:capacity_shortfall:{proof['allocation_period_id']}")
    assert shortfall["downstream_owner"] == "F5d_authorized_upstream_prescription_reconsideration"
    assert shortfall["recovery_feasibility_finding_ids"] == (finding.finding_id,)


def test_distinct_authoritative_and_generated_exposures_coexist_without_false_overlap_and_unknown_duration_stays_unknown():
    result = _evaluate(exposure_ledger={"exposures": (
        {"exposure_id": "authority:fixed", "authority": "authoritative", "source_lineage_id": "authority:fixed", "component_id": "fixed", "physical_duration_minutes": 30},
        {"exposure_id": "generated:row", "authority": "generated", "source_lineage_id": "generated:row", "component_id": "row", "physical_duration_minutes": 45},
        {"exposure_id": "authority:unknown", "authority": "authoritative", "source_lineage_id": "authority:unknown", "component_id": "unknown", "physical_duration_minutes": None, "occurrence": "known"},
    )})
    fixed = _finding(result, "recovery-feasibility:authoritative-exposure:authority:fixed")
    unknown = _finding(result, "recovery-feasibility:authoritative-exposure:authority:unknown")
    assert fixed.disposition == "supported_feasible_opportunity"
    assert unknown.disposition == "material_unresolved_feasibility"
    assert unknown.limitations == ("authoritative_physical_duration_unknown",)
    assert "authority:fixed" in fixed.exposure_ids and "authority:unknown" in unknown.exposure_ids


def test_contextual_protection_consumes_existing_interaction_evidence_without_creating_new_policy():
    result = _evaluate(protection_requirements={
        "interaction_findings": (
            {"rowing_exposure_id": "row:easy", "strength_exposure_id": "strength:maintenance", "relationship": "same_day_combined_training", "status": "conditional_compatibility"},
            {"rowing_exposure_id": "row:pp", "strength_exposure_id": "strength:explosive", "relationship": "same_day_combined_training", "status": "protect_key_stimulus_and_review_order"},
            {"rowing_exposure_id": "row:unknown", "strength_exposure_id": "strength:unknown", "relationship": "same_day_combined_training", "status": "unresolved_evidence"},
        ),
        "combined_training_context": {"demanding_double_authorization": "unknown"},
    })
    compatible = _finding(result, "recovery-feasibility:contextual:row:easy:strength:maintenance:same_day_combined_training")
    concern = _finding(result, "recovery-feasibility:contextual:row:pp:strength:explosive:same_day_combined_training")
    unknown = _finding(result, "recovery-feasibility:contextual:row:unknown:strength:unknown:same_day_combined_training")
    authorization = _finding(result, "recovery-feasibility:contextual:demanding-double-authorization")
    assert compatible.disposition == "supported_feasible_opportunity"
    assert concern.requirement_authority == "advisory" and concern.disposition == "supported_developmental_concern"
    assert unknown.disposition == authorization.disposition == "material_unresolved_feasibility"
    records = result.reconciliation_handoff.to_dict()["records"]
    assert len(records) == 1
    assert records[0]["acceptance_requirement"] == "required_demanding_double_authorization"
    assert records[0]["recovery_feasibility_finding_ids"] == (authorization.finding_id,)
    assert concern.finding_id not in records[0]["recovery_feasibility_finding_ids"]
    assert unknown.finding_id not in records[0]["recovery_feasibility_finding_ids"]


@pytest.mark.parametrize(("authorization", "expected"), [
    ("authorized", "supported_feasible_opportunity"),
    ("prohibited", "established_applicable_infeasibility"),
    ("unknown", "material_unresolved_feasibility"),
])
def test_demanding_double_authority_states_remain_distinct_from_compatibility(authorization, expected):
    result = _evaluate(protection_requirements={"combined_training_context": {"demanding_double_authorization": authorization}})
    finding = _finding(result, "recovery-feasibility:contextual:demanding-double-authorization")
    assert finding.disposition == expected
    assert "authorization_does_not_establish_compatibility_or_suitability" in finding.limitations


def _acceptance_from_e_handoff(handoff):
    return build_prescription_acceptance_decision(
        sustainable_dose={"intended_action": "maintenance", "decision_status": "supported",
                          "authorization_status": "explicit_athlete_or_coach_authorization_present"},
        category_progression={
            "original_proposal": {"physical_minutes": 45}, "restriction_evidence": {},
            "decisions": ({"decision_status": "supported", "intended_action": "maintenance",
                           "participates_in_aggregate_acceptance": True,
                           "authorization_status": "explicit_athlete_or_coach_authorization_present"},),
        },
        scheduling_feasibility={"known_feasible": True},
        workout_materialization_feasibility={"known_feasible": True},
        recovery_reconciliation_handoff=handoff,
    ).to_dict()


def test_established_demanding_double_authorization_does_not_create_unresolved_acceptance_requirement():
    result = _evaluate(protection_requirements={"combined_training_context": {
        "demanding_double_authorization": "authorized",
    }})
    finding = _finding(result, "recovery-feasibility:contextual:demanding-double-authorization")
    decision = _acceptance_from_e_handoff(result.reconciliation_handoff.to_dict())

    assert finding.disposition == "supported_feasible_opportunity"
    assert "authorization_does_not_establish_compatibility_or_suitability" in finding.limitations
    assert not result.reconciliation_handoff.records
    assert decision["acceptance_status"] == "provisional"
    assert "recovery_reconciliation_review:required_demanding_double_authorization" not in decision[
        "material_unresolved_requirements"
    ]


def test_evidence_for_existing_d_b_problem_is_associated_once_before_existing_acceptance():
    existing_problem = "recovery_reconciliation:material:existing-demanding-double"
    source_handoff = {
        "original_candidate_id": "original", "selected_candidate_id": "original",
        "records": ({
            "problem_id": existing_problem, "classification": "material_unresolved_evidence",
            "materiality": "material", "applicability": "selected_candidate_evidence",
            "acceptance_requirement": "required_demanding_double_authorization",
            "provenance": ("d_b",), "limitations": ("authorization_unknown",),
        },),
    }
    result = _evaluate(
        protection_requirements={"combined_training_context": {"demanding_double_authorization": "unknown"}},
        reconciliation_handoff=source_handoff,
    )
    records = result.reconciliation_handoff.to_dict()["records"]
    decision = _acceptance_from_e_handoff(result.reconciliation_handoff.to_dict())

    assert [record["problem_id"] for record in records] == [existing_problem]
    assert records[0]["provenance"] == ("d_b",)
    assert records[0]["recovery_feasibility_finding_ids"] == (
        "recovery-feasibility:contextual:demanding-double-authorization",
    )
    assert decision["material_unresolved_requirements"].count(
        "recovery_reconciliation_review:required_demanding_double_authorization"
    ) == 1


def test_conflicting_d_b_record_remains_canonical_and_cannot_be_overwritten_by_e_evidence():
    existing_problem = "recovery_reconciliation:material:conflicting-demanding-double"
    source_handoff = {
        "original_candidate_id": "original", "selected_candidate_id": "original",
        "records": ({
            "problem_id": existing_problem, "classification": "source_conflict_requires_review",
            "materiality": "contextual", "applicability": "not_selected_candidate_evidence",
            "acceptance_requirement": "required_demanding_double_authorization",
            "provenance": ("d_b_conflicting_source",), "limitations": ("source_applicability_conflicts",),
        },),
    }
    result = _evaluate(
        protection_requirements={"combined_training_context": {"demanding_double_authorization": "unknown"}},
        reconciliation_handoff=source_handoff,
    )
    records = result.reconciliation_handoff.to_dict()["records"]
    decision = _acceptance_from_e_handoff(result.reconciliation_handoff.to_dict())

    assert [record["problem_id"] for record in records] == [existing_problem]
    record = records[0]
    assert record["classification"] == "source_conflict_requires_review"
    assert record["materiality"] == "contextual"
    assert record["applicability"] == "not_selected_candidate_evidence"
    assert record["provenance"] == ("d_b_conflicting_source",)
    assert record["recovery_feasibility_finding_ids"] == (
        "recovery-feasibility:contextual:demanding-double-authorization",
    )
    assert decision["acceptance_status"] == "provisional"
    assert "recovery_reconciliation_review:required_demanding_double_authorization" not in decision[
        "material_unresolved_requirements"
    ]


def test_explicit_selected_date_evidence_supports_nonapplicability_without_claiming_recovery():
    result = _evaluate(protection_requirements={"interaction_findings": ({
        "rowing_exposure_id": "row:pp", "strength_exposure_id": "strength:explosive",
        "relationship": "same_day_combined_training", "status": "supported_not_applicable",
        "applicability_evidence": "selected_component_dates_differ",
    },)})
    finding = _finding(result, "recovery-feasibility:contextual:row:pp:strength:explosive:same_day_combined_training")
    assert finding.disposition == "supported_not_applicable"
    assert finding.limitations == ("same_day_relationship_removed_not_between_day_recovery_clearance",)


def test_actual_protection_builder_conditional_compatibility_is_scoped_and_missing_familiarity_is_not_positive():
    def protection(familiar):
        demand = {"exposure_characteristics": [
            {"exposure_id": "row", "physical_category": "rowing_specific", "purpose": "easy_aerobic", "date": DAY.isoformat(), "status": "generated_future", "active_demand_eligible": True},
            {"exposure_id": "strength", "physical_category": "strength", "purpose": "maintenance_strength" if familiar else "unknown", "strength_familiar": familiar, "date": DAY.isoformat(), "status": "generated_future", "active_demand_eligible": True},
        ]}
        return build_protection_requirements(recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={}).to_dict()
    supported = _evaluate(protection_requirements=protection(True))
    supported_finding = _finding(supported, "recovery-feasibility:contextual:row:strength:same_day_combined_training")
    assert supported_finding.disposition == "supported_feasible_opportunity"
    assert "within_day_timing_unknown" in supported_finding.limitations
    missing = _evaluate(protection_requirements=protection(None))
    missing_finding = _finding(missing, "recovery-feasibility:contextual:row:strength:same_day_combined_training")
    assert missing_finding.disposition == "material_unresolved_feasibility"


@pytest.mark.parametrize(("evidence", "expected_protection", "expected_e"), [
    ({"strength_purpose_subtype": "maintenance_strength", "relative_loading": "moderate", "strength_familiar": True, "evidence_provenance": ("coach",)}, "conditional_compatibility", "supported_feasible_opportunity"),
    ({"strength_purpose_subtype": "maintenance_strength", "relative_loading": "moderate", "strength_familiar": False, "evidence_provenance": ("coach",)}, "unresolved_evidence", "material_unresolved_feasibility"),
    ({"relative_loading": "moderate", "evidence_provenance": ("coach",)}, "unresolved_evidence", "material_unresolved_feasibility"),
])
def test_f60_attachment_demand_protection_and_evaluator_matched_path(evidence, expected_protection, expected_e):
    attachment = normalize_prospective_developmental_demand_evidence({"lineage:lift": evidence}, lineages=("lineage:lift", "lineage:row"))
    ledger = project_prospective_candidate_exposure_ledger(
        canonical_ledger={"version": "f60-e", "exposures": ()}, candidate_id="original",
        components=(
            {"component_id": "strength", "source_lineage_id": "lineage:lift", "date": DAY.isoformat(), "physical_category": "strength", "purpose": "strength", "duration_minutes": 45, "developmental_demand_evidence": dict(attachment["lineage:lift"])},
            {"component_id": "row", "source_lineage_id": "lineage:row", "date": DAY.isoformat(), "physical_category": "rowing_specific", "purpose": "easy_aerobic", "duration_minutes": 45},
        ),
    )
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    protection = build_protection_requirements(recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={}, evaluation_stage="post_materialization_candidate").to_dict()
    interaction = protection["interaction_findings"][0]
    assert interaction["status"] == expected_protection
    result = _evaluate(exposure_ledger=ledger, recovery_demand=demand, protection_requirements=protection)
    finding = _finding(result, "recovery-feasibility:contextual:component:row:component:strength:same_day_combined_training")
    assert finding.disposition == expected_e
    assert "within_day_timing_unknown" in finding.limitations


def _adjacent_quality_strength_artifacts(*, split_allocation_periods=False, remove_quality_demand_evidence=False):
    end = DAY + timedelta(days=1)
    if split_allocation_periods:
        segments = (
            TrainingAllocationSegment(DAY, DAY, 45, 0, 45, 0, 0, 0, 1, 1, 1, 45, rationale_codes=("adjacent",)),
            TrainingAllocationSegment(end, end, 45, 45, 0, 0, 0, 0, 0, 0, 0, 45, rationale_codes=("adjacent",)),
        )
    else:
        segments = (TrainingAllocationSegment(DAY, end, 90, 45, 45, 0, 0, 0, 1, 1, 1, 45, rationale_codes=("adjacent",)),)
    allocation = TrainingAllocation(DAY, end, segments, 90, 45, 45, 0, 0, 1, rationale_codes=("adjacent",), confidence="high")
    plan = generate_training_days_v3(allocation, (DailyTrainingCapacity(DAY, 45), DailyTrainingCapacity(end, 45)))
    rowing = next(item for item in plan.components if item.physical_category.value == "rowing_specific")
    revised_days = tuple(replace(day, components=tuple(
        replace(item, physiological_band=None if remove_quality_demand_evidence else "PP")
        if item.component_id == rowing.component_id else item for item in day.components
    )) for day in plan.days)
    plan = replace(plan, days=revised_days, preference_context={"recovery_placement": {"selected_candidate_id": "original"}})
    attachment = normalize_prospective_developmental_demand_evidence(
        {item.source_lineage_id: {"strength_purpose_subtype": "explosive_strength", "explosive_strength": True, "evidence_provenance": ("coach",)}
         for item in plan.components if item.physical_category.value == "strength"},
        lineages=tuple(item.source_lineage_id for item in plan.components),
    )
    ledger = project_prospective_candidate_exposure_ledger(canonical_ledger={"version": "adjacent", "exposures": ()}, candidate_id="original", components=tuple(
        {"component_id": item.component_id, "source_lineage_id": item.source_lineage_id, "date": day.date.isoformat(), "physical_category": item.physical_category.value, "purpose": item.purpose.value, "duration_minutes": item.duration_minutes, "physiological_band": item.physiological_band, "developmental_demand_evidence": dict(attachment.get(item.source_lineage_id, {}))}
        for day in plan.days for item in day.components
    ))
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    protection = build_protection_requirements(recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={}, evaluation_stage="post_materialization_candidate").to_dict()
    rowing = next(item for item in plan.components if item.physical_category.value == "rowing_specific")
    strength = next(item for item in plan.components if item.physical_category.value == "strength")
    return allocation, plan, ledger, demand, protection, rowing, strength


def _evaluate_adjacent_quality_strength(*, split_allocation_periods=False, remove_quality_demand_evidence=False, protection_override=None):
    allocation, plan, ledger, demand, protection, rowing, strength = _adjacent_quality_strength_artifacts(
        split_allocation_periods=split_allocation_periods, remove_quality_demand_evidence=remove_quality_demand_evidence,
    )
    if protection_override is not None:
        protection = protection_override(protection)
    capacities = {day.date: DailyTrainingCapacity(day.date, 45) for day in plan.days}
    daily = build_recovery_daily_placement_context(
        candidate_id="original", exposure_ledger=ledger, recovery_demand=demand,
        capacity_by_date=capacities, dated_constraints={},
    ).to_dict()
    result = evaluate_selected_candidate_recovery_feasibility(SelectedCandidateEvaluationInput(
        allocation, "r2-r5:adjacent", "original", plan, None, structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation={}, exposure_ledger=ledger, recovery_demand=demand, protection_requirements=protection,
        search_evidence={"daily_placement_context": daily},
    ))
    return result, plan, ledger, protection, rowing, strength


def test_actual_adjacent_quality_strength_relationship_is_independently_inventoried():
    result, _plan, _ledger, protection, rowing, strength = _evaluate_adjacent_quality_strength()
    assert protection["interaction_findings"][0]["relationship"] == "adjacent_existing_guard_context"
    concern = next(item for item in result.findings if item.relationship == "adjacent_existing_guard_context")
    assert concern.disposition == "supported_developmental_concern"
    assert {item.removeprefix("component:") for item in concern.component_ids} == {rowing.component_id, strength.component_id}
    assert not any(item.relationship == "adjacent_existing_guard_context" and item.disposition == "not_evaluated" for item in result.findings)


def test_actual_adjacent_quality_strength_relationship_spans_allocation_periods_without_duplicate_inventory():
    result, _plan, ledger, protection, rowing, strength = _evaluate_adjacent_quality_strength(split_allocation_periods=True)
    concern = next(item for item in result.findings if item.relationship == "adjacent_existing_guard_context")
    assert protection["interaction_findings"][0]["status"] == "protect_key_stimulus_and_review_order"
    assert concern.disposition == "supported_developmental_concern"
    assert concern.applicability == "applicable"
    assert rowing.allocation_segment_id != strength.allocation_segment_id
    assert set(concern.allocation_period_ids) == set()
    assert {item.removeprefix("component:") for item in concern.component_ids} == {rowing.component_id, strength.component_id}
    assert {record["exposure_id"].removeprefix("component:") for record in ledger["exposures"]} >= {rowing.component_id, strength.component_id}
    assert not any(item.relationship == "adjacent_existing_guard_context" and item.disposition == "not_evaluated" for item in result.findings)


def test_actual_adjacent_quality_strength_missing_protection_evidence_remains_required_not_evaluated():
    def without_matching_evidence(protection):
        interaction = protection["interaction_findings"][0]
        unrelated = {**interaction, "rowing_exposure_id": "component:unrelated-row", "strength_exposure_id": "component:unrelated-strength"}
        return {**protection, "interaction_findings": (unrelated,)}

    result, _plan, _ledger, _protection, rowing, strength = _evaluate_adjacent_quality_strength(
        protection_override=without_matching_evidence,
    )
    expected = next(item for item in result.findings if item.finding_id == (
        f"recovery-feasibility:expected-contextual:{rowing.component_id}:{strength.component_id}:adjacent"
    ))
    assert expected.requirement_authority == "required"
    assert expected.applicability == "applicable"
    assert expected.disposition == "not_evaluated"
    assert expected.requirement_id in result.coverage.required_requirement_ids
    assert expected.requirement_id not in result.coverage.evaluated_requirement_ids
    assert not any(
        item.relationship == "adjacent_existing_guard_context"
        and item.disposition == "supported_feasible_opportunity"
        for item in result.findings
    )


@pytest.mark.parametrize("split_allocation_periods", (False, True))
def test_continuous_cumulative_demand_inventory_preserves_adjacent_physical_context_across_periods(split_allocation_periods):
    result, _plan, _ledger, _protection, rowing, strength = _evaluate_adjacent_quality_strength(
        split_allocation_periods=split_allocation_periods,
    )
    finding = next(item for item in result.findings if item.relationship == "continuous_cumulative_physical_demand_context")
    assert finding.finding_id == f"recovery-feasibility:continuous-cumulative-demand:{DAY.isoformat()}:{(DAY + timedelta(days=1)).isoformat()}"
    assert finding.affected_dates == (DAY, DAY + timedelta(days=1))
    assert {item.removeprefix("component:") for item in finding.exposure_ids} == {rowing.component_id, strength.component_id}
    assert set(finding.component_ids) == {rowing.component_id, strength.component_id}
    assert (finding.applicability, finding.disposition, finding.evidence_sufficiency) == (
        "applicable", "material_unresolved_feasibility", "insufficient",
    )
    assert "continuous_physical_exposure_evidence_does_not_establish_cumulative_recovery_conclusion" in finding.limitations
    if split_allocation_periods:
        assert set(finding.allocation_period_ids) == {rowing.allocation_segment_id, strength.allocation_segment_id}
    else:
        assert finding.allocation_period_ids == (rowing.allocation_segment_id,)


def test_continuous_cumulative_demand_missing_dimension_remains_unresolved_without_reset_inference():
    result, _plan, _ledger, _protection, _rowing, _strength = _evaluate_adjacent_quality_strength(
        remove_quality_demand_evidence=True,
    )
    finding = next(item for item in result.findings if item.relationship == "continuous_cumulative_physical_demand_context")
    assert "continuous_demand_dimension_unknown:cardiovascular" in finding.limitations
    assert "complete_rest_or_active_recovery_is_not_an_automatic_accumulated_demand_reset" in finding.limitations
    assert finding.disposition == "material_unresolved_feasibility"
    assert not any(
        item.relationship == "continuous_cumulative_physical_demand_context"
        and item.disposition == "supported_feasible_opportunity"
        for item in result.findings
    )


def _sequence_authority(exposure_id, current, *, duration=30):
    return {
        "exposure_id": exposure_id, "source_lineage_id": exposure_id, "date": current.isoformat(),
        "status": "authoritative_commitment", "authority": "authoritative", "physical_category": "strength",
        "purpose": "strength", "physical_duration_minutes": duration,
    }


def test_contextual_sequence_preserves_cross_period_continuity_and_existing_protection_concern():
    result, _plan, _ledger, _protection, rowing, strength = _evaluate_adjacent_quality_strength(split_allocation_periods=True)
    sequence = next(item for item in result.findings if item.relationship == "contextual_recovery_sequence_evidence")
    concern = next(item for item in result.findings if item.relationship == "adjacent_existing_guard_context")
    assert sequence.affected_dates == (DAY, DAY + timedelta(days=1))
    assert set(sequence.allocation_period_ids) == {rowing.allocation_segment_id, strength.allocation_segment_id}
    assert {item.removeprefix("component:") for item in sequence.exposure_ids} == {rowing.component_id, strength.component_id}
    assert sequence.disposition == "material_unresolved_feasibility"
    assert concern.disposition == "supported_developmental_concern"


def test_contextual_sequence_retains_supported_rest_opportunity_without_claiming_recovery():
    future = _sequence_authority("authority:e-c2-sequence-future", DAY + timedelta(days=2))
    source, target, period_id, _accounting, _proof = _complete_rest_opportunity_source(planned=True, authority=future)
    result = evaluate_selected_candidate_recovery_feasibility(source)
    rest = _finding(result, f"recovery-feasibility:rest-opportunity:{period_id}:{target.isoformat()}")
    sequence = next(item for item in result.findings if item.finding_id == (
        f"recovery-feasibility:contextual-recovery-sequence:{DAY.isoformat()}:{(DAY + timedelta(days=2)).isoformat()}"
    ))
    assert rest.disposition == "supported_feasible_opportunity"
    assert sequence.affected_dates == (DAY, target, DAY + timedelta(days=2))
    assert "intervening_supported_complete_rest_opportunity_not_demonstrated_physiological_recovery" in sequence.limitations
    assert sequence.disposition == "material_unresolved_feasibility"


@pytest.mark.parametrize(("purpose", "expected_limitation"), (
    ("recovery", "purposeful_active_recovery_remains_physical_exposure_not_automatic_reset"),
    ("easy_aerobic", "ordinary_easy_developmental_training_is_not_reclassified_as_recovery"),
))
def test_contextual_sequence_distinguishes_active_recovery_and_ordinary_easy_training(purpose, expected_limitation):
    future = _sequence_authority("authority:e-c2-sequence-future", DAY + timedelta(days=2))
    source, target, _period_id, _accounting, _proof = _complete_rest_opportunity_source(
        planned=False, move_generated_purpose=purpose, authority=future,
    )
    result = evaluate_selected_candidate_recovery_feasibility(source)
    sequence = next(item for item in result.findings if item.finding_id == (
        f"recovery-feasibility:contextual-recovery-sequence:{target.isoformat()}:{(DAY + timedelta(days=2)).isoformat()}"
    ))
    assert expected_limitation in sequence.limitations
    assert sequence.disposition == "material_unresolved_feasibility"
    if purpose == "recovery":
        recovery = next(item for item in result.findings if item.relationship == "explicit_recovery_oriented_activity_documentation")
        assert recovery.disposition == "supported_feasible_opportunity"
    else:
        easy = next(item for item in result.findings if item.relationship == "explicit_recovery_oriented_activity_documentation")
        assert easy.disposition == "supported_not_applicable"


def test_contextual_sequence_preserves_unknown_intervening_physical_evidence_without_rest_inference():
    unknown = _sequence_authority("authority:e-c2-sequence-unknown", DAY + timedelta(days=1), duration=None)
    future = _sequence_authority("authority:e-c2-sequence-future", DAY + timedelta(days=2))
    source, _target, _period_id, _accounting, _proof = _complete_rest_opportunity_source(authority=(unknown, future))
    result = evaluate_selected_candidate_recovery_feasibility(source)
    sequences = [item for item in result.findings if item.relationship == "contextual_recovery_sequence_evidence"]
    assert any("physical_duration_not_invented" in item.limitations for item in sequences)
    assert all(item.disposition == "material_unresolved_feasibility" for item in sequences)
    assert not any("intervening_supported_complete_rest_opportunity_not_demonstrated_physiological_recovery" in item.limitations for item in sequences)


def _historical_adjacent_quality_strength_artifacts(*, historical_status="completed_actual"):
    allocation, plan, _ledger, _demand, _protection, rowing, strength = _adjacent_quality_strength_artifacts()
    plan = replace(plan, days=tuple(
        replace(day, components=tuple(component for component in day.components if component.component_id != strength.component_id))
        for day in plan.days if any(component.component_id != strength.component_id for component in day.components)
    ))
    rowing = next(item for item in plan.components if item.physical_category.value == "rowing_specific")
    canonical = {
        "version": "historical-adjacent",
        "exposures": ({
            "exposure_id": "historical:explosive-strength",
            "source_lineage_id": "historical:explosive-strength",
            "date": DAY.isoformat(),
            "status": historical_status,
            "source": "completed_history",
            "provenance": ("completed_log:explosive-strength",),
            "physical_category": "strength",
            "purpose": "strength",
            "physical_duration_minutes": 45,
            "strength_purpose_subtype": "explosive_strength",
            "explosive_strength": True,
        },),
    }
    ledger = project_prospective_candidate_exposure_ledger(canonical_ledger=canonical, candidate_id="original", components=tuple(
        {"component_id": item.component_id, "source_lineage_id": item.source_lineage_id, "date": day.date.isoformat(), "physical_category": item.physical_category.value, "purpose": item.purpose.value, "duration_minutes": item.duration_minutes, "physiological_band": item.physiological_band}
        for day in plan.days for item in day.components
    ))
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    protection = build_protection_requirements(recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={}, evaluation_stage="post_materialization_candidate").to_dict()
    return allocation, plan, ledger, demand, protection, rowing


def _evaluate_historical_adjacent_quality_strength(*, historical_status="completed_actual", protection_override=None):
    allocation, plan, ledger, demand, protection, rowing = _historical_adjacent_quality_strength_artifacts(
        historical_status=historical_status,
    )
    if protection_override is not None:
        protection = protection_override(protection)
    result = evaluate_selected_candidate_recovery_feasibility(SelectedCandidateEvaluationInput(
        allocation, "r2-r5:historical-adjacent", "original", plan, None, structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation={}, exposure_ledger=ledger, recovery_demand=demand, protection_requirements=protection,
    ))
    return result, ledger, demand, protection, rowing


def test_completed_historical_strength_participates_in_adjacent_protection_evaluation():
    result, ledger, demand, protection, rowing = _evaluate_historical_adjacent_quality_strength()
    historical = next(item for item in ledger["exposures"] if item["exposure_id"] == "historical:explosive-strength")
    demand_historical = next(item for item in demand["exposure_characteristics"] if item["exposure_id"] == historical["exposure_id"])
    interaction = protection["interaction_findings"][0]
    concern = next(item for item in result.findings if item.relationship == "adjacent_existing_guard_context")
    assert historical["status"] == "completed_actual" and historical["provenance"] == ("completed_log:explosive-strength",)
    assert demand_historical["observation_kind"] == "historical_observation" and demand_historical["active_demand_eligible"] is True
    assert interaction["strength_exposure_id"] == historical["exposure_id"]
    assert interaction["rowing_exposure_id"] == f"component:{rowing.component_id}"
    assert interaction["status"] == "protect_key_stimulus_and_review_order"
    assert concern.disposition == "supported_developmental_concern" and concern.requirement_authority == "advisory"
    assert not any(item.finding_id.startswith("recovery-feasibility:expected-contextual:") for item in result.findings)


def test_uncompleted_historical_strength_remains_audit_evidence_not_completed_adjacent_demand():
    result, ledger, demand, protection, _rowing = _evaluate_historical_adjacent_quality_strength(historical_status="planned_uncompleted")
    historical = next(item for item in ledger["exposures"] if item["exposure_id"] == "historical:explosive-strength")
    demand_historical = next(item for item in demand["exposure_characteristics"] if item["exposure_id"] == historical["exposure_id"])
    assert historical["status"] == "planned_uncompleted"
    assert demand_historical["observation_kind"] == "historical_uncompleted_prescription"
    assert demand_historical["active_demand_eligible"] is False
    assert protection["interaction_findings"] == []
    assert not any(item.relationship == "adjacent_existing_guard_context" for item in result.findings)


def test_completed_historical_strength_missing_protection_evidence_remains_required_not_evaluated():
    def without_matching_evidence(protection):
        interaction = protection["interaction_findings"][0]
        unrelated = {**interaction, "rowing_exposure_id": "component:unrelated-row", "strength_exposure_id": "historical:unrelated-strength"}
        return {**protection, "interaction_findings": (unrelated,)}

    result, ledger, _demand, _protection, rowing = _evaluate_historical_adjacent_quality_strength(
        protection_override=without_matching_evidence,
    )
    historical = next(item for item in ledger["exposures"] if item["exposure_id"] == "historical:explosive-strength")
    expected = next(item for item in result.findings if item.finding_id == (
        f"recovery-feasibility:expected-contextual:{rowing.component_id}:{historical['exposure_id']}:historical-adjacent"
    ))
    assert expected.requirement_authority == "required" and expected.disposition == "not_evaluated"
    assert expected.requirement_id in result.coverage.required_requirement_ids
    assert expected.requirement_id not in result.coverage.evaluated_requirement_ids
    assert not any(item.disposition == "supported_feasible_opportunity" and item.relationship == "adjacent_existing_guard_context" for item in result.findings)


def _authoritative_adjacent_quality_strength_artifacts(*, duration=45, include_generated=False, shared_lineage=False):
    allocation, plan, _ledger, _demand, _protection, rowing, strength = _adjacent_quality_strength_artifacts()
    plan = replace(plan, days=tuple(
        replace(day, components=tuple(component for component in day.components if component.component_id != strength.component_id))
        for day in plan.days if any(component.component_id != strength.component_id for component in day.components)
    ))
    rowing = next(item for item in plan.components if item.physical_category.value == "rowing_specific")
    authoritative_lineage = "shared:strength" if shared_lineage else "authority:explosive-strength"
    exposures = [{
        "exposure_id": "commitment:explosive-strength",
        "source_lineage_id": authoritative_lineage,
        "date": DAY.isoformat(),
        "status": "authoritative_commitment",
        "source": "authoritative_commitment",
        "authority": "authoritative",
        "provenance": ("normalized_authoritative_commitment", "coach_commitment"),
        "physical_category": "strength",
        "purpose": "strength",
        "physical_duration_minutes": duration,
        "strength_purpose_subtype": "explosive_strength",
        "explosive_strength": True,
    }]
    if include_generated:
        exposures.append({
            "exposure_id": "generated:separate-strength",
            "source_lineage_id": authoritative_lineage if shared_lineage else "generated:separate-strength",
            "date": DAY.isoformat(),
            "status": "generated_future",
            "source": "generated_calendar",
            "provenance": ("separate_generated_source",),
            "physical_category": "strength",
            "purpose": "strength",
            "physical_duration_minutes": 45,
            "strength_purpose_subtype": "explosive_strength",
            "explosive_strength": True,
        })
    ledger = project_prospective_candidate_exposure_ledger(canonical_ledger={"version": "authoritative-adjacent", "exposures": tuple(exposures)}, candidate_id="original", components=tuple(
        {"component_id": item.component_id, "source_lineage_id": item.source_lineage_id, "date": day.date.isoformat(), "physical_category": item.physical_category.value, "purpose": item.purpose.value, "duration_minutes": item.duration_minutes, "physiological_band": item.physiological_band}
        for day in plan.days for item in day.components
    ))
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    protection = build_protection_requirements(recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={}, evaluation_stage="post_materialization_candidate").to_dict()
    return allocation, plan, ledger, demand, protection, rowing


def _evaluate_authoritative_adjacent_quality_strength(**kwargs):
    protection_override = kwargs.pop("protection_override", None)
    allocation, plan, ledger, demand, protection, rowing = _authoritative_adjacent_quality_strength_artifacts(**kwargs)
    if protection_override is not None:
        protection = protection_override(protection)
    result = evaluate_selected_candidate_recovery_feasibility(SelectedCandidateEvaluationInput(
        allocation, "r2-r5:authoritative-adjacent", "original", plan, None, structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation={}, exposure_ledger=ledger, recovery_demand=demand, protection_requirements=protection,
    ))
    return result, ledger, demand, protection, rowing


def test_known_duration_authoritative_strength_participates_in_adjacent_protection_evaluation():
    result, ledger, demand, protection, rowing = _evaluate_authoritative_adjacent_quality_strength()
    authoritative = next(item for item in ledger["exposures"] if item["exposure_id"] == "commitment:explosive-strength")
    demand_authoritative = next(item for item in demand["exposure_characteristics"] if item["exposure_id"] == authoritative["exposure_id"])
    interaction = next(item for item in protection["interaction_findings"] if item["strength_exposure_id"] == authoritative["exposure_id"])
    concern = next(item for item in result.findings if item.finding_id == f"recovery-feasibility:contextual:component:{rowing.component_id}:{authoritative['exposure_id']}:adjacent_existing_guard_context")
    authority = _finding(result, "recovery-feasibility:authoritative-exposure:commitment:explosive-strength")
    assert (authoritative["status"], authoritative["physical_duration_minutes"], authoritative["provenance"]) == ("authoritative_commitment", 45, ("normalized_authoritative_commitment", "coach_commitment"))
    assert demand_authoritative["observation_kind"] == "anticipated_prescribed_or_authoritative" and demand_authoritative["active_demand_eligible"] is True
    assert interaction["status"] == "protect_key_stimulus_and_review_order"
    assert concern.disposition == "supported_developmental_concern" and concern.requirement_authority == "advisory"
    assert authority.disposition == "supported_feasible_opportunity"
    assert not any(item.finding_id.endswith(":authoritative-adjacent") for item in result.findings)


def test_unknown_duration_authoritative_strength_preserves_concern_and_duration_uncertainty():
    result, ledger, _demand, protection, _rowing = _evaluate_authoritative_adjacent_quality_strength(duration=None)
    authoritative = next(item for item in ledger["exposures"] if item["exposure_id"] == "commitment:explosive-strength")
    concern = next(item for item in result.findings if item.relationship == "adjacent_existing_guard_context")
    authority = _finding(result, "recovery-feasibility:authoritative-exposure:commitment:explosive-strength")
    assert authoritative["physical_duration_minutes"] is None
    assert protection["interaction_findings"][0]["status"] == "protect_key_stimulus_and_review_order"
    assert concern.disposition == "supported_developmental_concern"
    assert authority.disposition == "material_unresolved_feasibility"
    assert authority.applicability == "unknown" and authority.limitations == ("authoritative_physical_duration_unknown",)


def test_distinct_authoritative_and_generated_strength_exposures_coexist_without_false_overlap():
    result, ledger, _demand, _protection, _rowing = _evaluate_authoritative_adjacent_quality_strength(include_generated=True)
    authoritative = next(item for item in ledger["exposures"] if item["exposure_id"] == "commitment:explosive-strength")
    generated = next(item for item in ledger["exposures"] if item["exposure_id"] == "generated:separate-strength")
    authority = _finding(result, "recovery-feasibility:authoritative-exposure:commitment:explosive-strength")
    assert authoritative["source_lineage_id"] != generated["source_lineage_id"]
    assert authoritative["exposure_id"] != generated["exposure_id"]
    assert authority.disposition == "supported_feasible_opportunity"
    assert "authoritative_and_prospective_lineage_overlap" not in authority.limitations


def test_ambiguous_authoritative_generated_shared_lineage_remains_unresolved_not_positive():
    result, _ledger, _demand, _protection, _rowing = _evaluate_authoritative_adjacent_quality_strength(include_generated=True, shared_lineage=True)
    authority = _finding(result, "recovery-feasibility:authoritative-exposure:commitment:explosive-strength")
    assert authority.disposition == "material_unresolved_feasibility"
    assert authority.limitations == ("authoritative_and_prospective_lineage_overlap",)
    assert not any(item.relationship == "adjacent_existing_guard_context" and item.disposition == "supported_feasible_opportunity" for item in result.findings)


def test_authoritative_adjacent_missing_protection_evidence_remains_required_not_evaluated():
    def without_matching_evidence(protection):
        interaction = protection["interaction_findings"][0]
        unrelated = {**interaction, "rowing_exposure_id": "component:unrelated-row", "strength_exposure_id": "commitment:unrelated-strength"}
        return {**protection, "interaction_findings": (unrelated,)}

    result, ledger, _demand, _protection, rowing = _evaluate_authoritative_adjacent_quality_strength(
        protection_override=without_matching_evidence,
    )
    authoritative = next(item for item in ledger["exposures"] if item["exposure_id"] == "commitment:explosive-strength")
    expected = next(item for item in result.findings if item.finding_id == (
        f"recovery-feasibility:expected-contextual:{rowing.component_id}:{authoritative['exposure_id']}:authoritative-adjacent"
    ))
    assert expected.requirement_authority == "required" and expected.disposition == "not_evaluated"
    assert expected.requirement_id in result.coverage.required_requirement_ids
    assert expected.requirement_id not in result.coverage.evaluated_requirement_ids
    assert not any(item.relationship == "adjacent_existing_guard_context" and item.disposition == "supported_feasible_opportunity" for item in result.findings)


def _primary_easy_aerobic_artifacts(*, strength_evidence, selected_calendar=None):
    segment = TrainingAllocationSegment(DAY, DAY, 65, 20, 45, 0, 0, 0, 1, 1, 1, 45, rationale_codes=("primary-easy",))
    allocation = TrainingAllocation(DAY, DAY, (segment,), 65, 20, 45, 0, 0, 1, rationale_codes=("primary-easy",), confidence="high")
    plan = generate_training_days_v3(allocation, (DailyTrainingCapacity(DAY, 65),))
    plan = replace(plan, preference_context={"recovery_placement": {"selected_candidate_id": "selected", "selection_status": "selected_supported_improvement"}}) if selected_calendar is None else selected_calendar
    easy = next(item for item in plan.components if item.physical_category.value == "rowing_specific")
    strength = next(item for item in plan.components if item.physical_category.value == "strength")
    attachment = normalize_prospective_developmental_demand_evidence({
        easy.source_lineage_id: {"developmental_role": "primary_developmental", "evidence_provenance": ("coach",)},
        strength.source_lineage_id: strength_evidence,
    }, lineages=tuple(item.source_lineage_id for item in plan.components))
    ledger = project_prospective_candidate_exposure_ledger(canonical_ledger={"version": "primary-easy", "exposures": ()}, candidate_id="selected", components=tuple(
        {"component_id": item.component_id, "source_lineage_id": item.source_lineage_id, "date": day.date.isoformat(), "physical_category": item.physical_category.value, "purpose": item.purpose.value, "duration_minutes": item.duration_minutes, "physiological_band": item.physiological_band, "developmental_demand_evidence": dict(attachment.get(item.source_lineage_id, {}))}
        for day in plan.days for item in day.components
    ))
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    protection = build_protection_requirements(recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={}, evaluation_stage="post_materialization_candidate").to_dict()
    result = evaluate_selected_candidate_recovery_feasibility(SelectedCandidateEvaluationInput(
        allocation, "r2-r5:primary-easy", "selected", plan, None, structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation={}, exposure_ledger=ledger, recovery_demand=demand, protection_requirements=protection,
    ))
    return allocation, plan, ledger, demand, protection, result, easy, strength


def test_primary_easy_aerobic_role_is_preserved_as_protection_concern_with_scoped_compatibility():
    _allocation, _plan, _ledger, demand, protection, result, easy, strength = _primary_easy_aerobic_artifacts(
        strength_evidence={"strength_purpose_subtype": "maintenance_strength", "strength_familiar": True, "evidence_provenance": ("coach",)},
    )
    easy_demand = next(item for item in demand["exposure_characteristics"] if item["exposure_id"] == f"component:{easy.component_id}")
    primary = _finding(result, f"recovery-feasibility:contextual:developmental:component:{easy.component_id}:primary-stimulus-protection")
    compatibility = _finding(result, f"recovery-feasibility:contextual:component:{easy.component_id}:component:{strength.component_id}:same_day_combined_training")
    assert easy.purpose.value == "easy_aerobic" and easy_demand["developmental_role"] == "primary_developmental"
    assert next(item for item in protection["developmental_considerations"] if item["exposure_id"] == f"component:{easy.component_id}")["consideration"] == "protect_key_developmental_stimulus"
    assert next(item for item in protection["interaction_findings"] if item["rowing_exposure_id"] == f"component:{easy.component_id}")["status"] == "conditional_compatibility"
    assert primary.disposition == "supported_developmental_concern" and primary.requirement_authority == "advisory"
    assert compatibility.disposition == "supported_feasible_opportunity"
    assert "developmental_role_protection_not_placement_suitability" in primary.limitations


def test_primary_easy_aerobic_with_missing_strength_evidence_remains_materially_unresolved():
    _allocation, _plan, _ledger, _demand, protection, result, easy, strength = _primary_easy_aerobic_artifacts(
        strength_evidence={"evidence_provenance": ("coach",)},
    )
    primary = _finding(result, f"recovery-feasibility:contextual:developmental:component:{easy.component_id}:primary-stimulus-protection")
    interaction = next(item for item in protection["interaction_findings"] if item["strength_exposure_id"] == f"component:{strength.component_id}")
    unresolved = _finding(result, f"recovery-feasibility:contextual:component:{easy.component_id}:component:{strength.component_id}:same_day_combined_training")
    assert interaction["status"] == "unresolved_evidence"
    assert primary.disposition == "supported_developmental_concern"
    assert unresolved.disposition == "material_unresolved_feasibility"
    associated = {
        finding_id
        for record in result.reconciliation_handoff.to_dict()["records"]
        for finding_id in record.get("recovery_feasibility_finding_ids", ())
    }
    assert primary.finding_id not in associated and unresolved.finding_id not in associated


def test_selected_r4_relocation_evidence_does_not_convert_relative_improvement_into_absolute_recovery_feasibility():
    allocation, original, _ledger, _demand, _protection, _result, easy, strength = _primary_easy_aerobic_artifacts(
        strength_evidence={"strength_purpose_subtype": "maintenance_strength", "strength_familiar": True, "evidence_provenance": ("coach",)},
    )
    original_day = original.days[0]
    selected = TrainingDayPlanResult((
        TrainingDay(DAY, 65, (easy,), TrainingDayState.PLANNED_TRAINING),
        TrainingDay(DAY + timedelta(days=1), 45, (strength,), TrainingDayState.PLANNED_TRAINING),
    ), original.diagnostics, original.infeasibilities, original.race_events,
        {"recovery_placement": {"selected_candidate_id": "selected", "selection_status": "selected_supported_improvement", "candidate_comparisons": {"selected": {"supported_improvements": ("same-day-relationship-removed",)}}}},
    )
    _allocation, _plan, _ledger, _demand, protection, result, selected_easy, selected_strength = _primary_easy_aerobic_artifacts(
        strength_evidence={"strength_purpose_subtype": "maintenance_strength", "strength_familiar": True, "evidence_provenance": ("coach",)},
        selected_calendar=selected,
    )
    primary = _finding(result, f"recovery-feasibility:contextual:developmental:component:{selected_easy.component_id}:primary-stimulus-protection")
    assert allocation == _allocation and original_day.date == DAY
    assert protection["interaction_findings"] == []
    assert primary.disposition == "supported_developmental_concern"
    assert result.aggregate.disposition == "material_unresolved_feasibility"
    assert not any(item.disposition == "supported_feasible_opportunity" and item.relationship == "selected_candidate_recovery_feasibility" for item in result.findings)


def test_expected_same_day_relationship_inventory_survives_missing_protection_evidence():
    segment = TrainingAllocationSegment(DAY, DAY, 65, 20, 45, 0, 0, 0, 1, 1, 1, 45, rationale_codes=("contextual",))
    allocation = TrainingAllocation(DAY, DAY, (segment,), 65, 20, 45, 0, 0, 1, rationale_codes=("contextual",), confidence="high")
    plan = generate_training_days_v3(allocation, (DailyTrainingCapacity(DAY, 65),))
    plan = replace(plan, preference_context={"recovery_placement": {"selected_candidate_id": "original"}})
    result = evaluate_selected_candidate_recovery_feasibility(SelectedCandidateEvaluationInput(
        allocation, "r2-r5:contextual", "original", plan, materialize_training_days_v3(plan, allocation=allocation),
        structural_validation={"passed": True}, conservation_validation={"passed": True}, dated_constraint_validation={}, protection_requirements={},
    ))
    inventory = next(item for item in result.findings if item.finding_id.startswith("recovery-feasibility:expected-contextual:"))
    assert inventory.disposition == "not_evaluated"
    assert inventory.requirement_id in result.coverage.required_requirement_ids
    coverage = result.reconciliation_handoff.to_dict()["records"]
    expected = next(item for item in coverage if item["problem_id"] == f"recovery_reconciliation:coverage:{inventory.requirement_id}")
    assert expected["acceptance_requirement"] is None
    assert "declared_evaluation_coverage_missing_not_physiological_requirement" in expected["limitations"]
