"""Controlled, diagnostic-only final prescription acceptance integration.

This module consumes decisions made by R2--R6; it has no allocation,
scheduling, materialization, persistence, or live-routing authority.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from types import MappingProxyType
from typing import Any, Mapping


CONTROLLED_PRESCRIPTION_INTEGRATION_VERSION = "r9f5b4-controlled-prescription-integration-v1"
_PERMITTED = frozenset({"supported", "provisional", "review_required", "approval_required", "blocked", "infeasible"})


def _freeze(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return MappingProxyType(dict(value or {}))


def _result(value: Mapping[str, Any] | None, *, stage: str) -> dict[str, Any]:
    """Normalize explicit validation evidence without treating absence as pass."""
    item = dict(value or {})
    known = item.get("known_feasible")
    if known is True:
        status = "feasible"
    elif known is False:
        status = "infeasible"
    else:
        status = str(item.get("status") or "not_evaluated")
    return {"stage": stage, "status": status, "known_feasible": known,
            "scope": item.get("scope"), "details": item.get("details", {})}


def _fingerprint(original: Mapping[str, Any], proposed: Mapping[str, Any]) -> str:
    payload = json.dumps({"original": dict(original), "proposed": dict(proposed)}, sort_keys=True, default=str, separators=(",", ":"))
    return sha256(payload.encode("utf-8")).hexdigest()[:20]


@dataclass(frozen=True)
class ControlledPrescriptionIntegration:
    version: str
    policy_version: str | None
    candidate_origin: Mapping[str, Any]
    developmental_recommendation: Mapping[str, Any]
    sustainable_dose_reference: Mapping[str, Any]
    category_gate_reference: Mapping[str, Any]
    candidate_acceptance: Mapping[str, Any]
    r3_allocation_feasibility: Mapping[str, Any]
    r4_calendar_feasibility: Mapping[str, Any]
    r5_materialization_feasibility: Mapping[str, Any]
    r6_physiological_feasibility: Mapping[str, Any]
    constraint_validation: Mapping[str, Any]
    structural_validation: Mapping[str, Any]
    conservation_validation: Mapping[str, Any]
    final_controlled_disposition: str
    final_acceptance_status: str
    final_accepted_prescription: Mapping[str, Any] | None
    reasons: tuple[str, ...]
    required_evidence_or_approval: tuple[str, ...]
    reconciliation_handoff: tuple[Mapping[str, Any], ...]
    diagnostic_only: bool = True
    live_planner_unchanged: bool = True
    persisted: bool = False
    private_readiness_used: bool = False

    def __post_init__(self) -> None:
        if self.final_acceptance_status not in _PERMITTED:
            raise ValueError("controlled_prescription_acceptance_status_invalid")
        for name in ("candidate_origin", "developmental_recommendation", "sustainable_dose_reference", "category_gate_reference", "candidate_acceptance", "r3_allocation_feasibility", "r4_calendar_feasibility", "r5_materialization_feasibility", "r6_physiological_feasibility", "constraint_validation", "structural_validation", "conservation_validation"):
            object.__setattr__(self, name, _freeze(getattr(self, name)))
        if self.final_accepted_prescription is not None:
            object.__setattr__(self, "final_accepted_prescription", _freeze(self.final_accepted_prescription))
        object.__setattr__(self, "reasons", tuple(sorted(set(self.reasons))))
        object.__setattr__(self, "required_evidence_or_approval", tuple(sorted(set(self.required_evidence_or_approval))))
        object.__setattr__(self, "reconciliation_handoff", tuple(_freeze(item) for item in self.reconciliation_handoff))

    def to_dict(self) -> dict[str, Any]:
        result = {
            "version": self.version, "policy_version": self.policy_version,
            "candidate_origin": dict(self.candidate_origin),
            "developmental_recommendation": dict(self.developmental_recommendation),
            "sustainable_dose_reference": dict(self.sustainable_dose_reference),
            "category_gate_reference": dict(self.category_gate_reference),
            "candidate_acceptance": dict(self.candidate_acceptance),
            "r3_allocation_feasibility": dict(self.r3_allocation_feasibility),
            "r4_calendar_feasibility": dict(self.r4_calendar_feasibility),
            "r5_materialization_feasibility": dict(self.r5_materialization_feasibility),
            "r6_physiological_feasibility": dict(self.r6_physiological_feasibility),
            "constraint_validation": dict(self.constraint_validation),
            "structural_validation": dict(self.structural_validation),
            "conservation_validation": dict(self.conservation_validation),
            "final_controlled_disposition": self.final_controlled_disposition,
            "final_acceptance_status": self.final_acceptance_status,
            "final_accepted_prescription": dict(self.final_accepted_prescription) if self.final_accepted_prescription is not None else None,
            "reasons": list(self.reasons), "required_evidence_or_approval": list(self.required_evidence_or_approval),
            "reconciliation_handoff": [dict(item) for item in self.reconciliation_handoff],
            "diagnostic_only": self.diagnostic_only, "live_planner_unchanged": self.live_planner_unchanged,
            "persisted": self.persisted, "private_readiness_used": self.private_readiness_used,
        }
        return result


def build_controlled_prescription_integration(
    *, prescription_acceptance: Mapping[str, Any], developmental_recommendation: Mapping[str, Any] | None = None,
    sustainable_dose: Mapping[str, Any] | None = None, category_progression: Mapping[str, Any] | None = None,
    r3_feasibility: Mapping[str, Any] | None = None, r4_feasibility: Mapping[str, Any] | None = None,
    r5_feasibility: Mapping[str, Any] | None = None, r6_feasibility: Mapping[str, Any] | None = None,
    constraint_validation: Mapping[str, Any] | None = None,
    structural_validation: Mapping[str, Any] | None = None, conservation_validation: Mapping[str, Any] | None = None,
) -> ControlledPrescriptionIntegration:
    """Evaluate final controlled disposition from authoritative stage outcomes."""
    acceptance = dict(prescription_acceptance)
    original = dict(acceptance.get("original_proposal") or {})
    proposed = dict(acceptance.get("proposed_developmental_prescription") or original)
    r3, r4, r5, r6 = (_result(r3_feasibility, stage="R3"), _result(r4_feasibility, stage="R4"),
                       _result(r5_feasibility, stage="R5"), _result(r6_feasibility, stage="R6"))
    constraints = _result(constraint_validation or {"known_feasible": True, "status": "not_applicable"}, stage="constraints")
    structural = dict(structural_validation or {})
    conservation = dict(conservation_validation or {})
    structural_pass = structural.get("passed") is True
    conservation_pass = conservation.get("passed") is True
    stage_results = (r3, r4, r5, r6, constraints)
    infeasible = [item["stage"] for item in stage_results if item["known_feasible"] is False]
    unresolved_stages = [item["stage"] for item in stage_results if item["known_feasible"] is None]
    candidate_status = str(acceptance.get("acceptance_status") or "review_required")
    reasons: list[str] = []
    needs = list(acceptance.get("material_unresolved_requirements") or ())
    handoff: list[dict[str, Any]] = []
    # Preserve all independently applicable failures in the summary even when
    # an earlier candidate-evidence outcome determines the aggregate status.
    reasons.extend(f"applicable_{stage.lower()}_feasibility_infeasible" for stage in infeasible)
    reasons.extend(f"applicable_{stage.lower()}_feasibility_not_established" for stage in unresolved_stages)
    if not structural_pass:
        reasons.append("structural_validation_failed")
    if not conservation_pass:
        reasons.append("conservation_validation_failed")
    if candidate_status not in _PERMITTED:
        candidate_status = "review_required"
        reasons.append("candidate_acceptance_status_unrecognized")
    if candidate_status in {"blocked", "infeasible"}:
        status = candidate_status
        disposition = "candidate_not_eligible_for_final_controlled_acceptance"
        reasons.append("candidate_acceptance_pathway_does_not_permit_final_acceptance")
    elif candidate_status in {"review_required", "approval_required"}:
        status = candidate_status
        disposition = "unresolved_candidate_pending_reconciliation"
        reasons.append("candidate_evidence_or_authorization_remains_unresolved")
    elif infeasible or not structural_pass or not conservation_pass:
        status = "infeasible"
        disposition = "infeasible_candidate_pending_reconciliation"
        reasons.append("required_controlled_validation_failed")
    elif unresolved_stages:
        status = "review_required"
        disposition = "unresolved_candidate_pending_reconciliation"
        reasons.append("required_controlled_validation_not_established")
    else:
        status = candidate_status
        disposition = "final_controlled_acceptance_established"
        reasons.append("candidate_pathway_and_required_controlled_validations_passed")
    for stage in infeasible:
        handoff.append({"type": "downstream_feasibility_revision", "stage": stage,
                        "requirement": f"{stage.lower()}_feasibility_failure_requires_revision_or_review"})
    for stage in unresolved_stages:
        handoff.append({"type": "validation_required", "stage": stage,
                        "requirement": f"{stage.lower()}_feasibility_not_established"})
    if not structural_pass:
        handoff.append({"type": "structural_validation", "stage": "R4_R5", "requirement": "structural_validation_failure_requires_correction"})
    if not conservation_pass:
        handoff.append({"type": "upstream_or_downstream_reconciliation", "stage": "R2_R5", "requirement": "conservation_failure_requires_provenance_or_reconciliation"})
    if candidate_status in {"review_required", "approval_required", "blocked", "infeasible"}:
        handoff.append({"type": "candidate_acceptance", "stage": "acceptance", "requirement": "resolve_existing_candidate_requirements"})
    return ControlledPrescriptionIntegration(
        CONTROLLED_PRESCRIPTION_INTEGRATION_VERSION, acceptance.get("policy_version"),
        {"fingerprint": _fingerprint(original, proposed), "original_proposal": original,
         "proposed_developmental_prescription": proposed,
         "workload_relationship": dict(acceptance.get("workload_relationship") or {})},
        dict(developmental_recommendation or {}),
        {"intended_action": (sustainable_dose or {}).get("intended_action"), "decision_status": (sustainable_dose or {}).get("decision_status")},
        {"aggregate_disposition": (category_progression or {}).get("aggregate_gate_disposition"), "decision_count": len((category_progression or {}).get("decisions") or ())},
        {"acceptance_pathway": acceptance.get("acceptance_pathway"), "acceptance_status": candidate_status,
         "candidate_acceptance": acceptance.get("candidate_acceptance")},
        r3, r4, r5, r6, constraints,
        {"passed": structural_pass, "source": structural.get("source"), "value": structural.get("value")},
        {"passed": conservation_pass, "source": conservation.get("source"), "values": conservation.get("values", {})},
        disposition, status,
        proposed if disposition == "final_controlled_acceptance_established" else None,
        tuple(reasons), tuple(needs), tuple(handoff),
    )
