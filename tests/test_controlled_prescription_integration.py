"""Focused Task C controlled-integration contracts; all inputs are synthetic."""
from __future__ import annotations

from rowing_plan.controlled_prescription_integration import build_controlled_prescription_integration


def _acceptance(status="provisional", *, original=500, proposed=None):
    return {
        "policy_version": "test-policy", "acceptance_status": status,
        "acceptance_pathway": "provisional_maintenance_acceptance" if status == "provisional" else "evidence_supported_acceptance",
        "candidate_acceptance": "candidate", "original_proposal": {"physical_minutes": original, "identity": "r2-1"},
        "proposed_developmental_prescription": {"physical_minutes": original if proposed is None else proposed},
        "workload_relationship": {"intentional_lower_dose": proposed is not None and proposed < original},
        "material_unresolved_requirements": (),
    }


def _feasible():
    return {"known_feasible": True, "status": "feasible", "scope": "synthetic"}


def _build(*, acceptance=None, category=None, r3=None, r4=None, r5=None, r6=None, structural=True, conservation=True):
    return build_controlled_prescription_integration(
        prescription_acceptance=acceptance or _acceptance(),
        developmental_recommendation={"primary_adaptation": "endurance"},
        sustainable_dose={"intended_action": "maintenance", "decision_status": "provisional"},
        category_progression=category or {"aggregate_gate_disposition": "provisional", "decisions": ()},
        r3_feasibility=r3 or _feasible(), r4_feasibility=r4 or _feasible(),
        r5_feasibility=r5 or _feasible(), r6_feasibility=r6 or _feasible(),
        structural_validation={"passed": structural, "source": "test", "value": "PASS" if structural else "FAIL"},
        conservation_validation={"passed": conservation, "source": "test", "values": {}},
    ).to_dict()


def test_credible_provisional_maintenance_can_receive_final_controlled_acceptance():
    result = _build()
    assert result["final_controlled_disposition"] == "final_controlled_acceptance_established"
    assert result["final_acceptance_status"] == "provisional"
    assert result["final_accepted_prescription"]["physical_minutes"] == 500
    assert result["diagnostic_only"] and result["live_planner_unchanged"] and not result["persisted"]


def test_supported_developmental_change_without_more_minutes_can_be_accepted():
    result = _build(acceptance=_acceptance("supported"))
    assert result["final_acceptance_status"] == "supported"
    assert result["candidate_origin"]["original_proposal"]["physical_minutes"] == 500


def test_explicit_lower_developmental_revision_preserves_original_and_conserves_final_candidate():
    result = _build(acceptance=_acceptance("supported", original=500, proposed=420))
    assert result["final_accepted_prescription"]["physical_minutes"] == 420
    assert result["candidate_origin"]["original_proposal"]["physical_minutes"] == 500
    assert result["candidate_origin"]["workload_relationship"]["intentional_lower_dose"] is True


def test_candidate_review_or_approval_never_becomes_final_acceptance():
    for status in ("review_required", "approval_required", "blocked", "infeasible"):
        result = _build(acceptance=_acceptance(status))
        assert result["final_accepted_prescription"] is None
        assert result["final_acceptance_status"] == status
        assert result["reconciliation_handoff"]


def test_each_actual_downstream_failure_is_independent_and_prevents_acceptance():
    for stage in ("r3", "r4", "r5", "r6"):
        details = {"result_count": 2, "infeasibility_count": 1} if stage == "r6" else {}
        kwargs = {stage: {"known_feasible": False, "status": "infeasible", "scope": "synthetic", "details": details}}
        result = _build(acceptance=_acceptance("supported"), **kwargs)
        assert result["final_acceptance_status"] == "infeasible"
        assert result["final_accepted_prescription"] is None
        assert any(item["stage"] == stage.upper() for item in result["reconciliation_handoff"])
        if stage == "r6":
            assert result["r6_physiological_feasibility"]["details"] == details


