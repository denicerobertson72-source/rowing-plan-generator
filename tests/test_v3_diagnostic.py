import json
from dataclasses import replace
from datetime import date, timedelta
from types import MappingProxyType

from fastapi.encoders import jsonable_encoder
import rowing_plan.diagnostic_v3 as diagnostic_v3

from rowing_plan.diagnostic_v3 import (
    generate_persisted_v3_diagnostic_report,
    generate_v3_diagnostic_report,
    load_persisted_diagnostic_input,
    public_v3_diagnostic_payload,
)
from rowing_plan.generation_history import recover_generation_history
from rowing_plan.planning_domain import TrainingAllocation, TrainingAllocationSegment
from rowing_plan.training_days import DailyTrainingCapacity, generate_training_days_v3
from services.api.tests.disposable_browser_fixture import synthetic_profile


def test_reset_spine_diagnostic_separates_capacity_conservation_and_plausibility():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-16", "end_date": "2026-11-22"}
    profile["weekly_availability"] = [
        {"weekday": day, "available": True, "max_training_minutes": minutes, "rowing_modes": ["erg"]}
        for day, minutes in (("monday", 70), ("tuesday", 70), ("wednesday", 70), ("thursday", 70), ("friday", 70), ("saturday", 90), ("sunday", 90))
    ]
    profile["athlete"].update({"current_weekly_training_minutes": 350, "current_approx_weekly_rowing_minutes": 240, "current_rowing_sessions_per_week": 4})
    profile["training_context"] = {"current_strength_sessions_per_week": 3, "typical_strength_duration_minutes": 45}
    profile["planning_goals"] = {"primary_goal": "develop_strength", "secondary_goal": "build_endurance"}
    profile["training_preferences"] = {"combined_days": "preferred", "strength_plus_easy_aerobic": "preferred", "strength_plus_hard_rowing": "avoid"}
    timings = {}
    counts = {}
    report = generate_v3_diagnostic_report(
        profile, planning_date=date(2026, 11, 16),
        diagnostic_timings_ms=timings, diagnostic_counts=counts,
    )
    assert report["available_capacity_minutes"] == 530
    assert report["r2"]["recommended_physical_minutes"] < 530
    assert report["conservation"]["pass"]
    assert report["structural_validation"] == "PASS"
    assert report["training_plausibility"] == "GOOD"
    assert "R2 TOTAL DOSE" in report["human_readable"]
    assert "R4 CALENDAR" in report["human_readable"]
    assert "TRAINING PLAUSIBILITY REVIEW" in report["human_readable"]
    assert report["planning_goals"]["primary_goal"] == "develop_strength"
    assert report["training_preferences"]["combined_days"] == "preferred"
    assert report["rowing_modalities"] == ["erg"]
    assert report["r3_weekly_evidence"] == {
        "observation_window_days": 21,
        "raw_observation_rowing_minutes": 240,
        "raw_observation_strength_exposures": 3,
        "weekly_rowing_minutes": 240,
        "weekly_strength_exposures": 3,
        "rowing_evidence_source": "explicit_weekly_profile_context",
        "strength_evidence_source": "explicit_weekly_profile_context",
    }
    assert {result.materialized.modality.value for result in report["r5"].results if result.materialized and result.materialized.purpose.value != "strength"} == {"erg"}
    assert report["diagnostic_timing_ms"]
    assert report["diagnostic_counts"]["r4_day_count"] == len(report["calendar"])
    assert report["diagnostic_counts"]["r5_result_count"] == len(report["workouts"])
    public = public_v3_diagnostic_payload(report)
    assert "r4" not in public and "r5" not in public
    assert public["r4_status"]["success"] is True
    assert public["r4_status"]["infeasibilities"] == []
    assert any(item["code"] == "continuous_sequence_policy_applied"
               for item in public["r4_status"]["diagnostics"])
    assert public["sequence_enforcement"]["status"] == "applied"
    assert public["calendar"] == report["calendar"]
    assert public["workouts"] == report["workouts"]
    assert public["r3_weekly_evidence"] == report["r3_weekly_evidence"]
    assert public["r6_results"] == report["r6_results"]
    assert public["dated_context"] == report["dated_context"]
    constraints = public["dated_training_constraints"]
    assert constraints["version"] == "r9h0-dated-constraints-v2"
    assert constraints["diagnostic_only"] is True and constraints["live_planner_unchanged"] is True
    assert constraints["private_readiness_used"] is False
    ledger = public["training_exposure_ledger"]
    assert ledger["diagnostic_only"] is True
    assert ledger["prescription_behavior"] == "unchanged"
    assert ledger["reported_training_baseline"]["dated_exposures_created"] == 0
    assert ledger["sequence_policy_inventory"]
    assert json.loads(json.dumps(jsonable_encoder(public)))["conservation"]["pass"] is True


def test_recovery_demand_context_is_additive_and_leaves_r2_through_acceptance_deterministic():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-16", "end_date": "2026-11-22"}
    first = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))
    second = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))
    for key in ("r2", "r3", "r4_status", "r6_results", "calendar", "workouts", "conservation", "prescription_acceptance", "controlled_prescription_integration"):
        assert first[key] == second[key]
    context = first["recovery_demand_context"]
    assert context["pre_placement"]["evaluation_stage"] == "pre_placement_evidence"
    assert context["post_materialization"]["evaluation_stage"] == "post_materialization_candidate"
    assert context["pre_placement"]["private_readiness_used"] is False
    assert context["post_materialization"]["prescription_behavior"] == "unchanged"
    generated = [item for item in context["post_materialization"]["exposure_characteristics"] if item["status"] == "generated_future"]
    ledger_generated = [item for item in first["training_exposure_ledger"]["exposures"] if item["status"] == "generated_future"]
    assert {item["exposure_id"] for item in generated} == {item["exposure_id"] for item in ledger_generated}
    assert first["recovery_intent"]["diagnostic_only"] is True
    assert first["recovery_intent_compatibility"]["does_not_change_acceptance"] is True
    assert first["protection_requirements"]["prescription_unchanged"] is True
    public = public_v3_diagnostic_payload(first)
    assert public["recovery_demand_context"] == context
    assert public["recovery_intent"] == first["recovery_intent"]
    assert public["protection_requirements"] == first["protection_requirements"]


