from datetime import date, timedelta

import pytest

from rowing_plan.physiological_evidence import build_physiological_evidence_profile
from rowing_plan.physiological_state import reduce_physiological_state
from rowing_plan.planning_domain import (
    AuthoritySource, AuthorityType, AuthoritativeCommitment, ComponentAuthority,
    ConflictBehavior, HistoricalFact, HistoricalFactType, PhysicalCategory,
    PhysiologicalCredit, Provenance, ProvenanceSource, TrainingComponent,
    TrainingComponentPurpose, TrainingDay, TrainingDayPlanResult, TrainingDayState,
    TrainingModality, TrainingRole,
)
from rowing_plan.planning_normalization import AUTHORITY_PRECEDENCE, NormalizationDiagnostics, NormalizedPlanningContext
from rowing_plan.training_exposure_ledger import (
    build_continuous_training_exposure_ledger,
    project_prospective_candidate_exposure_ledger,
)
from rowing_plan.recovery_demand import build_recovery_demand_context
from rowing_plan.protection_requirements import build_protection_requirements
from rowing_plan.training_days import normalize_prospective_developmental_demand_evidence


START = date(2026, 11, 16)  # Monday


def _fact(identifier, day, kind, *, role=None, minutes=0, actual=None, planned=None):
    return HistoricalFact(
        identifier, day, kind, planned_prescription=planned,
        completed_actual=actual,
        physiological_credit=PhysiologicalCredit(role, 1, minutes, True) if role else PhysiologicalCredit(),
        provenance=Provenance(identifier, ProvenanceSource.COMPLETED_LOG, original_date=day),
    )


def _context(facts=(), commitments=()):
    return NormalizedPlanningContext(
        START, tuple(facts), tuple(commitments), (), (), AUTHORITY_PRECEDENCE,
        NormalizationDiagnostics(historical_facts=len(facts)),
    )


def _component(identifier, category, minutes, purpose, *, modality=None, band=None, authority=ComponentAuthority.GENERATED, sequence=1):
    return TrainingComponent(
        identifier, f"lineage:{identifier}", "r3:2026-11-16:2026-11-22", category, minutes,
        purpose, sequence=sequence, modality=modality, authority=authority,
        physiological_band=band,
        quality_work_minutes=20 if band else None,
        quality_requirement_id="q" if band else None,
        quality_exposure_id="q-e" if band else None,
    )


def _calendar():
    return TrainingDayPlanResult((
        TrainingDay(START, 70, (
            _component("lift", PhysicalCategory.STRENGTH, 45, TrainingComponentPurpose.STRENGTH,
                       modality=TrainingModality.STRENGTH),
            _component("stairs", PhysicalCategory.GENERAL_AEROBIC, 15, TrainingComponentPurpose.EASY_AEROBIC,
                       modality=TrainingModality.STAIR_CLIMBER, sequence=2),
        ), TrainingDayState.PLANNED_TRAINING),
        TrainingDay(START + timedelta(days=1), 70, (
            _component("easy", PhysicalCategory.ROWING_SPECIFIC, 45, TrainingComponentPurpose.EASY_AEROBIC,
                       modality=TrainingModality.ERG),
        ), TrainingDayState.PLANNED_TRAINING),
        TrainingDay(START + timedelta(days=2), 0, (), TrainingDayState.DESIGNATED_REST),
    ))


def _evidence(*tests):
    return build_physiological_evidence_profile(
        {"tests": {"testing_blocks": [{"id": "battery", "performance_tests": list(tests)}]}},
        as_of=START,
    )