def test_missing_validation_and_structural_or_conservation_failure_are_not_success():
    missing = _build(acceptance=_acceptance("supported"), r6={"known_feasible": None, "status": "not_evaluated"})
    assert missing["final_acceptance_status"] == "review_required"
    assert missing["final_controlled_disposition"] == "unresolved_candidate_pending_reconciliation"
    for kwargs in ({"structural": False}, {"conservation": False}):
        result = _build(acceptance=_acceptance("supported"), **kwargs)
        assert result["final_acceptance_status"] == "infeasible"


def test_applicable_dated_hard_restriction_independently_blocks_final_controlled_acceptance():
    result = build_controlled_prescription_integration(
        prescription_acceptance=_acceptance("supported"),
        r3_feasibility=_feasible(), r4_feasibility=_feasible(), r5_feasibility=_feasible(), r6_feasibility=_feasible(),
        constraint_validation={"known_feasible": False, "status": "infeasible", "scope": "controlled_dated_constraint_validation_only"},
        structural_validation={"passed": True}, conservation_validation={"passed": True},
    ).to_dict()
    assert result["constraint_validation"]["known_feasible"] is False
    assert result["final_acceptance_status"] == "infeasible"
    assert any(item["stage"] == "constraints" for item in result["reconciliation_handoff"])


def test_explicitly_nonapplicable_r6_requirement_is_not_treated_as_missing_validation():
    result = _build(
        acceptance=_acceptance("supported"),
        r6={"known_feasible": True, "status": "not_applicable_quality_requirement",
            "scope": "r6_physiological_quality_envelope",
            "details": {"nonapplicable_quality_requirement_count": 1}},
    )
    assert result["r6_physiological_feasibility"]["known_feasible"] is True
    assert result["r6_physiological_feasibility"]["details"]["nonapplicable_quality_requirement_count"] == 1
    assert result["final_controlled_disposition"] == "final_controlled_acceptance_established"


def test_identical_inputs_are_deterministic_and_do_not_use_private_readiness():
    first, second = _build(acceptance=_acceptance("supported")), _build(acceptance=_acceptance("supported"))
    assert first == second
    assert first["private_readiness_used"] is False


def test_production_shaped_2429_minute_candidate_remains_traceable_when_category_evidence_is_unresolved():
    proposal = {"physical_minutes": 2429, "rowing_specific_minutes": 1709,
                "strength_minutes": 585, "general_aerobic_minutes": 135}
    acceptance = {
        **_acceptance("review_required", original=2429),
        "original_proposal": proposal, "proposed_developmental_prescription": proposal,
        "material_unresolved_requirements": ("category_specific_tolerance_or_authorized_review",),
    }
    result = _build(acceptance=acceptance)
    assert result["candidate_origin"]["original_proposal"] == proposal
    assert result["r6_physiological_feasibility"]["known_feasible"] is True
    assert result["final_acceptance_status"] == "review_required"
    assert result["final_accepted_prescription"] is None


def test_authoritative_category_gate_disposition_and_r6_failure_both_remain_traceable():
    result = _build(
        acceptance=_acceptance("review_required"),
        r6={"known_feasible": False, "status": "infeasible", "scope": "r6", "details": {"infeasibility_count": 6}},
    )
    assert result["category_gate_reference"]["aggregate_disposition"] == "provisional"
    assert "applicable_r6_feasibility_infeasible" in result["reasons"]


def test_authoritative_category_gate_disposition_is_referenced_without_recomputation():
    for disposition in ("supported", "provisional", "review_required", "blocked"):
        result = _build(category={"aggregate_gate_disposition": disposition, "decisions": ({"participates_in_aggregate_acceptance": disposition != "supported"},)})
        assert result["category_gate_reference"]["aggregate_disposition"] == disposition
    nonapplicable_only = _build(category={"aggregate_gate_disposition": "provisional", "decisions": ({"participates_in_aggregate_acceptance": False},)})
    assert nonapplicable_only["category_gate_reference"] == {"aggregate_disposition": "provisional", "decision_count": 1}