def test_internal_recovery_feasibility_reuses_final_selected_evidence_without_changing_v3_or_public_output(monkeypatch):
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-16", "end_date": "2026-11-22"}
    captured = []
    captured_prescriptions = []
    acceptance_handoffs = []
    original = diagnostic_v3.evaluate_selected_candidate_recovery_feasibility
    original_fingerprint = diagnostic_v3._authorized_prescription_fingerprint
    original_acceptance = diagnostic_v3.build_prescription_acceptance_decision

    def capture(source):
        captured.append(source)
        return original(source)

    def capture_fingerprint(*, r2, r3):
        captured_prescriptions.append((r2, r3))
        return original_fingerprint(r2=r2, r3=r3)

    def capture_acceptance(**kwargs):
        # E must have completed first, and acceptance may receive only the
        # canonicalized E/D.B handoff rather than a second decision system.
        assert len(captured) == len(acceptance_handoffs) + 1
        acceptance_handoffs.append(kwargs["recovery_reconciliation_handoff"])
        return original_acceptance(**kwargs)

    monkeypatch.setattr(diagnostic_v3, "evaluate_selected_candidate_recovery_feasibility", capture)
    monkeypatch.setattr(diagnostic_v3, "_authorized_prescription_fingerprint", capture_fingerprint)
    monkeypatch.setattr(diagnostic_v3, "build_prescription_acceptance_decision", capture_acceptance)
    timings = {}
    first = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16), diagnostic_timings_ms=timings)
    second = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))
    source = captured[0]
    r2, r3 = captured_prescriptions[0]
    internal = first["recovery_feasibility"]

    assert source.authorized_prescription is r3
    assert source.selected_calendar is first["r4"] and source.materialization is first["r5"]
    assert source.selected_candidate_id == first["recovery_placement"]["selected_candidate_id"]
    assert source.r6_results and len(source.r6_results) == len(first["r6_results"])
    assert source.exposure_ledger["version"] == first["training_exposure_ledger"]["version"]
    assert tuple(item["exposure_id"] for item in source.exposure_ledger["exposures"]) == tuple(
        item["exposure_id"] for item in first["training_exposure_ledger"]["exposures"]
    )
    assert source.recovery_demand["evaluation_stage"] == "post_materialization_candidate"
    assert tuple(item["exposure_id"] for item in source.recovery_demand["exposure_characteristics"]) == tuple(
        item["exposure_id"] for item in first["recovery_demand_context"]["post_materialization"]["exposure_characteristics"]
    )
    assert source.protection_requirements["evaluation_stage"] == "post_materialization_candidate"
    assert tuple(item["finding_id"] for item in source.protection_requirements["interaction_findings"]) == tuple(
        item["finding_id"] for item in first["protection_requirements"]["post_materialization"]["interaction_findings"]
    )
    try:
        source.exposure_ledger["version"] = "changed"
    except TypeError:
        pass
    else:
        raise AssertionError("E input evidence must remain immutable")
    assert source.reconciliation_handoff == first["recovery_placement"]["recovery_reconciliation_handoff"]
    assert internal.aggregate.disposition == "material_unresolved_feasibility"
    assert internal.to_dict() == second["recovery_feasibility"].to_dict()
    assert "e_recovery_feasibility" in timings

    first_acceptance_handoff = acceptance_handoffs[0]
    original_handoff = first["recovery_reconciliation_handoff"]
    assert len(captured) == len(acceptance_handoffs) == 2
    assert len({record["problem_id"] for record in first_acceptance_handoff["records"]}) == len(
        first_acceptance_handoff["records"]
    )
    original_by_problem = {record["problem_id"]: record for record in original_handoff}
    acceptance_by_problem = {record["problem_id"]: record for record in first_acceptance_handoff["records"]}
    for problem_id, original_record in original_by_problem.items():
        assert acceptance_by_problem[problem_id]["classification"] == original_record["classification"]
        assert acceptance_by_problem[problem_id]["materiality"] == original_record["materiality"]
        assert acceptance_by_problem[problem_id]["applicability"] == original_record["applicability"]
        assert acceptance_by_problem[problem_id]["provenance"] == original_record["provenance"]
    governed = [record for record in first_acceptance_handoff["records"]
                if record.get("acceptance_requirement")]
    assert [(record["acceptance_requirement"], record["problem_id"]) for record in governed] == [
        ("required_demanding_double_authorization",
         "recovery_reconciliation:material:recovery-feasibility:contextual:demanding-double-authorization"),
    ]
    assert first["prescription_acceptance"]["material_unresolved_requirements"].count(
        "recovery_reconciliation_review:required_demanding_double_authorization"
    ) == 1

    fingerprint = source.authorized_prescription_fingerprint
    assert fingerprint == original_fingerprint(r2=r2, r3=r3)
    placement_only_source = replace(
        source,
        selected_calendar=replace(source.selected_calendar, preference_context={"recovery_placement": {"selected_candidate_id": "placement-only"}}),
    )
    assert placement_only_source.authorized_prescription_fingerprint == fingerprint
    segment = source.authorized_prescription.segments[0]
    assert segment.rowing_specific_minutes > segment.rowing_specific_floor_minutes
    changed_segment = replace(
        segment,
        rowing_specific_minutes=segment.rowing_specific_minutes - 1,
        general_aerobic_minutes=segment.general_aerobic_minutes + 1,
    )
    changed_r3 = replace(
        source.authorized_prescription,
        segments=(changed_segment, *source.authorized_prescription.segments[1:]),
        rowing_specific_minutes=source.authorized_prescription.rowing_specific_minutes - 1,
        general_aerobic_minutes=source.authorized_prescription.general_aerobic_minutes + 1,
    )
    assert original_fingerprint(r2=r2, r3=changed_r3) != fingerprint

    for key in ("r2", "r3", "r4_status", "r5", "r6_results", "calendar", "workouts", "conservation",
                "structural_validation", "prescription_acceptance", "controlled_prescription_integration",
                "recovery_reconciliation_handoff"):
        assert first[key] == second[key]
    public = public_v3_diagnostic_payload(first)
    assert public["recovery_feasibility"]["authorized_prescription_fingerprint"] == fingerprint
    assert {key: value for key, value in public.items() if key != "diagnostic_timing_ms"} == public_v3_diagnostic_payload(second)