def _ledger(facts=(), *, commitments=(), evidence_tests=()):
    context = _context(facts, commitments)
    state = reduce_physiological_state(context)
    return build_continuous_training_exposure_ledger(
        normalized_context=context, physiological_state=state,
        current_training=type("Current", (), {
            "source": type("Source", (), {"value": "mixed"})(), "observation_window_days": 21,
            "approximate_total_physical_minutes": 500, "approximate_rowing_minutes": 240,
            "strength_exposures": 3, "consistency": None,
        })(),
        training_days=_calendar(), physiological_evidence=_evidence(*evidence_tests),
        allocation_segments=(type("Segment", (), {"start_date": START, "end_date": START + timedelta(days=2)})(),
                             type("Segment", (), {"start_date": START + timedelta(days=3), "end_date": START + timedelta(days=6)})()),
        planning_start=START, planning_end=START + timedelta(days=6),
        profile={"planning_goals": {"primary_goal": "develop_strength"}},
    )


def test_completed_history_and_generated_calendar_remain_continuous_across_sunday_monday_boundary():
    sunday_quality = _fact(
        "sunday-quality", START - timedelta(days=1), HistoricalFactType.COMPLETED_PLANNED_SESSION,
        role=TrainingRole.QUALITY, minutes=35,
        actual={"status": "completed", "actual_duration_min": 45, "actual_intensity": "AT"},
    )
    ledger = _ledger((sunday_quality,))
    by_id = {item["exposure_id"]: item for item in ledger["exposures"]}
    assert by_id["historical:sunday-quality"]["status"] == "completed_actual"
    assert by_id["component:lift"]["status"] == "generated_future"
    assert ledger["rolling_completed_summaries"]["7d"]["quality_exposures"] == 1
    assert all(item["contiguous"] for item in ledger["continuity"]["cadence_boundaries"])


def test_combined_strength_and_general_aerobic_are_distinct_from_easy_rowing_and_recovery():
    ledger = _ledger()
    daily = {item["date"]: item for item in ledger["daily_summaries"]}
    monday = daily[START.isoformat()]
    tuesday = daily[(START + timedelta(days=1)).isoformat()]
    assert monday["combined_training_day"] is True
    assert monday["categories"] == {"general_aerobic": 15, "strength": 45}
    assert monday["modalities"] == ["stair_climber", "strength"]
    assert tuesday["explicit_recovery_or_technical"] is False
    assert daily[(START + timedelta(days=2)).isoformat()]["explicit_complete_rest"] is True


def test_race_occurrence_with_unknown_work_is_not_zero_and_scope_difference_is_explicit():
    races = (
        _fact("race-oct17", date(2026, 10, 17), HistoricalFactType.RACE_FACT, planned={"priority": "B"}),
        _fact("race-oct25", date(2026, 10, 25), HistoricalFactType.RACE_FACT, planned={"priority": "B"}),
    )
    ledger = _ledger(races)
    race = ledger["race_reconciliation"]
    race_exposures = [item for item in ledger["exposures"] if item["race_exposure"]]
    assert race["completed_race_occurrence_count_all_history"] == 2
    assert race["trailing_14d_recovery_race_exposure_count"] == 0
    assert race["scope_difference_explained"] is True
    assert race["unknown_race_work_is_not_zero"] is True
    assert all(item["physical_duration_minutes"] is None for item in race_exposures)


def test_assessment_occurrence_has_no_invented_session_duration_and_explicit_match_is_not_duplicated():
    matched = _fact(
        "assessment-session", START - timedelta(days=2), HistoricalFactType.COMPLETED_PLANNED_SESSION,
        role=TrainingRole.DEDICATED_UT2, minutes=40,
        actual={"status": "completed", "actual_duration_min": 40, "performance_test_id": "two-k"},
    )
    ledger = _ledger((matched,), evidence_tests=(
        {"id": "two-k", "protocol": "two_k", "test_date": "2026-11-14", "time_seconds": 480, "valid_for_profile": True},
        {"id": "seven", "protocol": "seven_stroke_peak", "test_date": "2026-11-12", "peak_watts": 500, "valid_for_profile": True},
    ))
    assessments = [item for item in ledger["exposures"] if item["assessment_exposure"]]
    assert [item["source_lineage_id"] for item in assessments] == ["seven"]
    assert assessments[0]["physical_duration_minutes"] is None
    assert "complete_assessment_session_duration_unknown" in assessments[0]["uncertainty"]


