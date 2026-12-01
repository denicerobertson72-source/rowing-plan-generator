"""Diagnostic-only evidence-qualified prescription acceptance.

This module evaluates an already-proposed R2--R5 workload.  It has no
allocation, scheduling, materialization, persistence, or enforcement authority.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping

from .training_policy import DEFAULT_TRAINING_POLICY, TrainingPolicy


PRESCRIPTION_ACCEPTANCE_VERSION = "r9f5b4-prescription-acceptance-v1"
PRESCRIPTION_ACCEPTANCE_POLICY_IDS = (
    "F01", "F02", "F04", "F05", "F06", "F08", "F09", "F10", "F13", "F14",
    "F21", "F22", "F24", "F30", "F33", "F39", "F41", "F44", "F45", "F46",
    "F47", "F48", "F52", "OP-01", "OP-07", "OP-08", "OP-09", "OP-10", "OP-11",
    "OP-21", "OP-22",
)
_UNRESOLVED = frozenset({"review_required", "approval_required", "infeasible"})


@dataclass(frozen=True)
class PrescriptionAcceptanceDecision:
    version: str
    policy_version: str
    applicable_policy_ids: tuple[str, ...]
    original_proposal: Mapping[str, Any]
    proposed_developmental_prescription: Mapping[str, Any]
    workload_relationship: Mapping[str, Any]
    sustainable_dose_recommendation: Mapping[str, Any]
    applicable_decisions: tuple[Mapping[str, Any], ...]
    nonapplicable_evidence_gaps: tuple[Mapping[str, Any], ...]
    recommended_training_action: str
    acceptance_pathway: str
    acceptance_status: str
    evidence_sufficiency: str
    authorization: Mapping[str, Any]
    applicable_restrictions: Mapping[str, Any]
    material_unresolved_requirements: tuple[str, ...]
    scheduling_feasibility: Mapping[str, Any]
    workout_materialization_feasibility: Mapping[str, Any]
    candidate_acceptance: str
    final_dated_prescription_acceptance: str
    required_downstream_validation: tuple[str, ...]
    required_upstream_revision_or_reconciliation: tuple[str, ...]
    rationale_codes: tuple[str, ...]
    uncertainty: tuple[str, ...]
    diagnostic_only: bool = True
    prescription_unchanged: bool = True
    private_readiness_used: bool = False

    def __post_init__(self) -> None:
        if self.acceptance_status not in {"supported", "provisional", "review_required", "approval_required", "blocked", "infeasible"}:
            raise ValueError("prescription_acceptance_status_invalid")
        object.__setattr__(self, "applicable_policy_ids", tuple(sorted(set(self.applicable_policy_ids))))
        for field in ("material_unresolved_requirements", "required_downstream_validation", "required_upstream_revision_or_reconciliation", "rationale_codes", "uncertainty"):
            object.__setattr__(self, field, tuple(sorted(set(getattr(self, field)))))
        for field in ("original_proposal", "proposed_developmental_prescription", "workload_relationship", "sustainable_dose_recommendation", "authorization", "applicable_restrictions", "scheduling_feasibility", "workout_materialization_feasibility"):
            object.__setattr__(self, field, MappingProxyType(dict(getattr(self, field))))
        object.__setattr__(self, "applicable_decisions", tuple(MappingProxyType(dict(item)) for item in self.applicable_decisions))
        object.__setattr__(self, "nonapplicable_evidence_gaps", tuple(MappingProxyType(dict(item)) for item in self.nonapplicable_evidence_gaps))

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version, "policy_version": self.policy_version,
            "applicable_policy_ids": list(self.applicable_policy_ids),
            "original_proposal": dict(self.original_proposal),
            "proposed_developmental_prescription": dict(self.proposed_developmental_prescription),
            "workload_relationship": dict(self.workload_relationship),
            "sustainable_dose_recommendation": dict(self.sustainable_dose_recommendation),
            "applicable_decisions": [dict(item) for item in self.applicable_decisions],
            "nonapplicable_evidence_gaps": [dict(item) for item in self.nonapplicable_evidence_gaps],
            "recommended_training_action": self.recommended_training_action,
            "acceptance_pathway": self.acceptance_pathway,
            "acceptance_status": self.acceptance_status,
            "evidence_sufficiency": self.evidence_sufficiency,
            "authorization": dict(self.authorization),
            "applicable_restrictions": dict(self.applicable_restrictions),
            "material_unresolved_requirements": list(self.material_unresolved_requirements),
            "scheduling_feasibility": dict(self.scheduling_feasibility),
            "workout_materialization_feasibility": dict(self.workout_materialization_feasibility),
            "candidate_acceptance": self.candidate_acceptance,
            "final_dated_prescription_acceptance": self.final_dated_prescription_acceptance,
            "required_downstream_validation": list(self.required_downstream_validation),
            "required_upstream_revision_or_reconciliation": list(self.required_upstream_revision_or_reconciliation),
            "rationale_codes": list(self.rationale_codes), "uncertainty": list(self.uncertainty),
            "diagnostic_only": self.diagnostic_only, "prescription_unchanged": self.prescription_unchanged,
            "private_readiness_used": self.private_readiness_used,
        }


def _feasibility(value: Mapping[str, Any] | None, *, unavailable: str) -> dict[str, Any]:
    return dict(value) if isinstance(value, Mapping) else {"status": unavailable, "known_feasible": None}


def build_prescription_acceptance_decision(
    *, sustainable_dose: Mapping[str, Any], category_progression: Mapping[str, Any],
    demand: Mapping[str, Any] | None = None, scheduling_feasibility: Mapping[str, Any] | None = None,
    workout_materialization_feasibility: Mapping[str, Any] | None = None,
    proposed_developmental_prescription: Mapping[str, Any] | None = None,
    proposal_context: Mapping[str, Any] | None = None,
    recovery_reconciliation_handoff: Mapping[str, Any] | None = None,
    policy: TrainingPolicy = DEFAULT_TRAINING_POLICY,
) -> PrescriptionAcceptanceDecision:
    """Return a deterministic candidate decision; never alter its proposal."""
    original = dict(category_progression.get("original_proposal", {})) if isinstance(category_progression.get("original_proposal"), Mapping) else {}
    proposed = dict(proposed_developmental_prescription) if isinstance(proposed_developmental_prescription, Mapping) else dict(original)
    context = dict(proposal_context) if isinstance(proposal_context, Mapping) else {}
    original_minutes = original.get("physical_minutes")
    proposed_minutes = proposed.get("physical_minutes")
    reduction_reason = context.get("workload_change_reason")
    recognized_reductions = {"intentional_developmental_reduction", "consolidation", "planned_recovery", "reactive_recovery", "taper", "restriction_driven", "feasibility_driven_revision"}
    lower = isinstance(original_minutes, int) and isinstance(proposed_minutes, int) and proposed_minutes < original_minutes
    workload_relationship = {
        "original_physical_minutes": original_minutes, "proposed_physical_minutes": proposed_minutes,
        "relation": "lower_than_original" if lower else "unchanged" if proposed_minutes == original_minutes else "higher_than_original" if isinstance(original_minutes, int) and isinstance(proposed_minutes, int) else "not_comparable",
        "workload_change_reason": reduction_reason if reduction_reason in recognized_reductions else None,
        "intentional_lower_dose": bool(lower and reduction_reason in recognized_reductions),
        "capacity_is_not_a_target": True,
        "sustainable_dose_is_not_an_obligation_to_fill_minutes": True,
    }
    all_decisions = [dict(item) for item in category_progression.get("decisions", ()) if isinstance(item, Mapping)]
    recovery_records = tuple(
        item for item in (recovery_reconciliation_handoff or {}).get("records", ())
        if isinstance(item, Mapping) and item.get("applicability") == "selected_candidate_evidence"
    ) if isinstance(recovery_reconciliation_handoff, Mapping) else ()
    recovery_required = []
    recovery_informational = []
    for record in recovery_records:
        classification = str(record.get("classification"))
        material = str(record.get("materiality")) == "material"
        requires_review = bool(record.get("acceptance_requirement")) and material and classification in {
            "material_unresolved_comparative_evidence", "material_unresolved_evidence",
        }
        decision = {
            **dict(record),
            "decision_id": f"recovery_reconciliation:{record.get('problem_id')}",
            "decision_status": "review_required" if requires_review else "informational",
            "participates_in_aggregate_acceptance": requires_review,
            "unresolved_evidence_needs": (
                f"recovery_reconciliation_review:{record.get('acceptance_requirement')}",
            ) if requires_review else (),
            "acceptance_scope": "selected_candidate_recovery_reconciliation_evidence",
        }
        (recovery_required if requires_review else recovery_informational).append(decision)
    all_decisions.extend(recovery_required)
    applicable = [item for item in all_decisions if item.get("participates_in_aggregate_acceptance", True)]
    informational = [item for item in all_decisions if not item.get("participates_in_aggregate_acceptance", True)] + recovery_informational
    unresolved = [item for item in applicable if item.get("decision_status") in _UNRESOLVED]
    blocked = [item for item in applicable if item.get("decision_status") == "blocked"]
    needs = [need for item in unresolved for need in item.get("unresolved_evidence_needs", ()) if need]
    dose_status = str(sustainable_dose.get("decision_status") or "review_required")
    dose_action = str(sustainable_dose.get("intended_action") or "maintenance")
    sustainable_development = sustainable_dose.get("developmental_context", {}) if isinstance(sustainable_dose.get("developmental_context"), Mapping) else {}
    developmental_benefit = context.get("developmental_benefit") or context.get("developmental_change") or sustainable_development.get("primary_emphasis")
    authorization = str(sustainable_dose.get("authorization_status") or "unknown_authorization")
    restrictions = dict(category_progression.get("restriction_evidence", {})) if isinstance(category_progression.get("restriction_evidence"), Mapping) else {}
    scheduling = _feasibility(scheduling_feasibility, unavailable="not_evaluated_by_acceptance_decision")
    materialization = _feasibility(workout_materialization_feasibility, unavailable="not_evaluated_by_acceptance_decision")
    rationale = ["diagnostic_only_prescription_unchanged", "candidate_acceptance_is_not_final_dated_prescription_acceptance"]
    uncertainty = ["private_readiness_excluded", "assessment_performance_not_used_as_tolerance_evidence"]
    if recovery_required:
        rationale.append("applicable_material_recovery_reconciliation_evidence_requires_review")
    if recovery_informational:
        rationale.append("recovery_reconciliation_evidence_is_informational_without_applicable_material_requirement")

    if lower and not workload_relationship["intentional_lower_dose"]:
        unresolved.append({"decision_status": "review_required", "unresolved_evidence_needs": ["lower_workload_requires_developmental_or_recovery_rationale"]})
        needs.append("lower_workload_requires_developmental_or_recovery_rationale")
    if dose_action == "progression" and not developmental_benefit:
        unresolved.append({"decision_status": "review_required", "unresolved_evidence_needs": ["developmental_benefit_for_increased_workload"]})
        needs.append("developmental_benefit_for_increased_workload")
    if blocked or dose_status == "blocked":
        pathway, status, evidence, candidate = "blocked_by_applicable_restriction", "blocked", "applicable_restriction_authoritative", "not_accepted"
        rationale.append("applicable_hard_restriction_precedes_evidence_and_authorization")
        needs.append("upstream_revision_or_restriction_resolution")
    elif dose_status == "infeasible" or scheduling.get("known_feasible") is False or materialization.get("known_feasible") is False:
        pathway, status, evidence, candidate = "unresolved_pending_reconciliation", "infeasible", "known_downstream_infeasibility", "not_accepted"
        rationale.append("known_feasibility_failure_prevents_candidate_acceptance")
        needs.append("upstream_reconciliation")
    elif dose_status in _UNRESOLVED or unresolved:
        pathway = "approval_required" if dose_status == "approval_required" or any(item.get("decision_status") == "approval_required" for item in unresolved) else "review_required"
        status = "approval_required" if pathway == "approval_required" else "review_required"
        evidence, candidate = "material_applicable_evidence_or_authorization_unresolved", "not_accepted"
        rationale.append("applicable_unresolved_dimension_prevents_silent_acceptance")
    else:
        introduction = any(item.get("intended_action") in {"confirmed_introduction", "possible_introduction"} for item in applicable)
        restoration = dose_action == "restoration" or any(item.get("intended_action") == "restoration" for item in applicable)
        if restoration:
            pathway, status, evidence = "evidence_qualified_restoration", "provisional", "restoration_evidence_qualified_not_progression_tolerance"
            candidate = "provisional_continuation_pending_downstream_validation"
            rationale.append("restoration_is_distinct_from_ordinary_progression")
        elif introduction:
            pathway, status, evidence = "provisional_foundational_introduction", "provisional", "approved_foundational_policy_basis_with_limited_history"
            candidate = "provisional_continuation_pending_downstream_validation"
            rationale.append("introduction_does_not_require_prior_favorable_tolerance")
        elif dose_action == "maintenance" and dose_status in {"provisional", "supported"} and not context.get("developmental_change"):
            pathway, status, evidence = "provisional_maintenance_acceptance", "provisional", "credible_unchanged_workload_with_explicit_limitations"
            candidate = "provisional_continuation_pending_downstream_validation"
            rationale.append("absence_of_progression_authorization_does_not_block_unchanged_maintenance")
        else:
            pathway, status, evidence = "evidence_supported_acceptance", "supported", "relevant_evidence_and_authorization_support_candidate"
            candidate = "progression_consideration_only_pending_downstream_validation"
            rationale.append("evidence_support_does_not_authorize_live_prescription_change")

    if workload_relationship["intentional_lower_dose"]:
        rationale.append("intentional_lower_dose_not_rejected_for_failing_to_fill_original_or_capacity_minutes")

    downstream = ["dated_scheduling_and_workout_materialization_validation", "controlled_integration_owns_final_dated_prescription_disposition"]
    if scheduling.get("known_feasible") is None:
        downstream.append("scheduling_feasibility_not_established")
    if materialization.get("known_feasible") is None:
        downstream.append("workout_materialization_feasibility_not_established")
    return PrescriptionAcceptanceDecision(
        PRESCRIPTION_ACCEPTANCE_VERSION, policy.version, PRESCRIPTION_ACCEPTANCE_POLICY_IDS,
        original, proposed, workload_relationship,
        {"intended_action": dose_action, "decision_status": dose_status, "evidence_sufficiency": sustainable_dose.get("evidence_sufficiency")},
        tuple(applicable), tuple(informational), dose_action, pathway, status, evidence,
        {"overall": authorization, "category_dimension_statuses": sorted({str(item.get("authorization_status")) for item in applicable})},
        restrictions, tuple(needs), scheduling, materialization, candidate,
        "preliminary_candidate_only_final_disposition_owned_by_controlled_integration", tuple(downstream),
        ("upstream_revision_or_reconciliation_required",) if status in {"blocked", "infeasible"} else (),
        tuple(rationale), tuple(uncertainty),
    )