def test_public_recovery_feasibility_projection_is_bounded_deterministic_and_preserves_existing_handoff():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-16", "end_date": "2026-11-22"}
    report = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))
    second = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))
    internal = report["recovery_feasibility"]
    public = public_v3_diagnostic_payload(report)
    public_e = public["recovery_feasibility"]
    internal_dict = internal.to_dict()

    assert public_e["version"] == internal_dict["version"]
    assert public_e["selected_candidate_id"] == internal_dict["selected_candidate_id"]
    assert public_e["authorized_prescription_fingerprint"] == internal_dict["prescription_fingerprint"]
    assert public_e["coverage"] == internal_dict["coverage"]
    assert public_e["aggregate"] == internal_dict["aggregate"]
    assert public_e["findings"] == internal_dict["findings"]
    assert {item["requirement_authority"] for item in public_e["findings"]} >= {
        "required", "advisory", "preference",
    }
    assert any(item["acceptance_requirement"] == "required_demanding_double_authorization"
               for item in public_e["findings"])
    assert internal.aggregate.disposition == "material_unresolved_feasibility"
    assert public_e["aggregate"]["disposition"] == "material_unresolved_feasibility"
    assert public_e["diagnostic_only"] is True
    assert public_e["acceptance_decision_created"] is False

    expected_associations = []
    for record in internal.reconciliation_handoff.to_dict()["records"]:
        if not record.get("recovery_feasibility_finding_ids"):
            continue
        expected_associations.append({
            key: record.get(key)
            for key in (
                "problem_id", "classification", "materiality", "applicability",
                "allocation_period_id", "downstream_owner", "acceptance_requirement",
                "required_review_scope", "authority_status",
                "recovery_feasibility_finding_ids",
                "recovery_feasibility_dispositions",
                "recovery_feasibility_evidence_references",
            )
        })
    assert public_e["reconciliation_associations"] == expected_associations
    assert public["recovery_reconciliation_handoff"] == report["recovery_reconciliation_handoff"]
    assert all("finding_ids" not in item for item in public_e["reconciliation_associations"])

    without_internal = dict(report)
    without_internal.pop("recovery_feasibility")
    without_e_public = public_v3_diagnostic_payload(without_internal)
    assert "recovery_feasibility" not in without_e_public
    assert {key: value for key, value in public.items() if key != "recovery_feasibility"} == without_e_public
    assert public["prescription_acceptance"] == report["prescription_acceptance"]
    assert public["controlled_prescription_integration"] == report["controlled_prescription_integration"]

    encoded = json.dumps(jsonable_encoder(public_e), sort_keys=True, separators=(",", ":"))
    assert encoded == json.dumps(
        jsonable_encoder(public_v3_diagnostic_payload(second)["recovery_feasibility"]),
        sort_keys=True, separators=(",", ":"),
    )
    for private_key in (
        "candidate_projection_summaries", "candidate_contextual_findings",
        "daily_placement_context_by_candidate", "complete_rest_accounting_by_candidate",
        "complete_rest_capacity_proof_by_candidate", "measurement", "selected_calendar",
        "materialization_evidence", "r6_evidence", "conservation_evidence",
    ):
        assert private_key not in encoded


def test_preplacement_recovery_bundle_is_constructed_before_r4_and_core_plan_is_equivalent_without_flexible_rest(monkeypatch):
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-16", "end_date": "2026-11-22"}
    captured = []
    original = diagnostic_v3.generate_training_days_v3

    def capture(*args, **kwargs):
        captured.append(kwargs.get("recovery_context"))
        return original(*args, **kwargs)

    monkeypatch.setattr(diagnostic_v3, "generate_training_days_v3", capture)
    with_context = diagnostic_v3.generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))
    assert len(captured) == 1
    bundle = captured[0]
    assert isinstance(bundle, MappingProxyType)
    assert set(bundle) == {
        "recovery_demand", "recovery_intent", "protection_requirements",
        "dated_constraints", "operational_sequence", "exposure_ledger",
    }
    assert bundle["recovery_demand"]["evaluation_stage"] == "pre_placement_evidence"
    assert bundle["recovery_intent"]["diagnostic_only"] is True
    assert bundle["protection_requirements"]["evaluation_stage"] == "pre_placement_evidence"
    assert bundle["operational_sequence"] is not None
    assert bundle["exposure_ledger"]["version"]

    def omit_context(*args, **kwargs):
        kwargs.pop("recovery_context", None)
        return original(*args, **kwargs)

    monkeypatch.setattr(diagnostic_v3, "generate_training_days_v3", omit_context)
    without_context = diagnostic_v3.generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))
    for key in ("r2", "r3", "r4_status", "calendar", "workouts", "conservation", "structural_validation"):
        assert with_context[key] == without_context[key]