def test_planned_or_cancelled_work_never_receives_completed_credit_and_reported_baseline_stays_undated():
    planned = _fact("planned", START - timedelta(days=2), HistoricalFactType.PRESCRIBED_SESSION, planned={"mode": "erg"})
    cancelled = _fact(
        "cancelled", START - timedelta(days=1), HistoricalFactType.COMPLETED_PLANNED_SESSION,
        role=TrainingRole.STRENGTH, minutes=45, actual={"status": "skipped", "actual_duration_min": 45},
    )
    ledger = _ledger((planned, cancelled))
    rows = {item["exposure_id"]: item for item in ledger["exposures"]}
    assert rows["historical:planned"]["status"] == "planned_uncompleted"
    assert rows["historical:cancelled"]["status"] == "cancelled_or_missed"
    assert ledger["rolling_completed_summaries"]["7d"]["completed_physical_minutes"] == 0
    assert ledger["reported_training_baseline"]["dated_exposures_created"] == 0
    assert ledger["sequence_policy_inventory"]
    assert ledger["privacy"] == {
        "private_readiness_used": False, "free_text_notes_exposed": False,
        "time_resolution": "date_only_when_exact_time_is_not_recorded",
    }


def test_authoritative_future_commitment_is_prospective_and_never_completed_history():
    commitment = AuthoritativeCommitment(
        "fixed-race", AuthorityType.RACE, START + timedelta(days=5), None, 0,
        AuthoritySource.RACE_PROFILE, ConflictBehavior.PRESERVE_AND_REPORT,
        Provenance("race-profile:fixed-race", ProvenanceSource.RACE_PROFILE),
    )
    ledger = _ledger(commitments=(commitment,))
    race = next(item for item in ledger["exposures"] if item["exposure_id"] == "commitment:fixed-race")
    assert race["status"] == "authoritative_commitment"
    assert race["physical_duration_minutes"] is None
    assert ledger["rolling_completed_summaries"]["7d"]["race_exposures"] == 0


def test_candidate_projection_replaces_moved_lineage_without_mutating_canonical_evidence():
    commitment = AuthoritativeCommitment(
        "fixed-race", AuthorityType.RACE, START + timedelta(days=5), None, 0,
        AuthoritySource.RACE_PROFILE, ConflictBehavior.PRESERVE_AND_REPORT,
        Provenance("race-profile:fixed-race", ProvenanceSource.RACE_PROFILE),
    )
    completed = _fact(
        "completed-ut2", START - timedelta(days=1), HistoricalFactType.COMPLETED_PLANNED_SESSION,
        role=TrainingRole.DEDICATED_UT2, minutes=40,
        actual={"status": "completed", "actual_duration_min": 40, "actual_intensity": "UT2"},
    )
    canonical = _ledger((completed,), commitments=(commitment,))
    original = project_prospective_candidate_exposure_ledger(
        canonical_ledger=canonical, candidate_id="original",
        components=[{"component_id": "quality", "source_lineage_id": "lineage:quality", "date": "2026-11-16",
                     "category": "rowing_specific", "purpose": "quality", "physiological_band": "AT", "duration_minutes": 30}],
    )
    alternative = project_prospective_candidate_exposure_ledger(
        canonical_ledger=original, candidate_id="alternative",
        components=[{"component_id": "quality", "source_lineage_id": "lineage:quality", "date": "2026-11-18",
                     "category": "rowing_specific", "purpose": "quality", "physiological_band": "AT", "duration_minutes": 30}],
    )
    original_quality = [item for item in original["exposures"] if item["source_lineage_id"] == "lineage:quality"]
    alternative_quality = [item for item in alternative["exposures"] if item["source_lineage_id"] == "lineage:quality"]
    assert [item["date"] for item in original_quality] == ["2026-11-16"]
    assert [item["date"] for item in alternative_quality] == ["2026-11-18"]
    assert alternative["candidate_projection"]["replaced_prospective_exposure_ids"] == ["component:quality"]
    assert sum(item.get("physical_duration_minutes") or 0 for item in original["exposures"] if item["status"] in {"generated_future", "authoritative_commitment"}) == sum(item.get("physical_duration_minutes") or 0 for item in alternative["exposures"] if item["status"] in {"generated_future", "authoritative_commitment"})
    original_demand = build_recovery_demand_context(exposure_ledger=original, evaluation_stage="post_materialization_candidate").to_dict()
    alternative_demand = build_recovery_demand_context(exposure_ledger=alternative, evaluation_stage="post_materialization_candidate").to_dict()
    original_protection = build_protection_requirements(recovery_demand=original_demand, recovery_intent={}, dated_constraints={}, development_recommendation={}).to_dict()
    alternative_protection = build_protection_requirements(recovery_demand=alternative_demand, recovery_intent={}, dated_constraints={}, development_recommendation={}).to_dict()
    assert len(original_protection["interaction_findings"]) == 1
    assert original_protection["interaction_findings"][0]["relationship"] == "same_day_combined_training"
    assert alternative_protection["interaction_findings"] == []
    assert next(item for item in alternative["exposures"] if item["exposure_id"] == "commitment:fixed-race")["date"] == "2026-11-21"
    assert next(item for item in alternative["exposures"] if item["exposure_id"] == "historical:completed-ut2")["date"] == "2026-11-15"
    assert not any(item["source_lineage_id"] == "lineage:quality" for item in canonical["exposures"])


