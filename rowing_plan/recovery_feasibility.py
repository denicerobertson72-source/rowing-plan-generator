"""Typed, scoped recovery-feasibility evidence for F.5c.E.

This module intentionally contains no candidate evaluation, physiological rule,
placement search, R6 calculation, prescription action, or acceptance decision.
It provides the immutable evidence vocabulary that a later selected-candidate
evaluator will populate from the existing R4/R5/R6 and recovery contracts.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from types import MappingProxyType
from typing import Any, Iterable, Mapping

from .materialization_v3 import MaterializedTrainingDayPlanResult
from .planning_domain import RowingQualityPlanResult, TrainingAllocation, TrainingDayPlanResult
from .training_days import CompleteRestCapacityProof, CompleteRestPeriodAccounting, RecoveryReconciliationHandoff


RECOVERY_FEASIBILITY_VERSION = "r9f5c-e-recovery-feasibility-v1"
_DISPOSITIONS = frozenset({
    "supported_feasible_opportunity",
    "supported_developmental_concern",
    "established_applicable_infeasibility",
    "material_unresolved_feasibility",
    "nonessential_uncertainty",
    "supported_not_applicable",
    "not_evaluated",
    "structural_failure_prevents_meaningful_evaluation",
})
_AUTHORITIES = frozenset({"hard", "required", "preference", "advisory"})
_APPLICABILITY = frozenset({"applicable", "not_applicable", "unknown", "not_evaluated"})
_SUFFICIENCY = frozenset({"sufficient", "insufficient", "not_applicable", "not_evaluated"})
# E.A may only reference an acceptance requirement that already exists in the
# repository's established acceptance path.  New mappings require owner review.
_EXISTING_ACCEPTANCE_REQUIREMENTS = frozenset({"required_demanding_double_authorization"})


def _ordered(values: Iterable[str]) -> tuple[str, ...]:
    return tuple(sorted(set(str(value) for value in values if str(value))))


def _freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze(item) for key, item in sorted(value.items(), key=lambda item: str(item[0]))})
    if isinstance(value, (tuple, list)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, set):
        return tuple(sorted((_freeze(item) for item in value), key=repr))
    return value


def _thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw(item) for item in value]
    return value


@dataclass(frozen=True)
class RecoveryFeasibilityFinding:
    """One relationship-level conclusion within an explicitly declared scope."""

    finding_id: str
    candidate_id: str
    prescription_fingerprint: str
    evaluation_scope_id: str
    relationship: str
    requirement_id: str | None
    requirement_authority: str
    applicability: str
    disposition: str
    evidence_sufficiency: str
    affected_dates: tuple[date, ...] = ()
    exposure_ids: tuple[str, ...] = ()
    component_ids: tuple[str, ...] = ()
    allocation_period_ids: tuple[str, ...] = ()
    evidence_references: tuple[str, ...] = ()
    provenance: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    uncertainty: tuple[str, ...] = ()
    downstream_owner: str | None = None
    acceptance_requirement: str | None = None

    def __post_init__(self) -> None:
        if not all((self.finding_id, self.candidate_id, self.prescription_fingerprint,
                    self.evaluation_scope_id, self.relationship)):
            raise ValueError("recovery_feasibility_finding_identity_required")
        if self.requirement_authority not in _AUTHORITIES:
            raise ValueError("recovery_feasibility_requirement_authority_invalid")
        if self.applicability not in _APPLICABILITY:
            raise ValueError("recovery_feasibility_applicability_invalid")
        if self.disposition not in _DISPOSITIONS:
            raise ValueError("recovery_feasibility_disposition_invalid")
        if self.evidence_sufficiency not in _SUFFICIENCY:
            raise ValueError("recovery_feasibility_evidence_sufficiency_invalid")
        if self.acceptance_requirement is not None and self.acceptance_requirement not in _EXISTING_ACCEPTANCE_REQUIREMENTS:
            raise ValueError("recovery_feasibility_acceptance_requirement_not_established")
        if self.acceptance_requirement is not None and self.requirement_authority not in {"hard", "required"}:
            raise ValueError("recovery_feasibility_acceptance_requirement_authority_invalid")
        if self.disposition == "supported_feasible_opportunity":
            if self.applicability != "applicable" or self.evidence_sufficiency != "sufficient":
                raise ValueError("recovery_feasibility_supported_opportunity_requires_applicable_sufficient_evidence")
        elif self.disposition == "established_applicable_infeasibility":
            if self.applicability != "applicable" or self.evidence_sufficiency != "sufficient":
                raise ValueError("recovery_feasibility_infeasibility_requires_supported_applicable_evidence")
        elif self.disposition == "supported_not_applicable":
            if self.applicability != "not_applicable" or self.evidence_sufficiency != "sufficient":
                raise ValueError("recovery_feasibility_nonapplicability_requires_supported_evidence")
        elif self.disposition == "supported_developmental_concern":
            if self.applicability != "applicable" or self.evidence_sufficiency != "sufficient":
                raise ValueError("recovery_feasibility_supported_concern_requires_applicable_sufficient_evidence")
        elif self.disposition == "not_evaluated":
            if self.evidence_sufficiency != "not_evaluated":
                raise ValueError("recovery_feasibility_not_evaluated_requires_not_evaluated_evidence")
        elif self.disposition == "material_unresolved_feasibility":
            if self.evidence_sufficiency not in {"insufficient", "not_evaluated"}:
                raise ValueError("recovery_feasibility_material_unknown_requires_insufficient_evidence")
        elif self.disposition == "nonessential_uncertainty" and self.evidence_sufficiency == "sufficient":
            raise ValueError("recovery_feasibility_nonessential_uncertainty_requires_uncertain_evidence")
        elif self.disposition == "structural_failure_prevents_meaningful_evaluation" and self.evidence_sufficiency == "sufficient":
            raise ValueError("recovery_feasibility_structural_prevention_requires_limited_evidence")
        object.__setattr__(self, "affected_dates", tuple(sorted(set(self.affected_dates))))
        for field_name in ("exposure_ids", "component_ids", "allocation_period_ids", "evidence_references",
                           "provenance", "limitations", "uncertainty"):
            object.__setattr__(self, field_name, _ordered(getattr(self, field_name)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id, "candidate_id": self.candidate_id,
            "prescription_fingerprint": self.prescription_fingerprint,
            "evaluation_scope_id": self.evaluation_scope_id, "relationship": self.relationship,
            "requirement_id": self.requirement_id, "requirement_authority": self.requirement_authority,
            "applicability": self.applicability, "disposition": self.disposition,
            "evidence_sufficiency": self.evidence_sufficiency,
            "affected_dates": [item.isoformat() for item in self.affected_dates],
            "exposure_ids": list(self.exposure_ids), "component_ids": list(self.component_ids),
            "allocation_period_ids": list(self.allocation_period_ids),
            "evidence_references": list(self.evidence_references), "provenance": list(self.provenance),
            "limitations": list(self.limitations), "uncertainty": list(self.uncertainty),
            "downstream_owner": self.downstream_owner,
            "acceptance_requirement": self.acceptance_requirement,
        }


@dataclass(frozen=True)
class RecoveryFeasibilityCoverage:
    """Declared requirements covered by a scoped, selected-candidate evaluation."""

    evaluation_scope_id: str
    required_requirement_ids: tuple[str, ...]
    evaluated_requirement_ids: tuple[str, ...]
    coverage_complete: bool
    structural_validation: str = "passed"

    def __post_init__(self) -> None:
        if not self.evaluation_scope_id:
            raise ValueError("recovery_feasibility_coverage_scope_required")
        if self.structural_validation not in {"passed", "failed", "unknown"}:
            raise ValueError("recovery_feasibility_structural_validation_invalid")
        object.__setattr__(self, "required_requirement_ids", _ordered(self.required_requirement_ids))
        object.__setattr__(self, "evaluated_requirement_ids", _ordered(self.evaluated_requirement_ids))
        if not set(self.evaluated_requirement_ids).issubset(set(self.required_requirement_ids)):
            raise ValueError("recovery_feasibility_coverage_evaluation_outside_declared_requirements")
        if self.coverage_complete and set(self.evaluated_requirement_ids) != set(self.required_requirement_ids):
            raise ValueError("recovery_feasibility_complete_coverage_requires_all_declared_requirements")

    def to_dict(self) -> dict[str, Any]:
        return {
            "evaluation_scope_id": self.evaluation_scope_id,
            "required_requirement_ids": list(self.required_requirement_ids),
            "evaluated_requirement_ids": list(self.evaluated_requirement_ids),
            "coverage_complete": self.coverage_complete,
            "structural_validation": self.structural_validation,
        }


@dataclass(frozen=True)
class RecoveryFeasibilityAggregate:
    disposition: str
    evaluation_scope_id: str
    coverage: RecoveryFeasibilityCoverage
    applicable_required_finding_ids: tuple[str, ...] = ()
    established_infeasibility_finding_ids: tuple[str, ...] = ()
    material_unresolved_finding_ids: tuple[str, ...] = ()
    nonessential_uncertainty_finding_ids: tuple[str, ...] = ()
    supported_developmental_concern_finding_ids: tuple[str, ...] = ()
    preference_or_advisory_limitation_ids: tuple[str, ...] = ()
    supported_nonapplicability_finding_ids: tuple[str, ...] = ()
    unevaluated_requirement_ids: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.disposition not in _DISPOSITIONS:
            raise ValueError("recovery_feasibility_aggregate_disposition_invalid")
        if self.evaluation_scope_id != self.coverage.evaluation_scope_id:
            raise ValueError("recovery_feasibility_aggregate_scope_mismatch")
        for field_name in ("applicable_required_finding_ids", "established_infeasibility_finding_ids",
                           "material_unresolved_finding_ids", "nonessential_uncertainty_finding_ids",
                           "supported_developmental_concern_finding_ids",
                           "preference_or_advisory_limitation_ids", "supported_nonapplicability_finding_ids",
                           "unevaluated_requirement_ids", "limitations"):
            object.__setattr__(self, field_name, _ordered(getattr(self, field_name)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "disposition": self.disposition, "evaluation_scope_id": self.evaluation_scope_id,
            "coverage": self.coverage.to_dict(),
            "applicable_required_finding_ids": list(self.applicable_required_finding_ids),
            "established_infeasibility_finding_ids": list(self.established_infeasibility_finding_ids),
            "material_unresolved_finding_ids": list(self.material_unresolved_finding_ids),
            "nonessential_uncertainty_finding_ids": list(self.nonessential_uncertainty_finding_ids),
            "supported_developmental_concern_finding_ids": list(self.supported_developmental_concern_finding_ids),
            "preference_or_advisory_limitation_ids": list(self.preference_or_advisory_limitation_ids),
            "supported_nonapplicability_finding_ids": list(self.supported_nonapplicability_finding_ids),
            "unevaluated_requirement_ids": list(self.unevaluated_requirement_ids),
            "limitations": list(self.limitations),
        }


def aggregate_recovery_feasibility(
    *, findings: Iterable[RecoveryFeasibilityFinding], coverage: RecoveryFeasibilityCoverage,
) -> RecoveryFeasibilityAggregate:
    """Aggregate declared-scope evidence without inventing completeness or authority."""
    ordered = tuple(sorted(findings, key=lambda item: item.finding_id))
    if len({item.finding_id for item in ordered}) != len(ordered):
        raise ValueError("recovery_feasibility_finding_identity_not_unique")
    if any(item.evaluation_scope_id != coverage.evaluation_scope_id for item in ordered):
        raise ValueError("recovery_feasibility_finding_scope_mismatch")
    required = set(coverage.required_requirement_ids)
    evaluated = set(coverage.evaluated_requirement_ids)
    undeclared_required = {
        item.requirement_id for item in ordered
        if item.requirement_authority in {"hard", "required"}
        and item.requirement_id not in required
    }
    if undeclared_required:
        raise ValueError("recovery_feasibility_required_finding_not_declared_in_coverage")
    unevaluated = required - evaluated
    required_findings = [item for item in ordered if item.requirement_authority in {"hard", "required"}]
    applicable_required = [item for item in required_findings if item.applicability == "applicable"]
    infeasible = [item for item in applicable_required if item.disposition == "established_applicable_infeasibility"]
    # Unknown applicability is not favorable evidence.  When it belongs to a
    # declared required relationship, it remains a material unresolved result
    # rather than being silently discarded as nonapplicable.
    unresolved = [item for item in required_findings
                  if item.requirement_id in required and item.disposition == "material_unresolved_feasibility"]
    unevaluated_findings = [item for item in applicable_required if item.disposition == "not_evaluated"]
    nonessential = [item for item in ordered if item.disposition == "nonessential_uncertainty"]
    concerns = [item for item in ordered if item.disposition == "supported_developmental_concern"]
    nonapplicable = [item for item in ordered if item.disposition == "supported_not_applicable"]
    preference_limits = [item for item in ordered if item.requirement_authority in {"preference", "advisory"}
                         and item.disposition in {"established_applicable_infeasibility", "material_unresolved_feasibility"}]
    supported_required = {item.requirement_id for item in applicable_required
                          if item.disposition == "supported_feasible_opportunity" and item.requirement_id}
    supported_nonapplicable = {item.requirement_id for item in required_findings
                               if item.disposition == "supported_not_applicable" and item.requirement_id}
    missing_affirmative = {
        requirement for requirement in required
        if requirement not in supported_required and requirement not in supported_nonapplicable
    }
    limitations = []
    if not ordered:
        limitations.append("empty_findings_do_not_establish_feasibility")
    if not coverage.coverage_complete:
        limitations.append("declared_evaluation_coverage_incomplete")
    if unevaluated:
        limitations.append("declared_required_relationships_not_evaluated")
    if unevaluated_findings:
        limitations.append("applicable_required_relationship_not_evaluated")
    if missing_affirmative:
        limitations.append("affirmative_required_evidence_incomplete")
    if coverage.structural_validation == "failed":
        disposition = "structural_failure_prevents_meaningful_evaluation"
        limitations.append("structural_validation_failed")
    elif infeasible:
        disposition = "established_applicable_infeasibility"
    elif unresolved:
        disposition = "material_unresolved_feasibility"
    elif (not ordered or not coverage.coverage_complete or unevaluated or unevaluated_findings
          or missing_affirmative):
        disposition = "not_evaluated"
    elif applicable_required:
        disposition = "supported_feasible_opportunity"
    elif nonapplicable:
        disposition = "supported_not_applicable"
    else:
        disposition = "not_evaluated"
    return RecoveryFeasibilityAggregate(
        disposition, coverage.evaluation_scope_id, coverage,
        applicable_required_finding_ids=tuple(item.finding_id for item in applicable_required),
        established_infeasibility_finding_ids=tuple(item.finding_id for item in infeasible),
        material_unresolved_finding_ids=tuple(item.finding_id for item in unresolved),
        nonessential_uncertainty_finding_ids=tuple(item.finding_id for item in nonessential),
        supported_developmental_concern_finding_ids=tuple(item.finding_id for item in concerns),
        preference_or_advisory_limitation_ids=tuple(item.finding_id for item in preference_limits),
        supported_nonapplicability_finding_ids=tuple(item.finding_id for item in nonapplicable),
        unevaluated_requirement_ids=tuple(sorted(unevaluated | {item.requirement_id for item in unevaluated_findings if item.requirement_id})),
        limitations=tuple(limitations),
    )


@dataclass(frozen=True)
class RecoveryFeasibility:
    """Immutable E.A container; it is not an acceptance or prescription result."""

    selected_candidate_id: str
    prescription_fingerprint: str
    coverage: RecoveryFeasibilityCoverage
    findings: tuple[RecoveryFeasibilityFinding, ...]
    aggregate: RecoveryFeasibilityAggregate
    structural_validation: Mapping[str, Any] = field(default_factory=dict)
    conservation_evidence: Mapping[str, Any] = field(default_factory=dict)
    materialization_evidence: Mapping[str, Any] = field(default_factory=dict)
    r6_evidence: Mapping[str, Any] = field(default_factory=dict)
    reconciliation_handoff: RecoveryReconciliationHandoff | None = None
    version: str = RECOVERY_FEASIBILITY_VERSION
    diagnostic_only: bool = True

    def __post_init__(self) -> None:
        if not self.selected_candidate_id or not self.prescription_fingerprint:
            raise ValueError("recovery_feasibility_identity_required")
        ordered = tuple(sorted(self.findings, key=lambda item: item.finding_id))
        if len({item.finding_id for item in ordered}) != len(ordered):
            raise ValueError("recovery_feasibility_finding_identity_not_unique")
        if any(item.candidate_id != self.selected_candidate_id or item.prescription_fingerprint != self.prescription_fingerprint for item in ordered):
            raise ValueError("recovery_feasibility_finding_candidate_or_prescription_mismatch")
        if self.aggregate.coverage != self.coverage:
            raise ValueError("recovery_feasibility_aggregate_coverage_mismatch")
        object.__setattr__(self, "findings", ordered)
        for field_name in ("structural_validation", "conservation_evidence", "materialization_evidence", "r6_evidence"):
            object.__setattr__(self, field_name, _freeze(getattr(self, field_name)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version, "selected_candidate_id": self.selected_candidate_id,
            "prescription_fingerprint": self.prescription_fingerprint,
            "coverage": self.coverage.to_dict(), "findings": [item.to_dict() for item in self.findings],
            "aggregate": self.aggregate.to_dict(), "structural_validation": _thaw(self.structural_validation),
            "conservation_evidence": _thaw(self.conservation_evidence),
            "materialization_evidence": _thaw(self.materialization_evidence),
            "r6_evidence": _thaw(self.r6_evidence), "diagnostic_only": self.diagnostic_only,
            "acceptance_decision_created": False,
        }


@dataclass(frozen=True)
class SelectedCandidateEvaluationInput:
    """Immutable selected-candidate source bundle for E.B.

    This is intentionally supplied by a later orchestration seam.  It accepts
    existing typed R3/R4/R5/R6 and recovery artifacts and never executes them.
    Recovery dictionaries are retained as source evidence because their current
    public contracts are mapping-shaped; E.B does not reconstruct them from a
    public diagnostic response.
    """

    authorized_prescription: TrainingAllocation
    authorized_prescription_fingerprint: str
    selected_candidate_id: str
    selected_calendar: TrainingDayPlanResult
    materialization: MaterializedTrainingDayPlanResult | None
    r6_results: tuple[RowingQualityPlanResult, ...] = ()
    structural_validation: Mapping[str, Any] = field(default_factory=dict)
    conservation_validation: Mapping[str, Any] = field(default_factory=dict)
    dated_constraint_validation: Mapping[str, Any] = field(default_factory=dict)
    exposure_ledger: Mapping[str, Any] = field(default_factory=dict)
    recovery_demand: Mapping[str, Any] = field(default_factory=dict)
    recovery_intent: Mapping[str, Any] = field(default_factory=dict)
    protection_requirements: Mapping[str, Any] = field(default_factory=dict)
    dated_constraints: Mapping[str, Any] = field(default_factory=dict)
    complete_rest_accounting: CompleteRestPeriodAccounting | Mapping[str, Any] | None = None
    complete_rest_capacity_proof: CompleteRestCapacityProof | Mapping[str, Any] | None = None
    reconciliation_handoff: RecoveryReconciliationHandoff | Mapping[str, Any] | None = None
    search_evidence: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.authorized_prescription_fingerprint or not self.selected_candidate_id:
            raise ValueError("selected_candidate_evaluation_identity_required")
        object.__setattr__(self, "r6_results", tuple(self.r6_results))
        for field_name in ("structural_validation", "conservation_validation", "dated_constraint_validation",
                           "exposure_ledger", "recovery_demand", "recovery_intent", "protection_requirements",
                           "dated_constraints", "search_evidence"):
            object.__setattr__(self, field_name, _freeze(getattr(self, field_name)))


def _source_mapping(value: Any) -> Mapping[str, Any]:
    if value is None:
        return {}
    if hasattr(value, "to_dict"):
        return _freeze(value.to_dict())
    return value if isinstance(value, Mapping) else {}


def _allocation_segment_ids(value: TrainingAllocation) -> set[str]:
    return {f"r3:{item.start_date.isoformat()}:{item.end_date.isoformat()}" for item in value.segments}


def _finding(
    *, finding_id: str, source: SelectedCandidateEvaluationInput, relationship: str,
    requirement_id: str | None, authority: str, applicability: str, disposition: str,
    sufficiency: str, evidence: Iterable[str] = (), provenance: Iterable[str] = (),
    limitations: Iterable[str] = (), uncertainty: Iterable[str] = (), exposure_ids: Iterable[str] = (), component_ids: Iterable[str] = (),
    allocation_period_ids: Iterable[str] = (), affected_dates: Iterable[date] = (), downstream_owner: str | None = None,
    acceptance_requirement: str | None = None,
) -> RecoveryFeasibilityFinding:
    return RecoveryFeasibilityFinding(
        finding_id, source.selected_candidate_id, source.authorized_prescription_fingerprint,
        "selected_materialized_foundation", relationship, requirement_id, authority,
        applicability, disposition, sufficiency,
        affected_dates=tuple(affected_dates),
        exposure_ids=tuple(exposure_ids), component_ids=tuple(component_ids), allocation_period_ids=tuple(allocation_period_ids),
        evidence_references=tuple(evidence), provenance=tuple(provenance), limitations=tuple(limitations),
        uncertainty=tuple(uncertainty), downstream_owner=downstream_owner,
        acceptance_requirement=acceptance_requirement,
    )


def _selected_candidate_identity_matches(source: SelectedCandidateEvaluationInput) -> bool | None:
    placement = source.selected_calendar.preference_context.get("recovery_placement")
    if not isinstance(placement, Mapping):
        return None
    selected = placement.get("selected_candidate_id")
    return selected == source.selected_candidate_id if selected is not None else None


def _rest_findings(source: SelectedCandidateEvaluationInput) -> list[RecoveryFeasibilityFinding]:
    accounting = _source_mapping(source.complete_rest_accounting)
    proof = _source_mapping(source.complete_rest_capacity_proof)
    handoff = _source_mapping(source.reconciliation_handoff)
    accounting_by_period = {str(item.get("allocation_period_id")): item for item in accounting.get("periods", ()) if isinstance(item, Mapping)}
    handoff_by_period = {
        str(item.get("allocation_period_id")): item for item in handoff.get("records", ())
        if isinstance(item, Mapping) and item.get("allocation_period_id")
    }
    records: list[RecoveryFeasibilityFinding] = []
    for item in proof.get("periods", ()):
        if not isinstance(item, Mapping):
            continue
        period_id = str(item.get("allocation_period_id"))
        classification = str(item.get("classification"))
        handoff_record = handoff_by_period.get(period_id)
        handoff_id = str(handoff_record.get("problem_id")) if handoff_record and handoff_record.get("problem_id") else None
        evidence = (f"complete_rest_capacity_proof:{period_id}:{classification}", *(() if handoff_id is None else (f"reconciliation_handoff:{handoff_id}",)))
        basis = item.get("accounting_basis")
        limitations = tuple(str(value) for value in item.get("limitations", ())) + ((f"accounting_basis:{basis}",) if basis else ())
        if classification == "proven_aggregate_capacity_shortfall":
            records.append(_finding(
                finding_id=f"recovery-feasibility:rest-proof:{period_id}", source=source,
                relationship="complete_rest_mathematical_capacity", requirement_id=f"preference:flexible-rest:{period_id}",
                authority="preference", applicability="applicable", disposition="established_applicable_infeasibility",
                sufficiency="sufficient", evidence=evidence, provenance=("complete_rest_capacity_proof", *(() if handoff_id is None else ("recovery_reconciliation_handoff",))),
                limitations=(*limitations, "mathematical_shortfall_is_not_dose_action"),
                allocation_period_ids=(period_id,), downstream_owner="F5d_authorized_upstream_prescription_reconsideration",
            ))
        elif classification in {"unresolved_capacity_or_rest_preference_evidence", "insufficient_eligible_rest_dates"}:
            records.append(_finding(
                finding_id=f"recovery-feasibility:rest-proof:{period_id}", source=source,
                relationship="complete_rest_mathematical_capacity", requirement_id=f"preference:flexible-rest:{period_id}",
                authority="preference", applicability="applicable", disposition="material_unresolved_feasibility",
                sufficiency="insufficient", evidence=evidence, provenance=("complete_rest_capacity_proof", *(() if handoff_id is None else ("recovery_reconciliation_handoff",))),
                limitations=limitations, allocation_period_ids=(period_id,),
            ))
        elif classification == "supported_rest_preference_satisfied":
            records.append(_finding(
                finding_id=f"recovery-feasibility:rest-proof:{period_id}", source=source,
                relationship="complete_rest_mathematical_capacity", requirement_id=f"preference:flexible-rest:{period_id}",
                authority="preference", applicability="applicable", disposition="supported_feasible_opportunity",
                sufficiency="sufficient", evidence=evidence, provenance=("complete_rest_capacity_proof", *(() if handoff_id is None else ("recovery_reconciliation_handoff",))),
                limitations=limitations, allocation_period_ids=(period_id,),
            ))
    for period_id, item in accounting_by_period.items():
        if item.get("flexible_rest_applicability") != "unresolved_partial_calendar_week_remaining_obligation":
            continue
        records.append(_finding(
            finding_id=f"recovery-feasibility:partial-week:{period_id}", source=source,
            relationship="complete_rest_calendar_week_applicability", requirement_id=f"preference:flexible-rest:{period_id}",
            authority="preference", applicability="unknown", disposition="material_unresolved_feasibility",
            sufficiency="insufficient", evidence=(f"complete_rest_period_accounting:{period_id}",),
            provenance=("complete_rest_period_accounting",),
            limitations=("partial_calendar_week", "remaining_rest_obligation_unresolved", "not_prorated"),
            allocation_period_ids=(period_id,),
        ))
    return records


def _complete_rest_opportunity_findings(source: SelectedCandidateEvaluationInput) -> list[RecoveryFeasibilityFinding]:
    """Expose existing daily rest classifications without allocating rest anew.

    `CompleteRestPeriodAccounting` is the sole classifier of rest opportunity
    and `RecoveryDailyPlacementContext` remains the source for active exposure
    identity.  This adapter only gives that evidence stable E identities and
    preserves its fixed-versus-preference authority.
    """
    accounting = _source_mapping(source.complete_rest_accounting)
    daily_context = _source_mapping(source.search_evidence.get("daily_placement_context"))
    daily_by_date = {
        str(item.get("date")): item for item in daily_context.get("days", ())
        if isinstance(item, Mapping) and item.get("date")
    }
    findings: list[RecoveryFeasibilityFinding] = []
    for period in accounting.get("periods", ()):
        if not isinstance(period, Mapping):
            continue
        period_id = str(period.get("allocation_period_id"))
        planned = {str(value) for value in period.get("planned_complete_rest_dates", ())}
        configured = {
            str(value) for value in source.dated_constraints.get("planned_complete_rest_dates", ())
            if isinstance(value, str)
        }
        for record in period.get("date_classifications", ()):
            if not isinstance(record, Mapping) or not record.get("date"):
                continue
            current = str(record["date"])
            classification = str(record.get("classification"))
            daily = daily_by_date.get(current, {})
            fixed = classification in {"fixed_complete_rest", "fixed_rest_conflicts_with_physical_exposure"}
            requested = current in configured
            authority = "hard" if fixed else "preference" if requested else "advisory"
            requirement_id = (
                f"hard:fixed-complete-rest:{current}" if fixed else
                f"preference:planned-complete-rest:{period_id}:{current}" if requested else None
            )
            active_ids = tuple(str(item) for item in record.get("active_exposure_ids", daily.get("active_exposure_ids", ())))
            common = dict(
                finding_id=f"recovery-feasibility:rest-opportunity:{period_id}:{current}", source=source,
                relationship="complete_rest_daily_opportunity", requirement_id=requirement_id,
                authority=authority, evidence=(f"complete_rest_period_accounting:{period_id}:{current}",),
                provenance=("complete_rest_period_accounting", "recovery_daily_placement_context"),
                allocation_period_ids=(period_id,), exposure_ids=active_ids,
                affected_dates=(date.fromisoformat(current),),
            )
            if classification == "fixed_complete_rest":
                findings.append(_finding(**common, applicability="applicable", disposition="supported_feasible_opportunity", sufficiency="sufficient",
                                         limitations=("fixed_rest_evidence_not_flexible_rest_credit_without_existing_counting_contract",)))
            elif classification == "fixed_rest_conflicts_with_physical_exposure":
                findings.append(_finding(**common, applicability="applicable", disposition="established_applicable_infeasibility", sufficiency="sufficient",
                                         limitations=("physical_exposure_conflicts_with_existing_fixed_complete_rest",)))
            elif classification == "eligible_empty_available_date" and requested and current in planned:
                findings.append(_finding(**common, applicability="applicable", disposition="supported_feasible_opportunity", sufficiency="sufficient",
                                         limitations=("planned_complete_rest_opportunity_not_demonstrated_physiological_recovery",)))
            elif classification == "eligible_empty_available_date":
                findings.append(_finding(**common, applicability="applicable", disposition="not_evaluated", sufficiency="not_evaluated",
                                         limitations=("unallocated_date_does_not_establish_complete_rest_intent_or_recovery",)))
            elif classification == "authoritative_physical_occurrence_unknown_duration":
                findings.append(_finding(**common, applicability="unknown", disposition="material_unresolved_feasibility", sufficiency="insufficient",
                                         limitations=("known_physical_occurrence_excludes_complete_rest", "physical_duration_not_invented")))
            elif classification in {"active_recovery_is_physical_not_complete_rest", "easy_endurance_is_physical_not_complete_rest", "authoritative_physical_commitment", "unavailable_not_established_rest"}:
                findings.append(_finding(**common, applicability="not_applicable", disposition="supported_not_applicable", sufficiency="sufficient",
                                         limitations=("physical_training_or_unavailability_is_not_complete_rest", classification)))
            else:
                findings.append(_finding(**common, applicability="applicable", disposition="not_evaluated", sufficiency="not_evaluated",
                                         limitations=("daily_rest_opportunity_not_established", classification)))
    return findings


def _active_recovery_findings(source: SelectedCandidateEvaluationInput) -> list[RecoveryFeasibilityFinding]:
    """Characterize explicit recovery-oriented activity without inferring recovery.

    This is intentionally a purpose/evidence adapter.  It does not create an
    intensity threshold, a recovery interval, or a physiological clearance; any
    relevant demand concern remains the separately emitted protection finding.
    """
    daily_context = _source_mapping(source.search_evidence.get("daily_placement_context"))
    daily_by_date = {
        str(item.get("date")): item for item in daily_context.get("days", ())
        if isinstance(item, Mapping) and item.get("date")
    }
    intent = _source_mapping(source.recovery_intent)
    findings: list[RecoveryFeasibilityFinding] = []
    for exposure in source.recovery_demand.get("exposure_characteristics", ()):
        if not isinstance(exposure, Mapping) or exposure.get("active_demand_eligible") is not True:
            continue
        purpose = str(exposure.get("purpose") or "unknown")
        role = str(exposure.get("developmental_role") or "unknown")
        recovery_oriented = purpose == "recovery" or (role == "recovery" and purpose in {"mobility", "stability", "technical"})
        easy_developmental = purpose in {"easy_aerobic", "easy_endurance"}
        if not recovery_oriented and not easy_developmental:
            continue
        exposure_id = str(exposure.get("exposure_id") or "unknown-recovery-exposure")
        date_key = str(exposure.get("date") or "")
        daily = daily_by_date.get(date_key, {})
        unknown_duration = exposure.get("physical_duration_minutes") is None
        fixed_rest = bool(daily.get("fixed_complete_rest"))
        common = dict(
            finding_id=f"recovery-feasibility:active-recovery:{exposure_id}", source=source,
            relationship="explicit_recovery_oriented_activity_documentation", requirement_id=f"required:recovery-purpose:{exposure_id}",
            authority="advisory", evidence=(f"recovery_demand:{exposure_id}", f"recovery_daily_placement_context:{date_key}",
                                               *((f"recovery_intent:{intent.get('overall_intent')}",) if intent.get("overall_intent") else ())),
            provenance=("canonical_exposure_ledger", "recovery_demand_context", "recovery_daily_placement_context",
                        *(("recovery_intent",) if intent else ())),
            exposure_ids=(exposure_id,), component_ids=(exposure_id,),
        )
        if fixed_rest:
            findings.append(_finding(**{**common, "authority": "hard"}, applicability="applicable", disposition="established_applicable_infeasibility", sufficiency="sufficient",
                                     limitations=("physical_activity_does_not_satisfy_existing_fixed_complete_rest",)))
        elif recovery_oriented and unknown_duration:
            findings.append(_finding(**common, applicability="unknown", disposition="material_unresolved_feasibility", sufficiency="insufficient",
                                     limitations=("explicit_recovery_purpose_without_known_physical_demand_or_suitability", "physical_duration_not_invented")))
        elif recovery_oriented:
            findings.append(_finding(**common, applicability="applicable", disposition="supported_feasible_opportunity", sufficiency="sufficient",
                                     limitations=("documented_recovery_oriented_activity_only", "does_not_establish_actual_physiological_recovery", "does_not_establish_contextual_recovery_suitability",)))
            findings.append(_finding(
                finding_id=f"recovery-feasibility:active-recovery-suitability:{exposure_id}", source=source,
                relationship="active_recovery_contextual_suitability", requirement_id=f"required:active-recovery-suitability:{exposure_id}",
                authority="advisory", applicability="unknown", disposition="material_unresolved_feasibility", sufficiency="insufficient",
                evidence=common["evidence"], provenance=common["provenance"],
                exposure_ids=(exposure_id,), component_ids=(exposure_id,),
                limitations=("explicit_recovery_purpose_and_known_duration_do_not_establish_contextual_suitability",
                             "no_existing_active_recovery_suitability_contract",),
            ))
        else:
            findings.append(_finding(**common, applicability="not_applicable", disposition="supported_not_applicable", sufficiency="sufficient",
                                     limitations=("easy_intensity_or_aerobic_purpose_does_not_establish_active_recovery", "developmental_purpose_preserved")))
    return findings


def _continuous_cumulative_demand_findings(source: SelectedCandidateEvaluationInput) -> list[RecoveryFeasibilityFinding]:
    """Inventory continuous physical-demand evidence without calculating recovery.

    This records only adjacent *physical* exposure dates already represented by
    the canonical demand builder.  It keeps completed historical,
    authoritative, and selected prospective evidence in one dated context, but
    deliberately does not introduce an accumulation threshold, a reset rule,
    or a conclusion about physiological recovery.  One daily-pair record avoids
    an all-exposure-pairs matrix while retaining stable exposure identities.
    """
    by_date: dict[date, list[Mapping[str, Any]]] = {}
    daily_context = _source_mapping(source.search_evidence.get("daily_placement_context"))
    daily_by_date = {
        str(item.get("date")): item for item in daily_context.get("days", ())
        if isinstance(item, Mapping) and item.get("date")
    }
    protection = _source_mapping(source.protection_requirements)
    for exposure in source.recovery_demand.get("exposure_characteristics", ()):
        if not isinstance(exposure, Mapping) or exposure.get("active_demand_eligible") is not True:
            continue
        if not exposure.get("physical_category"):
            continue
        try:
            exposure_date = date.fromisoformat(str(exposure.get("date")))
        except (TypeError, ValueError):
            continue
        by_date.setdefault(exposure_date, []).append(exposure)

    segments = tuple(source.authorized_prescription.segments)

    def period_ids_for(day: date) -> tuple[str, ...]:
        return tuple(
            f"r3:{segment.start_date.isoformat()}:{segment.end_date.isoformat()}"
            for segment in segments if segment.start_date <= day <= segment.end_date
        )

    intent = _source_mapping(source.recovery_intent)
    findings: list[RecoveryFeasibilityFinding] = []
    for prior_day in sorted(by_date):
        current_day = prior_day.fromordinal(prior_day.toordinal() + 1)
        if current_day not in by_date:
            continue
        pair = tuple(by_date[prior_day]) + tuple(by_date[current_day])
        exposure_ids = tuple(sorted(str(item.get("exposure_id")) for item in pair if item.get("exposure_id")))
        component_ids = tuple(item.removeprefix("component:") for item in exposure_ids if item.startswith("component:"))
        pair_identities = {item.removeprefix("component:") for item in exposure_ids}
        unknown_dimensions = sorted({
            dimension
            for item in pair
            for dimension, characterization in _source_mapping(item.get("dimensions")).items()
            if _source_mapping(characterization).get("status") == "unknown"
        })
        relationship_id = f"{prior_day.isoformat()}:{current_day.isoformat()}"
        limitations = [
            "continuous_physical_exposure_evidence_does_not_establish_cumulative_recovery_conclusion",
            "complete_rest_or_active_recovery_is_not_an_automatic_accumulated_demand_reset",
            "no_existing_cumulative_demand_threshold_or_recovery_interval_contract",
        ]
        limitations.extend(f"continuous_demand_dimension_unknown:{dimension}" for dimension in unknown_dimensions)
        protection_evidence = tuple(
            f"protection_requirements:{item.get('rowing_exposure_id')}:{item.get('strength_exposure_id')}:{item.get('relationship')}"
            for item in protection.get("interaction_findings", ())
            if isinstance(item, Mapping)
            and {str(item.get("rowing_exposure_id") or "").removeprefix("component:"),
                 str(item.get("strength_exposure_id") or "").removeprefix("component:")}.issubset(pair_identities)
        )
        daily_evidence = tuple(
            f"recovery_daily_placement_context:{item.isoformat()}"
            for item in (prior_day, current_day) if item.isoformat() in daily_by_date
        )
        findings.append(_finding(
            finding_id=f"recovery-feasibility:continuous-cumulative-demand:{relationship_id}", source=source,
            relationship="continuous_cumulative_physical_demand_context",
            requirement_id=f"required:continuous-cumulative-demand:{relationship_id}", authority="advisory",
            applicability="applicable", disposition="material_unresolved_feasibility", sufficiency="insufficient",
            affected_dates=(prior_day, current_day), exposure_ids=exposure_ids, component_ids=component_ids,
            allocation_period_ids=(*period_ids_for(prior_day), *period_ids_for(current_day)),
            evidence=tuple(f"recovery_demand:{item}" for item in exposure_ids) + daily_evidence + protection_evidence +
                     ((f"recovery_intent:{intent.get('overall_intent')}",) if intent.get("overall_intent") else ()),
            provenance=("canonical_exposure_ledger", "recovery_demand_context", "recovery_daily_placement_context"),
            limitations=limitations,
            uncertainty=tuple(f"continuous_demand_dimension_unknown:{dimension}" for dimension in unknown_dimensions) or
                        ("continuous_demand_interpretation_not_established",),
        ))
    return findings


def _contextual_recovery_sequence_findings(
    source: SelectedCandidateEvaluationInput,
    rest_opportunities: Iterable[RecoveryFeasibilityFinding],
    active_recovery: Iterable[RecoveryFeasibilityFinding],
) -> list[RecoveryFeasibilityFinding]:
    """Retain bounded dated sequence context without modeling recovery kinetics."""
    by_date: dict[date, list[Mapping[str, Any]]] = {}
    for exposure in source.recovery_demand.get("exposure_characteristics", ()):
        if not isinstance(exposure, Mapping) or exposure.get("active_demand_eligible") is not True:
            continue
        if not exposure.get("physical_category"):
            continue
        try:
            exposure_date = date.fromisoformat(str(exposure.get("date")))
        except (TypeError, ValueError):
            continue
        by_date.setdefault(exposure_date, []).append(exposure)
    rest_by_date = {
        item.affected_dates[0]: item for item in rest_opportunities
        if item.relationship == "complete_rest_daily_opportunity" and item.affected_dates
    }
    recovery_ids = {
        exposure_id for item in active_recovery
        if item.relationship == "explicit_recovery_oriented_activity_documentation"
        for exposure_id in item.exposure_ids
    }
    daily_context = _source_mapping(source.search_evidence.get("daily_placement_context"))
    daily_by_date = {
        str(item.get("date")): item for item in daily_context.get("days", ())
        if isinstance(item, Mapping) and item.get("date")
    }
    segments = tuple(source.authorized_prescription.segments)

    def periods_for(days: Iterable[date]) -> tuple[str, ...]:
        return tuple(
            f"r3:{segment.start_date.isoformat()}:{segment.end_date.isoformat()}"
            for segment in segments for current in days
            if segment.start_date <= current <= segment.end_date
        )

    findings: list[RecoveryFeasibilityFinding] = []
    ordered_dates = sorted(by_date)
    for index, prior_day in enumerate(ordered_dates):
        for current_day in ordered_dates[index + 1:index + 3]:
            gap = (current_day - prior_day).days
            if gap not in {1, 2}:
                continue
            if gap == 2 and prior_day.fromordinal(prior_day.toordinal() + 1) in by_date:
                continue
            pair = tuple(by_date[prior_day]) + tuple(by_date[current_day])
            exposure_ids = tuple(sorted(str(item.get("exposure_id")) for item in pair if item.get("exposure_id")))
            component_ids = tuple(item.removeprefix("component:") for item in exposure_ids if item.startswith("component:"))
            limitations = [
                "sequence_context_does_not_establish_demand_persistence_magnitude_or_recovery_sufficiency",
                "no_existing_cumulative_demand_threshold_decay_or_recovery_interval_contract",
            ]
            uncertainty: list[str] = ["sequence_level_physiological_interpretation_not_established"]
            if any(item.get("physical_duration_minutes") is None for item in pair):
                limitations.append("physical_duration_not_invented")
                uncertainty.append("sequence_contains_unknown_physical_duration")
            if any(exposure_id in recovery_ids for exposure_id in exposure_ids):
                limitations.append("purposeful_active_recovery_remains_physical_exposure_not_automatic_reset")
            if any(str(item.get("purpose") or "") in {"easy_aerobic", "easy_endurance"} for item in pair):
                limitations.append("ordinary_easy_developmental_training_is_not_reclassified_as_recovery")
            affected = (prior_day, current_day)
            if gap == 2:
                intervening = prior_day.fromordinal(prior_day.toordinal() + 1)
                affected = (prior_day, intervening, current_day)
                rest = rest_by_date.get(intervening)
                if rest is not None and rest.disposition == "supported_feasible_opportunity":
                    limitations.append("intervening_supported_complete_rest_opportunity_not_demonstrated_physiological_recovery")
                else:
                    daily = daily_by_date.get(intervening.isoformat(), {})
                    if daily.get("known_physical_occurrence") or daily.get("active_exposure_ids"):
                        limitations.append("intervening_physical_evidence_does_not_establish_complete_rest")
                    else:
                        limitations.append("intervening_empty_or_unavailable_date_does_not_establish_rest_or_reset")
                    uncertainty.append("intervening_recovery_status_not_established")
            identity = f"{prior_day.isoformat()}:{current_day.isoformat()}"
            findings.append(_finding(
                finding_id=f"recovery-feasibility:contextual-recovery-sequence:{identity}", source=source,
                relationship="contextual_recovery_sequence_evidence",
                requirement_id=f"required:contextual-recovery-sequence:{identity}", authority="advisory",
                applicability="applicable", disposition="material_unresolved_feasibility", sufficiency="insufficient",
                affected_dates=affected, exposure_ids=exposure_ids, component_ids=component_ids,
                allocation_period_ids=periods_for(affected),
                evidence=tuple(f"recovery_demand:{item}" for item in exposure_ids) + tuple(
                    f"recovery_daily_placement_context:{item.isoformat()}" for item in affected
                    if item.isoformat() in daily_by_date
                ),
                provenance=("canonical_exposure_ledger", "recovery_demand_context", "recovery_daily_placement_context"),
                limitations=limitations, uncertainty=uncertainty,
            ))
    return findings


def _developmental_cycle_and_consolidation_findings(source: SelectedCandidateEvaluationInput) -> list[RecoveryFeasibilityFinding]:
    """Adapt established recovery-intent evidence without adding periodization policy."""
    intent = _source_mapping(source.recovery_intent)
    overall = str(intent.get("overall_intent") or "")
    if not overall:
        return []
    qualification = str(intent.get("evidence_qualification") or "intent_evidence_qualification_missing")
    common = dict(
        source=source, authority="advisory", applicability="applicable",
        evidence=(f"recovery_intent:{overall}",), provenance=("recovery_intent",),
    )
    findings: list[RecoveryFeasibilityFinding] = []
    if overall == "development_loading":
        findings.append(_finding(
            finding_id="recovery-feasibility:developmental-cycle:intent", relationship="developmental_accumulation_intent",
            requirement_id="required:developmental-cycle-intent", disposition="supported_feasible_opportunity", sufficiency="sufficient",
            limitations=("developmental_accumulation_intent_not_recovery_infeasibility", "does_not_establish_adaptation_or_readiness"),
            **common,
        ))
    elif "consolidation" in overall:
        findings.append(_finding(
            finding_id="recovery-feasibility:developmental-cycle:intent", relationship="overall_consolidation_intent",
            requirement_id="required:developmental-cycle-intent", disposition="supported_feasible_opportunity", sufficiency="sufficient",
            limitations=("planned_consolidation_not_demonstrated_recovery_or_adaptation", "does_not_establish_readiness_for_progression"),
            **common,
        ))
    cycle = _source_mapping(intent.get("cycle_context"))
    established = cycle.get("status") == "authoritative"
    findings.append(_finding(
        finding_id="recovery-feasibility:developmental-cycle:position", relationship="developmental_cycle_position",
        source=source,
        requirement_id="required:developmental-cycle-position", authority="advisory",
        applicability="applicable" if established else "unknown",
        disposition="supported_feasible_opportunity" if established else "material_unresolved_feasibility",
        sufficiency="sufficient" if established else "insufficient",
        evidence=("recovery_intent:cycle_context",), provenance=("recovery_intent",),
        limitations=("cycle_position_is_context_not_readiness",) if established else ("cycle_position_provisional_or_unknown", qualification),
    ))
    trajectories = tuple(item for item in intent.get("demand_trajectories", ()) if isinstance(item, Mapping))
    for trajectory in trajectories:
        if trajectory.get("trajectory") != "consolidate":
            continue
        dimension = str(trajectory.get("dimension") or "unspecified")
        findings.append(_finding(
            finding_id=f"recovery-feasibility:developmental-cycle:demand-specific:{dimension}",
            source=source,
            relationship="demand_specific_consolidation_intent", requirement_id=f"required:demand-specific-consolidation:{dimension}",
            authority="advisory", applicability="applicable", disposition="supported_feasible_opportunity", sufficiency="sufficient",
            evidence=(f"recovery_intent:demand_trajectory:{dimension}",), provenance=("recovery_intent",),
            limitations=("demand_specific_consolidation_does_not_require_reduction_of_unrelated_dimensions", "intent_not_demonstrated_recovery"),
        ))
    if "consolidation" in overall:
        reference = _source_mapping(intent.get("comparable_reference_dose"))
        current_minutes = source.authorized_prescription.recommended_physical_minutes
        reference_minutes = reference.get("weekly_physical_minutes")
        comparable = reference.get("status") == "comparable_established_reference" and isinstance(reference_minutes, (int, float))
        reduced = comparable and current_minutes < reference_minutes
        findings.append(_finding(
            finding_id="recovery-feasibility:developmental-cycle:comparable-reduction",
            source=source,
            relationship="comparable_physical_dose_reduction_evidence", requirement_id="required:consolidation-comparable-reference",
            authority="advisory", applicability="applicable" if comparable else "unknown",
            disposition="supported_feasible_opportunity" if reduced else "material_unresolved_feasibility",
            sufficiency="sufficient" if reduced else "insufficient",
            evidence=("recovery_intent:comparable_reference_dose", "authorized_prescription:recommended_physical_minutes"),
            provenance=("recovery_intent", "training_allocation"),
            limitations=("supported_relative_physical_dose_reduction_not_consolidation_suitability",) if reduced else
                        ("comparable_reference_missing_or_no_supported_reduction", "does_not_establish_recovery_or_readiness"),
        ))
    return findings


def _competition_and_connected_episode_findings(source: SelectedCandidateEvaluationInput) -> list[RecoveryFeasibilityFinding]:
    """Expose existing competition evidence without recalculating its policy.

    OP-18 and OP-19 are deliberately advisory/shadow evidence here.  Existing
    sequence and dated-constraint owners remain the only source of an applied
    taper or post-event restriction; this adapter never turns their descriptive
    envelopes into a recovery clearance, readiness claim, or new gate.
    """
    intent = _source_mapping(source.recovery_intent)
    protection = _source_mapping(source.protection_requirements)
    demand = {
        str(item.get("exposure_id")): item
        for item in source.recovery_demand.get("exposure_characteristics", ())
        if isinstance(item, Mapping) and item.get("exposure_id")
    }
    findings: list[RecoveryFeasibilityFinding] = []
    for guidance in protection.get("race_shadow_guidance", ()):
        if not isinstance(guidance, Mapping):
            continue
        exposure_id = str(guidance.get("exposure_id") or "unknown-race")
        record = demand.get(exposure_id, {})
        try:
            affected = (date.fromisoformat(str(record.get("date"))),) if record.get("date") else ()
        except (TypeError, ValueError):
            affected = ()
        classification = str(guidance.get("classification") or guidance.get("status") or "unknown")
        classified = guidance.get("status") == "classified_shadow_only"
        findings.append(_finding(
            finding_id=f"recovery-feasibility:competition:race:{exposure_id}", source=source,
            relationship="competition_demand_and_existing_guard_context", requirement_id=None,
            authority="advisory", applicability="applicable" if classified else "unknown",
            disposition="supported_developmental_concern" if classified else "material_unresolved_feasibility",
            sufficiency="sufficient" if classified else "insufficient",
            evidence=(f"protection_requirements:race_shadow_guidance:{exposure_id}",
                      f"recovery_demand:{exposure_id}"),
            provenance=("canonical_exposure_ledger", "recovery_demand_context", "protection_requirements"),
            exposure_ids=(exposure_id,), component_ids=(exposure_id,), affected_dates=affected,
            limitations=(
                "race_priority_and_physical_demand_remain_separate",
                "op18_shadow_guidance_does_not_change_existing_enforcement",
                "competition_context_does_not_establish_readiness_or_recovery_clearance",
                f"competition_classification:{classification}",
            ),
            uncertainty=(() if classified else ("competition_event_demand_or_duration_insufficient",)),
        ))
        if record.get("physical_duration_minutes") is None:
            findings.append(_finding(
                finding_id=f"recovery-feasibility:competition:duration:{exposure_id}", source=source,
                relationship="competition_duration_dependent_suitability", requirement_id=None,
                authority="advisory", applicability="unknown", disposition="material_unresolved_feasibility",
                sufficiency="insufficient", evidence=(f"recovery_demand:{exposure_id}",),
                provenance=("canonical_exposure_ledger", "recovery_demand_context"),
                exposure_ids=(exposure_id,), component_ids=(exposure_id,), affected_dates=affected,
                limitations=("competition_occurrence_does_not_invent_physical_duration", "duration_dependent_suitability_unresolved"),
                uncertainty=("competition_physical_duration_unknown",),
            ))
    for context in protection.get("competition_context", ()):
        if not isinstance(context, Mapping):
            continue
        event_ids = tuple(str(item) for item in context.get("event_ids", ()) if item)
        dates: list[date] = []
        for event_id in event_ids:
            value = demand.get(event_id, {}).get("date")
            try:
                if value:
                    dates.append(date.fromisoformat(str(value)))
            except (TypeError, ValueError):
                pass
        context_id = str(context.get("context_id") or "competition-context")
        findings.append(_finding(
            finding_id=f"recovery-feasibility:competition:episode:{context_id}", source=source,
            relationship=str(context.get("kind") or "competition_context"), requirement_id=None,
            authority="advisory", applicability="applicable", disposition="not_evaluated", sufficiency="not_evaluated",
            evidence=(f"protection_requirements:competition_context:{context_id}",),
            provenance=("canonical_exposure_ledger", "protection_requirements"),
            exposure_ids=event_ids, component_ids=event_ids, affected_dates=dates,
            limitations=("connected_competition_event_load_not_duplicated", "no_stacked_recovery_or_taper",
                         "connected_episode_context_does_not_establish_recovery_suitability"),
        ))
    competition_context = _source_mapping(intent.get("competition_and_assessment_context"))
    if intent.get("overall_intent") == "taper" and competition_context.get("next_race_context_present") is True:
        findings.append(_finding(
            finding_id="recovery-feasibility:competition:taper-intent", source=source,
            relationship="competition_preparation_taper_intent", requirement_id=None,
            authority="advisory", applicability="applicable", disposition="not_evaluated", sufficiency="not_evaluated",
            evidence=("recovery_intent:competition_and_assessment_context",), provenance=("recovery_intent",),
            limitations=("taper_intent_is_advisory", "reduced_minutes_do_not_establish_readiness", "does_not_recalculate_taper_window"),
        ))
    for violation in source.dated_constraint_validation.get("hard_restriction_violations", ()):
        if not isinstance(violation, Mapping):
            continue
        code = str(violation.get("code") or violation.get("type") or "")
        if "race" not in code or "recover" not in code:
            continue
        value = violation.get("date")
        try:
            affected = (date.fromisoformat(str(value)),) if value else ()
        except (TypeError, ValueError):
            affected = ()
        findings.append(_finding(
            finding_id=f"recovery-feasibility:competition:applied-guard:{code}:{value or 'unknown-date'}", source=source,
            relationship="existing_post_competition_restriction", requirement_id=f"hard:existing-competition-guard:{code}",
            authority="hard", applicability="applicable", disposition="established_applicable_infeasibility", sufficiency="sufficient",
            evidence=(f"dated_constraint_validation:{code}",), provenance=("existing_dated_or_sequence_constraint",),
            affected_dates=affected, limitations=("existing_guard_preserved_without_recalculation", "guard_expiry_does_not_establish_recovery_clearance"),
        ))
    return findings


def _assessment_exposure_findings(source: SelectedCandidateEvaluationInput) -> list[RecoveryFeasibilityFinding]:
    """Adapt established assessment evidence without treating a result as training.

    The assessment ledger and protection builder own occurrence, protocol, and
    effort characterization.  This adapter deliberately does not derive a
    full session duration, test frequency, recovery interval, or readiness.
    """
    demand = {
        str(item.get("exposure_id")): item
        for item in source.recovery_demand.get("exposure_characteristics", ())
        if isinstance(item, Mapping) and item.get("exposure_id")
    }
    assessments = tuple(
        item for item in _source_mapping(source.protection_requirements).get("assessment_considerations", ())
        if isinstance(item, Mapping)
    )
    by_lineage: dict[str, list[Mapping[str, Any]]] = {}
    for item in assessments:
        exposure_id = str(item.get("exposure_id") or "unknown-assessment")
        lineage = str(demand.get(exposure_id, {}).get("source_lineage_id") or exposure_id)
        by_lineage.setdefault(lineage, []).append(item)
    findings: list[RecoveryFeasibilityFinding] = []
    for lineage, grouped in sorted(by_lineage.items()):
        if len(grouped) > 1:
            ids = tuple(sorted(str(item.get("exposure_id") or "unknown-assessment") for item in grouped))
            findings.append(_finding(
                finding_id=f"recovery-feasibility:assessment:shared-lineage:{lineage}", source=source,
                relationship="assessment_shared_lineage_identity", requirement_id=None, authority="advisory",
                applicability="unknown", disposition="material_unresolved_feasibility", sufficiency="insufficient",
                evidence=tuple(f"protection_requirements:assessment:{item}" for item in ids),
                provenance=("canonical_exposure_ledger", "protection_requirements"), exposure_ids=ids, component_ids=ids,
                limitations=("shared_assessment_lineage_does_not_duplicate_physical_workload", "assessment_identity_requires_source_resolution"),
                uncertainty=("assessment_shared_lineage_ambiguous",),
            ))
            continue
        item = grouped[0]
        exposure_id = str(item.get("exposure_id") or "unknown-assessment")
        record = demand.get(exposure_id, {})
        assessment = _source_mapping(record.get("assessment"))
        status = str(record.get("status") or "unknown")
        effort = str(item.get("effort_intent") or assessment.get("effort_intent") or "unspecified")
        protocol = item.get("protocol") or assessment.get("protocol")
        try:
            affected = (date.fromisoformat(str(record.get("date"))),) if record.get("date") else ()
        except (TypeError, ValueError):
            affected = ()
        common = dict(
            source=source, authority="advisory", exposure_ids=(exposure_id,), component_ids=(exposure_id,), affected_dates=affected,
            evidence=(f"recovery_demand:{exposure_id}", f"protection_requirements:assessment:{exposure_id}"),
            provenance=("canonical_exposure_ledger", "recovery_demand_context", "protection_requirements"),
        )
        if status == "planned_uncompleted":
            findings.append(_finding(
                finding_id=f"recovery-feasibility:assessment:{exposure_id}", relationship="planned_assessment_audit_record",
                requirement_id=None, applicability="not_applicable", disposition="supported_not_applicable", sufficiency="sufficient",
                limitations=("planned_uncompleted_assessment_is_audit_evidence_not_completed_physical_demand",), **common,
            ))
            continue
        if not assessment or not protocol or effort not in {"maximal", "submaximal"}:
            findings.append(_finding(
                finding_id=f"recovery-feasibility:assessment:{exposure_id}", relationship="assessment_protocol_effort_protection",
                requirement_id=None, applicability="unknown", disposition="material_unresolved_feasibility", sufficiency="insufficient",
                limitations=("assessment_protocol_or_effort_insufficient_for_scoped_protection_characterization",),
                uncertainty=("assessment_effort_or_protocol_unknown",), **common,
            ))
            continue
        findings.append(_finding(
            finding_id=f"recovery-feasibility:assessment:{exposure_id}", relationship="assessment_protocol_effort_protection",
            requirement_id=None, applicability="applicable", disposition="supported_developmental_concern", sufficiency="sufficient",
            limitations=("assessment_protocol_and_effort_are_not_full_recovery_suitability", "assessment_measurement_does_not_duplicate_physical_workload", f"assessment_effort:{effort}"),
            **common,
        ))
        if item.get("full_session_duration_status") == "unknown_not_invented" or record.get("physical_duration_minutes") is None:
            findings.append(_finding(
                finding_id=f"recovery-feasibility:assessment:duration:{exposure_id}", relationship="assessment_total_physical_session_duration",
                source=source, requirement_id=None, authority="advisory", applicability="unknown", disposition="material_unresolved_feasibility",
                sufficiency="insufficient", evidence=common["evidence"], provenance=common["provenance"],
                exposure_ids=(exposure_id,), component_ids=(exposure_id,), affected_dates=affected,
                limitations=("measured_assessment_work_is_not_full_session_physical_duration", "assessment_total_duration_not_invented"),
                uncertainty=("assessment_total_physical_duration_unknown",),
            ))
    return findings


def _interruption_and_restoration_findings(source: SelectedCandidateEvaluationInput) -> list[RecoveryFeasibilityFinding]:
    """Expose existing interruption/restoration context without making a return rule.

    ``RecoveryIntent`` retains the authoritative distinction between a
    documented interruption, sparse history, and health-return context.  E
    records that supplied context and comparable-dose evidence only; it never
    selects a restoration percentage, catch-up workload, or clearance.
    """
    intent = _source_mapping(source.recovery_intent)
    overall = str(intent.get("overall_intent") or "")
    qualification = str(intent.get("evidence_qualification") or "")
    progression = _source_mapping(intent.get("resumption_restoration_progression"))
    reference = _source_mapping(intent.get("comparable_reference_dose"))
    findings: list[RecoveryFeasibilityFinding] = []
    if overall == "restoration":
        findings.append(_finding(
            finding_id="recovery-feasibility:interruption:documented-restoration", source=source,
            relationship="documented_training_interruption_restoration_context", requirement_id=None,
            authority="advisory", applicability="applicable", disposition="supported_feasible_opportunity", sufficiency="sufficient",
            evidence=("recovery_intent:overall_intent", "recovery_intent:resumption_restoration_progression"), provenance=("recovery_intent",),
            limitations=("documented_interruption_is_not_inferred_from_missing_logs", "restoration_context_does_not_establish_readiness_or_health_clearance", str(progression.get("new_progression") or "new_progression_requires_separate_evidence_and_authority")),
        ))
        reference_minutes = reference.get("weekly_physical_minutes")
        comparable = reference.get("status") == "comparable_established_reference" and isinstance(reference_minutes, (int, float))
        reduced = comparable and source.authorized_prescription.recommended_physical_minutes < reference_minutes
        findings.append(_finding(
            finding_id="recovery-feasibility:interruption:comparative-restoration", source=source,
            relationship="comparative_restoration_prescription_evidence", requirement_id=None, authority="advisory",
            applicability="applicable" if comparable else "unknown",
            disposition="supported_feasible_opportunity" if reduced else "material_unresolved_feasibility",
            sufficiency="sufficient" if reduced else "insufficient",
            evidence=("recovery_intent:comparable_reference_dose", "authorized_prescription:recommended_physical_minutes"),
            provenance=("recovery_intent", "training_allocation"),
            limitations=("supported_relative_restoration_evidence_not_recovery_suitability_or_dose_authority",) if reduced else
                        ("previously_tolerated_comparable_reference_missing_or_no_supported_relative_reduction", "does_not_establish_readiness"),
        ))
    elif qualification == "health_context_requires_existing_restriction_pathway":
        findings.append(_finding(
            finding_id="recovery-feasibility:interruption:health-return-context", source=source,
            relationship="health_related_return_to_training_context", requirement_id=None, authority="advisory",
            applicability="unknown", disposition="material_unresolved_feasibility", sufficiency="insufficient",
            evidence=("recovery_intent:overall_intent",), provenance=("recovery_intent",),
            limitations=("health_return_authority_and_response_contract_required", "existing_hard_restrictions_remain_authoritative", "restriction_expiry_does_not_establish_clearance"),
        ))
    else:
        coverage = _source_mapping(source.recovery_demand.get("coverage"))
        if coverage.get("historical_observation_count") in {0, None}:
            findings.append(_finding(
                finding_id="recovery-feasibility:interruption:history-coverage", source=source,
                relationship="historical_activity_interruption_evidence", requirement_id=None, authority="advisory",
                applicability="unknown", disposition="material_unresolved_feasibility", sufficiency="insufficient",
                evidence=("recovery_demand:coverage",), provenance=("canonical_exposure_ledger", "recovery_demand_context"),
                limitations=("missing_or_incomplete_history_does_not_establish_inactivity_or_interruption",),
            ))
    for record in source.recovery_demand.get("exposure_characteristics", ()):
        if not isinstance(record, Mapping) or record.get("observation_kind") != "historical_uncompleted_prescription":
            continue
        exposure_id = str(record.get("exposure_id") or "unknown-uncompleted")
        findings.append(_finding(
            finding_id=f"recovery-feasibility:interruption:uncompleted:{exposure_id}", source=source,
            relationship="planned_uncompleted_training_audit", requirement_id=None, authority="advisory",
            applicability="not_applicable", disposition="supported_not_applicable", sufficiency="sufficient",
            evidence=(f"recovery_demand:{exposure_id}",), provenance=("canonical_exposure_ledger", "recovery_demand_context"),
            exposure_ids=(exposure_id,), component_ids=(exposure_id,),
            limitations=("planned_uncompleted_training_is_audit_evidence_not_completed_physical_demand", "no_catch_up_or_training_debt_obligation"),
        ))
    return findings


def _authoritative_exposure_findings(source: SelectedCandidateEvaluationInput) -> list[RecoveryFeasibilityFinding]:
    """Preserve, but do not reinterpret, authority evidence supplied by R4/E.A.

    E.B is not an authority resolver.  It records whether the canonical ledger
    presents stable authoritative lineage and flags ambiguous overlap rather
    than allowing the evaluator to count it as positive coverage.
    """
    ledger = source.exposure_ledger
    raw_records = ledger.get("exposures", ()) if isinstance(ledger, Mapping) else ()
    records = tuple(item for item in raw_records if isinstance(item, Mapping))
    authoritative = tuple(
        item for item in records
        if item.get("authority") == "authoritative" or item.get("status") == "authoritative_commitment"
    )
    if not authoritative:
        return []
    lineage: dict[str, list[Mapping[str, Any]]] = {}
    for item in records:
        key = item.get("source_lineage_id") or item.get("lineage_id")
        if key:
            lineage.setdefault(str(key), []).append(item)
    findings: list[RecoveryFeasibilityFinding] = []
    for item in authoritative:
        exposure_id = str(item.get("exposure_id") or item.get("id") or "unknown")
        lineage_id = str(item.get("source_lineage_id") or item.get("lineage_id") or exposure_id)
        related = lineage.get(lineage_id, [item])
        mixed_authority = any(
            other is not item
            and other.get("authority") != "authoritative"
            and other.get("status") != "authoritative_commitment"
            for other in related
        )
        unknown_duration = item.get("physical_duration_minutes", item.get("duration_minutes")) is None
        findings.append(_finding(
            finding_id=f"recovery-feasibility:authoritative-exposure:{exposure_id}", source=source,
            relationship="authoritative_exposure_lineage_preservation", requirement_id=None,
            authority="advisory", applicability="unknown" if mixed_authority or unknown_duration else "applicable",
            disposition="material_unresolved_feasibility" if mixed_authority or unknown_duration else "supported_feasible_opportunity",
            sufficiency="insufficient" if mixed_authority or unknown_duration else "sufficient",
            evidence=(f"exposure_ledger:{exposure_id}",), provenance=("canonical_exposure_ledger",),
            exposure_ids=(exposure_id,), component_ids=(str(item.get("component_id")),) if item.get("component_id") else (),
            limitations=("authoritative_and_prospective_lineage_overlap",) if mixed_authority else
                        ("authoritative_physical_duration_unknown",) if unknown_duration else
                        ("authority_evidence_preserved_without_reinterpretation",),
        ))
    return findings


def _contextual_protection_findings(source: SelectedCandidateEvaluationInput) -> list[RecoveryFeasibilityFinding]:
    """Translate existing post-materialization protection evidence, without policy expansion."""
    protection = source.protection_requirements
    interactions = protection.get("interaction_findings", ()) if isinstance(protection, Mapping) else ()
    developmental = protection.get("developmental_considerations", ()) if isinstance(protection, Mapping) else ()
    combined = protection.get("combined_training_context", {}) if isinstance(protection, Mapping) else {}
    findings: list[RecoveryFeasibilityFinding] = []
    for consideration in developmental:
        if not isinstance(consideration, Mapping):
            continue
        if consideration.get("role") != "primary_developmental" or consideration.get("consideration") != "protect_key_developmental_stimulus":
            continue
        exposure_id = str(consideration.get("exposure_id") or "unknown-primary-exposure")
        findings.append(_finding(
            finding_id=f"recovery-feasibility:contextual:developmental:{exposure_id}:primary-stimulus-protection",
            source=source, relationship="primary_developmental_stimulus_protection", requirement_id=None,
            authority="advisory", applicability="applicable", disposition="supported_developmental_concern",
            sufficiency="sufficient", exposure_ids=(exposure_id,), component_ids=(exposure_id,),
            evidence=(f"protection_requirements:developmental:{exposure_id}",),
            provenance=("protection_requirements", "recovery_demand_context"),
            limitations=("developmental_role_protection_not_placement_suitability", "recovery_feasibility_not_established"),
        ))
    for interaction in interactions:
        if not isinstance(interaction, Mapping):
            continue
        row = str(interaction.get("rowing_exposure_id") or "unknown-row")
        strength = str(interaction.get("strength_exposure_id") or "unknown-strength")
        relation = str(interaction.get("relationship") or "contextual_relationship")
        status = str(interaction.get("status") or "unresolved_evidence")
        identifier = f"recovery-feasibility:contextual:{row}:{strength}:{relation}"
        common = dict(
            finding_id=identifier, source=source, relationship=relation, requirement_id=None,
            authority="advisory", component_ids=(row, strength),
            evidence=(f"protection_requirements:{row}:{strength}:{relation}",),
            provenance=("protection_requirements", "recovery_demand_context"),
        )
        if status == "supported_not_applicable" and interaction.get("applicability_evidence") == "selected_component_dates_differ":
            findings.append(_finding(**common, applicability="not_applicable", disposition="supported_not_applicable", sufficiency="sufficient",
                                     limitations=("same_day_relationship_removed_not_between_day_recovery_clearance",)))
        elif status == "conditional_compatibility":
            findings.append(_finding(**common, applicability="applicable", disposition="supported_feasible_opportunity", sufficiency="sufficient",
                                     limitations=("conditional_compatibility_not_execution_suitability_or_recovery_clearance", "within_day_timing_unknown")))
        elif status in {"protect_key_stimulus_and_review_order", "protect_key_stimulus_and_review_separation", "contextual_review"}:
            # Established protection evidence expresses a concern and review
            # need, not a violated hard/required feasibility condition.
            findings.append(_finding(**common, applicability="applicable", disposition="supported_developmental_concern", sufficiency="sufficient",
                                     limitations=("supported_developmental_protection_concern_not_established_infeasibility", "within_day_timing_unknown"),
                                     uncertainty=("execution_suitability_not_established",)))
        else:
            findings.append(_finding(**common, applicability="unknown", disposition="material_unresolved_feasibility", sufficiency="insufficient",
                                     limitations=("contextual_demand_or_suitability_evidence_insufficient", "within_day_timing_unknown")))
    authorization = combined.get("demanding_double_authorization") if isinstance(combined, Mapping) else None
    if authorization in {"authorized", "prohibited", "unknown"}:
        disposition = "supported_feasible_opportunity" if authorization == "authorized" else "established_applicable_infeasibility" if authorization == "prohibited" else "material_unresolved_feasibility"
        findings.append(_finding(
            finding_id="recovery-feasibility:contextual:demanding-double-authorization", source=source,
            relationship="demanding_double_authorization", requirement_id="required:demanding-double-authorization",
            authority="required", applicability="applicable" if authorization != "unknown" else "unknown",
            disposition=disposition, sufficiency="sufficient" if authorization != "unknown" else "insufficient",
            evidence=("protection_requirements:combined_training_context",), provenance=("dated_constraints", "protection_requirements"),
            limitations=("authorization_does_not_establish_compatibility_or_suitability", "within_day_timing_unknown"),
            acceptance_requirement="required_demanding_double_authorization",
        ))
    return findings


def _has_matching_contextual_evidence(
    *,
    row_component_id: str,
    strength_component_id: str,
    relationship: str,
    findings: Iterable[RecoveryFeasibilityFinding],
) -> bool:
    """Match ledger exposure identifiers back to selected-component identities."""
    expected = {row_component_id, strength_component_id}
    return any(
        finding.relationship == relationship
        and expected.issubset({component_id.removeprefix("component:") for component_id in finding.component_ids})
        for finding in findings
    )


def _expected_same_day_relationship_findings(source: SelectedCandidateEvaluationInput, emitted: Iterable[RecoveryFeasibilityFinding]) -> list[RecoveryFeasibilityFinding]:
    """Declare selected-calendar same-day rowing/strength relationships first.

    This deliberately small inventory is independent of ProtectionRequirements:
    absent contextual output therefore cannot silently erase an applicable
    selected-calendar relationship.  It is not a universal all-pairs model.
    """
    evidence_ids = {item.finding_id for item in emitted}
    records: list[RecoveryFeasibilityFinding] = []
    for day in source.selected_calendar.days:
        rows = [item for item in day.components if getattr(item.physical_category, "value", item.physical_category) == "rowing_specific"]
        strengths = [item for item in day.components if getattr(item.physical_category, "value", item.physical_category) == "strength"]
        for row in rows:
            for strength in strengths:
                identifier = f"recovery-feasibility:expected-contextual:{row.component_id}:{strength.component_id}:same-day"
                matched = _has_matching_contextual_evidence(
                    row_component_id=row.component_id,
                    strength_component_id=strength.component_id,
                    relationship="same_day_combined_training",
                    findings=emitted,
                )
                if not matched:
                    records.append(_finding(
                        finding_id=identifier, source=source, relationship="same_day_combined_training",
                        requirement_id=f"required:contextual:{row.component_id}:{strength.component_id}:same-day",
                        authority="required", applicability="applicable", disposition="not_evaluated",
                        sufficiency="not_evaluated", component_ids=(row.component_id, strength.component_id),
                        evidence=(f"selected_calendar:{day.date.isoformat()}",), provenance=("training_days",),
                        limitations=("expected_relationship_has_no_matching_selected_candidate_protection_evidence",),
                    ))
    # Reuse the same bounded applicability adopted by ProtectionRequirements:
    # adjacent quality/peak-power rowing or explosive strength.  This preserves
    # continuity across allocation periods without creating an all-pairs model.
    components = tuple(source.selected_calendar.components)
    for row in components:
        if getattr(row.physical_category, "value", row.physical_category) != "rowing_specific":
            continue
        row_day = next((day.date for day in source.selected_calendar.days if row in day.components), None)
        for strength in components:
            if getattr(strength.physical_category, "value", strength.physical_category) != "strength":
                continue
            strength_day = next((day.date for day in source.selected_calendar.days if strength in day.components), None)
            if row_day is None or strength_day is None or abs((row_day - strength_day).days) != 1:
                continue
            band = str(getattr(row, "physiological_band", "") or "").upper()
            purpose = str(getattr(strength, "purpose", "") or "").lower()
            if band not in {"AT", "TR", "AN", "PP"} and "explosive" not in purpose:
                continue
            matched = _has_matching_contextual_evidence(
                row_component_id=row.component_id,
                strength_component_id=strength.component_id,
                relationship="adjacent_existing_guard_context",
                findings=emitted,
            )
            if not matched:
                records.append(_finding(
                    finding_id=f"recovery-feasibility:expected-contextual:{row.component_id}:{strength.component_id}:adjacent",
                    source=source, relationship="adjacent_existing_guard_context",
                    requirement_id=f"required:contextual:{row.component_id}:{strength.component_id}:adjacent",
                    authority="required", applicability="applicable", disposition="not_evaluated", sufficiency="not_evaluated",
                    component_ids=(row.component_id, strength.component_id),
                    evidence=(f"selected_calendar:adjacent:{row_day.isoformat()}:{strength_day.isoformat()}",),
                    provenance=("training_days", "protection_requirements"),
                    limitations=("expected_adjacent_relationship_has_no_matching_selected_candidate_protection_evidence",),
                ))
    # Completed history remains active dated evidence.  Planned-but-uncompleted
    # history remains auditable in the ledger but cannot stand in for a
    # completed physical exposure in this selected-candidate relationship
    # inventory.
    historical_exposures = tuple(
        item for item in source.recovery_demand.get("exposure_characteristics", ())
        if isinstance(item, Mapping)
        and item.get("observation_kind") == "historical_observation"
        and item.get("active_demand_eligible") is True
        and item.get("status") == "completed_actual"
        and item.get("physical_category") == "strength"
    )
    for row in components:
        if getattr(row.physical_category, "value", row.physical_category) != "rowing_specific":
            continue
        row_day = next((day.date for day in source.selected_calendar.days if row in day.components), None)
        if row_day is None:
            continue
        band = str(getattr(row, "physiological_band", "") or "").upper()
        for strength in historical_exposures:
            strength_id = str(strength.get("exposure_id"))
            try:
                strength_day = date.fromisoformat(str(strength.get("date")))
            except (TypeError, ValueError):
                strength_day = None
            if strength_day is None or abs((row_day - strength_day).days) != 1:
                continue
            purpose = str(strength.get("strength_purpose_subtype") or strength.get("purpose") or "").lower()
            if band not in {"AT", "TR", "AN", "PP"} and "explosive" not in purpose:
                continue
            matched = _has_matching_contextual_evidence(
                row_component_id=row.component_id,
                strength_component_id=strength_id,
                relationship="adjacent_existing_guard_context",
                findings=emitted,
            )
            if not matched:
                records.append(_finding(
                    finding_id=f"recovery-feasibility:expected-contextual:{row.component_id}:{strength_id}:historical-adjacent",
                    source=source, relationship="adjacent_existing_guard_context",
                    requirement_id=f"required:contextual:{row.component_id}:{strength_id}:historical-adjacent",
                    authority="required", applicability="applicable", disposition="not_evaluated", sufficiency="not_evaluated",
                    component_ids=(row.component_id, strength_id),
                    evidence=(f"selected_calendar:historical-adjacent:{row_day.isoformat()}:{strength_day.isoformat()}",),
                    provenance=("training_exposure_ledger", "protection_requirements"),
                    limitations=("expected_historical_adjacent_relationship_has_no_matching_selected_candidate_protection_evidence",),
                ))
    authoritative_exposures = tuple(
        item for item in source.recovery_demand.get("exposure_characteristics", ())
        if isinstance(item, Mapping)
        and item.get("status") == "authoritative_commitment"
        and item.get("observation_kind") == "anticipated_prescribed_or_authoritative"
        and item.get("active_demand_eligible") is True
        and item.get("physical_category") == "strength"
    )
    for row in components:
        if getattr(row.physical_category, "value", row.physical_category) != "rowing_specific":
            continue
        row_day = next((day.date for day in source.selected_calendar.days if row in day.components), None)
        if row_day is None:
            continue
        band = str(getattr(row, "physiological_band", "") or "").upper()
        for strength in authoritative_exposures:
            strength_id = str(strength.get("exposure_id"))
            try:
                strength_day = date.fromisoformat(str(strength.get("date")))
            except (TypeError, ValueError):
                strength_day = None
            if strength_day is None or abs((row_day - strength_day).days) != 1:
                continue
            purpose = str(strength.get("strength_purpose_subtype") or strength.get("purpose") or "").lower()
            if band not in {"AT", "TR", "AN", "PP"} and "explosive" not in purpose:
                continue
            matched = _has_matching_contextual_evidence(
                row_component_id=row.component_id,
                strength_component_id=strength_id,
                relationship="adjacent_existing_guard_context",
                findings=emitted,
            )
            if not matched:
                records.append(_finding(
                    finding_id=f"recovery-feasibility:expected-contextual:{row.component_id}:{strength_id}:authoritative-adjacent",
                    source=source, relationship="adjacent_existing_guard_context",
                    requirement_id=f"required:contextual:{row.component_id}:{strength_id}:authoritative-adjacent",
                    authority="required", applicability="applicable", disposition="not_evaluated", sufficiency="not_evaluated",
                    component_ids=(row.component_id, strength_id),
                    evidence=(f"selected_calendar:authoritative-adjacent:{row_day.isoformat()}:{strength_day.isoformat()}",),
                    provenance=("canonical_exposure_ledger", "protection_requirements"),
                    limitations=("expected_authoritative_adjacent_relationship_has_no_matching_selected_candidate_protection_evidence",),
                ))
    return records


def build_recovery_feasibility_reconciliation_handoff(
    *, source: SelectedCandidateEvaluationInput,
    findings: Iterable[RecoveryFeasibilityFinding],
    aggregate: RecoveryFeasibilityAggregate,
) -> RecoveryReconciliationHandoff:
    """Associate E evidence with the existing diagnostic reconciliation handoff.

    This is a pure adapter.  It preserves D.B's problem identifiers and ownership,
    attaches E evidence to an existing semantic problem where one is already
    represented, and creates only the two already-governed records that lack an
    existing source record: missing *declared* required evaluation coverage and
    the established demanding-double authorization requirement.  Advisory findings
    remain in E's relationship evidence and do not become reconciliation requests.
    """
    existing = _source_mapping(source.reconciliation_handoff)
    records = {
        str(item.get("problem_id")): dict(item)
        for item in existing.get("records", ())
        if isinstance(item, Mapping) and item.get("problem_id")
    }
    original_id = str(existing.get("original_candidate_id") or source.selected_candidate_id)
    selected_id = str(existing.get("selected_candidate_id") or source.selected_candidate_id)

    def associate(problem_id: str, finding: RecoveryFeasibilityFinding) -> None:
        record = records[problem_id]
        record["recovery_feasibility_finding_ids"] = _ordered(
            (*record.get("recovery_feasibility_finding_ids", ()), finding.finding_id)
        )
        record["recovery_feasibility_dispositions"] = _ordered(
            (*record.get("recovery_feasibility_dispositions", ()), finding.disposition)
        )
        record["recovery_feasibility_evidence_references"] = _ordered(
            (*record.get("recovery_feasibility_evidence_references", ()), *finding.evidence_references)
        )

    def add_existing_governed_record(
        *, problem_id: str, classification: str, finding: RecoveryFeasibilityFinding,
        materiality: str, downstream_owner: str = "unresolved_owner",
    ) -> None:
        records.setdefault(problem_id, {
            "problem_id": problem_id,
            "classification": classification,
            "materiality": materiality,
            "applicability": "selected_candidate_evidence",
            "original_candidate_id": original_id,
            "selected_candidate_id": selected_id,
            "allocation_period_id": finding.allocation_period_ids[0] if len(finding.allocation_period_ids) == 1 else None,
            "finding_ids": (),
            "provenance": finding.provenance,
            "limitations": finding.limitations,
            "downstream_owner": downstream_owner,
            "acceptance_requirement": finding.acceptance_requirement,
            "required_review_scope": (
                "existing_prescription_acceptance_authority"
                if finding.acceptance_requirement else "diagnostic_reconciliation_only"
            ),
            "authority_status": "diagnostic_only_reconciliation_not_started",
        })
        associate(problem_id, finding)

    ordered = tuple(sorted(findings, key=lambda item: item.finding_id))
    for finding in ordered:
        referenced = next((value.removeprefix("reconciliation_handoff:") for value in finding.evidence_references
                           if value.startswith("reconciliation_handoff:") and value.removeprefix("reconciliation_handoff:") in records), None)
        if referenced:
            associate(referenced, finding)
            continue
        if finding.relationship == "r4_bounded_search_context":
            problem_id = "recovery_reconciliation:bounded_search"
            if problem_id in records:
                associate(problem_id, finding)
            continue
        if (finding.acceptance_requirement == "required_demanding_double_authorization"
                and finding.disposition == "material_unresolved_feasibility"):
            matches = [problem_id for problem_id, record in records.items()
                       if record.get("acceptance_requirement") == finding.acceptance_requirement]
            problem_id = matches[0] if len(matches) == 1 else f"recovery_reconciliation:material:{finding.finding_id}"
            add_existing_governed_record(
                problem_id=problem_id, classification="material_unresolved_evidence", finding=finding,
                materiality="material",
            )

    for requirement_id in aggregate.unevaluated_requirement_ids:
        matching = next((item for item in ordered if item.requirement_id == requirement_id), None)
        if matching is None:
            continue
        problem_id = f"recovery_reconciliation:coverage:{requirement_id}"
        add_existing_governed_record(
            problem_id=problem_id, classification="material_unresolved_evidence", finding=matching,
            materiality="material",
        )
        records[problem_id]["limitations"] = _ordered((*records[problem_id].get("limitations", ()),
                                                        "declared_evaluation_coverage_missing_not_physiological_requirement"))

    return RecoveryReconciliationHandoff(
        original_id, selected_id, tuple(records[key] for key in sorted(records)),
    )


def evaluate_selected_candidate_recovery_feasibility(
    source: SelectedCandidateEvaluationInput,
) -> RecoveryFeasibility:
    """Evaluate only E.B's established selected-candidate foundation.

    Contextual/multidimensional recovery relationships are deliberately declared
    unevaluated.  The returned aggregate therefore cannot claim comprehensive
    recovery feasibility.
    """
    findings: list[RecoveryFeasibilityFinding] = []
    required = {
        "required:selected-candidate-identity", "required:structural-validation",
        "required:prescription-conservation", "required:materialization-completeness",
        "required:dated-hard-constraints",
    }
    selected_match = _selected_candidate_identity_matches(source)
    candidate_components = {item.component_id: item for item in source.selected_calendar.components}
    if selected_match is True:
        findings.append(_finding(
            finding_id="recovery-feasibility:selected-candidate-identity", source=source,
            relationship="selected_r4_candidate_identity", requirement_id="required:selected-candidate-identity",
            authority="required", applicability="applicable", disposition="supported_feasible_opportunity",
            sufficiency="sufficient", evidence=("r4:recovery_placement:selected_candidate_id",),
            provenance=("training_days",), component_ids=tuple(candidate_components),
        ))
    else:
        findings.append(_finding(
            finding_id="recovery-feasibility:selected-candidate-identity", source=source,
            relationship="selected_r4_candidate_identity", requirement_id="required:selected-candidate-identity",
            authority="required", applicability="applicable" if selected_match is False else "unknown",
            disposition="not_evaluated" if selected_match is None else "material_unresolved_feasibility",
            sufficiency="not_evaluated" if selected_match is None else "insufficient",
            evidence=("r4:recovery_placement:selected_candidate_id",), provenance=("training_days",),
            limitations=("selected_candidate_identity_missing_or_mismatched",),
        ))
    structural = source.structural_validation
    structural_passed = structural.get("passed") if isinstance(structural.get("passed"), bool) else None
    if structural_passed is True:
        findings.append(_finding(
            finding_id="recovery-feasibility:structural-validation", source=source,
            relationship="selected_candidate_structural_validation", requirement_id="required:structural-validation",
            authority="required", applicability="applicable", disposition="supported_feasible_opportunity",
            sufficiency="sufficient", evidence=("structural_validation",), provenance=("existing_r4_r5_structural_validation",),
        ))
    elif structural_passed is False:
        findings.append(_finding(
            finding_id="recovery-feasibility:structural-validation", source=source,
            relationship="selected_candidate_structural_validation", requirement_id="required:structural-validation",
            authority="required", applicability="applicable", disposition="established_applicable_infeasibility",
            sufficiency="sufficient", evidence=("structural_validation",), provenance=("existing_r4_r5_structural_validation",),
        ))
    else:
        findings.append(_finding(
            finding_id="recovery-feasibility:structural-validation", source=source,
            relationship="selected_candidate_structural_validation", requirement_id="required:structural-validation",
            authority="required", applicability="unknown", disposition="not_evaluated",
            sufficiency="not_evaluated", evidence=("structural_validation",),
            limitations=("structural_validation_evidence_missing",),
        ))
    conservation = source.conservation_validation
    conserved = conservation.get("passed") if isinstance(conservation.get("passed"), bool) else None
    if conserved is True:
        disposition, sufficiency = "supported_feasible_opportunity", "sufficient"
    elif conserved is False:
        disposition, sufficiency = "established_applicable_infeasibility", "sufficient"
    else:
        disposition, sufficiency = "not_evaluated", "not_evaluated"
    findings.append(_finding(
        finding_id="recovery-feasibility:prescription-conservation", source=source,
        relationship="authorized_prescription_conservation", requirement_id="required:prescription-conservation",
        authority="required", applicability="applicable" if conserved is not None else "unknown",
        disposition=disposition, sufficiency=sufficiency, evidence=("conservation_validation",),
        provenance=("existing_r2_r5_conservation",),
        limitations=() if conserved is not None else ("conservation_evidence_missing",),
    ))
    materialized_ids: set[str] = set()
    materialized_ok = None
    if source.materialization is not None:
        materialized_ids = {item.component_id for item in source.materialization.results if item.success}
        materialized_ok = source.materialization.success and materialized_ids == set(candidate_components)
    findings.append(_finding(
        finding_id="recovery-feasibility:materialization-completeness", source=source,
        relationship="selected_candidate_materialization", requirement_id="required:materialization-completeness",
        authority="required", applicability="applicable" if materialized_ok is not None else "unknown",
        disposition="supported_feasible_opportunity" if materialized_ok is True else "established_applicable_infeasibility" if materialized_ok is False else "not_evaluated",
        sufficiency="sufficient" if materialized_ok is not None else "not_evaluated",
        evidence=("r5:materialized_component_ids",), provenance=("materialization_v3",),
        component_ids=tuple(sorted(materialized_ids)),
        limitations=() if materialized_ok is not None else ("materialization_evidence_missing",),
    ))
    constraint = source.dated_constraint_validation
    known = constraint.get("known_feasible") if isinstance(constraint.get("known_feasible"), bool) else None
    hard = tuple(constraint.get("hard_restriction_violations", ()))
    findings.append(_finding(
        finding_id="recovery-feasibility:dated-hard-constraints", source=source,
        relationship="selected_candidate_dated_hard_constraints", requirement_id="required:dated-hard-constraints",
        authority="hard", applicability="applicable" if known is not None else "unknown",
        disposition="supported_feasible_opportunity" if known is True else "established_applicable_infeasibility" if hard else "material_unresolved_feasibility" if known is None and constraint else "not_evaluated",
        sufficiency="sufficient" if known is not None else "insufficient" if constraint else "not_evaluated",
        evidence=("dated_constraint_validation",), provenance=("evaluate_controlled_dated_constraints",),
        limitations=() if known is not None else ("dated_constraint_validation_not_established",),
    ))
    allocation_periods = _allocation_segment_ids(source.authorized_prescription)
    for result in source.r6_results:
        period_id = result.plan.allocation_segment_id if result.plan is not None else result.infeasibilities[0].allocation_segment_id
        requirement_id = f"required:r6-quality-envelope:{period_id}"
        required.add(requirement_id)
        matching = period_id in allocation_periods
        findings.append(_finding(
            finding_id=f"recovery-feasibility:r6:{period_id}", source=source,
            relationship="r6_rowing_quality_composition_envelope", requirement_id=requirement_id,
            authority="required", applicability="applicable" if matching else "unknown",
            disposition="supported_feasible_opportunity" if matching and result.success else "established_applicable_infeasibility" if matching else "material_unresolved_feasibility",
            sufficiency="sufficient" if matching else "insufficient",
            evidence=(f"r6:{period_id}",), provenance=("rowing_quality_v3",), allocation_period_ids=(period_id,),
            limitations=("r6_scope_is_quality_composition_envelope_not_comprehensive_recovery_feasibility",),
        ))
    findings.extend(_rest_findings(source))
    rest_opportunities = _complete_rest_opportunity_findings(source)
    findings.extend(rest_opportunities)
    required.update(item.requirement_id for item in rest_opportunities if item.requirement_id)
    active_recovery = _active_recovery_findings(source)
    findings.extend(active_recovery)
    required.update(item.requirement_id for item in active_recovery if item.requirement_id)
    continuous_demand = _continuous_cumulative_demand_findings(source)
    findings.extend(continuous_demand)
    required.update(item.requirement_id for item in continuous_demand if item.requirement_id)
    sequence_context = _contextual_recovery_sequence_findings(source, rest_opportunities, active_recovery)
    findings.extend(sequence_context)
    required.update(item.requirement_id for item in sequence_context if item.requirement_id)
    developmental_cycle = _developmental_cycle_and_consolidation_findings(source)
    findings.extend(developmental_cycle)
    required.update(item.requirement_id for item in developmental_cycle if item.requirement_id)
    competition_context = _competition_and_connected_episode_findings(source)
    findings.extend(competition_context)
    required.update(item.requirement_id for item in competition_context if item.requirement_id)
    assessment_context = _assessment_exposure_findings(source)
    findings.extend(assessment_context)
    required.update(item.requirement_id for item in assessment_context if item.requirement_id)
    interruption_context = _interruption_and_restoration_findings(source)
    findings.extend(interruption_context)
    required.update(item.requirement_id for item in interruption_context if item.requirement_id)
    findings.extend(_authoritative_exposure_findings(source))
    contextual_findings = _contextual_protection_findings(source)
    findings.extend(contextual_findings)
    required.update(item.requirement_id for item in contextual_findings if item.requirement_id)
    expected_contextual = _expected_same_day_relationship_findings(source, contextual_findings)
    findings.extend(expected_contextual)
    required.update(item.requirement_id for item in expected_contextual if item.requirement_id)
    if source.search_evidence.get("termination") == "evaluation_cap":
        findings.append(_finding(
            finding_id="recovery-feasibility:bounded-search", source=source,
            relationship="r4_bounded_search_context", requirement_id=None, authority="advisory",
            applicability="unknown", disposition="nonessential_uncertainty", sufficiency="insufficient",
            evidence=("recovery_placement_search",), provenance=("training_days",),
            limitations=("bounded_search_not_global_optimum", "not_infeasibility_proof"),
        ))
    # E.C now declares concrete relationship coverage above.  Do not retain the
    # former blanket E.B sentinel: it would make a bounded, fully evaluated
    # declared scope permanently incomplete while adding no relationship-level
    # evidence.  This remains a scoped aggregate, not comprehensive recovery
    # clearance, acceptance, or an upstream prescription decision.
    evaluated_requirement_ids = {
        item.requirement_id for item in findings
        if item.requirement_id in required and item.disposition != "not_evaluated"
    }
    coverage = RecoveryFeasibilityCoverage(
        "selected_materialized_foundation", tuple(required),
        tuple(evaluated_requirement_ids),
        coverage_complete=evaluated_requirement_ids == required,
        structural_validation="passed" if structural_passed is True else "failed" if structural_passed is False else "unknown",
    )
    aggregate = aggregate_recovery_feasibility(findings=findings, coverage=coverage)
    reconciliation_handoff = build_recovery_feasibility_reconciliation_handoff(
        source=source, findings=findings, aggregate=aggregate,
    )
    return RecoveryFeasibility(
        source.selected_candidate_id, source.authorized_prescription_fingerprint, coverage, tuple(findings), aggregate,
        structural_validation=source.structural_validation,
        conservation_evidence=source.conservation_validation,
        materialization_evidence={"present": source.materialization is not None, "complete_component_ids": sorted(materialized_ids)},
        r6_evidence={"result_count": len(source.r6_results), "scope": "rowing_quality_composition_envelope"},
        reconciliation_handoff=reconciliation_handoff,
    )