def test_recovery_placement_is_bounded_conserved_and_never_materializes_candidates():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-16", "end_date": "2026-11-22"}
    profile["recurring_activities"] = [
        {"activity_id": "rest", "activity_type": "rest", "sessions_per_week": 1,
         "scheduling_status": "flexible", "fixed_days": [], "preferred_days": [],
         "allowed_days": [], "prohibited_days": [], "planner_may_choose_day": True},
    ]
    report = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))
    placement = report["recovery_placement"]
    assert placement["search"]["evaluations"] <= 37
    assert placement["search"]["raw_generation_attempts"] <= 240
    assert placement["search"]["max_depth"] == 2
    assert placement["search"]["max_first_operation_alternatives"] == 24
    assert placement["search"]["max_second_operation_alternatives"] == 12
    assert placement["search"]["deduplicated"] is True
    assert placement["search"]["r5_r6_called"] is False
    assert 0 < placement["search"]["candidate_projection_count"] <= placement["search"]["raw_generation_attempts"]
    assert placement["candidate_projection_summaries"]
    assert all(item["replaced_prospective_exposure_ids"] for item in placement["candidate_projection_summaries"])
    assert all(item["r5_or_r6_executed"] is False for item in placement["candidate_projection_summaries"])
    assert placement["prescription_unchanged"] is True
    assert report["conservation"]["pass"] is True
    assert placement["rest_capacity_proof"]


def test_v3_keeps_partial_allocation_period_rest_obligation_unresolved_without_reserving_capacity():
    """Calendar-week applicability is distinct from complete daily-context coverage."""
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-12-02", "end_date": "2026-12-15"}
    profile["recurring_activities"] = [{
        "activity_id": "rest", "activity_type": "rest", "sessions_per_week": 1,
        "scheduling_status": "flexible", "fixed_days": [], "preferred_days": [],
        "allowed_days": [], "prohibited_days": [], "planner_may_choose_day": True,
    }]

    report = generate_v3_diagnostic_report(profile, planning_date=date(2026, 12, 2))
    placement = report["recovery_placement"]
    accounting = placement["complete_rest_accounting"]["periods"]
    partial = [item for item in accounting if item["calendar_week_coverage"] == "partial_calendar_week"]
    complete = next(item for item in accounting if item["calendar_week_coverage"] == "contains_complete_calendar_week")

    assert partial and all(item["period_coverage"] == "complete" for item in partial)
    assert all(item["additional_flexible_rest_requested"] is None for item in partial)
    assert all(item["flexible_rest_applicability"] == "unresolved_partial_calendar_week_remaining_obligation" for item in partial)
    assert complete["additional_flexible_rest_requested"] == 1
    assert complete["flexible_rest_applicability"] == "applicable_complete_calendar_week"
    assert report["conservation"]["pass"] is True
    assert placement["search"]["r5_r6_called"] is False

    public = public_v3_diagnostic_payload(report)
    assert public["recovery_placement_result"] == placement["recovery_placement_result"]
    assert "complete_rest_accounting" not in json.dumps(jsonable_encoder(public), sort_keys=True)


def test_public_diagnostic_serializes_compact_recovery_result_without_raw_candidate_state():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-16", "end_date": "2026-11-22"}
    profile["recurring_activities"] = [{
        "activity_id": "rest", "activity_type": "rest", "sessions_per_week": 1,
        "scheduling_status": "flexible", "fixed_days": [], "preferred_days": [],
        "allowed_days": [], "prohibited_days": [], "planner_may_choose_day": True,
    }]

    report = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))
    public = public_v3_diagnostic_payload(report)
    placement = report["recovery_placement"]

    assert report["conservation"]["pass"] is True
    assert public["recovery_placement_result"] == placement["recovery_placement_result"]
    assert public["recovery_reconciliation_evidence"] == placement["recovery_reconciliation_evidence"]
    assert public["recovery_reconciliation_handoff"] == report["recovery_reconciliation_handoff"]
    assert public["recovery_placement_result"]["conservation"]["component_identity_conserved"] is True
    assert public["recovery_placement_result"]["search"]["r5_r6_called"] is False
    assert public["prescription_acceptance"] == report["prescription_acceptance"]
    assert "recovery_placement" not in public
    encoded = json.loads(json.dumps(jsonable_encoder(public)))
    compact_recovery_text = json.dumps({
        "recovery_placement_result": encoded["recovery_placement_result"],
        "recovery_reconciliation_evidence": encoded["recovery_reconciliation_evidence"],
        "recovery_reconciliation_handoff": encoded["recovery_reconciliation_handoff"],
    }, sort_keys=True)
    for private_key in (
        "candidate_projection_summaries", "candidate_contextual_findings",
        "daily_placement_context_by_candidate", "complete_rest_accounting_by_candidate",
        "complete_rest_capacity_proof_by_candidate", "measurement",
    ):
        assert private_key not in compact_recovery_text