def test_candidate_projection_preserves_explicit_prospective_strength_demand_evidence_when_moved():
    canonical = _ledger()
    evidence = {"strength_purpose_subtype":"maintenance_strength", "relative_loading":"moderate", "muscular_demand_qualification":"known", "neuromuscular_demand_qualification":"unknown", "strength_familiar":True, "evidence_provenance":["coach"], "uncertainty":["timing_unknown"]}
    first = project_prospective_candidate_exposure_ledger(canonical_ledger=canonical, candidate_id="first", components=[{"component_id":"lift", "source_lineage_id":"lineage:lift", "date":"2026-11-16", "physical_category":"strength", "purpose":"strength", "duration_minutes":45, "developmental_demand_evidence":evidence}])
    moved = project_prospective_candidate_exposure_ledger(canonical_ledger=first, candidate_id="moved", components=[{"component_id":"lift", "source_lineage_id":"lineage:lift", "date":"2026-11-18", "physical_category":"strength", "purpose":"strength", "duration_minutes":45, "developmental_demand_evidence":evidence}])
    item = next(x for x in moved["exposures"] if x["source_lineage_id"] == "lineage:lift")
    assert item["date"] == "2026-11-18"
    for key, value in evidence.items(): assert item[key] == value
    demand = build_recovery_demand_context(exposure_ledger=moved, evaluation_stage="post_materialization_candidate").to_dict()
    characterized = next(x for x in demand["exposure_characteristics"] if x["source_lineage_id"] == "lineage:lift")
    assert all(characterized[key] == evidence[key] for key in ("strength_purpose_subtype", "relative_loading", "muscular_demand_qualification", "neuromuscular_demand_qualification", "strength_familiar"))


