"""Evidence-qualified, advisory loading-cycle and recovery intent for F.5c.B."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping

from .training_policy import DEFAULT_TRAINING_POLICY, TrainingPolicy


RECOVERY_INTENT_VERSION = "r9f5c-b-recovery-intent-v1"
RECOVERY_INTENT_POLICY_IDS = (
    "F02", "F03", "F04", "F05", "F06", "F08", "F09", "F10", "F15", "F16", "F17",
    "F18", "F19", "F20", "F21", "F22", "F23", "F33", "F34", "F37", "F38", "F39",
    "F40", "F41", "F44", "F47", "F52", "OP-02", "OP-03", "OP-04", "OP-06", "OP-15",
    "OP-16", "OP-18", "OP-19", "OP-21", "OP-22", "OP-23",
)
_INTENTS = frozenset({
    "development_loading", "maintenance", "composition_focused_consolidation",
    "ordinary_consolidation", "more_substantial_recovery", "restoration", "taper", "transition", "unresolved",
})
_OP03_GUIDANCE = {
    "composition_focused_consolidation": {"relative_physical_dose_reduction_percent": [0, 10], "policy_id": "OP-03"},
    "ordinary_consolidation": {"relative_physical_dose_reduction_percent": [10, 25], "policy_id": "OP-03"},
    "more_substantial_recovery": {"relative_physical_dose_reduction_percent": [25, 40], "policy_id": "OP-03"},
}


@dataclass(frozen=True)
class RecoveryIntent:
    version: str
    policy_version: str
    applicable_policy_ids: tuple[str, ...]
    overall_intent: str
    evidence_qualification: str
    rationale: tuple[str, ...]
    cycle_context: Mapping[str, Any]
    loading_cycle_template: Mapping[str, Any]
    demand_trajectories: tuple[Mapping[str, Any], ...]
    comparable_reference_dose: Mapping[str, Any]
    advisory_guidance: Mapping[str, Any]
    resumption_restoration_progression: Mapping[str, Any]
    competition_and_assessment_context: Mapping[str, Any]
    review_opportunities: tuple[str, ...]
    unresolved_evidence_needs: tuple[str, ...]
    limitations: tuple[str, ...]
    diagnostic_only: bool = True
    private_readiness_used: bool = False
    prescription_unchanged: bool = True

    def __post_init__(self) -> None:
        if self.overall_intent not in _INTENTS:
            raise ValueError("recovery_intent_overall_intent_invalid")
        object.__setattr__(self, "applicable_policy_ids", tuple(sorted(set(self.applicable_policy_ids))))
        for field in ("rationale", "review_opportunities", "unresolved_evidence_needs", "limitations"):
            object.__setattr__(self, field, tuple(sorted(set(getattr(self, field)))))
        object.__setattr__(self, "cycle_context", MappingProxyType(dict(self.cycle_context)))
        object.__setattr__(self, "loading_cycle_template", MappingProxyType(dict(self.loading_cycle_template)))
        object.__setattr__(self, "demand_trajectories", tuple(
            MappingProxyType(dict(item)) for item in sorted(self.demand_trajectories, key=lambda item: str(item["dimension"]))
        ))
        for field in ("comparable_reference_dose", "advisory_guidance", "resumption_restoration_progression", "competition_and_assessment_context"):
            object.__setattr__(self, field, MappingProxyType(dict(getattr(self, field))))

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version, "policy_version": self.policy_version,
            "applicable_policy_ids": list(self.applicable_policy_ids),
            "overall_intent": self.overall_intent, "evidence_qualification": self.evidence_qualification,
            "rationale": list(self.rationale), "cycle_context": dict(self.cycle_context),
            "loading_cycle_template": dict(self.loading_cycle_template),
            "demand_trajectories": [dict(item) for item in self.demand_trajectories],
            "comparable_reference_dose": dict(self.comparable_reference_dose),
            "advisory_guidance": dict(self.advisory_guidance),
            "resumption_restoration_progression": dict(self.resumption_restoration_progression),
            "competition_and_assessment_context": dict(self.competition_and_assessment_context),
            "review_opportunities": list(self.review_opportunities),
            "unresolved_evidence_needs": list(self.unresolved_evidence_needs),
            "limitations": list(self.limitations), "diagnostic_only": self.diagnostic_only,
            "private_readiness_used": self.private_readiness_used,
            "prescription_unchanged": self.prescription_unchanged,
        }


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _unfamiliar_dimensions(category_progression: Mapping[str, Any]) -> tuple[str, ...]:
    values = []
    for decision in category_progression.get("decisions", ()):
        if not isinstance(decision, Mapping):
            continue
        action = str(decision.get("intended_action") or "")
        if action in {"confirmed_introduction", "possible_introduction"}:
            values.append(str(decision.get("training_dimension") or decision.get("physical_category") or "unspecified_dimension"))
    return tuple(sorted(set(values)))


def _template(*, unfamiliar: tuple[str, ...], cycle_context: Mapping[str, Any], overall_intent: str, baseline: Mapping[str, Any]) -> dict[str, Any]:
    if overall_intent in {"taper", "more_substantial_recovery", "transition", "restoration"}:
        return {"candidate": "flexible_context", "policy_id": "OP-02", "selection_status": "contextual_not_fixed_ratio"}
    if unfamiliar:
        return {"candidate": "2:1", "policy_id": "OP-02", "selection_status": "candidate_for_unfamiliar_dimension", "applies_to_dimensions": list(unfamiliar)}
    if cycle_context.get("demonstrated_relevant_extended_cycle_tolerance") is True:
        return {"candidate": "4:1", "policy_id": "OP-02", "selection_status": "candidate_requires_contextual_review", "applies_to_dimensions": list(cycle_context.get("relevant_dimensions", ())) }
    selected = _mapping(baseline.get("selected_working_baseline"))
    if selected.get("weekly_physical_minutes") is not None:
        return {"candidate": "3:1", "policy_id": "OP-02", "selection_status": "provisional_established_consistency_consideration"}
    return {"candidate": None, "policy_id": "OP-02", "selection_status": "provisional_no_cycle_template_selected"}


def build_recovery_intent(
    *, recovery_demand: Mapping[str, Any], baseline: Mapping[str, Any], tolerance: Mapping[str, Any],
    development_recommendation: Mapping[str, Any], sustainable_dose: Mapping[str, Any],
    category_progression: Mapping[str, Any], profile: Mapping[str, Any],
    next_race_context: Mapping[str, Any] | None = None,
    authoritative_cycle_context: Mapping[str, Any] | None = None,
    policy: TrainingPolicy = DEFAULT_TRAINING_POLICY,
) -> RecoveryIntent:
    """Return intent from evidence/context, never from the generated R2/R3 workload."""
    context = _mapping(profile.get("training_context"))
    cycle = _mapping(authoritative_cycle_context)
    unfamiliar = _unfamiliar_dimensions(category_progression)
    rationale = ["diagnostic_only_recovery_intent", "recovery_intent_is_independent_of_generated_prescription"]
    needs: list[str] = []
    health = context.get("health_return_state")
    planned = context.get("planned_consolidation") is True
    interrupted = context.get("documented_training_interruption") is True
    race = _mapping(next_race_context)
    recovery_active = bool(development_recommendation.get("recommendation_type") == "recovery_reconditioning")
    if health and health != "ordinary_training":
        overall, qualification = "unresolved", "health_context_requires_existing_restriction_pathway"
        rationale.append("health_return_not_reclassified_as_ordinary_inactivity")
        needs.append("health_return_authority_and_response_contract")
    elif race.get("days_to_race") is not None or race.get("race_count", 0):
        overall, qualification = "taper", "competition_context_present_taper_intent_advisory"
        rationale.append("race_priority_and_demand_remain_distinct")
    elif recovery_active:
        overall, qualification = "more_substantial_recovery", "existing_recovery_context_without_new_recovery_claim"
        rationale.append("existing_recovery_context_precedes_developmental_loading")
    elif planned:
        overall, qualification = "ordinary_consolidation", "explicit_planned_consolidation_context"
        rationale.append("consolidation_kind_is_provisional_without_dimension_specific_authority")
        needs.append("consolidation_dimension_and_comparable_reference")
    elif interrupted:
        overall, qualification = "restoration", "documented_interruption_requires_contextual_restoration_review"
        rationale.append("documented_interruption_is_not_inferred_from_missing_logs")
        needs.append("previously_tolerated_dose_and_interruption_context")
    elif cycle.get("intended_phase") in _INTENTS:
        overall, qualification = str(cycle["intended_phase"]), "authoritative_cycle_context"
        rationale.append("authoritative_cycle_context_preserved")
    else:
        overall, qualification = "maintenance", "provisional_evidence_qualified_ordinary_context"
        rationale.append("unknown_historical_cycle_position_not_invented")
        needs.append("authoritative_cycle_identity_or_review_context")
    template = _template(unfamiliar=unfamiliar, cycle_context=cycle, overall_intent=overall, baseline=sustainable_dose)
    if template["candidate"] == "4:1" and cycle.get("demonstrated_relevant_extended_cycle_tolerance") is not True:
        raise AssertionError("extended_cycle_template_requires_relevant_tolerance")
    trajectories = [
        {"dimension": "overall_physical_duration", "trajectory": "restore" if overall == "restoration" else "consolidate" if "consolidation" in overall else "reduce_demand" if overall in {"more_substantial_recovery", "taper"} else "maintain", "basis": "overall_intent_not_prescribed_dose"},
        {"dimension": "rowing_quality_or_demanding_work", "trajectory": "review" if overall in {"more_substantial_recovery", "taper", "unresolved"} else "maintain", "basis": "separate_from_total_minutes"},
        {"dimension": "strength_purpose_and_muscular_demand", "trajectory": "review" if "strength" in " ".join(unfamiliar) else "unresolved", "basis": "dimension_specific_experience_and_load_unknowns"},
        {"dimension": "technical_development", "trajectory": "maintain", "basis": "technical_and_physical_demand_are_separate"},
    ]
    selected = _mapping(sustainable_dose.get("selected_working_baseline"))
    reference = {"weekly_physical_minutes": selected.get("weekly_physical_minutes"), "source": selected.get("source"), "confidence": selected.get("confidence"), "status": "comparable_established_reference" if selected.get("weekly_physical_minutes") is not None else "reference_unavailable_no_absolute_minutes_invented"}
    guidance = {"op02_templates": {"2:1": "unfamiliar_stimulus", "3:1": "established_consistency", "4:1": "demonstrated_relevant_longer_cycle_tolerance", "flexible": "interruption_or_competition_cluster"}, "op03": _OP03_GUIDANCE, "not_new_thresholds": True, "selected_midpoint": None}
    resumption = {"ordinary_consolidation_resumption": "provisional_return_to_established_ordinary_training_not_progression" if overall == "ordinary_consolidation" else "not_current_context", "restoration": "toward_previously_tolerated_dose_only_when_established" if overall == "restoration" else "not_current_context", "new_progression": "requires_separate_evidence_and_authority"}
    competition = {"next_race_context_present": bool(race), "race_priority_and_demand_separate": True, "assessment_occurrence_count": sum(bool(item.get("assessment")) for item in recovery_demand.get("exposure_characteristics", ()) if isinstance(item, Mapping)), "no_duplicate_assessment_load": True, "overlapping_reductions": "not_automatically_stacked"}
    return RecoveryIntent(
        RECOVERY_INTENT_VERSION, policy.version, RECOVERY_INTENT_POLICY_IDS, overall, qualification, tuple(rationale),
        {"identity": cycle.get("identity"), "intended_position": cycle.get("intended_position"), "status": "authoritative" if cycle else "unknown_historical_cycle_context", "completed_developmental_exposure": "read_from_canonical_ledger_not_inferred_from_calendar", "prospective_recommendation": True},
        template, tuple(trajectories), reference, guidance, resumption, competition,
        ("review_at_regular_pattern_or_block_boundary_without_invented_deadline", *(() if not unfamiliar else ("earlier_dimension_specific_review_for_unfamiliar_stimulus",))),
        tuple(needs),
        ("does_not_select_or_change_r2_r3_dose", "does_not_persist_cycle_state", "missing_logs_do_not_establish_inactivity_or_recovery", "no_private_readiness"),
    )


def evaluate_recovery_intent_compatibility(
    intent: Mapping[str, Any], *, sustainable_dose: Mapping[str, Any], category_progression: Mapping[str, Any],
) -> dict[str, Any]:
    """Compare an already-built intent with the existing proposal without gate authority."""
    findings: list[dict[str, Any]] = []
    action = sustainable_dose.get("intended_action")
    overall = intent.get("overall_intent")
    if overall in {"ordinary_consolidation", "more_substantial_recovery", "taper"} and action == "progression":
        findings.append({"code": "progression_may_conflict_with_recovery_or_taper_intent", "resolution_owner": "F5d_upstream_r2_r3_review"})
    if overall == "restoration" and action == "progression":
        findings.append({"code": "progression_is_distinct_from_restoration", "resolution_owner": "F5d_upstream_r2_review"})
    if any(item.get("decision_status") in {"review_required", "approval_required", "blocked", "infeasible"} for item in category_progression.get("decisions", ()) if isinstance(item, Mapping)):
        findings.append({"code": "category_specific_evidence_or_restriction_requires_review", "resolution_owner": "existing_category_progression_owner"})
    return {"status": "advisory_review" if findings else "no_advisory_incompatibility_identified", "findings": findings, "original_proposal_preserved": True, "does_not_change_acceptance": True, "upstream_review_implications": findings, "diagnostic_only": True}