def test_public_diagnostic_keeps_compact_recovery_proof_when_structure_fails():
    """The public adapter does not suppress a separate bounded rest proof on R4 failure."""
    start = date(2026, 1, 4)
    first = TrainingAllocationSegment(
        start, start, 1, 0, 0, 1, 0, 0, 0, 0, 0, 45, rationale_codes=("fixture",),
    )
    second = TrainingAllocationSegment(
        start + timedelta(days=1), start + timedelta(days=7), 501, 501, 0, 0, 0, 0, 0, 0, 0, 45,
        rationale_codes=("fixture",),
    )
    allocation = TrainingAllocation(
        start, start + timedelta(days=7), (first, second), 502, 501, 0, 1, 0, 0,
        rationale_codes=("fixture",), confidence="high",
    )
    capacity = tuple(
        DailyTrainingCapacity(
            start + timedelta(days=index),
            90 if (start + timedelta(days=index)).weekday() in {5, 6} else 70,
        )
        for index in range(8)
    )
    r4 = generate_training_days_v3(
        allocation, capacity,
        recovery_context={
            "dated_constraints": {
                "rest_intent": {"flexible_sessions_per_week": 1},
                "daily_capacity_accounting": {
                    item.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"}
                    for item in capacity
                },
            },
            "exposure_ledger": {"version": "public-serialization-fixture", "exposures": ()},
        },
    )
    placement = r4.preference_context["recovery_placement"]
    failed = {
        "r4_status": {"success": r4.success, "infeasibilities": [item.code for item in r4.infeasibilities]},
        "structural_validation": "PASS" if r4.success else "FAIL",
        "conservation": {"pass": r4.success},
        "prescription_acceptance": {"final_disposition": "infeasible", "final_accepted_prescription": None},
        "recovery_placement": placement,
        "recovery_reconciliation_handoff": list(placement["recovery_reconciliation_handoff"]["records"]),
    }

    public = public_v3_diagnostic_payload(failed)

    assert public["r4_status"]["success"] is False
    assert public["structural_validation"] == "FAIL"
    assert public["prescription_acceptance"]["final_disposition"] == "infeasible"
    assert public["prescription_acceptance"]["final_accepted_prescription"] is None
    proof = placement["complete_rest_capacity_proof"]["periods"][0]
    assert proof["authorized_generated_workload_minutes"] == 501
    assert proof["remaining_capacity_upper_bound_minutes"] == 460
    assert proof["proven_shortfall_minutes"] == 41
    assert public["recovery_placement_result"] == placement["recovery_placement_result"]
    assert public["recovery_placement_result"]["search"]["r5_r6_called"] is False
    evidence = public["recovery_reconciliation_evidence"]
    assert evidence == placement["recovery_reconciliation_evidence"]
    assert evidence[0]["kind"] == "proven_aggregate_capacity_shortfall"
    assert evidence[0]["provenance"] == ("complete_rest_capacity_proof", "complete_rest_period_accounting")
    handoff = public["recovery_reconciliation_handoff"]
    assert handoff[0]["classification"] == "proven_aggregate_capacity_shortfall"
    assert handoff[0]["downstream_owner"] == "F5d_authorized_upstream_prescription_reconsideration"
    assert "recovery_placement" not in public


def test_operational_dated_fixed_rest_is_consumed_by_controlled_calendar_without_live_planner_routing():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-16", "end_date": "2026-11-22"}
    profile["weekly_availability"] = [
        {"weekday": day, "available": True, "max_training_minutes": 90, "rowing_modes": ["erg"]}
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    ]
    profile["athlete"].update({"current_weekly_training_minutes": 240, "current_approx_weekly_rowing_minutes": 180, "current_rowing_sessions_per_week": 3})
    profile["training_context"] = {"current_strength_sessions_per_week": 1, "typical_strength_duration_minutes": 45}
    profile["dated_training_constraints"] = [{"date": "2026-11-17", "fixed_rest": True, "authority": "athlete"}]
    report = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))
    tuesday = next(item for item in report["calendar"] if item["date"] == "2026-11-17")
    assert tuesday["components"] == []
    assert "2026-11-17" in report["dated_training_constraints"]["controlled_consumption"]["date_wide_capacity_constraints_applied"]
    assert report["dated_training_constraints"]["live_planner_unchanged"] is True


def test_controlled_r4_uses_category_and_modality_prohibitions_before_materialization():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-16", "end_date": "2026-11-22"}
    profile["weekly_availability"] = [
        {"weekday": day, "available": True, "max_training_minutes": 90, "rowing_modes": ["erg", "on_water"]}
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    ]
    profile["athlete"].update({"current_weekly_training_minutes": 240, "current_approx_weekly_rowing_minutes": 180, "current_rowing_sessions_per_week": 3})
    profile["training_context"] = {"current_strength_sessions_per_week": 1, "typical_strength_duration_minutes": 45}
    profile["dated_training_constraints"] = [{
        "date": "2026-11-16", "category_permissions": {"strength": False},
        "modality_permissions": {"on_water": False}, "authority": "athlete",
    }]
    report = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))
    monday = next(item for item in report["calendar"] if item["date"] == "2026-11-16")
    assert all(component["category"] != "strength" for component in monday["components"])
    assert all(component["modality"] != "on_water" for component in monday["components"])
    assert all("on_water" not in component["permitted_modalities"] for component in monday["components"] if component["category"] == "rowing_specific")
    consumed = report["dated_training_constraints"]["controlled_consumption"]
    assert consumed["category_prohibitions_applied_to_r4_eligibility"] == ["2026-11-16"]
    assert consumed["modality_prohibitions_applied_to_r4_eligibility"] == ["2026-11-16"]


def test_persisted_diagnostic_adapter_uses_only_read_methods():
    class ReadOnlyRepository:
        def __init__(self): self.calls = []
        def get(self, athlete_id): self.calls.append(("get", athlete_id)); return {"athlete": {"display_name": "Persisted"}}
        def latest_plan_for_athlete(self, athlete_id): self.calls.append(("latest_plan_for_athlete", athlete_id)); return {"plan_id": "plan-1", "plan": {"sessions": []}}
        def logs_for_plan(self, plan_id): self.calls.append(("logs_for_plan", plan_id)); return [{"payload": {"actual_duration_min": 30}}]
        def weekly_overrides(self, athlete_id): self.calls.append(("weekly_overrides", athlete_id)); return [{"payload": {"action_type": "move"}}]
        def __getattr__(self, name): raise AssertionError(f"write_or_unexpected_method:{name}")
    repository = ReadOnlyRepository()
    loaded = load_persisted_diagnostic_input(repository, "athlete-1")
    assert loaded.athlete_id == "athlete-1"
    assert loaded.profile["athlete"]["display_name"] == "Persisted"
    assert len(loaded.workout_logs) == len(loaded.weekly_overrides) == 1
    assert [name for name, _value in repository.calls] == ["get", "latest_plan_for_athlete", "logs_for_plan", "weekly_overrides"]