def _characterize_supplied_strength(evidence, *, rowing_purpose="easy_aerobic", rowing_band=None):
    """Exercise the attachment, projection, demand, and protection path."""
    attached = normalize_prospective_developmental_demand_evidence(
        {"lineage:lift": evidence}, lineages=("lineage:lift", "lineage:row"),
    )
    projected = project_prospective_candidate_exposure_ledger(
        canonical_ledger=_ledger(), candidate_id="differentiated-strength",
        components=(
            {"component_id": "lift", "source_lineage_id": "lineage:lift", "date": "2026-11-16",
             "physical_category": "strength", "purpose": "strength", "duration_minutes": 45,
             "developmental_demand_evidence": dict(attached["lineage:lift"])},
            {"component_id": "row", "source_lineage_id": "lineage:row", "date": "2026-11-16",
             "physical_category": "rowing_specific", "purpose": rowing_purpose, "duration_minutes": 45,
             "physiological_band": rowing_band},
        ),
    )
    demand = build_recovery_demand_context(
        exposure_ledger=projected, evaluation_stage="post_materialization_candidate",
    ).to_dict()
    protection = build_protection_requirements(
        recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={},
        evaluation_stage="post_materialization_candidate",
    ).to_dict()
    strength = next(item for item in demand["exposure_characteristics"] if item["source_lineage_id"] == "lineage:lift")
    return strength, protection["interaction_findings"]


def test_differentiated_strength_evidence_uses_the_production_characterization_path():
    maintenance, maintenance_findings = _characterize_supplied_strength({
        "strength_purpose_subtype": "maintenance_strength", "relative_loading": "moderate",
        "strength_familiar": True, "evidence_provenance": ["coach"], "uncertainty": ["timing_unknown"],
    })
    assert maintenance["strength_purpose_subtype"] == "maintenance_strength"
    assert maintenance["relative_loading"] == "moderate"
    assert maintenance["evidence_provenance"] == ["coach"]
    assert maintenance["uncertainty"] == ["timing_unknown"]
    assert maintenance_findings[0]["consideration"] == "easy_endurance_with_familiar_maintenance_strength"

    mobility, mobility_findings = _characterize_supplied_strength({
        "strength_purpose_subtype": "mobility", "relative_loading": "high",
        "evidence_provenance": ["coach"],
    })
    assert mobility["dimensions"]["muscular"]["status"] == "not_substantial_by_default"
    assert mobility["relative_loading"] == "high"
    assert mobility_findings[0]["consideration"] == "technical_with_mobility_or_stability"

    explosive, explosive_findings = _characterize_supplied_strength({
        "strength_purpose_subtype": "explosive_strength", "explosive_strength": True,
        "evidence_provenance": ["coach"],
    }, rowing_purpose="quality", rowing_band="PP")
    assert explosive["dimensions"]["neuromuscular"]["status"] == "unknown"
    assert explosive_findings[0]["consideration"] == "peak_power_with_explosive_strength_neuromuscular_overlap"

    qualified, qualified_findings = _characterize_supplied_strength({
        "muscular_demand_qualification": "known", "neuromuscular_demand_qualification": "known",
        "evidence_provenance": ["coach"],
    })
    assert qualified["dimensions"]["muscular"]["status"] == "known"
    assert qualified["dimensions"]["neuromuscular"]["status"] == "known"
    assert qualified_findings[0]["status"] == "unresolved_evidence"

    loading_only, loading_findings = _characterize_supplied_strength({
        "relative_loading": "high", "evidence_provenance": ["coach"],
    })
    assert loading_only["relative_loading"] == "high"
    assert loading_only["dimensions"]["muscular"]["status"] == "unknown"
    assert loading_only["dimensions"]["neuromuscular"]["status"] == "unknown"
    assert loading_findings[0]["status"] == "unresolved_evidence"

    unspecified, unspecified_findings = _characterize_supplied_strength({"evidence_provenance": ["coach"]})
    assert unspecified["strength_purpose_subtype"] is None
    assert unspecified["dimensions"]["muscular"]["status"] == "unknown"
    assert unspecified_findings[0]["consideration"] == "strength_purpose_or_demand_unknown"


def test_differentiated_strength_attachment_rejects_invalid_values_without_cross_field_conflict():
    with pytest.raises(ValueError, match="value_unsupported"):
        _characterize_supplied_strength({"muscular_demand_qualification": "high"})
    strength, findings = _characterize_supplied_strength({
        "strength_purpose_subtype": "stability", "relative_loading": "high",
    })
    assert strength["relative_loading"] == "high"
    assert findings[0]["consideration"] == "technical_with_mobility_or_stability"