def test_persisted_diagnostic_consumes_the_canonical_completed_history_path():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-16", "end_date": "2026-11-22"}
    profile["weekly_availability"] = [
        {"weekday": day, "available": True, "max_training_minutes": 70, "rowing_modes": ["erg"]}
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    ]
    profile["races"] = []
    profile["planning_goals"] = {"primary_goal": "develop_strength"}
    profile["tests"] = {"testing_blocks": [{"performance_tests": [{"test_type": "2k", "date": "2026-11-01", "result_seconds": 480}]}]}
    completed_days = ("2026-10-30", "2026-11-09")
    sessions = [
        {"date": day, "session_id": "ROW", "mode": "erg", "total_training_minutes": 40}
        for day in completed_days
    ] + [{"date": "2026-11-10", "session_id": "UNFINISHED", "mode": "erg", "total_training_minutes": 90}]
    logs = {
        f"{day}:ROW:erg": {"status": "completed", "activity_type": "erg", "actual_duration_min": 40}
        for day in completed_days
    }
    logs["2026-11-10:UNFINISHED:erg"] = {"status": "in_progress", "activity_type": "erg", "actual_duration_min": 90}

    class ReadOnlyRepository:
        def get(self, athlete_id): return profile
        def latest_plan_for_athlete(self, athlete_id):
            return {"plan_id": "plan-current", "plan": {"sessions": sessions, "generation_input_context": {"actual_plan_ids": ("plan-history",)}}}
        def logs_for_plan(self, plan_id):
            if plan_id == "plan-history":
                return [{"session_key": key, "payload": payload} for key, payload in logs.items()]
            return []
        def weekly_overrides(self, athlete_id): return [{"payload": {"action_type": "move"}}]
        def __getattr__(self, name): raise AssertionError(f"unexpected_repository_method:{name}")

    repository = ReadOnlyRepository()
    persisted = load_persisted_diagnostic_input(repository, "athlete-1")
    report = generate_persisted_v3_diagnostic_report(repository, "athlete-1", planning_date=date(2026, 11, 16))
    locked, actuals, source_ids = recover_generation_history(
        {"plan_id": persisted.prior_plan_id, "plan": persisted.prior_plan},
        lambda plan_id: persisted.workout_logs_by_plan.get(plan_id, ()),
    )
    canonical = generate_v3_diagnostic_report(
        persisted.profile, planning_date=date(2026, 11, 16), prior_plan=persisted.prior_plan,
        history_actuals=actuals, locked_sessions=locked,
    )

    assert report["current_training"] == canonical["current_training"]
    assert report["current_training"]["source"] == "mixed"
    assert len(report["current_training"]["completed_history_ids"]) == len(completed_days)
    assert all("UNFINISHED" not in item for item in report["current_training"]["completed_history_ids"])
    assert report["persisted_input_audit"]["actual_plan_ids"] == source_ids
    assert report["persisted_input_audit"]["weekly_overrides_planner_input"] is False
    assert report["persisted_input_audit"]["performance_tests_source"] == "persisted_profile"
    assert report["persisted_input_audit"]["race_context_source"] == "persisted_profile"
    assert report["dated_context"]
    assert all(item["phase_provenance"] == "season_phase" for item in report["dated_context"])
    assert report["r6_results"]
    assert report["conservation"]["pass"]
    assert report["training_exposure_ledger"]["privacy"]["private_readiness_used"] is False
    evidence = report["physiological_evidence"]
    assert evidence["legacy_limiter"]["status"] == "legacy_compatibility_heuristic_not_physiological_diagnosis"
    assert public_v3_diagnostic_payload(report)["physiological_evidence"] == evidence
    assert "private_readiness" not in json.dumps(evidence)


def test_persisted_style_21_day_observation_is_reported_and_normalized_before_r3_allocation():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-18", "end_date": "2026-12-25"}
    profile["weekly_availability"] = [
        {"weekday": day, "available": True, "max_training_minutes": 90, "rowing_modes": ["erg"]}
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    ]
    profile["athlete"].pop("current_approx_weekly_rowing_minutes", None)
    profile["athlete"].pop("current_rowing_sessions_per_week", None)
    profile["training_context"] = {"typical_strength_duration_minutes": 45}
    history_actuals = {
        f"actual:{day}:erg": {"status": "completed", "activity_type": "erg", "actual_duration_min": 80}
        for day in ("2026-10-28", "2026-11-04", "2026-11-10")
    }
    history_actuals.update({
        f"actual:{day}:strength": {"status": "completed", "activity_type": "strength", "actual_duration_min": 45}
        for day in ("2026-10-31", "2026-11-07", "2026-11-14")
    })

    report = generate_v3_diagnostic_report(
        profile, planning_date=date(2026, 11, 18), history_actuals=history_actuals,
    )

    evidence = report["r3_weekly_evidence"]
    assert evidence["observation_window_days"] == 21
    assert evidence["raw_observation_rowing_minutes"] == 240
    assert evidence["raw_observation_strength_exposures"] == 3
    assert evidence["weekly_rowing_minutes"] == 80
    assert evidence["weekly_strength_exposures"] == 1
    assert evidence["rowing_evidence_source"] == "normalized_observation_window_evidence"
    assert evidence["strength_evidence_source"] == "normalized_observation_window_evidence"
    assert any(item["recommended_strength_exposures"] > 0 for item in report["r3"]["segments"])
    assert report["conservation"]["pass"]


def test_persisted_style_sparse_actuals_do_not_dilute_explicit_r2_weekly_total_baseline():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-18", "end_date": "2026-12-25"}
    profile["weekly_availability"] = [
        {"weekday": day, "available": True, "max_training_minutes": 90, "rowing_modes": ["erg"]}
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    ]
    profile["athlete"].update({
        "current_weekly_training_minutes": 500,
        "current_approx_weekly_rowing_minutes": 240,
    })
    profile["training_context"] = {
        "current_strength_sessions_per_week": 3,
        "typical_strength_duration_minutes": 45,
    }
    history_actuals = {
        f"actual:{day}:erg": {"status": "completed", "activity_type": "erg", "actual_duration_min": 60}
        for day in ("2026-10-29", "2026-11-02", "2026-11-06", "2026-11-10")
    }

    report = generate_v3_diagnostic_report(
        profile, planning_date=date(2026, 11, 18), history_actuals=history_actuals,
    )

    evidence = report["r2_baseline_evidence"]
    assert evidence["actual_history_sufficient"] is False
    assert evidence["explicit_weekly_total_training_minutes"] == 500
    assert evidence["selected_baseline_weekly_minutes"] == 500
    assert evidence["selected_baseline_source"] == "explicit_weekly_total_training_estimate"
    assert evidence["insufficient_actual_history_not_used_for_dose"] is True
    assert report["r2"]["recommended_physical_minutes"] == 2_714
    assert report["conservation"]["pass"]


def test_production_shaped_baseline_and_tolerance_diagnostic_is_additive_and_does_not_gate_existing_allocation():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-18", "end_date": "2026-12-25"}
    profile["weekly_availability"] = [
        {"weekday": day, "available": True, "max_training_minutes": 90, "rowing_modes": ["erg"]}
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    ]
    profile["athlete"].update({"current_weekly_training_minutes": 500, "current_approx_weekly_rowing_minutes": 240})
    profile["training_context"] = {"current_strength_sessions_per_week": 3}
    sparse = {
        f"actual:{day}:erg": {"status": "completed", "activity_type": "erg", "actual_duration_min": 60}
        for day in ("2026-10-29", "2026-11-02", "2026-11-06", "2026-11-10")
    }

    report = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 18), history_actuals=sparse)
    evidence = report["baseline_and_tolerance_evidence"]
    reported = evidence["baseline"]["reported_observations"]

    assert report["r2"]["recommended_physical_minutes"] == 2_714
    comparison = evidence["prospective_comparison"]
    assert comparison["prospective_rowing_specific_minutes"] == report["r3"]["rowing_specific_minutes"]
    assert comparison["established_reported_rowing_minutes"] == 240
    assert comparison["status"] == "descriptive_prospective_comparison_not_progression_gate"
    assert comparison["established_tolerance_for_prospective_rowing"] == "not_established_by_total_volume_or_completion_alone"
    assert {item["value"] for item in reported if item["metric"] == "total_physical_minutes" and item["known"]} == {500}
    assert {item["value"] for item in reported if item["metric"] == "rowing_minutes" and item["known"]} == {240}
    assert {item["value"] for item in reported if item["metric"] == "strength_exposures" and item["known"]} == {3}
    assert any(item["metric"] == "strength_minutes" and not item["known"] for item in reported)
    assert evidence["baseline"]["prescription_behavior"] == "unchanged"
    assert evidence["tolerance"]["completion_alone_establishes_favorable_tolerance"] is False
    assert evidence["tolerance"]["private_readiness_used"] is False
    assert public_v3_diagnostic_payload(report)["baseline_and_tolerance_evidence"] == evidence
    acceptance = report["prescription_acceptance"]
    assert acceptance["diagnostic_only"] is True and acceptance["prescription_unchanged"] is True
    assert acceptance["final_dated_prescription_acceptance"] == "preliminary_candidate_only_final_disposition_owned_by_controlled_integration"
    assert public_v3_diagnostic_payload(report)["prescription_acceptance"] == acceptance
    controlled = report["controlled_prescription_integration"]
    assert controlled["version"] == "r9f5b4-controlled-prescription-integration-v1"
    assert controlled["diagnostic_only"] is True
    assert controlled["live_planner_unchanged"] is True
    assert controlled["persisted"] is False
    assert controlled["private_readiness_used"] is False
    assert controlled["candidate_origin"]["original_proposal"] == acceptance["original_proposal"]
    assert public_v3_diagnostic_payload(report)["controlled_prescription_integration"] == controlled


def test_persisted_style_observed_rowing_duration_reaches_category_gate_without_inventing_comfortable_duration():
    profile = synthetic_profile()
    profile["season"] = {"start_date": "2026-11-18", "end_date": "2026-12-25"}
    profile["athlete"].pop("longest_comfortable_continuous_row_minutes", None)
    profile["current_training_state"] = {}
    profile["weekly_availability"] = [
        {"weekday": day, "available": True, "max_training_minutes": 90, "rowing_modes": ["on_water"]}
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    ]
    history = {
        f"actual:{day}:on_water": {"status": "completed", "activity_type": "on_water", "actual_duration_min": minutes}
        for day, minutes in (("2026-10-20", 24), ("2026-10-27", 32), ("2026-11-03", 40), ("2026-11-10", 47))
    }
    report = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 18), history_actuals=history)
    duration = next(item for item in report["category_progression"]["decisions"]
                    if item["physical_category"] == "rowing_specific" and item["training_dimension"] == "maximum_session_duration")
    assert duration["observed_duration_distribution"]["minimum_minutes"] == 24
    assert duration["observed_maximum_session_minutes"] == 47
    assert duration["established_longest_comfortable_row_minutes"] is None
    assert duration["decision_status"] == "review_required"
    assert report["controlled_prescription_integration"]["category_gate_reference"]["aggregate_disposition"] == "review_required"


def _quality_context_profile(*, planning_end="2026-12-27", races=True):
    profile = synthetic_profile()
    profile["season"] = {
        "start_date": "2026-11-16", "end_date": planning_end,
        "current_weekly_endurance_minutes": 210, "target_peak_weekly_endurance_minutes": 270,
    }
    profile["recurring_activities"] = []
    profile["tests"] = {"testing_blocks": [{"performance_tests": [
        {"protocol": "two_k", "test_date": "2026-11-01", "time_seconds": 496, "valid_for_profile": True},
        {"protocol": "sixty_second", "test_date": "2026-11-01", "average_watts": 220, "valid_for_profile": True},
        {"protocol": "seven_stroke_peak", "test_date": "2026-11-01", "average_watts": 287, "valid_for_profile": True},
    ]}]}
    profile["races"] = ([{
        "event_name": "Context race", "start_date": "2026-12-20", "end_date": "2026-12-20",
        "priority": "B", "race_type": "head_5k",
    }] if races else [])
    return profile


def test_diagnostic_uses_each_segment_actual_phase_for_r6_r4_and_r5():
    report = generate_v3_diagnostic_report(
        _quality_context_profile(), planning_date=date(2026, 11, 16),
    )

    contexts = {item["allocation_segment_id"]: item for item in report["dated_context"]}
    threshold = next(item for item in report["r6_results"] if item["plan"] and item["plan"]["segment_start"] == date(2026, 11, 16))
    threshold_context = contexts[threshold["plan"]["allocation_segment_id"]]
    assert threshold_context["phase_id"] == "threshold_development"
    assert threshold_context["phase_provenance"] == "season_phase"
    assert threshold["success"] and threshold["outcome"] == "requirements_generated"
    assert threshold["plan"]["requirements"][0]["physiological_band"] == "AT"
    assert any(item["purpose"] == "threshold" and item["status"] == "success" for item in report["workouts"])
    assert len({item["phase_id"] for item in report["dated_context"]}) > 2
    # The final one-day race segment retains an R3 physical allocation from
    # the existing dose stage.  R9F.4b must now expose, rather than silently
    # place, the automatic rowing conflict on the formal race date.
    assert not report["conservation"]["pass"]
    assert any(item["code"] == "rowing_partition_infeasible"
               for item in report["r4_status"]["infeasibilities"])


def test_general_preparation_catalog_conflict_is_reported_not_disguised_as_successful_easy_quality():
    report = generate_v3_diagnostic_report(
        _quality_context_profile(planning_end="2026-11-22", races=False), planning_date=date(2026, 11, 16),
    )

    result = report["r6_results"][0]
    assert report["dated_context"][0]["phase_id"] == "general_preparation"
    assert report["dated_context"][0]["phase_provenance"] == "season_phase"
    assert "no_race_dates_configured" in report["dated_context"][0]["evidence_limitations"]
    assert result["success"] is False
    assert result["outcome"] == "infeasible"
    assert [item["code"] for item in result["infeasibilities"]] == ["no_r5_compatible_quality_envelope"]
    assert result["plan"]["requirements"] == ()
    # R4 still honours physical R3 minutes as ordinary rowing; it does not
    # claim that R6 successfully prescribed a quality exposure.
    assert report["conservation"]["pass"]


def test_diagnostic_represents_race_taper_recovery_fixed_and_flexible_rest_context_without_placing_flexible_rest():
    profile = _quality_context_profile()
    for item in profile["weekly_availability"]:
        item["fixed_rest"] = item["weekday"] == "wednesday"
    profile["recurring_activities"] = [{
        "activity_id": "flex-rest", "activity_type": "rest", "sessions_per_week": 1,
        "scheduling_status": "flexible", "fixed_days": [], "preferred_days": ["friday"],
        "allowed_days": ["friday", "saturday"], "prohibited_days": [], "planner_may_choose_day": True,
    }]
    report = generate_v3_diagnostic_report(profile, planning_date=date(2026, 11, 16))

    contexts = report["dated_context"]
    assert any(item["phase_id"] == "taper" for item in contexts)
    recovery = next(item for item in contexts if item["phase_id"] == "post_race_recovery")
    assert recovery["recovery_context"]["active"] is True
    assert any(item["recovery_context"]["fixed_rest_dates"] for item in contexts)
    assert {item["recovery_context"]["flexible_rest_sessions_per_week"] for item in contexts} == {1}
    assert report["recovery_context_summary"]["readiness_auto_adjustment"] == "not_applied"


def test_completed_quality_strength_and_race_evidence_are_auditable_context_not_new_prescription():
    profile = _quality_context_profile(planning_end="2026-11-22", races=False)
    profile["races"] = [{
        "event_name": "Past race", "start_date": "2026-11-14", "end_date": "2026-11-14",
        "priority": "B", "race_type": "head_5k",
    }]
    prior_plan = {"sessions": [
        {"date": "2026-11-10", "session_id": "THRESHOLD", "mode": "erg", "band": "AT", "total_training_minutes": 45},
        {"date": "2026-11-12", "session_id": "LIFT", "mode": "strength", "total_training_minutes": 45},
    ]}
    actuals = {
        "2026-11-10:THRESHOLD:erg": {"status": "completed", "activity_type": "erg", "actual_duration_min": 45, "actual_intensity": "AT"},
        "2026-11-12:LIFT:strength": {"status": "completed", "activity_type": "strength", "actual_duration_min": 45},
    }
    report = generate_v3_diagnostic_report(
        profile, planning_date=date(2026, 11, 16), prior_plan=prior_plan, history_actuals=actuals,
    )

    context = report["dated_context"][0]
    evidence = context["completed_exposure_evidence"]
    assert evidence == {"quality_exposures": 2, "strength_exposures": 1, "race_exposures": 1}
    assert context["recovery_context"]["active"] is True
    assert report["r6_results"][0]["outcome"] == "intentional_phase_policy_suppression"
    assert report["conservation"]["pass"]
