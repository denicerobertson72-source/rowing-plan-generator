"""R4 component-aware physical calendar foundation.

This is deliberately a small, deterministic placement layer.  It consumes the
authoritative R3 allocation exactly; it neither selects catalog workouts nor
rowing intensity composition.  It resolves an athlete-approved general-aerobic
modality because that decision needs the dated placement context, not another
physical-dose allocation.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from hashlib import sha256
from itertools import combinations
from time import perf_counter
from types import MappingProxyType
from typing import Any, Iterable, Mapping

from .planning_domain import (
    ComponentAuthority,
    GeneralAerobicModalityCapability,
    PhysicalCategory,
    RaceEvent,
    TrainingAllocation,
    TrainingAllocationSegment,
    TrainingComponent,
    TrainingComponentPurpose,
    TrainingDay,
    TrainingDayDiagnostic,
    TrainingDayInfeasibility,
    TrainingDayPlanResult,
    TrainingDayState,
    PhysiologicalCredit,
    PhysiologicalState,
    ProjectedSequenceItem,
    ProjectedSequenceState,
    SequenceEligibility,
    TrainingNeed,
    TrainingModality,
    TrainingRole,
    CurrentTrainingState,
    QualityRequirementPriority,
    RowingQualityPlan,
    RowingQualityRequirement,
    SUPPLEMENTAL_GENERAL_AEROBIC_MINIMUM_MINUTES,
    SUPPLEMENTAL_GENERAL_AEROBIC_PREFERRED_MINUTES,
)
from .materialization_v3 import (
    MaterializationContext, preflight_quality_duration_v3,
    preflight_rowing_duration_v3,
)
from .planning_normalization import NormalizedPlanningContext
from .protection_requirements import build_protection_requirements
from .recovery_demand import build_recovery_demand_context
from .sequence_constraints import evaluate_sequence_constraint
from .training_exposure_ledger import project_prospective_candidate_exposure_ledger
from .training_policy import DEFAULT_TRAINING_POLICY, TrainingPolicy


@dataclass(frozen=True)
class OperationalSequenceContext:
    """The existing continuous policy context made available to R4.

    R4 does not create a second recovery policy.  It receives the same
    normalized completed-history state used by the replacement spine and keeps
    a separate immutable projected state for authoritative and accepted
    generated future exposures.
    """

    normalized_context: NormalizedPlanningContext
    physiological_state: PhysiologicalState
    policy: TrainingPolicy = DEFAULT_TRAINING_POLICY

    def __post_init__(self) -> None:
        if self.physiological_state.as_of_date != self.normalized_context.planning_date:
            raise ValueError("operational_sequence_context_planning_date_mismatch")


@dataclass(frozen=True)
class ContextualFinding:
    """Immutable, candidate-local evidence for D.B.2 comparison.

    It deliberately contains no score or selection decision.  Identity is
    semantic and date-free; candidate dates and applicability are recomputed.
    """
    finding_id: str
    provenance: tuple[str, ...]
    component_lineage: tuple[str, ...]
    relationship: str
    affected_dates: tuple[date, ...]
    consideration: str
    applicability: str
    evidence_status: str
    materiality: str
    rationale: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.evidence_status not in {"supported_favorable", "supported_concern", "material_unknown", "nonessential_unknown", "supported_not_applicable", "not_evaluated", "missing_or_unmatched"}:
            raise ValueError("contextual_finding_evidence_status_invalid")
        object.__setattr__(self, "provenance", tuple(sorted(set(self.provenance))))
        object.__setattr__(self, "component_lineage", tuple(sorted(set(self.component_lineage))))
        object.__setattr__(self, "affected_dates", tuple(sorted(set(self.affected_dates))))
        object.__setattr__(self, "rationale", tuple(sorted(set(self.rationale))))

    def to_dict(self) -> dict[str, Any]:
        return {"finding_id": self.finding_id, "provenance": list(self.provenance), "component_lineage": list(self.component_lineage), "relationship": self.relationship, "affected_dates": [item.isoformat() for item in self.affected_dates], "consideration": self.consideration, "applicability": self.applicability, "evidence_status": self.evidence_status, "materiality": self.materiality, "rationale": list(self.rationale)}


_PROSPECTIVE_DEMAND_FIELDS = frozenset({"strength_familiar", "explosive_strength", "developmental_role", "strength_purpose_subtype", "relative_loading", "muscular_demand_qualification", "neuromuscular_demand_qualification", "evidence_provenance", "uncertainty"})
_DEMAND_VALUES = {
    "developmental_role": {"primary_developmental", "supporting_developmental", "maintenance", "technical", "recovery", "optional_supplemental", "unknown"},
    "relative_loading": {"unknown", "low", "moderate", "high"},
    "muscular_demand_qualification": {"known", "unknown", "not_applicable", "not_substantial_by_default"},
    "neuromuscular_demand_qualification": {"known", "unknown", "not_applicable"},
}
_STRENGTH_PURPOSE_SUBTYPES = {"unknown", "maintenance_strength", "mobility", "stability", "explosive_strength"}


def normalize_prospective_developmental_demand_evidence(value: Mapping[str, Any] | None, *, lineages: Iterable[str]) -> Mapping[str, Any]:
    """Validate, canonically order, and recursively freeze supplied evidence."""
    supplied = value or {}
    if not isinstance(supplied, Mapping): raise ValueError("prospective_developmental_demand_evidence_must_be_mapping")
    allowed = set(lineages)
    result = {}
    for lineage, raw in supplied.items():
        if lineage not in allowed: raise ValueError("prospective_developmental_demand_evidence_unmatched_lineage")
        if not isinstance(raw, Mapping): raise ValueError("prospective_developmental_demand_evidence_item_must_be_mapping")
        unknown = set(raw) - _PROSPECTIVE_DEMAND_FIELDS
        if unknown: raise ValueError("prospective_developmental_demand_evidence_field_unsupported")
        item = dict(raw)
        for key, values in _DEMAND_VALUES.items():
            if key in item and item[key] not in values: raise ValueError("prospective_developmental_demand_evidence_value_unsupported")
        if "strength_purpose_subtype" in item and item["strength_purpose_subtype"] not in _STRENGTH_PURPOSE_SUBTYPES:
            raise ValueError("prospective_developmental_demand_evidence_value_unsupported")
        for key in ("strength_familiar", "explosive_strength"):
            if key in item and not isinstance(item[key], bool): raise ValueError("prospective_developmental_demand_evidence_boolean_required")
        if item.get("strength_purpose_subtype") == "explosive_strength" and item.get("explosive_strength") is False:
            raise ValueError("prospective_developmental_demand_evidence_conflicting_descriptors")
        for key in ("evidence_provenance", "uncertainty"):
            if key in item and (not isinstance(item[key], (tuple, list)) or not all(isinstance(x, str) for x in item[key])): raise ValueError("prospective_developmental_demand_evidence_text_sequence_required")
            if key in item: item[key] = tuple(sorted(set(item[key])))
        result[str(lineage)] = MappingProxyType({key: item[key] for key in sorted(item)})
    return MappingProxyType({key: result[key] for key in sorted(result)})


@dataclass(frozen=True)
class RecoveryDailyPlacementContext:
    """Immutable, candidate-local daily accounting; it is not a rest proof."""
    candidate_id: str
    days: tuple[Mapping[str, Any], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "days", tuple(_freeze_daily_context_value(day) for day in self.days))

    def to_dict(self) -> dict[str, Any]:
        return {"candidate_id": self.candidate_id, "days": [dict(day) for day in self.days]}


def _freeze_daily_context_value(value: Any) -> Any:
    """Recursively freeze diagnostic context without changing its values."""
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze_daily_context_value(item) for key, item in value.items()})
    if isinstance(value, (tuple, list)):
        return tuple(_freeze_daily_context_value(item) for item in value)
    if isinstance(value, set):
        return frozenset(_freeze_daily_context_value(item) for item in value)
    return value


def build_recovery_daily_placement_context(*, candidate_id: str, exposure_ledger: Mapping[str, Any],
                                           recovery_demand: Mapping[str, Any],
                                           capacity_by_date: Mapping[date, Any],
                                           dated_constraints: Mapping[str, Any]) -> RecoveryDailyPlacementContext:
    """Describe active and auditable evidence by date without allocating rest."""
    demand = {str(item.get("exposure_id")): item for item in recovery_demand.get("exposure_characteristics", ()) if isinstance(item, Mapping)}
    rows = []
    for day in sorted(capacity_by_date):
        capacity = capacity_by_date[day]
        exposures = [item for item in exposure_ledger.get("exposures", ()) if isinstance(item, Mapping) and str(item.get("date")) == day.isoformat()]
        active = [item for item in exposures if item.get("status") in {"generated_future", "authoritative_commitment"}]
        inactive = [item for item in exposures if item.get("status") == "planned_uncompleted"]
        active_minutes = sum(int(item.get("physical_duration_minutes") or 0) for item in active)
        commitment_minutes = sum(int(item.get("physical_duration_minutes") or 0) for item in active if item.get("status") == "authoritative_commitment")
        generated_minutes = sum(int(item.get("physical_duration_minutes") or 0) for item in active if item.get("status") == "generated_future")
        unknown_occurrence = any(item.get("status") == "authoritative_commitment" and item.get("physical_duration_minutes") is None for item in active)
        accounting = ((dated_constraints.get("daily_capacity_accounting") or {}).get(day.isoformat()) or {})
        capacity_semantics = accounting.get("semantics", "gross_available_before_candidate_accounting")
        if capacity_semantics not in {"gross_available_before_candidate_accounting", "net_after_fixed_commitments"}:
            capacity_semantics = "unknown"
        remaining_generated = None if capacity_semantics == "unknown" or (unknown_occurrence and capacity_semantics == "gross_available_before_candidate_accounting") else capacity.usable_minutes - generated_minutes - (commitment_minutes if capacity_semantics == "gross_available_before_candidate_accounting" else 0)
        rows.append({
            "date": day.isoformat(), "available_capacity_minutes": capacity.usable_minutes,
            "capacity_semantics": capacity_semantics,
            "fixed_complete_rest": capacity.fixed_rest, "unavailable": not capacity.available,
            "active_physical_minutes": active_minutes,
            "active_physical_minutes_complete": not unknown_occurrence,
            "active_anticipated_exposure_count": len(active),
            "unallocated_capacity_minutes": remaining_generated,
            "fixed_commitment_physical_minutes": commitment_minutes,
            "generated_prospective_physical_minutes": generated_minutes,
            "unknown_duration_physical_occurrence": unknown_occurrence,
            "active_exposure_ids": tuple(sorted(str(item.get("exposure_id")) for item in active)),
            "historical_uncompleted_exposure_ids": tuple(sorted(str(item.get("exposure_id")) for item in inactive)),
            "historical_uncompleted_audit_count": len(inactive),
            "active_role_inventory": tuple(sorted(str(demand.get(str(item.get("exposure_id")), {}).get("developmental_role") or "unknown") for item in active)),
            "active_recovery_purpose_ids": tuple(sorted(str(item.get("exposure_id")) for item in active if item.get("purpose") == "recovery")),
            "active_purpose_by_exposure": tuple(sorted((str(item.get("exposure_id")), str(item.get("purpose") or "unknown")) for item in active)),
            "flexible_complete_rest_preference": (dated_constraints.get("rest_intent") or {}).get("flexible_sessions_per_week"),
        })
    return RecoveryDailyPlacementContext(candidate_id, tuple(rows))


@dataclass(frozen=True)
class CompleteRestPeriodAccounting:
    """Immutable D.B.3b.1 accounting; it is not a capacity proof or selector."""
    candidate_id: str
    periods: tuple[Mapping[str, Any], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "periods", tuple(_freeze_daily_context_value(item) for item in self.periods))

    def to_dict(self) -> dict[str, Any]:
        return {"candidate_id": self.candidate_id, "periods": [dict(item) for item in self.periods]}


def build_complete_rest_period_accounting(*, candidate_id: str, candidate: TrainingDayPlanResult,
                                          daily_context: Mapping[str, Any],
                                          dated_constraints: Mapping[str, Any]) -> CompleteRestPeriodAccounting:
    """Classify supported rest opportunities without allocating or proving rest."""
    rest_intent = dated_constraints.get("rest_intent") or {}
    requested = rest_intent.get("flexible_sessions_per_week") if isinstance(rest_intent, Mapping) else None
    requested = requested if isinstance(requested, int) and requested > 0 else None
    fixed_counts = rest_intent.get("fixed_rest_counts_toward_flexible") if isinstance(rest_intent, Mapping) else None
    planned = frozenset(str(item) for item in dated_constraints.get("planned_complete_rest_dates", ()) if isinstance(item, str))
    by_date = {str(item.get("date")): item for item in daily_context.get("days", ()) if isinstance(item, Mapping)}
    periods = sorted({item.allocation_segment_id for item in candidate.components})
    records = []
    for period_id in periods:
        _prefix, start_text, end_text = period_id.split(":", 2)
        start, end = date.fromisoformat(start_text), date.fromisoformat(end_text)
        expected_dates = tuple(start + timedelta(days=index) for index in range((end - start).days + 1))
        rows = [(item, by_date.get(item.isoformat())) for item in expected_dates]
        coverage_complete = all(row is not None for _, row in rows)
        # ``period_coverage`` below intentionally remains about daily-context
        # coverage.  A weekly flexible-rest request has a separate calendar
        # applicability: an allocation segment can have all of its own dates
        # represented while still covering only part of a Monday--Sunday week.
        first_monday = start + timedelta(days=(7 - start.weekday()) % 7)
        complete_calendar_week = first_monday + timedelta(days=6) <= end
        date_records = []
        eligible, movable, excluded, unresolved, fixed = [], [], [], [], []
        for current, row in rows:
            key = current.isoformat()
            if row is None:
                date_records.append({"date": key, "classification": "outside_available_context", "eligible_for_flexible_rest": False})
                unresolved.append(key)
                continue
            active_ids = tuple(row.get("active_exposure_ids", ()))
            purposes = {purpose for _identifier, purpose in row.get("active_purpose_by_exposure", ())}
            historical = tuple(row.get("historical_uncompleted_exposure_ids", ()))
            if row.get("fixed_complete_rest"):
                if active_ids:
                    classification = "fixed_rest_conflicts_with_physical_exposure"
                    excluded.append(key)
                else:
                    classification = "fixed_complete_rest"
                    fixed.append(key)
                date_records.append({"date": key, "classification": classification, "eligible_for_flexible_rest": False, "active_exposure_ids": active_ids})
                continue
            if row.get("unavailable"):
                date_records.append({"date": key, "classification": "unavailable_not_established_rest", "eligible_for_flexible_rest": False})
                excluded.append(key)
                continue
            authority = row.get("fixed_commitment_physical_minutes", 0) or row.get("unknown_duration_physical_occurrence")
            generated = row.get("generated_prospective_physical_minutes", 0) or 0
            if authority:
                classification = "authoritative_physical_occurrence_unknown_duration" if row.get("unknown_duration_physical_occurrence") else "authoritative_physical_commitment"
                date_records.append({"date": key, "classification": classification, "eligible_for_flexible_rest": False, "active_exposure_ids": active_ids})
                (unresolved if row.get("unknown_duration_physical_occurrence") else excluded).append(key)
            elif generated:
                if "recovery" in purposes:
                    classification = "active_recovery_is_physical_not_complete_rest"
                elif "easy_aerobic" in purposes:
                    classification = "easy_endurance_is_physical_not_complete_rest"
                else:
                    classification = "movable_generated_training_requires_candidate_relocation"
                date_records.append({"date": key, "classification": classification, "eligible_for_flexible_rest": False, "candidate_relocation_pathway": True, "active_exposure_ids": active_ids})
                movable.append(key)
            else:
                classification = "eligible_empty_available_date"
                date_records.append({"date": key, "classification": classification, "eligible_for_flexible_rest": True, "historical_uncompleted_audit_ids": historical,
                                     "actual_historical_rest": "not_established"})
                eligible.append(key)
        planned_supported = sorted(set(planned) & {item.isoformat() for item in expected_dates} & set(eligible + fixed))
        fixed_supported = fixed if fixed_counts is True else []
        satisfied = bool(requested and len(planned_supported) + len(fixed_supported) >= requested)
        partial_week = not complete_calendar_week
        additional = (
            None if requested is None else
            0 if satisfied else
            None if partial_week else
            requested - len(planned_supported) - len(fixed_supported)
        )
        rest_applicability = (
            "not_requested_or_unresolved" if requested is None else
            "satisfied_by_established_evidence" if satisfied else
            "unresolved_partial_calendar_week_remaining_obligation" if partial_week else
            "applicable_complete_calendar_week"
        )
        records.append({
            "allocation_period_id": period_id, "start_date": start_text, "end_date": end_text,
            "period_coverage": "complete" if coverage_complete else "partial",
            "calendar_week_coverage": "contains_complete_calendar_week" if complete_calendar_week else "partial_calendar_week",
            "flexible_rest_applicability": rest_applicability,
            "flexible_rest_preference_sessions_per_week": requested,
            "fixed_rest_counts_toward_flexible": fixed_counts,
            "fixed_complete_rest_dates": tuple(fixed), "planned_complete_rest_dates": tuple(planned_supported),
            "additional_flexible_rest_requested": additional,
            "flexible_rest_status": (
                "satisfied_by_supported_opportunity" if satisfied else
                "partial_period_obligation_unresolved" if requested and partial_week else
                "additional_opportunity_requested" if requested else "not_requested_or_unresolved"
            ),
            "eligible_flexible_rest_dates": tuple(eligible), "movable_generated_training_dates": tuple(movable),
            "excluded_rest_dates": tuple(excluded), "unresolved_eligibility_dates": tuple(unresolved),
            "date_classifications": tuple(date_records),
            "capacity_evidence": tuple({"date": row["date"], "available_capacity_minutes": row.get("available_capacity_minutes"), "capacity_semantics": row.get("capacity_semantics"), "unallocated_capacity_minutes": row.get("unallocated_capacity_minutes"), "active_physical_minutes_complete": row.get("active_physical_minutes_complete")} for _day, row in rows if row is not None and row["date"] in eligible),
            "limitations": tuple(sorted(set(
                ([] if not partial_week else ["partial_period_preference_not_prorated"])
                + ([] if coverage_complete else ["daily_context_coverage_incomplete", "partial_period_preference_not_prorated"])
                + (["fixed_rest_counting_semantics_unresolved"] if fixed and fixed_counts is None else [])
                + ["flexible_preference_is_not_hard_eligibility", "empty_history_does_not_establish_actual_rest"]
            ))),
        })
    return CompleteRestPeriodAccounting(candidate_id, tuple(records))


@dataclass(frozen=True)
class CompleteRestCapacityProof:
    """Immutable aggregate upper-bound evidence; never a placement decision."""
    candidate_id: str
    periods: tuple[Mapping[str, Any], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "periods", tuple(_freeze_daily_context_value(item) for item in self.periods))

    def to_dict(self) -> dict[str, Any]:
        return {"candidate_id": self.candidate_id, "periods": [dict(item) for item in self.periods]}


@dataclass(frozen=True)
class RecoveryReconciliationHandoff:
    """Bounded, diagnostic-only problems for the existing reconciliation path."""
    original_candidate_id: str
    selected_candidate_id: str
    records: tuple[Mapping[str, Any], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "records", tuple(_freeze_daily_context_value(item) for item in self.records))

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_candidate_id": self.original_candidate_id,
            "selected_candidate_id": self.selected_candidate_id,
            "records": [dict(item) for item in self.records],
            "authority_status": "diagnostic_only_reconciliation_not_started",
        }


def build_recovery_reconciliation_handoff(*, placement: Mapping[str, Any]) -> RecoveryReconciliationHandoff:
    """Structure existing selected-calendar evidence; never reconcile or accept it."""
    original_id = str(placement.get("original_candidate_id") or "original")
    selected_id = str(placement.get("selected_candidate_id") or "original")
    records: dict[str, Mapping[str, Any]] = {}

    def add(problem_id: str, classification: str, *, materiality: str, provenance: tuple[str, ...],
            allocation_period_id: str | None = None, finding_ids: tuple[str, ...] = (),
            limitations: tuple[str, ...] = (), downstream_owner: str = "unresolved_owner",
            acceptance_requirement: str | None = None) -> None:
        records.setdefault(problem_id, {
            "problem_id": problem_id, "classification": classification,
            "materiality": materiality, "applicability": "selected_candidate_evidence",
            "original_candidate_id": original_id, "selected_candidate_id": selected_id,
            "allocation_period_id": allocation_period_id,
            "finding_ids": tuple(sorted(set(finding_ids))),
            "provenance": tuple(sorted(set(provenance))),
            "limitations": tuple(sorted(set(limitations))),
            "downstream_owner": downstream_owner,
            # A material comparison label alone is not an acceptance policy.
            # Only an already-established, problem-specific requirement may
            # participate in the sole prescription-acceptance authority.
            "acceptance_requirement": acceptance_requirement,
            "required_review_scope": (
                "existing_prescription_acceptance_authority"
                if acceptance_requirement else "diagnostic_reconciliation_only"
            ),
            "authority_status": "diagnostic_only_reconciliation_not_started",
        })

    proof = placement.get("complete_rest_capacity_proof")
    if isinstance(proof, Mapping):
        for period in proof.get("periods", ()):
            if not isinstance(period, Mapping):
                continue
            period_id = str(period.get("allocation_period_id"))
            classification = str(period.get("classification"))
            if classification == "proven_aggregate_capacity_shortfall":
                add(f"recovery_reconciliation:capacity_shortfall:{period_id}", classification,
                    materiality="material", provenance=("complete_rest_capacity_proof", "complete_rest_period_accounting"),
                    allocation_period_id=period_id, limitations=tuple(period.get("limitations", ())),
                    downstream_owner="F5d_authorized_upstream_prescription_reconsideration")
            elif classification == "insufficient_eligible_rest_dates":
                add(f"recovery_reconciliation:insufficient_rest_dates:{period_id}", classification,
                    materiality="contextual", provenance=("complete_rest_capacity_proof", "complete_rest_period_accounting"),
                    allocation_period_id=period_id, limitations=tuple(period.get("limitations", ())),
                    downstream_owner="F5c_E_recovery_feasibility_evaluation")
            elif classification == "unresolved_capacity_or_rest_preference_evidence":
                add(f"recovery_reconciliation:unresolved_rest_evidence:{period_id}", classification,
                    materiality="material", provenance=("complete_rest_capacity_proof", "complete_rest_period_accounting"),
                    allocation_period_id=period_id, limitations=tuple(period.get("limitations", ())),
                    downstream_owner="F5c_E_recovery_feasibility_evaluation")
    comparison = placement.get("candidate_comparisons", {}).get(selected_id, {}) if isinstance(placement.get("candidate_comparisons"), Mapping) else {}
    if isinstance(comparison, Mapping):
        for finding_id in tuple(comparison.get("material_unknowns", ())) + tuple(comparison.get("unmatched_material", ())) + tuple(comparison.get("incomparable", ())):
            add(f"recovery_reconciliation:comparative:{finding_id}", "material_unresolved_comparative_evidence",
                materiality="material", provenance=("contextual_findings", "compare_contextual_findings"),
                finding_ids=(str(finding_id),), downstream_owner="unresolved_owner")
    findings = placement.get("candidate_contextual_findings", {}).get(selected_id, ()) if isinstance(placement.get("candidate_contextual_findings"), Mapping) else ()
    for finding in findings:
        if not isinstance(finding, Mapping):
            continue
        finding_id = str(finding.get("finding_id"))
        evidence = str(finding.get("evidence_status"))
        if evidence == "nonessential_unknown":
            add(f"recovery_reconciliation:nonessential:{finding_id}", "nonessential_uncertainty",
                materiality="nonessential", provenance=tuple(finding.get("provenance", ())), finding_ids=(finding_id,))
        elif evidence == "material_unknown" and finding_id not in set(comparison.get("material_unknowns", ()) if isinstance(comparison, Mapping) else ()):
            rationale = {str(value) for value in finding.get("rationale", ())}
            requirement = (
                "required_demanding_double_authorization"
                if finding.get("consideration") == "combination_authorization_and_protection"
                and "demanding_double_authorization_unknown" in rationale
                else None
            )
            add(f"recovery_reconciliation:material:{finding_id}", "material_unresolved_evidence",
                materiality="material", provenance=tuple(finding.get("provenance", ())), finding_ids=(finding_id,),
                limitations=tuple(sorted(rationale)), acceptance_requirement=requirement)
    search = placement.get("search", {})
    if isinstance(search, Mapping) and search.get("termination") == "evaluation_cap":
        add("recovery_reconciliation:bounded_search", "bounded_search_limitation", materiality="contextual",
            provenance=("recovery_placement_search",), limitations=("bounded_search_not_global_optimum",), downstream_owner="unresolved_owner")
    return RecoveryReconciliationHandoff(original_id, selected_id, tuple(records[key] for key in sorted(records)))


def build_complete_rest_capacity_proof(*, candidate_id: str, candidate: TrainingDayPlanResult,
                                       daily_context: Mapping[str, Any],
                                       rest_accounting: Mapping[str, Any],
                                       authorized_workload_by_period: Mapping[str, int] | None = None,
                                       independent_upper_bounds: Mapping[str, int] | None = None) -> CompleteRestCapacityProof:
    """Calculate a same-basis optimistic capacity bound without selecting dates."""
    daily_by_date = {str(item.get("date")): item for item in daily_context.get("days", ()) if isinstance(item, Mapping)}
    override = authorized_workload_by_period or {}
    independent = independent_upper_bounds or {}
    records = []
    for accounting in rest_accounting.get("periods", ()):
        if not isinstance(accounting, Mapping):
            continue
        period_id = str(accounting["allocation_period_id"])
        components = [item for item in candidate.components if item.allocation_segment_id == period_id and item.authority is ComponentAuthority.GENERATED]
        workload = int(override[period_id]) if period_id in override else sum(item.duration_minutes for item in components)
        additional = accounting.get("additional_flexible_rest_requested")
        classifications = {str(item.get("date")): item for item in accounting.get("date_classifications", ()) if isinstance(item, Mapping)}
        available_rows = []
        limitations = list(accounting.get("limitations", ()))
        capacity_missing = False
        for key, classification in sorted(classifications.items()):
            row = daily_by_date.get(key)
            if row is None or classification.get("classification") in {"fixed_complete_rest", "unavailable_not_established_rest", "fixed_rest_conflicts_with_physical_exposure", "outside_available_context"}:
                continue
            semantics = row.get("capacity_semantics")
            capacity = row.get("available_capacity_minutes")
            if not isinstance(capacity, int) or semantics not in {"gross_available_before_candidate_accounting", "net_after_fixed_commitments"}:
                capacity_missing = True
                continue
            unknown = bool(row.get("unknown_duration_physical_occurrence"))
            if unknown and semantics == "gross_available_before_candidate_accounting":
                capacity_missing = True
                continue
            fixed = int(row.get("fixed_commitment_physical_minutes") or 0)
            effective = capacity - fixed if semantics == "gross_available_before_candidate_accounting" else capacity
            available_rows.append((key, effective, semantics))
        reservable = sorted(
            set(accounting.get("eligible_flexible_rest_dates", ())) | set(accounting.get("movable_generated_training_dates", ())),
            key=lambda key: (next((value for date_key, value, _semantics in available_rows if date_key == key), 10**9), key),
        )
        upper_override = independent.get(period_id)
        independent_bound = isinstance(upper_override, int)
        if independent_bound:
            base_capacity = upper_override
            loss = 0
            upper_bound = upper_override
            basis = "independent_supported_optimistic_upper_bound"
            capacity_missing = False
        else:
            base_capacity = sum(value for _key, value, _semantics in available_rows)
            reserve_count = additional if isinstance(additional, int) and additional > 0 else 0
            chosen = reservable[:reserve_count]
            loss = sum(next(value for date_key, value, _semantics in available_rows if date_key == key) for key in chosen) if len(chosen) == reserve_count else None
            upper_bound = None if loss is None else base_capacity - loss
            basis = "generated_workload_vs_effective_daily_capacity"
        fixed_count_unresolved = "fixed_rest_counting_semantics_unresolved" in limitations
        if isinstance(additional, int) and additional > len(reservable):
            classification = "insufficient_eligible_rest_dates"
        elif ((capacity_missing or accounting.get("period_coverage") == "partial" or additional is None) and not independent_bound) or fixed_count_unresolved:
            classification = "unresolved_capacity_or_rest_preference_evidence"
        elif upper_bound is not None and workload > upper_bound:
            classification = "proven_aggregate_capacity_shortfall"
        elif accounting.get("flexible_rest_status") == "satisfied_by_supported_opportunity":
            classification = "supported_rest_preference_satisfied"
        else:
            classification = "aggregate_capacity_sufficient_placement_unproven"
        records.append({
            "allocation_period_id": period_id, "candidate_id": candidate_id,
            "accounting_basis": basis, "authorized_generated_workload_minutes": workload,
            "daily_context_coverage": accounting.get("period_coverage"),
            "calendar_week_coverage": accounting.get("calendar_week_coverage"),
            "flexible_rest_applicability": accounting.get("flexible_rest_applicability"),
            "fixed_complete_rest_dates": tuple(accounting.get("fixed_complete_rest_dates", ())),
            "additional_flexible_rest_required": additional,
            "eligible_rest_dates": tuple(reservable), "excluded_rest_dates": tuple(accounting.get("excluded_rest_dates", ())),
            "aggregate_capacity_before_additional_rest_minutes": base_capacity,
            "optimistic_reserved_rest_dates": tuple(chosen) if upper_override is None else (),
            "optimistic_capacity_loss_minutes": loss,
            "remaining_capacity_upper_bound_minutes": upper_bound,
            "proven_shortfall_minutes": max(0, workload - upper_bound) if isinstance(upper_bound, int) else None,
            "evidence_complete": independent_bound or not (capacity_missing or accounting.get("period_coverage") == "partial" or fixed_count_unresolved or additional is None),
            "classification": classification,
            "limitations": tuple(sorted(set(limitations + (["capacity_evidence_missing_or_unresolved"] if capacity_missing else [])))),
            "rationale": "optimistic_bound_is_not_calendar_selection_or_recovery_feasibility",
        })
    return CompleteRestCapacityProof(candidate_id, tuple(records))


def compare_contextual_findings(
    baseline: Iterable[ContextualFinding], candidate: Iterable[ContextualFinding],
) -> Mapping[str, Any]:
    """Compare only identical semantic findings; this is not a recovery score."""
    before = {item.finding_id: item for item in baseline}
    after = {item.finding_id: item for item in candidate}
    improvements: list[str] = []
    disadvantages: list[str] = []
    material_unknowns: list[str] = []
    unmatched_material: list[str] = []
    incomparable: list[str] = []
    for finding_id in sorted(set(before) | set(after)):
        left, right = before.get(finding_id), after.get(finding_id)
        if left is None or right is None:
            (unmatched_material if (left or right).materiality == "material" else incomparable).append(finding_id)
            continue
        if left.evidence_status == "material_unknown" and right.evidence_status == "material_unknown" and left.applicability != right.applicability:
            incomparable.append(finding_id)
            continue
        if left.evidence_status == "supported_concern" and right.evidence_status in {"supported_favorable", "supported_not_applicable"}:
            improvements.append(finding_id)
        elif left.evidence_status == "supported_favorable" and right.evidence_status != "supported_favorable":
            disadvantages.append(finding_id)
        elif right.evidence_status == "material_unknown" and left.evidence_status != "material_unknown":
            material_unknowns.append(finding_id)
        elif left.evidence_status != right.evidence_status and (
            "not_evaluated" in {left.evidence_status, right.evidence_status}
            or "missing_or_unmatched" in {left.evidence_status, right.evidence_status}
        ):
            incomparable.append(finding_id)
        elif left.evidence_status != right.evidence_status:
            incomparable.append(finding_id)
    supported_dominance = bool(improvements) and not (disadvantages or material_unknowns or unmatched_material or incomparable)
    return MappingProxyType({
        "supported_improvements": tuple(improvements), "supported_disadvantages": tuple(disadvantages),
        "material_unknowns": tuple(material_unknowns), "unmatched_material": tuple(unmatched_material),
        "incomparable": tuple(incomparable), "supported_dominance": supported_dominance,
        "limitations": ("no_universal_evidence_state_ordering", "bounded_candidate_set_not_global_optimum"),
    })


def allocation_segment_id(segment: TrainingAllocationSegment) -> str:
    """A stable R3 lineage key; it is independent of component date/order."""
    return f"r3:{segment.start_date.isoformat()}:{segment.end_date.isoformat()}"


def stable_component_identity(*, source_lineage_id: str, allocation_segment_id: str,
                              physical_category: PhysicalCategory,
                              duration_minutes: int,
                              purpose: TrainingComponentPurpose,
                              authority: ComponentAuthority,
                              modality: TrainingModality | None = None) -> str:
    """Return a deterministic semantic identity, deliberately excluding date/sequence."""
    payload = "|".join((
        "training-component-v1", source_lineage_id, allocation_segment_id,
        physical_category.value, str(duration_minutes), purpose.value,
        authority.value, modality.value if modality else "",
    ))
    return f"cmp_{sha256(payload.encode('utf-8')).hexdigest()[:24]}"


@dataclass(frozen=True)
class DailyTrainingCapacity:
    date: date
    available_minutes: int
    available: bool = True
    fixed_rest: bool = False
    restriction_codes: tuple[str, ...] = ()
    prohibited_categories: tuple[PhysicalCategory, ...] = ()
    prohibited_modalities: tuple[TrainingModality, ...] = ()

    def __post_init__(self) -> None:
        if self.available_minutes < 0:
            raise ValueError("daily_training_capacity_minutes_must_be_nonnegative")
        if self.fixed_rest and not self.available:
            raise ValueError("daily_training_capacity_rest_must_be_available")
        object.__setattr__(self, "restriction_codes", tuple(sorted(set(self.restriction_codes))))
        object.__setattr__(self, "prohibited_categories", tuple(sorted(set(self.prohibited_categories), key=lambda item: item.value)))
        object.__setattr__(self, "prohibited_modalities", tuple(sorted(set(self.prohibited_modalities), key=lambda item: item.value)))

    @property
    def usable_minutes(self) -> int:
        return self.available_minutes if self.available and not self.fixed_rest else 0

    def permits(self, category: PhysicalCategory, modality: TrainingModality | None = None) -> bool:
        return category not in self.prohibited_categories and (modality is None or modality not in self.prohibited_modalities)


@dataclass(frozen=True)
class AuthoritativeComponentFact:
    """A fixed dated activity that must survive R4 placement.

    A missing category/modality is intentionally representable so the result
    can return ``unresolved_authority_classification`` without inventing
    ``OTHER`` work.
    """

    authority_id: str
    date: date
    duration_minutes: int
    physical_category: PhysicalCategory | None = None
    modality: TrainingModality | None = None
    purpose: TrainingComponentPurpose | None = None
    rationale_codes: tuple[str, ...] = ()
    constraint_codes: tuple[str, ...] = ()
    physiological_band: str | None = None
    quality_work_minutes: int | None = None
    user_fixed: bool = False
    # Some carried legacy authorities retain a generic quality role without a
    # safe concrete subtype.  Keep the sequence classification explicit rather
    # than inventing AT/TR/AN/PP merely to seed the shared constraint state.
    sequence_role: TrainingRole | None = None

    def __post_init__(self) -> None:
        if not self.authority_id or self.duration_minutes <= 0:
            raise ValueError("authoritative_component_fact_values_are_invalid")
        if self.quality_work_minutes is not None and self.quality_work_minutes < 0:
            raise ValueError("authoritative_component_fact_quality_work_is_invalid")
        if self.quality_work_minutes is not None and not self.physiological_band:
            raise ValueError("authoritative_component_fact_quality_band_is_required")
        object.__setattr__(self, "rationale_codes", tuple(sorted(set(self.rationale_codes))))
        object.__setattr__(self, "constraint_codes", tuple(sorted(set(self.constraint_codes))))


@dataclass(frozen=True)
class RowingComponentRequirement:
    """Derived R6/R5 placement input; never an independent dose authority."""

    requirement_id: str
    exposure_id: str
    family: str
    purpose: TrainingComponentPurpose
    physiological_band: str
    desired_work_minutes: int
    minimum_work_minutes: int
    maximum_work_minutes: int
    minimum_spacing_hours: int
    priority: QualityRequirementPriority
    rationale_codes: tuple[str, ...] = ()
    provenance: tuple[str, ...] = ()


@dataclass(frozen=True)
class CombinedDayPreferences:
    combined_days: str = "allowed"  # avoid | allowed | preferred
    strength_plus_easy_aerobic: str = "allowed"  # avoid | allowed | preferred
    strength_plus_hard_rowing: str = "avoid"  # avoid | allowed
    maximum_combined_days_per_week: int | None = None

    def __post_init__(self) -> None:
        if self.combined_days not in {"avoid", "allowed", "preferred"}:
            raise ValueError("combined_days_preference_is_invalid")
        if self.strength_plus_easy_aerobic not in {"avoid", "allowed", "preferred"}:
            raise ValueError("strength_plus_easy_aerobic_preference_is_invalid")
        if self.strength_plus_hard_rowing not in {"avoid", "allowed"}:
            raise ValueError("strength_plus_hard_rowing_preference_is_invalid")
        if self.maximum_combined_days_per_week is not None and self.maximum_combined_days_per_week < 0:
            raise ValueError("maximum_combined_days_per_week_is_invalid")

    def to_dict(self) -> dict[str, object]:
        return {
            "combined_days": self.combined_days,
            "strength_plus_easy_aerobic": self.strength_plus_easy_aerobic,
            "strength_plus_hard_rowing": self.strength_plus_hard_rowing,
            "maximum_combined_days_per_week": self.maximum_combined_days_per_week,
        }


def combined_day_preferences_from_profile(profile: Mapping[str, object]) -> CombinedDayPreferences:
    """Normalize the persisted combined-day contract for every diagnostic consumer."""
    raw = profile.get("training_preferences", {})
    raw = raw if isinstance(raw, Mapping) else {}
    maximum = raw.get("maximum_combined_days_per_week")
    return CombinedDayPreferences(
        combined_days=str(raw.get("combined_days", "allowed")),
        strength_plus_easy_aerobic=str(raw.get("strength_plus_easy_aerobic", "allowed")),
        strength_plus_hard_rowing=str(raw.get("strength_plus_hard_rowing", "avoid")),
        maximum_combined_days_per_week=maximum if isinstance(maximum, int) else None,
    )


@dataclass(frozen=True)
class CadenceCategoryFeasibility:
    """Read-only R4/R5-backed feasibility evidence for one R3 cadence segment.

    It reports physical-category feasibility under the same optional sequence
    context used by R4.  R6 still owns quality composition, so it deliberately
    does not claim quality-specific final feasibility before R6 is available.
    """

    allocation_segment_id: str
    feasible: bool
    runtime_ms: float
    infeasibility_codes: tuple[str, ...] = ()
    classification: str = "successful_feasible_placement"
    sequence_constraint_codes: tuple[str, ...] = ()
    quality_specific_feasibility: str = "deferred_until_r6"

    def __post_init__(self) -> None:
        if self.runtime_ms < 0:
            raise ValueError("cadence_category_feasibility_runtime_is_invalid")
        object.__setattr__(self, "infeasibility_codes", tuple(sorted(set(self.infeasibility_codes))))
        object.__setattr__(self, "sequence_constraint_codes", tuple(sorted(set(self.sequence_constraint_codes))))


def _category_from_modality(modality: TrainingModality | None) -> PhysicalCategory | None:
    if modality in {TrainingModality.ERG, TrainingModality.ON_WATER}:
        return PhysicalCategory.ROWING_SPECIFIC
    if modality is TrainingModality.STRENGTH:
        return PhysicalCategory.STRENGTH
    if modality in {TrainingModality.BIKE, TrainingModality.ELLIPTICAL, TrainingModality.STAIR_CLIMBER, TrainingModality.RUNNING}:
        return PhysicalCategory.GENERAL_AEROBIC
    return None


def _default_purpose(category: PhysicalCategory) -> TrainingComponentPurpose:
    return {
        PhysicalCategory.ROWING_SPECIFIC: TrainingComponentPurpose.EASY_AEROBIC,
        PhysicalCategory.STRENGTH: TrainingComponentPurpose.STRENGTH,
        PhysicalCategory.GENERAL_AEROBIC: TrainingComponentPurpose.EASY_AEROBIC,
        PhysicalCategory.OTHER: TrainingComponentPurpose.RECOVERY,
    }[category]


_GENERAL_AEROBIC_PREFERENCE = {"prefer": 0, "neutral": 1}
_GENERAL_AEROBIC_FAMILIARITY = {"regular": 0, "some_experience": 1, "new": 2, None: 3}


def _resolve_general_aerobic_modality(
    capabilities: tuple[GeneralAerobicModalityCapability, ...],
) -> GeneralAerobicModalityCapability | None:
    """Choose only an R3-carried athlete-approved modality, deterministically.

    Preference is the primary athlete direction, familiarity is the stable
    tie-break, and modality name makes otherwise equal profile input fully
    deterministic.  R4 owns this selection because it creates the dated
    component; R3 remains the sole authority for *whether* general-aerobic
    minutes exist.
    """
    if not capabilities:
        return None
    return min(
        capabilities,
        key=lambda item: (
            _GENERAL_AEROBIC_PREFERENCE[item.preference],
            _GENERAL_AEROBIC_FAMILIARITY[item.familiarity],
            item.modality.value,
        ),
    )


_QUALITY_PURPOSE_BY_FAMILY = {
    "aerobic_strength": TrainingComponentPurpose.AEROBIC_STRENGTH,
    "threshold": TrainingComponentPurpose.THRESHOLD,
    "race_specific": TrainingComponentPurpose.RACE_SPECIFIC,
    "anaerobic": TrainingComponentPurpose.ANAEROBIC,
    "power": TrainingComponentPurpose.POWER,
}


_ROLE_BY_PURPOSE = {
    TrainingComponentPurpose.EASY_AEROBIC: TrainingRole.DEDICATED_UT2,
    TrainingComponentPurpose.TECHNICAL: TrainingRole.TECHNICAL_REENTRY,
    TrainingComponentPurpose.AEROBIC_STRENGTH: TrainingRole.UT1_AEROBIC_STRENGTH,
    TrainingComponentPurpose.STRENGTH: TrainingRole.STRENGTH,
    TrainingComponentPurpose.THRESHOLD: TrainingRole.THRESHOLD_AT,
    TrainingComponentPurpose.RACE_SPECIFIC: TrainingRole.RACE_SPECIFIC_TR,
    TrainingComponentPurpose.ANAEROBIC: TrainingRole.ANAEROBIC_AN,
    TrainingComponentPurpose.POWER: TrainingRole.POWER_PP,
    TrainingComponentPurpose.RACE: TrainingRole.RACE,
    TrainingComponentPurpose.RECOVERY: TrainingRole.RECOVERY_AEROBIC,
    TrainingComponentPurpose.COACHED: TrainingRole.COACHED_TRAINING,
    TrainingComponentPurpose.PRIVATE_COACHING: TrainingRole.PRIVATE_COACHING,
}


def _sequence_role(category: PhysicalCategory, purpose: TrainingComponentPurpose) -> TrainingRole | None:
    """Classify only established sequence-policy exposures.

    General aerobic has no approved cross-category spacing policy in this
    milestone, so it deliberately remains out of the projected sequence.
    """
    if category is PhysicalCategory.GENERAL_AEROBIC or category is PhysicalCategory.OTHER:
        return None
    return _ROLE_BY_PURPOSE.get(purpose)


def _sequence_need(
    *,
    lineage: str,
    role: TrainingRole,
    minutes: int,
    candidate_date: date,
) -> TrainingNeed:
    return TrainingNeed(
        id=f"r4-sequence:{lineage}:{candidate_date.isoformat()}",
        role=role,
        target_credit=PhysiologicalCredit(role, 1, max(0, minutes), True),
        earliest_date=candidate_date,
        latest_date=candidate_date,
        recovery_cost="hard" if role in {
            TrainingRole.STRENGTH, TrainingRole.THRESHOLD_AT,
            TrainingRole.RACE_SPECIFIC_TR, TrainingRole.ANAEROBIC_AN,
            TrainingRole.POWER_PP, TrainingRole.RACE,
        } else "low",
        priority="r4_authoritative_allocation",
        source_policy="r4_continuous_sequence_enforcement",
    )


def _rowing_component_requirements(plan: RowingQualityPlan) -> tuple[RowingComponentRequirement, ...]:
    result: list[RowingComponentRequirement] = []
    for item in plan.requirements:
        purpose = _QUALITY_PURPOSE_BY_FAMILY.get(item.family.value)
        if purpose is None:
            continue
        for ordinal in range(1, item.target_exposures + 1):
            result.append(RowingComponentRequirement(
                item.requirement_id, f"{item.requirement_id}:exposure:{ordinal}", item.family.value,
                purpose, item.physiological_band, item.desired_work_minutes,
                item.minimum_work_minutes, item.maximum_work_minutes,
                item.minimum_spacing_hours, item.priority,
                item.rationale_codes, item.provenance,
            ))
    return tuple(result)


def _segment_for(day: date, segments: Iterable[TrainingAllocationSegment]) -> TrainingAllocationSegment | None:
    return next((segment for segment in segments if segment.start_date <= day <= segment.end_date), None)


def _dates(start: date, end: date) -> tuple[date, ...]:
    return tuple(start + timedelta(days=offset) for offset in range((end - start).days + 1))


def _calendar_week(day: date) -> tuple[int, int]:
    iso = day.isocalendar()
    return iso.year, iso.week


def evaluate_cadence_category_feasibility(
    segment: TrainingAllocationSegment,
    capacity: Iterable[DailyTrainingCapacity],
    *,
    authorities: Iterable[AuthoritativeComponentFact] = (),
    preferences: CombinedDayPreferences = CombinedDayPreferences(),
    restrictions: Mapping[date, tuple[str, ...]] | None = None,
    materialization_context: MaterializationContext = MaterializationContext(),
    current_training_state: CurrentTrainingState | None = None,
    operational_sequence: OperationalSequenceContext | None = None,
) -> CadenceCategoryFeasibility:
    """Ask whether one exact R3 category partition can become dated work.

    The query deliberately delegates to the normal R4 component placer with
    an empty R6 quality plan, so its ordinary-rowing envelope decisions come
    from the same R5 preflight used by real placement.  It neither mutates an
    allocation nor creates a second prescription; R3 consumes this evidence
    only when deciding whether its own category partition is viable.
    """
    started = perf_counter()
    segment_id = allocation_segment_id(segment)
    allocation = TrainingAllocation(
        planning_start=segment.start_date,
        planning_end=segment.end_date,
        segments=(segment,),
        recommended_physical_minutes=segment.recommended_physical_minutes,
        rowing_specific_minutes=segment.rowing_specific_minutes,
        strength_minutes=segment.strength_minutes,
        general_aerobic_minutes=segment.general_aerobic_minutes,
        other_physical_minutes=segment.other_physical_minutes,
        recommended_strength_exposures=segment.recommended_strength_exposures,
        rationale_codes=("cadence_category_feasibility_query",),
        confidence="high",
    )
    # R6 has no authority to remove ordinary rowing.  An explicitly empty
    # plan invokes R4's exact residual-rowing path without inventing quality.
    ordinary_plan = RowingQualityPlan(
        allocation_segment_id=segment_id,
        segment_start=segment.start_date,
        segment_end=segment.end_date,
        rowing_specific_minutes=segment.rowing_specific_minutes,
        low_intensity_guard_minutes=0,
        requirements=(),
        dominant_focus="ordinary_aerobic",
        secondary_focus=None,
        performance_confidence="high",
        policy_version="cadence-category-feasibility-v1",
        performance_profile_version="cadence-category-feasibility-v1",
        basis_fingerprint=segment_id,
    )
    relevant_authorities = tuple(
        item for item in authorities
        if segment.start_date <= item.date <= segment.end_date
    )
    result = generate_training_days_v3(
        allocation,
        tuple(item for item in capacity if segment.start_date <= item.date <= segment.end_date),
        authorities=relevant_authorities,
        preferences=preferences,
        restrictions=restrictions,
        rowing_quality_plans=(ordinary_plan,),
        materialization_context=materialization_context,
        current_training_state=current_training_state,
        operational_sequence=operational_sequence,
    )
    codes = tuple(item.code for item in result.infeasibilities)
    # Some exact-partition paths exhaust their candidates before returning a
    # category-specific error (for example ``rowing_partition_infeasible``).
    # Keep the shared sequence rejection provenance in that case instead of
    # misclassifying a formal race/spacing conflict as an ordinary envelope
    # failure.  The final R4 result remains the source of the exact failed
    # category/conservation details.
    has_direct_sequence_conflict = any(
        item.code == "continuous_sequence_infeasible"
        for item in result.infeasibilities
    )
    direct_sequence_codes = tuple(
        item.detail for item in result.infeasibilities
        if item.code == "continuous_sequence_infeasible" and item.detail
    )
    candidate_rejection_codes = tuple(
        item.source_lineage_id
        for item in result.diagnostics
        if item.code == "continuous_sequence_candidate_rejections" and item.source_lineage_id
    )
    sequence_codes = (*direct_sequence_codes, *candidate_rejection_codes)
    if result.success:
        classification = "successful_physical_category_sequence_feasibility"
    elif has_direct_sequence_conflict:
        classification = "existing_physiological_sequence_constraint_conflict"
    elif any("capacity" in code or "partition" in code or "conservation" in code for code in codes):
        classification = "physical_capacity_or_category_envelope_infeasibility"
    else:
        # R4 is deterministic but bounded; do not claim a global proof when a
        # remaining failure is only what this placement pass exhausted.
        classification = "bounded_placement_search_exhausted"
    return CadenceCategoryFeasibility(
        allocation_segment_id=segment_id,
        feasible=result.success,
        runtime_ms=round((perf_counter() - started) * 1000, 3),
        infeasibility_codes=codes,
        classification=classification,
        sequence_constraint_codes=sequence_codes,
    )


def _combined_days_in_week(days: Mapping[date, list[TrainingComponent]], candidate: date) -> int:
    key = _calendar_week(candidate)
    return sum(len(items) > 1 for current, items in days.items() if _calendar_week(current) == key)


def _can_combine(days: Mapping[date, list[TrainingComponent]], candidate: date,
                 preferences: CombinedDayPreferences) -> bool:
    current = days[candidate]
    if not current:
        return True
    if preferences.maximum_combined_days_per_week is None:
        return True
    # A day which is already combined does not create another combined day.
    if len(current) > 1:
        return True
    return _combined_days_in_week(days, candidate) < preferences.maximum_combined_days_per_week


def _candidate_sort_key(days: Mapping[date, list[TrainingComponent]], candidate: date,
                        category: PhysicalCategory, preferences: CombinedDayPreferences) -> tuple[int, date]:
    existing = days[candidate]
    combined = bool(existing)
    preference = preferences.combined_days
    if category is PhysicalCategory.GENERAL_AEROBIC and any(item.physical_category is PhysicalCategory.STRENGTH for item in existing):
        # Avoidance is the conservative result when broad and pair-specific
        # lifestyle preferences disagree.  This remains a soft ordering, not
        # a dose or hard-compatibility rule.
        pair = preferences.strength_plus_easy_aerobic
        if "avoid" in {preference, pair}:
            preference = "avoid"
        elif "preferred" in {preference, pair}:
            preference = "preferred"
    penalty = 0
    if preference == "avoid":
        penalty = 1 if combined else 0
    elif preference == "preferred":
        penalty = 0 if combined else 1
    return penalty, candidate


def _make_component(*, lineage: str, segment_id: str, category: PhysicalCategory,
                    minutes: int, purpose: TrainingComponentPurpose,
                    authority: ComponentAuthority, sequence: int,
                    modality: TrainingModality | None = None,
                    permitted_modalities: tuple[TrainingModality, ...] = (),
                    rationale_codes: tuple[str, ...] = (),
                    constraint_codes: tuple[str, ...] = (),
                    quality_requirement_id: str | None = None,
                    quality_exposure_id: str | None = None,
                    physiological_band: str | None = None,
                    quality_work_minutes: int | None = None,
                    minimum_quality_work_minutes: int | None = None,
                    maximum_quality_work_minutes: int | None = None,
                    capability_provenance: tuple[str, ...] = ()) -> TrainingComponent:
    return TrainingComponent(
        component_id=stable_component_identity(
            source_lineage_id=lineage, allocation_segment_id=segment_id,
            physical_category=category, duration_minutes=minutes,
            purpose=purpose, authority=authority, modality=modality,
        ),
        source_lineage_id=lineage, allocation_segment_id=segment_id,
        physical_category=category, duration_minutes=minutes, purpose=purpose,
        sequence=sequence, modality=modality, permitted_modalities=permitted_modalities,
        authority=authority, rationale_codes=rationale_codes,
        constraint_codes=constraint_codes,
        quality_requirement_id=quality_requirement_id,
        quality_exposure_id=quality_exposure_id,
        physiological_band=physiological_band,
        quality_work_minutes=quality_work_minutes,
        minimum_quality_work_minutes=minimum_quality_work_minutes,
        maximum_quality_work_minutes=maximum_quality_work_minutes,
        capability_provenance=capability_provenance,
    )


def generate_training_days_v3(
    allocation: TrainingAllocation, capacity: Iterable[DailyTrainingCapacity],
    authorities: Iterable[AuthoritativeComponentFact] = (),
    preferences: CombinedDayPreferences = CombinedDayPreferences(),
    restrictions: Mapping[date, tuple[str, ...]] | None = None,
    race_context: Iterable[RaceEvent] = (),
    rowing_quality_plans: Iterable[RowingQualityPlan] = (),
    materialization_context: MaterializationContext = MaterializationContext(),
    current_training_state: CurrentTrainingState | None = None,
    operational_sequence: OperationalSequenceContext | None = None,
    recovery_context: Mapping[str, Any] | None = None,
) -> TrainingDayPlanResult:
    """Create a deterministic component calendar without catalog materialization.

    This foundation intentionally uses a simple capability-first date chooser.
    When the normalized physiological state is supplied, every generated
    strength or rowing candidate is additionally checked against the existing
    continuous sequence policy before it can consume dated capacity.
    ``recovery_context`` is the immutable pre-placement evidence bundle used
    by the bounded D.B candidate comparison; it never changes R2/R3 dose or
    invokes R5/R6 while alternatives are being evaluated.
    """
    capacity_by_date = {item.date: item for item in capacity}
    authorities = tuple(authorities)
    race_context = tuple(race_context)
    expected_dates = _dates(allocation.planning_start, allocation.planning_end)
    diagnostics: list[TrainingDayDiagnostic] = []
    infeasibilities: list[TrainingDayInfeasibility] = []
    restrictions = restrictions or {}
    quality_plan_by_segment = {item.allocation_segment_id: item for item in rowing_quality_plans}
    for day in expected_dates:
        if day not in capacity_by_date:
            capacity_by_date[day] = DailyTrainingCapacity(day, 0, available=False, restriction_codes=("missing_capacity",))
            diagnostics.append(TrainingDayDiagnostic("missing_daily_capacity", day))
    # Ignore unrelated capacity facts rather than manufacturing extra days.
    daily_components: dict[date, list[TrainingComponent]] = {day: [] for day in expected_dates}
    authority_ids: dict[date, set[str]] = {day: set() for day in expected_dates}
    authority_sequence_roles: dict[str, TrainingRole] = {}
    projected_sequence = ProjectedSequenceState()
    sequence_rejection_counts: dict[str, int] = {}
    sequence_authoritative_count = 0
    sequence_generated_count = 0
    # Formal races retain their priority in ``NormalizedPlanningContext`` and
    # are therefore evaluated by the existing sequence policy from that source
    # rather than being re-seeded here with an invented/default priority.
    if operational_sequence is not None:
        for race_day_text, priority, _event_name, _race_type in operational_sequence.normalized_context.race_context:
            race_day = date.fromisoformat(race_day_text)
            projected_sequence = projected_sequence.with_item(ProjectedSequenceItem(
                f"race:{race_day.isoformat()}:{priority}", race_day, TrainingRole.RACE,
                authoritative=True, source=f"race:{priority}",
            ))

    authority_category_minutes: dict[tuple[str, PhysicalCategory], int] = {}
    authority_strength_counts: dict[str, int] = {}
    for fact in sorted(authorities, key=lambda item: (item.date, item.authority_id)):
        if fact.date not in daily_components:
            diagnostics.append(TrainingDayDiagnostic("authority_date_outside_planning_range", fact.date, fact.authority_id))
            continue
        if capacity_by_date[fact.date].fixed_rest or not capacity_by_date[fact.date].available:
            diagnostics.append(TrainingDayDiagnostic("authority_day_state_conflict", fact.date, fact.authority_id))
            continue
        category = fact.physical_category or _category_from_modality(fact.modality)
        if category is None:
            diagnostics.append(TrainingDayDiagnostic("unresolved_authority_classification", fact.date, fact.authority_id))
            continue
        segment = _segment_for(fact.date, allocation.segments)
        if segment is None:  # defensive; the date-range check above should make this unreachable
            diagnostics.append(TrainingDayDiagnostic("authority_date_outside_allocation_segment", fact.date, fact.authority_id))
            continue
        segment_id = allocation_segment_id(segment)
        purpose = fact.purpose or _default_purpose(category)
        component = _make_component(
            lineage=f"authority:{fact.authority_id}", segment_id=segment_id,
            category=category, minutes=fact.duration_minutes, purpose=purpose,
            authority=ComponentAuthority.AUTHORITATIVE,
            sequence=len(daily_components[fact.date]) + 1, modality=fact.modality,
            rationale_codes=("fixed_authority", *fact.rationale_codes),
            constraint_codes=(*fact.constraint_codes, *(("user_fixed",) if fact.user_fixed else ())),
            physiological_band=fact.physiological_band,
            quality_work_minutes=fact.quality_work_minutes,
        )
        daily_components[fact.date].append(component)
        if fact.sequence_role is not None:
            authority_sequence_roles[component.component_id] = fact.sequence_role
        authority_ids[fact.date].add(fact.authority_id)
        key = (segment_id, category)
        authority_category_minutes[key] = authority_category_minutes.get(key, 0) + fact.duration_minutes
        if category is PhysicalCategory.STRENGTH:
            authority_strength_counts[segment_id] = authority_strength_counts.get(segment_id, 0) + 1

    if operational_sequence is not None:
        # Kept deliberately as aggregate diagnostics: candidate search may
        # inspect many dates and a full trace would expose implementation noise
        # rather than useful sequence evidence.
        for current_day in expected_dates:
            for component in daily_components[current_day]:
                if component.authority is not ComponentAuthority.AUTHORITATIVE:
                    continue
                role = authority_sequence_roles.get(component.component_id) or _sequence_role(
                    component.physical_category, component.purpose,
                )
                if role is None:
                    continue
                projected_sequence = projected_sequence.with_item(ProjectedSequenceItem(
                    component.component_id, current_day, role,
                    PhysiologicalCredit(role, 1, component.duration_minutes, True),
                    authoritative=True, source="authoritative_component",
                ))
                sequence_authoritative_count += 1

    blocked_generated_dates: set[date] = set()
    for day in expected_dates:
        fact = capacity_by_date[day]
        authoritative_minutes = sum(item.duration_minutes for item in daily_components[day])
        if authoritative_minutes > fact.usable_minutes:
            blocked_generated_dates.add(day)
            diagnostics.append(TrainingDayDiagnostic("authoritative_capacity_conflict", day))

    def remaining(day: date) -> int:
        return max(0, capacity_by_date[day].usable_minutes - sum(item.duration_minutes for item in daily_components[day]))

    def sequence_decision(day: date, *, lineage: str, category: PhysicalCategory,
                          purpose: TrainingComponentPurpose, minutes: int):
        if operational_sequence is None:
            return None
        role = _sequence_role(category, purpose)
        if role is None:
            return None
        return evaluate_sequence_constraint(
            operational_sequence.normalized_context,
            operational_sequence.physiological_state,
            _sequence_need(lineage=lineage, role=role, minutes=minutes, candidate_date=day),
            day, operational_sequence.policy, projected=projected_sequence,
        )

    def eligible_days(segment: TrainingAllocationSegment, category: PhysicalCategory, minutes: int,
                      *, purpose: TrainingComponentPurpose | None = None,
                      lineage: str = "generated", modality: TrainingModality | None = None) -> list[date]:
        result=[]
        for day in _dates(segment.start_date, segment.end_date):
            fact=capacity_by_date[day]
            if not fact.available or fact.fixed_rest or day in blocked_generated_dates:
                continue
            if not fact.permits(category, modality):
                continue
            if category is PhysicalCategory.ROWING_SPECIFIC and modality is None and all(
                candidate in fact.prohibited_modalities for candidate in (TrainingModality.ERG, TrainingModality.ON_WATER)
            ):
                continue
            if restrictions.get(day):
                continue
            if remaining(day) < minutes or not _can_combine(daily_components, day, preferences):
                continue
            decision = sequence_decision(
                day, lineage=lineage, category=category,
                purpose=purpose or _default_purpose(category), minutes=minutes,
            )
            if decision is not None and decision.eligibility is SequenceEligibility.PROHIBITED:
                for code in decision.hard_rejection_reasons:
                    sequence_rejection_counts[code] = sequence_rejection_counts.get(code, 0) + 1
                continue
            result.append(day)
        return sorted(
            result,
            key=lambda item: (
                int(
                    category is PhysicalCategory.STRENGTH
                    and any(component.physical_category is PhysicalCategory.STRENGTH
                            for component in daily_components[item])
                ),
                _candidate_sort_key(daily_components, item, category, preferences),
            ),
        )

    def sequence_conflict_detail(before: Mapping[str, int]) -> str | None:
        changed = [
            f"{code}:{count - before.get(code, 0)}"
            for code, count in sorted(sequence_rejection_counts.items())
            if count > before.get(code, 0)
        ]
        return ",".join(changed) if changed else None

    def append_generated(day: date, *, lineage: str, segment_id: str, category: PhysicalCategory,
                         minutes: int, purpose: TrainingComponentPurpose,
                         quality: RowingComponentRequirement | None = None,
                         modality: TrainingModality | None = None,
                         capability_provenance: tuple[str, ...] = (),
                         track_sequence: bool = True) -> None:
        nonlocal projected_sequence, sequence_generated_count
        permitted = (tuple(candidate for candidate in (TrainingModality.ERG, TrainingModality.ON_WATER)
                           if candidate not in capacity_by_date[day].prohibited_modalities) if category is PhysicalCategory.ROWING_SPECIFIC
                     else (TrainingModality.BIKE, TrainingModality.ELLIPTICAL, TrainingModality.STAIR_CLIMBER, TrainingModality.RUNNING)
                     if category is PhysicalCategory.GENERAL_AEROBIC else ())
        accepted_decision = (
            sequence_decision(day, lineage=lineage, category=category, purpose=purpose, minutes=minutes)
            if operational_sequence is not None and track_sequence else None
        )
        component = _make_component(
            lineage=lineage, segment_id=segment_id, category=category, minutes=minutes,
            purpose=purpose, authority=ComponentAuthority.GENERATED,
            sequence=len(daily_components[day]) + 1, modality=modality, permitted_modalities=permitted,
            rationale_codes=("r3_allocation_component",),
            quality_requirement_id=quality.requirement_id if quality else None,
            quality_exposure_id=quality.exposure_id if quality else None,
            physiological_band=quality.physiological_band if quality else None,
            quality_work_minutes=quality.desired_work_minutes if quality else None,
            minimum_quality_work_minutes=quality.minimum_work_minutes if quality else None,
            maximum_quality_work_minutes=quality.maximum_work_minutes if quality else None,
            capability_provenance=capability_provenance,
        )
        daily_components[day].append(component)
        if accepted_decision is not None and accepted_decision.eligibility is not SequenceEligibility.ELIGIBLE:
            reasons = (*accepted_decision.soft_constraints, *accepted_decision.authority_conflicts)
            suggested = (
                accepted_decision.recommended_credit_adjustment.minutes
                if accepted_decision.recommended_credit_adjustment is not None else None
            )
            diagnostics.append(TrainingDayDiagnostic(
                "continuous_sequence_accepted_constraint", day, lineage,
                f"category={category.value};purpose={purpose.value};"
                f"eligibility={accepted_decision.eligibility.value};"
                f"recovery={accepted_decision.recovery_status};"
                f"spacing={accepted_decision.spacing_status};"
                f"reasons={','.join(reasons) or 'low_cost_exception'};"
                f"suggested_minutes={suggested if suggested is not None else 'none'}",
            ))
        if operational_sequence is not None and track_sequence:
            role = _sequence_role(category, purpose)
            if role is not None:
                projected_sequence = projected_sequence.with_item(ProjectedSequenceItem(
                    component.component_id, day, role,
                    PhysiologicalCredit(role, 1, minutes, True), source="generated_component",
                ))
                sequence_generated_count += 1

    def supplemental_general_aerobic_partition(
        segment: TrainingAllocationSegment,
        required: int,
        modality: TrainingModality | None,
    ) -> tuple[tuple[date, int], ...] | None:
        """Return one exact, useful strength-day supplement partition.

        This is deliberately a small bounded subset search: a cadence segment
        has at most seven dates and the R3 policy caps deliberate supplemental
        aerobic work.  The same R4 routine is used by the cadence-feasibility
        query, so preflight cannot approve a duration partition that final
        placement would later reject.
        """
        maximum = segment.general_aerobic_supplemental_max_minutes
        if maximum is None or maximum < SUPPLEMENTAL_GENERAL_AEROBIC_MINIMUM_MINUTES:
            return None
        if required < SUPPLEMENTAL_GENERAL_AEROBIC_MINIMUM_MINUTES:
            return None
        if preferences.combined_days == "avoid" or preferences.strength_plus_easy_aerobic == "avoid":
            return None
        candidates = [
            day for day in eligible_days(segment, PhysicalCategory.GENERAL_AEROBIC, 1, modality=modality)
            if any(item.physical_category is PhysicalCategory.STRENGTH for item in daily_components[day])
            and not any(item.physical_category is PhysicalCategory.GENERAL_AEROBIC for item in daily_components[day])
            and min(maximum, remaining(day)) >= SUPPLEMENTAL_GENERAL_AEROBIC_MINIMUM_MINUTES
        ]
        preferred_count = max(1, (required + SUPPLEMENTAL_GENERAL_AEROBIC_PREFERRED_MINUTES - 1)
                              // SUPPLEMENTAL_GENERAL_AEROBIC_PREFERRED_MINUTES)

        alternatives: list[tuple[tuple[date, int], ...]] = []
        # At most seven cadence dates are considered.  Enumerating the day
        # subsets is therefore bounded (2^7), unlike the old long-horizon
        # fill-and-remainder loop.  Each feasible subset is filled by a
        # deterministic water-fill that keeps durations as even as capacity
        # allows.
        for count in range(1, len(candidates) + 1):
            if required < count * SUPPLEMENTAL_GENERAL_AEROBIC_MINIMUM_MINUTES:
                continue
            for selected_days in combinations(candidates, count):
                caps = [min(maximum, remaining(day)) for day in selected_days]
                if sum(caps) < required:
                    continue
                durations = [SUPPLEMENTAL_GENERAL_AEROBIC_MINIMUM_MINUTES] * count
                outstanding = required - sum(durations)
                while outstanding:
                    eligible_indexes = [index for index, cap in enumerate(caps) if durations[index] < cap]
                    if not eligible_indexes:  # defensive; the sum check covers it
                        break
                    index = min(eligible_indexes, key=lambda item: (durations[item], selected_days[item]))
                    durations[index] += 1
                    outstanding -= 1
                if outstanding == 0:
                    alternatives.append(tuple(zip(selected_days, durations)))
        if not alternatives:
            return None

        def score(partition: tuple[tuple[date, int], ...]) -> tuple[object, ...]:
            durations = tuple(minutes for _, minutes in partition)
            # First use the physiologically useful number of add-ons, then
            # balance them, then bring them toward the 10–15 minute range.
            return (
                abs(len(durations) - preferred_count),
                max(durations) - min(durations),
                sum(abs(minutes - SUPPLEMENTAL_GENERAL_AEROBIC_PREFERRED_MINUTES) for minutes in durations),
                tuple((day.isoformat(), minutes) for day, minutes in partition),
            )

        return min(alternatives, key=score)

    rowing_duration_feasibility: dict[tuple[str, TrainingComponentPurpose, int], bool] = {}

    def context_for_segment(segment_id: str) -> MaterializationContext:
        return materialization_context.for_allocation_segment(segment_id)

    def ordinary_rowing_duration_is_feasible(segment_id: str, purpose: TrainingComponentPurpose, duration: int) -> bool:
        """Cache R5's exact-envelope answer for bounded R4 feasibility work."""
        key = (segment_id, purpose, duration)
        if key not in rowing_duration_feasibility:
            rowing_duration_feasibility[key] = bool(preflight_rowing_duration_v3(
                purpose, duration_minutes=duration, context=context_for_segment(segment_id),
            ))
        return rowing_duration_feasibility[key]

    def ordinary_rowing_purpose(segment_id: str) -> TrainingComponentPurpose:
        plan = quality_plan_by_segment.get(segment_id)
        if plan and plan.recovery_emphasis:
            return TrainingComponentPurpose.RECOVERY
        if plan and plan.technical_emphasis:
            return TrainingComponentPurpose.TECHNICAL
        return TrainingComponentPurpose.EASY_AEROBIC

    def residual_rowing_partition_exists(segment: TrainingAllocationSegment, segment_id: str) -> bool:
        """Return whether remaining dated capacity can exactly honour R3 rowing.

        The search is deliberately bounded to one R9B cadence segment.  It
        uses the same exact-duration R5 preflight as ordinary rowing placement
        and therefore prevents strength from fragmenting capacity into values
        that cannot become physical rowing components.
        """
        placed = sum(
            component.duration_minutes
            for current_day in _dates(segment.start_date, segment.end_date)
            for component in daily_components[current_day]
            if (
                component.allocation_segment_id == segment_id
                and component.physical_category is PhysicalCategory.ROWING_SPECIFIC
            )
        )
        residual = segment.rowing_specific_minutes - placed
        if residual < 0:
            return False
        if residual == 0:
            return True
        purpose = ordinary_rowing_purpose(segment_id)
        candidates = [
            current_day for current_day in eligible_days(
                segment, PhysicalCategory.ROWING_SPECIFIC, 1, purpose=purpose,
                lineage=f"{segment_id}:residual-rowing",
            )
            if not any(item.physical_category is PhysicalCategory.ROWING_SPECIFIC for item in daily_components[current_day])
        ]
        totals = {0}
        for current_day in candidates:
            options = [
                duration for duration in range(1, remaining(current_day) + 1)
                if ordinary_rowing_duration_is_feasible(segment_id, purpose, duration)
            ]
            totals |= {
                total + duration
                for total in tuple(totals)
                for duration in options
                if total + duration <= residual
            }
        return residual in totals

    def joint_strength_rowing_detail(segment: TrainingAllocationSegment, segment_id: str,
                                     remaining_strength_exposures: int) -> str:
        purpose = ordinary_rowing_purpose(segment_id)
        segment_days = _dates(segment.start_date, segment.end_date)
        usable_capacity = sum(remaining(current_day) for current_day in segment_days)
        unusable = sum(
            remaining(current_day)
            for current_day in segment_days
            if remaining(current_day) and not any(
                ordinary_rowing_duration_is_feasible(segment_id, purpose, duration)
                for duration in range(1, remaining(current_day) + 1)
            )
        )
        return (
            f"segment={segment.start_date.isoformat()}:{segment.end_date.isoformat()};"
            f"rowing_required={segment.rowing_specific_minutes};"
            f"strength_required={remaining_strength_exposures * segment.expected_strength_duration_minutes};"
            f"strength_exposures_required={remaining_strength_exposures};"
            f"usable_capacity={usable_capacity};unusable_rowing_capacity={unusable}"
        )

    def future_strength_and_rowing_partition_exists(segment: TrainingAllocationSegment, segment_id: str,
                                                     remaining_strength_exposures: int) -> bool:
        """Bounded joint feasibility for remaining strength plus R3 rowing."""
        if remaining_strength_exposures == 0:
            return residual_rowing_partition_exists(segment, segment_id)
        for current_day in eligible_days(segment, PhysicalCategory.STRENGTH, segment.expected_strength_duration_minutes):
            append_generated(
                current_day,
                lineage=f"{segment_id}:strength:probe:{remaining_strength_exposures}",
                segment_id=segment_id, category=PhysicalCategory.STRENGTH,
                minutes=segment.expected_strength_duration_minutes,
                purpose=TrainingComponentPurpose.STRENGTH,
                track_sequence=False,
            )
            try:
                if future_strength_and_rowing_partition_exists(
                    segment, segment_id, remaining_strength_exposures - 1,
                ):
                    return True
            finally:
                daily_components[current_day].pop()
        return False

    def strength_day_preserves_rowing_partition(segment: TrainingAllocationSegment, segment_id: str,
                                                current_day: date, remaining_strength_exposures: int) -> bool:
        """Trial a strength date while reserving feasibility for later exposures."""
        append_generated(
            current_day, lineage=f"{segment_id}:strength:probe:{remaining_strength_exposures}", segment_id=segment_id,
            category=PhysicalCategory.STRENGTH,
            minutes=segment.expected_strength_duration_minutes,
            purpose=TrainingComponentPurpose.STRENGTH,
            track_sequence=False,
        )
        try:
            return future_strength_and_rowing_partition_exists(
                segment, segment_id, remaining_strength_exposures - 1,
            )
        finally:
            daily_components[current_day].pop()

    def place_quality_aware_rowing(segment: TrainingAllocationSegment, segment_id: str,
                                   plan: RowingQualityPlan) -> None:
        """Replace the legacy generic-rowing fill with an exact R6/R5 partition."""
        requirements = list(_rowing_component_requirements(plan))
        satisfied: set[str] = set()
        quality_dates: list[tuple[date, RowingComponentRequirement]] = []
        user_fixed_quality_dates: list[tuple[date, RowingComponentRequirement]] = []
        low_duration_feasibility: dict[tuple[TrainingComponentPurpose, int], bool] = {}

        def low_duration_is_feasible(purpose: TrainingComponentPurpose, duration: int) -> bool:
            key = (purpose, duration)
            if key not in low_duration_feasibility:
                low_duration_feasibility[key] = preflight_rowing_duration_v3(
                    purpose, duration_minutes=duration,
                    context=context_for_segment(segment_id),
                )
            return low_duration_feasibility[key]

        # Fixed content counts once physically and only satisfies quality when
        # its purpose, band, and known work amount explicitly match.
        for current_day in _dates(segment.start_date, segment.end_date):
            for index, component in enumerate(tuple(daily_components[current_day])):
                if component.physical_category is not PhysicalCategory.ROWING_SPECIFIC:
                    continue
                for requirement in requirements:
                    if requirement.exposure_id in satisfied:
                        continue
                    if (
                        component.purpose is requirement.purpose
                        and component.physiological_band == requirement.physiological_band
                        and component.quality_work_minutes is not None
                        and requirement.minimum_work_minutes <= component.quality_work_minutes <= requirement.maximum_work_minutes
                    ):
                        daily_components[current_day][index] = replace(
                            component,
                            quality_requirement_id=requirement.requirement_id,
                            quality_exposure_id=requirement.exposure_id,
                            minimum_quality_work_minutes=requirement.minimum_work_minutes,
                            maximum_quality_work_minutes=requirement.maximum_work_minutes,
                            capability_provenance=("authoritative_known_content",),
                        )
                        satisfied.add(requirement.exposure_id)
                        quality_dates.append((current_day, requirement))
                        if "user_fixed" in component.constraint_codes:
                            user_fixed_quality_dates.append((current_day, requirement))
                        break

        def spacing_ok(candidate: date, requirement: RowingComponentRequirement) -> bool:
            for prior_day, prior_requirement in quality_dates:
                required_hours = max(requirement.minimum_spacing_hours, prior_requirement.minimum_spacing_hours)
                if abs((candidate - prior_day).days) * 24 < required_hours:
                    return False
            return True

        def candidate_key(candidate: date, duration: int) -> tuple[int, int, date, int]:
            items = daily_components[candidate]
            has_strength = any(item.physical_category is PhysicalCategory.STRENGTH for item in items)
            # Hard rowing with strength is a strong soft avoidance, never a
            # hidden dose mutation.
            hard_penalty = int(has_strength and preferences.strength_plus_hard_rowing == "avoid")
            combined_penalty = int(bool(items) and preferences.combined_days == "avoid")
            typical = current_training_state.longest_comfortable_row_minutes if current_training_state else None
            duration_penalty = abs(duration - typical) if typical else duration
            return hard_penalty, combined_penalty, candidate, duration_penalty

        def residual_partition_feasible_after(quality_day: date, quality_duration: int) -> bool:
            """Prove a quality envelope leaves an exact R3 rowing partition.

            An R6 requirement is physiological only; it must never cause R4
            to strand a non-materializable physical remainder.  This is a
            small, local feasibility query, not another dose allocator.
            """
            placed_after = sum(
                component.duration_minutes
                for current_day in _dates(segment.start_date, segment.end_date)
                for component in daily_components[current_day]
                if (
                    component.allocation_segment_id == segment_id
                    and component.physical_category is PhysicalCategory.ROWING_SPECIFIC
                )
            ) + quality_duration
            residual_after = segment.rowing_specific_minutes - placed_after
            if residual_after < 0:
                return False
            if residual_after == 0:
                return True
            low_purpose = (
                TrainingComponentPurpose.RECOVERY if plan.recovery_emphasis else
                TrainingComponentPurpose.TECHNICAL if plan.technical_emphasis else
                TrainingComponentPurpose.EASY_AEROBIC
            )
            totals = {0}
            for current_day in _dates(segment.start_date, segment.end_date):
                if current_day == quality_day or any(
                    item.physical_category is PhysicalCategory.ROWING_SPECIFIC
                    for item in daily_components[current_day]
                ):
                    continue
                options = [
                    duration
                    for duration in range(1, remaining(current_day) + 1)
                    if low_duration_is_feasible(low_purpose, duration)
                ]
                totals |= {
                    total + duration
                    for total in tuple(totals)
                    for duration in options
                    if total + duration <= residual_after
                }
            return residual_after in totals

        for requirement in sorted(requirements, key=lambda item: (item.priority.value != "hard", item.priority.value != "preferred", item.exposure_id)):
            if requirement.exposure_id in satisfied:
                continue
            possibilities: list[tuple[tuple[int, int, date, int], date, int, tuple[str, ...]]] = []
            for current_day in eligible_days(
                segment, PhysicalCategory.ROWING_SPECIFIC, 1,
                purpose=requirement.purpose, lineage=requirement.exposure_id,
            ):
                if not spacing_ok(current_day, requirement):
                    continue
                for duration in range(1, remaining(current_day) + 1):
                    preflight = preflight_quality_duration_v3(
                        requirement.purpose, physiological_band=requirement.physiological_band,
                        work_minutes=requirement.desired_work_minutes, duration_minutes=duration,
                        context=context_for_segment(segment_id),
                    )
                    if preflight.feasible:
                        possibilities.append((candidate_key(current_day, duration), current_day, duration, preflight.capability_ids))
            if not possibilities:
                blocked_by_user_fixed = any(
                    abs((current_day - fixed_day).days) * 24 < max(
                        requirement.minimum_spacing_hours,
                        fixed_requirement.minimum_spacing_hours,
                    )
                    for fixed_day, fixed_requirement in user_fixed_quality_dates
                    for current_day in eligible_days(
                        segment, PhysicalCategory.ROWING_SPECIFIC, 1,
                        purpose=requirement.purpose, lineage=requirement.exposure_id,
                    )
                )
                code = "hard_quality_requirement_unplaceable" if requirement.priority is QualityRequirementPriority.HARD else "quality_requirement_deferred"
                if requirement.priority is QualityRequirementPriority.HARD:
                    infeasibilities.append(TrainingDayInfeasibility(code, segment_id, PhysicalCategory.ROWING_SPECIFIC, 0, requirement.exposure_id))
                else:
                    diagnostics.append(TrainingDayDiagnostic(
                        "user_fixed_quality_spacing_conflict" if blocked_by_user_fixed else code,
                        None, requirement.requirement_id,
                        requirement.exposure_id,
                    ))
                continue
            partition_safe = [
                item for item in possibilities
                if residual_partition_feasible_after(item[1], item[2])
            ]
            if requirement.priority is QualityRequirementPriority.PREFERRED and not partition_safe:
                diagnostics.append(TrainingDayDiagnostic(
                    "quality_requirement_deferred", None, requirement.requirement_id,
                    "no_exact_r3_partition_after_quality_envelope",
                ))
                continue
            selected = partition_safe or possibilities
            # A duration that consumes the otherwise tiny remainder is better
            # than a shorter envelope that would make R3 impossible to honour.
            _key, selected_day, duration, capability_ids = min(
                selected,
                key=lambda item: (item[0], -item[2]),
            )
            append_generated(
                selected_day, lineage=requirement.exposure_id, segment_id=segment_id,
                category=PhysicalCategory.ROWING_SPECIFIC, minutes=duration,
                purpose=requirement.purpose, quality=requirement,
                capability_provenance=tuple(f"r5:{item}" for item in capability_ids),
            )
            satisfied.add(requirement.exposure_id)
            quality_dates.append((selected_day, requirement))

        placed = sum(
            component.duration_minutes for current_day in _dates(segment.start_date, segment.end_date)
            for component in daily_components[current_day]
            if component.allocation_segment_id == segment_id and component.physical_category is PhysicalCategory.ROWING_SPECIFIC
        )
        residual = segment.rowing_specific_minutes - placed
        if residual < 0:
            infeasibilities.append(TrainingDayInfeasibility("rowing_partition_infeasible", segment_id, PhysicalCategory.ROWING_SPECIFIC, -residual))
            return

        low_purpose = (TrainingComponentPurpose.RECOVERY if plan.recovery_emphasis else
                       TrainingComponentPurpose.TECHNICAL if plan.technical_emphasis else
                       TrainingComponentPurpose.EASY_AEROBIC)
        low_candidates = [
            day for day in eligible_days(
                segment, PhysicalCategory.ROWING_SPECIFIC, 1, purpose=low_purpose,
                lineage=f"{segment_id}:quality-residual",
            )
            if not any(item.physical_category is PhysicalCategory.ROWING_SPECIFIC for item in daily_components[day])
        ]

        # Bounded deterministic DP. Each date contributes zero or one valid
        # residual component; all durations are verified through R5 first.
        states: dict[tuple[int, int], tuple[tuple[date, int], ...]] = {(0, 0): ()}
        for current_day in low_candidates:
            options = [duration for duration in range(1, remaining(current_day) + 1)
                       if low_duration_is_feasible(low_purpose, duration)]
            next_states = dict(states)
            for (total, count), placements in states.items():
                for duration in options:
                    updated = total + duration
                    if updated > residual:
                        continue
                    proposed = placements + ((current_day, duration),)
                    key = (updated, count + 1)
                    existing = next_states.get(key)
                    if existing is None or (max(value for _day, value in proposed), proposed) < (max(value for _day, value in existing), existing):
                        next_states[key] = proposed
            states = next_states
        partitions = [(count, placements) for (total, count), placements in states.items() if total == residual]
        target_exposures = current_training_state.rowing_exposures if current_training_state and current_training_state.rowing_exposures is not None else None
        current_rowing = sum(
            1 for current_day in _dates(segment.start_date, segment.end_date)
            for component in daily_components[current_day]
            if component.allocation_segment_id == segment_id and component.physical_category is PhysicalCategory.ROWING_SPECIFIC
        )
        partition = (min(
            partitions,
            key=lambda item: (
                abs(current_rowing + item[0] - target_exposures) if target_exposures is not None else max((value for _day, value in item[1]), default=0),
                max((value for _day, value in item[1]), default=0), item[0], item[1],
            ),
        )[1] if partitions else None)
        if partition is None:
            code = "residual_below_component_minimum" if 0 < residual < 25 else "rowing_partition_infeasible"
            infeasibilities.append(TrainingDayInfeasibility(code, segment_id, PhysicalCategory.ROWING_SPECIFIC, residual))
            return
        if current_training_state is None or current_training_state.rowing_exposures is None:
            diagnostics.append(TrainingDayDiagnostic("frequency_target_low_confidence", None, segment_id))
        for ordinal, (current_day, duration) in enumerate(partition, 1):
            append_generated(current_day, lineage=f"{segment_id}:low_intensity:{ordinal}", segment_id=segment_id,
                             category=PhysicalCategory.ROWING_SPECIFIC, minutes=duration, purpose=low_purpose)

    for segment in allocation.segments:
        segment_id = allocation_segment_id(segment)
        expected = {
            PhysicalCategory.ROWING_SPECIFIC: segment.rowing_specific_minutes,
            PhysicalCategory.STRENGTH: segment.strength_minutes,
            PhysicalCategory.GENERAL_AEROBIC: segment.general_aerobic_minutes,
            PhysicalCategory.OTHER: segment.other_physical_minutes,
        }
        for category, expected_minutes in expected.items():
            committed = authority_category_minutes.get((segment_id, category), 0)
            if committed > expected_minutes:
                infeasibilities.append(TrainingDayInfeasibility(
                    "authoritative_component_exceeds_r3_allocation", segment_id, category,
                    committed - expected_minutes,
                ))
        expected_strength = segment.recommended_strength_exposures
        committed_strength = authority_strength_counts.get(segment_id, 0)
        if committed_strength > expected_strength:
            infeasibilities.append(TrainingDayInfeasibility(
                "authoritative_strength_exposures_exceed_r3_allocation", segment_id,
                PhysicalCategory.STRENGTH, committed_strength - expected_strength,
            ))
        if any(
            component.physical_category is PhysicalCategory.STRENGTH
            and component.duration_minutes != segment.expected_strength_duration_minutes
            for day in expected_dates for component in daily_components[day]
            if component.allocation_segment_id == segment_id
        ):
            infeasibilities.append(TrainingDayInfeasibility(
                "strength_component_duration_mismatch", segment_id,
                PhysicalCategory.STRENGTH, 0,
            ))
        for exposure in range(committed_strength + 1, expected_strength + 1):
            sequence_before = dict(sequence_rejection_counts)
            days = eligible_days(segment, PhysicalCategory.STRENGTH, segment.expected_strength_duration_minutes)
            if not days:
                sequence_detail = sequence_conflict_detail(sequence_before)
                infeasibilities.append(TrainingDayInfeasibility(
                    "continuous_sequence_infeasible" if sequence_detail else "generated_component_capacity_infeasible", segment_id,
                    PhysicalCategory.STRENGTH, segment.expected_strength_duration_minutes,
                    sequence_detail,
                ))
                break
            # Generic R4 rowing retains its legacy direct-placement contract.
            # Once an R6 composition plan is present, however, ordinary
            # residual rowing must meet R5's exact catalog envelope, so a
            # strength candidate has to preserve that physical partition.
            rowing_safe_days = (
                [
                    current_day for current_day in days
                    if strength_day_preserves_rowing_partition(
                        segment, segment_id, current_day, expected_strength - exposure + 1,
                    )
                ]
                if segment_id in quality_plan_by_segment else days
            )
            if not rowing_safe_days:
                remaining_exposures = expected_strength - exposure + 1
                detail = joint_strength_rowing_detail(segment, segment_id, remaining_exposures)
                infeasibilities.append(TrainingDayInfeasibility(
                    "joint_strength_rowing_partition_infeasible", segment_id,
                    PhysicalCategory.STRENGTH,
                    remaining_exposures * segment.expected_strength_duration_minutes,
                    detail,
                ))
                diagnostics.append(TrainingDayDiagnostic(
                    "strength_candidate_would_strand_rowing_partition", None, segment_id, detail,
                ))
                break
            append_generated(rowing_safe_days[0], lineage=f"{segment_id}:strength:{exposure}", segment_id=segment_id,
                             category=PhysicalCategory.STRENGTH,
                             minutes=segment.expected_strength_duration_minutes,
                             purpose=TrainingComponentPurpose.STRENGTH)

        category_order = (
            (PhysicalCategory.GENERAL_AEROBIC, PhysicalCategory.ROWING_SPECIFIC, PhysicalCategory.OTHER)
            if segment.general_aerobic_supplemental_only
            else (PhysicalCategory.ROWING_SPECIFIC, PhysicalCategory.GENERAL_AEROBIC, PhysicalCategory.OTHER)
        )
        for category in category_order:
            if category is PhysicalCategory.ROWING_SPECIFIC and segment_id in quality_plan_by_segment:
                quality_plan = quality_plan_by_segment[segment_id]
                if quality_plan.rowing_specific_minutes != segment.rowing_specific_minutes:
                    # R6 refines the composition of R3 rowing minutes; it
                    # cannot replace R3 as the physical-dose authority.  A
                    # stale/empty composition budget is therefore observable,
                    # but must not silently delete the owning R3 allocation.
                    diagnostics.append(TrainingDayDiagnostic(
                        "quality_plan_r3_rowing_mismatch", None, segment_id,
                        f"r6={quality_plan.rowing_specific_minutes};r3={segment.rowing_specific_minutes}",
                    ))
                place_quality_aware_rowing(segment, segment_id, quality_plan)
                continue
            required = max(0, expected[category] - authority_category_minutes.get((segment_id, category), 0))
            general_capability = None
            if category is PhysicalCategory.GENERAL_AEROBIC and required:
                general_capability = _resolve_general_aerobic_modality(segment.general_aerobic_capabilities)
                if general_capability is None:
                    infeasibilities.append(TrainingDayInfeasibility(
                        "general_aerobic_modality_unresolved", segment_id, category, required,
                        "r3_authorized_general_aerobic_requires_enabled_non_avoided_profile_modality",
                    ))
                    diagnostics.append(TrainingDayDiagnostic(
                        "general_aerobic_modality_unresolved", None, segment_id,
                        "no_enabled_non_avoided_profile_cross_training_modality",
                    ))
                    continue
            if category is PhysicalCategory.OTHER and required:
                split_allowed = any(code in {"allow_split", "splittable"} for code in segment.other_provenance)
                one_day = eligible_days(segment, category, required)
                if not one_day and not split_allowed:
                    infeasibilities.append(TrainingDayInfeasibility(
                        "other_component_split_not_authorized", segment_id, category, required,
                    ))
                    continue
            if category is PhysicalCategory.GENERAL_AEROBIC and segment.general_aerobic_supplemental_only:
                partition = supplemental_general_aerobic_partition(segment, required, general_capability.modality if general_capability else None)
                if partition is None:
                    code = (
                        "supplemental_general_aerobic_duration_policy_conflict"
                        if (segment.general_aerobic_supplemental_max_minutes or 0)
                        < SUPPLEMENTAL_GENERAL_AEROBIC_MINIMUM_MINUTES
                        else "supplemental_general_aerobic_partition_infeasible"
                    )
                    infeasibilities.append(TrainingDayInfeasibility(
                        code, segment_id, category, required,
                        f"minimum={SUPPLEMENTAL_GENERAL_AEROBIC_MINIMUM_MINUTES};"
                        f"maximum={segment.general_aerobic_supplemental_max_minutes};"
                        "requires_strength_day=true",
                    ))
                    continue
                for index, (chosen, minutes) in enumerate(partition, start=1):
                    append_generated(chosen, lineage=f"{segment_id}:{category.value}:{index}", segment_id=segment_id,
                                     category=category, minutes=minutes, purpose=_default_purpose(category),
                                     modality=general_capability.modality if general_capability else None,
                                     capability_provenance=(
                                         (
                                             "r4:general_aerobic_modality_resolution",
                                             "r4:supplemental_general_aerobic_exact_partition",
                                             *general_capability.provenance,
                                         )
                                         if general_capability else ()
                                     ))
                    if general_capability:
                        diagnostics.append(TrainingDayDiagnostic(
                            "general_aerobic_modality_selected", chosen, segment_id,
                            f"modality={general_capability.modality.value};preference={general_capability.preference};"
                            f"familiarity={general_capability.familiarity or 'unspecified'}",
                        ))
                continue
            index = 1
            while required:
                sequence_before = dict(sequence_rejection_counts)
                candidates = eligible_days(segment, category, 1, modality=general_capability.modality if general_capability and category is PhysicalCategory.GENERAL_AEROBIC else None)
                if not candidates:
                    sequence_detail = sequence_conflict_detail(sequence_before)
                    infeasibilities.append(TrainingDayInfeasibility(
                        "continuous_sequence_infeasible" if sequence_detail else "generated_component_capacity_infeasible",
                        segment_id, category, required, sequence_detail,
                    ))
                    break
                chosen = candidates[0]
                minutes = min(required, remaining(chosen))
                if category is PhysicalCategory.GENERAL_AEROBIC and segment.general_aerobic_supplemental_max_minutes is not None:
                    minutes = min(minutes, segment.general_aerobic_supplemental_max_minutes)
                append_generated(chosen, lineage=f"{segment_id}:{category.value}:{index}", segment_id=segment_id,
                                 category=category, minutes=minutes, purpose=_default_purpose(category),
                                 modality=general_capability.modality if general_capability else None,
                                 capability_provenance=(
                                     ("r4:general_aerobic_modality_resolution", *general_capability.provenance)
                                     if general_capability else ()
                                 ))
                if general_capability:
                    diagnostics.append(TrainingDayDiagnostic(
                        "general_aerobic_modality_selected", chosen, segment_id,
                        f"modality={general_capability.modality.value};preference={general_capability.preference};"
                        f"familiarity={general_capability.familiarity or 'unspecified'}",
                    ))
                required -= minutes
                index += 1

    # Exact R3 reconciliation is required even if the result is otherwise
    # infeasible; this prevents a partial calendar from looking successful.
    for segment in allocation.segments:
        segment_id = allocation_segment_id(segment)
        all_components = [
            component for day in expected_dates for component in daily_components[day]
            if component.allocation_segment_id == segment_id
        ]
        expected = {
            PhysicalCategory.ROWING_SPECIFIC: segment.rowing_specific_minutes,
            PhysicalCategory.STRENGTH: segment.strength_minutes,
            PhysicalCategory.GENERAL_AEROBIC: segment.general_aerobic_minutes,
            PhysicalCategory.OTHER: segment.other_physical_minutes,
        }
        for category, minutes in expected.items():
            actual = sum(item.duration_minutes for item in all_components if item.physical_category is category)
            if actual != minutes:
                infeasibilities.append(TrainingDayInfeasibility(
                    "r3_category_conservation_mismatch", segment_id, category, abs(minutes - actual),
                ))
        strength_components = [item for item in all_components if item.physical_category is PhysicalCategory.STRENGTH]
        if len(strength_components) != segment.recommended_strength_exposures:
            infeasibilities.append(TrainingDayInfeasibility(
                "strength_exposure_conservation_mismatch", segment_id,
                PhysicalCategory.STRENGTH,
                abs(segment.recommended_strength_exposures - len(strength_components)),
            ))
        total = sum(item.duration_minutes for item in all_components)
        if total != segment.recommended_physical_minutes:
            infeasibilities.append(TrainingDayInfeasibility(
                "r3_total_physical_conservation_mismatch", segment_id, None,
                abs(segment.recommended_physical_minutes - total),
            ))

    if operational_sequence is not None:
        rules = {item.key: item.value for item in operational_sequence.policy.rules}
        diagnostics.append(TrainingDayDiagnostic(
            "continuous_sequence_policy_applied", None, None,
            "resolution=date_only;"
            f"quality_spacing_days={rules.get('quality_minimum_spacing_days')};"
            f"strength_spacing_days={rules.get('strength_minimum_spacing_days')};"
            f"race_recovery={rules.get('race_recovery_days_by_priority')};"
            f"race_soft_recovery={rules.get('race_soft_recovery_days_by_priority')}",
        ))
        historical_completed = sum(
            1 for fact in operational_sequence.normalized_context.historical_facts
            if fact.completed_actual is not None or fact.type.value == "race_fact"
        )
        diagnostics.append(TrainingDayDiagnostic(
            "continuous_sequence_history_coverage", None, None,
            f"completed_historical_exposures={historical_completed};"
            "planned_uncompleted_excluded=true;reported_baseline_excluded=true",
        ))
        diagnostics.append(TrainingDayDiagnostic(
            "continuous_sequence_context_summary", None, None,
            f"authoritative_exposures={sequence_authoritative_count};"
            f"accepted_generated_exposures={sequence_generated_count};"
            f"projected_items={len(projected_sequence.items)}",
        ))
        for code, count in sorted(sequence_rejection_counts.items()):
            diagnostics.append(TrainingDayDiagnostic(
                "continuous_sequence_candidate_rejections", None, code,
                f"count={count}",
            ))

    days=[]
    for day in expected_dates:
        fact=capacity_by_date[day]
        components=tuple(daily_components[day])
        if fact.fixed_rest:
            state=TrainingDayState.DESIGNATED_REST
        elif not fact.available:
            state=TrainingDayState.UNAVAILABLE
        elif components:
            state=TrainingDayState.PLANNED_TRAINING
        else:
            state=TrainingDayState.UNUSED_AVAILABLE
        codes=tuple((*fact.restriction_codes, *(restrictions.get(day, ()))))
        if day in blocked_generated_dates:
            codes=tuple((*codes, "authoritative_capacity_conflict"))
        days.append(TrainingDay(day, fact.usable_minutes, components, state,
                                tuple(authority_ids[day]), codes))
    result = TrainingDayPlanResult(
        tuple(days), tuple(diagnostics), tuple(infeasibilities), tuple(race_context),
        preferences.to_dict(),
    )
    # D.B is deliberately a bounded rearrangement of the already-valid R4
    # calendar, never a second allocator.  It runs after the original has been
    # constructed, retains every component verbatim, and evaluates only
    # date moves within the component's existing allocation segment.
    if recovery_context is not None:
        placement_context = dict(recovery_context)
        # The explicit R4 sequence argument remains the authoritative owner;
        # accept a prebuilt immutable bundle when supplied by diagnostics, but
        # never allow a direct R4 caller to accidentally skip replay.
        placement_context.setdefault("operational_sequence", operational_sequence)
        result = _apply_recovery_aware_placement(
            result, capacity_by_date=capacity_by_date, recovery_context=placement_context,
        )
    return result


def _apply_recovery_aware_placement(
    original: TrainingDayPlanResult, *, capacity_by_date: Mapping[date, DailyTrainingCapacity],
    recovery_context: Mapping[str, Any],
    candidate_paths: Mapping[str, tuple[tuple[str, date], ...]] | None = None,
    search_limits: Mapping[str, int] | None = None,
    benchmark_measurement: bool = False,
) -> TrainingDayPlanResult:
    """Select a conserved, bounded R4 arrangement; no R5/R6 is consulted."""
    constraints = recovery_context.get("dated_constraints", {})
    rest = constraints.get("rest_intent", {}) if isinstance(constraints, Mapping) else {}
    requested = rest.get("flexible_sessions_per_week") if isinstance(rest, Mapping) else None
    requested = requested if isinstance(requested, int) and requested > 0 else 0
    demanding_double_authorization = (
        constraints.get("demanding_double_authorization", "unknown")
        if isinstance(constraints, Mapping) else "unknown"
    )
    preferences = CombinedDayPreferences(**dict(original.preference_context))
    # Private benchmark seam.  The public R4 owner does not pass this
    # argument, so production remains exactly 37/240/24/12/depth-two.
    limits = dict(search_limits or {})
    max_evaluations = int(limits.get("max_evaluations", 37))
    max_first_operations = int(limits.get("max_first_operation_alternatives", 24))
    max_second_operations = int(limits.get("max_second_operation_alternatives", 12))
    max_attempts = int(limits.get("max_raw_generation_attempts", 240))
    if min(max_evaluations, max_first_operations, max_second_operations, max_attempts) < 1:
        raise ValueError("recovery_placement_search_limits_must_be_positive")
    rejection_counts: dict[str, int] = {}
    search_started = perf_counter() if benchmark_measurement else None
    search_measurement = {
        "original_candidate_evaluations": 1,
        "first_operation_evaluations": 0,
        "second_operation_evaluations": 0,
        "duplicate_generation_attempts": 0,
        "hard_ineligible_candidates": 0,
        "generation_attempts_by_allocation_period": {},
        "distinct_evaluations_by_allocation_period": {},
        "attempted_allocation_period_ids": set(),
        "evaluated_allocation_period_ids": set(),
        "operation_types_attempted": {}, "operation_types_evaluated": {},
    }
    candidate_projections: dict[str, Mapping[str, Any]] = {}
    candidate_eligibility: dict[str, dict[str, Any]] = {}
    candidate_path_observations: list[dict[str, Any]] = []
    candidate_contextual_findings: dict[str, tuple[ContextualFinding, ...]] = {}
    attachment = normalize_prospective_developmental_demand_evidence(
        recovery_context.get("prospective_developmental_demand_evidence"),
        lineages=(item.source_lineage_id for item in original.components),
    )
    protection_by_candidate: dict[str, Mapping[str, Any]] = {}
    daily_context_by_candidate: dict[str, Mapping[str, Any]] = {}
    complete_rest_accounting_by_candidate: dict[str, Mapping[str, Any]] = {}
    complete_rest_capacity_proof_by_candidate: dict[str, Mapping[str, Any]] = {}

    def as_mapping(value: Any) -> Mapping[str, Any]:
        return value if isinstance(value, Mapping) else {}

    original_protection = as_mapping(recovery_context.get("protection_requirements"))
    original_demand = as_mapping(recovery_context.get("recovery_demand"))
    source_roles = {
        str(exposure.get("source_lineage_id")): str(requirement.get("role"))
        for exposure in original_demand.get("exposure_characteristics", ())
        if isinstance(exposure, Mapping)
        for requirement in original_protection.get("developmental_considerations", ())
        if isinstance(requirement, Mapping) and str(requirement.get("exposure_id")) == str(exposure.get("exposure_id"))
    }
    primary_emphasis = next((
        item.get("primary_emphasis") for item in original_protection.get("developmental_considerations", ())
        if isinstance(item, Mapping) and item.get("primary_emphasis") is not None
    ), None)

    def protection_for_candidate(candidate_id: str, candidate_ledger: Mapping[str, Any] | None) -> Mapping[str, Any]:
        if not isinstance(candidate_ledger, Mapping):
            return {}
        demand = build_recovery_demand_context(
            exposure_ledger=candidate_ledger,
            evaluation_stage="post_materialization_candidate",
            physiological_evidence=recovery_context.get("physiological_evidence"),
        ).to_dict()
        daily_context_by_candidate[candidate_id] = build_recovery_daily_placement_context(
            candidate_id=candidate_id, exposure_ledger=candidate_ledger, recovery_demand=demand,
            capacity_by_date=capacity_by_date, dated_constraints=as_mapping(recovery_context.get("dated_constraints")),
        ).to_dict()
        candidate_roles = {
            str(exposure.get("exposure_id")): source_roles[str(exposure.get("source_lineage_id"))]
            for exposure in demand.get("exposure_characteristics", ())
            if isinstance(exposure, Mapping) and str(exposure.get("source_lineage_id")) in source_roles
        }
        result = build_protection_requirements(
            recovery_demand=demand,
            recovery_intent=as_mapping(recovery_context.get("recovery_intent")),
            dated_constraints=as_mapping(recovery_context.get("dated_constraints")),
            development_recommendation={"primary_emphasis": primary_emphasis},
            developmental_roles=candidate_roles,
            evaluation_stage="post_materialization_candidate",
        ).to_dict()
        protection_by_candidate[candidate_id] = result
        return result

    def construct_findings(
        candidate: TrainingDayPlanResult, *, candidate_id: str,
        candidate_ledger: Mapping[str, Any] | None = None,
    ) -> tuple[ContextualFinding, ...]:
        controlled = recovery_context.get("_test_contextual_findings")
        if callable(controlled):
            return tuple(controlled(candidate_id, candidate))
        """Build candidate-local evidence without turning it into a score.

        The relationship inventory is deliberately based on stable component
        lineage, rather than on a candidate's currently applicable pairs.  It
        means a relationship that has ceased to apply has an explicit,
        evaluated ``supported_not_applicable`` record instead of disappearing
        from the comparison payload.
        """
        values: list[ContextualFinding] = []
        component_dates = {
            component.source_lineage_id: day.date
            for day in candidate.days for component in day.components
        }
        components = tuple(sorted(candidate.components, key=lambda item: item.source_lineage_id))
        for day in candidate.days:
            for component in day.components:
                primary_easy = component.primary and component.purpose is TrainingComponentPurpose.EASY_AEROBIC
                role_evidence = (
                    "not_evaluated" if primary_easy
                    else "material_unknown" if component.primary
                    else "nonessential_unknown"
                )
                role_materiality = "material" if primary_easy or component.primary else "nonessential"
                values.append(ContextualFinding(
                    f"component:{component.source_lineage_id}:developmental_protection", ("r4_component",),
                    (component.source_lineage_id,), "component_placement", (day.date,),
                    "primary_easy_endurance_requires_contextual_protection" if primary_easy else "component_role_not_authoritatively_enriched", "applicable",
                    # Establishing a developmental role is not evidence that
                    # this candidate placement is suitable.  Generated roles
                    # are likewise not silently downgraded when the component
                    # is primary and therefore decision-relevant.
                    role_evidence, role_materiality,
                    ("role_identification_is_not_placement_suitability", "date_recomputed_from_candidate", "generated_role_not_invented"),
                ))
        # With canonical evidence, C.2 is the owner of relationship
        # applicability.  Rebuild it from the projected ledger rather than
        # creating unrestricted category-pair interactions in R4.
        protection = protection_for_candidate(candidate_id, candidate_ledger)
        complete_rest_accounting_by_candidate[candidate_id] = build_complete_rest_period_accounting(
            candidate_id=candidate_id, candidate=candidate,
            daily_context=daily_context_by_candidate.get(candidate_id, {}),
            dated_constraints=as_mapping(recovery_context.get("dated_constraints")),
        ).to_dict()
        complete_rest_capacity_proof_by_candidate[candidate_id] = build_complete_rest_capacity_proof(
            candidate_id=candidate_id, candidate=candidate,
            daily_context=daily_context_by_candidate.get(candidate_id, {}),
            rest_accounting=complete_rest_accounting_by_candidate[candidate_id],
        ).to_dict()

        # D.B.3c recovery findings reuse the already-built daily accounting
        # rather than introducing a second recovery model.  Identities are
        # allocation-period/date semantic keys; their dates, applicability and
        # evidence state are rebuilt for every projected candidate.
        proof_by_period = {
            str(item.get("allocation_period_id")): item
            for item in complete_rest_capacity_proof_by_candidate[candidate_id].get("periods", ())
            if isinstance(item, Mapping)
        }
        for period in complete_rest_accounting_by_candidate[candidate_id].get("periods", ()):
            if not isinstance(period, Mapping):
                continue
            period_id = str(period.get("allocation_period_id"))
            start = date.fromisoformat(str(period.get("start_date")))
            end = date.fromisoformat(str(period.get("end_date")))
            period_dates = (start, end) if start != end else (start,)
            requested_rest = period.get("flexible_rest_preference_sessions_per_week")
            rest_status = str(period.get("flexible_rest_status"))
            additional = period.get("additional_flexible_rest_requested")
            if rest_status == "satisfied_by_supported_opportunity":
                rest_evidence, rest_applicability, rest_rationale = (
                    "supported_favorable", "applicable",
                    ("supported_flexible_rest_preference_satisfied", "calendar_level_opportunity_not_physiological_feasibility"),
                )
            elif isinstance(requested_rest, int) and requested_rest > 0 and isinstance(additional, int) and additional > 0:
                rest_evidence, rest_applicability, rest_rationale = (
                    "supported_concern", "applicable",
                    ("supported_flexible_rest_preference_unsatisfied", "flexible_preference_is_not_hard_eligibility"),
                )
            elif requested_rest is None:
                rest_evidence, rest_applicability, rest_rationale = (
                    "supported_not_applicable", "not_applicable_after_candidate_evaluation",
                    ("no_supported_flexible_rest_preference",),
                )
            else:
                rest_evidence, rest_applicability, rest_rationale = (
                    "not_evaluated", "applicable", ("rest_preference_evidence_not_decisive",),
                )
            values.append(ContextualFinding(
                f"recovery:flexible_complete_rest:{period_id}",
                ("complete_rest_period_accounting", "recovery_intent"), (),
                "allocation_period_complete_rest", period_dates,
                "flexible_complete_rest_preference", rest_applicability,
                rest_evidence, "contextual", rest_rationale,
            ))
            for record in period.get("date_classifications", ()):
                if not isinstance(record, Mapping) or not record.get("date"):
                    continue
                current = date.fromisoformat(str(record["date"]))
                classification = str(record.get("classification"))
                finding_id = f"recovery:daily_rest_context:{period_id}:{current.isoformat()}"
                if classification == "fixed_complete_rest":
                    evidence, applicability, rationale = "supported_not_applicable", "not_applicable_after_candidate_evaluation", ("explicit_fixed_complete_rest", "fixed_rest_not_automatically_flexible_preference")
                elif classification == "fixed_rest_conflicts_with_physical_exposure":
                    evidence, applicability, rationale = "supported_concern", "applicable", ("fixed_rest_conflict_preserved_for_existing_hard_eligibility",)
                elif classification == "active_recovery_is_physical_not_complete_rest":
                    evidence, applicability, rationale = "not_evaluated", "applicable", ("explicit_active_recovery_is_physical_training", "active_recovery_not_inferred_from_intensity")
                elif classification == "easy_endurance_is_physical_not_complete_rest":
                    evidence, applicability, rationale = "not_evaluated", "applicable", ("easy_endurance_is_developmentally_distinct_from_recovery",)
                elif classification == "unavailable_not_established_rest":
                    evidence, applicability, rationale = "supported_not_applicable", "not_applicable_after_candidate_evaluation", ("unavailable_date_is_not_complete_rest",)
                elif classification == "authoritative_physical_occurrence_unknown_duration":
                    evidence, applicability, rationale = "material_unknown", "applicable", ("known_physical_occurrence_excludes_complete_rest", "duration_not_invented")
                elif classification == "authoritative_physical_commitment":
                    evidence, applicability, rationale = "supported_not_applicable", "not_applicable_after_candidate_evaluation", ("known_physical_commitment_excludes_complete_rest",)
                elif classification == "eligible_empty_available_date":
                    evidence, applicability, rationale = "not_evaluated", "applicable", ("unallocated_capacity_does_not_establish_recovery_intent",)
                else:
                    evidence, applicability, rationale = "not_evaluated", "applicable", ("candidate_specific_rest_context_recomputed", classification)
                values.append(ContextualFinding(
                    finding_id, ("recovery_daily_placement_context", "complete_rest_period_accounting"), (),
                    "daily_complete_rest_context", (current,), classification,
                    applicability, evidence, "contextual", rationale,
                ))
            configured_planned_dates = tuple(sorted(
                date.fromisoformat(str(item))
                for item in as_mapping(recovery_context.get("dated_constraints")).get("planned_complete_rest_dates", ())
                if isinstance(item, str) and start <= date.fromisoformat(item) <= end
            ))
            supported_planned_dates = {str(item) for item in period.get("planned_complete_rest_dates", ())}
            for current in configured_planned_dates:
                supported = current.isoformat() in supported_planned_dates
                values.append(ContextualFinding(
                    f"recovery:planned_complete_rest:{period_id}:{current.isoformat()}",
                    ("complete_rest_period_accounting", "dated_constraints"), (),
                    "planned_complete_rest_opportunity", (current,),
                    "supported_planned_complete_rest_opportunity", "applicable",
                    "supported_favorable" if supported and rest_status == "satisfied_by_supported_opportunity" else "supported_concern" if isinstance(requested_rest, int) and requested_rest > 0 else "supported_not_applicable",
                    "contextual", (
                        "planned_opportunity_is_not_physiological_feasibility",
                        "planned_date_not_complete_rest_in_this_candidate" if not supported else "planned_date_supported_in_this_candidate",
                    ),
                ))
            for limitation in period.get("limitations", ()):
                if limitation not in {"fixed_rest_counting_semantics_unresolved", "partial_period_preference_not_prorated"}:
                    continue
                values.append(ContextualFinding(
                    f"recovery:rest_semantics:{period_id}:{limitation}",
                    ("complete_rest_period_accounting",), (), "allocation_period_rest_semantics",
                    period_dates, str(limitation), "applicable", "material_unknown", "material",
                    ("rest_counting_or_period_semantics_unresolved",),
                ))
            proof = proof_by_period.get(period_id)
            if proof:
                classification = str(proof.get("classification"))
                if classification == "proven_aggregate_capacity_shortfall":
                    evidence, rationale = "supported_concern", ("candidate_independent_optimistic_capacity_shortfall", "does_not_recommend_workload_reduction")
                elif classification == "supported_rest_preference_satisfied":
                    # Preference satisfaction is already represented by the
                    # matched flexible-rest finding.  The proof confirms its
                    # mathematical context but must not duplicate that
                    # candidate-specific benefit in comparison.
                    evidence, rationale = "not_evaluated", ("capacity_proof_confirms_supported_rest_preference", "preference_benefit_represented_by_rest_finding", "not_recovery_feasibility")
                elif classification == "aggregate_capacity_sufficient_placement_unproven":
                    evidence, rationale = "not_evaluated", ("aggregate_capacity_is_not_recovery_feasibility", "placement_unproven")
                elif classification == "insufficient_eligible_rest_dates":
                    evidence, rationale = "supported_concern", ("insufficient_supported_rest_dates", "flexible_preference_is_not_hard_eligibility")
                else:
                    evidence, rationale = "material_unknown", ("capacity_or_rest_evidence_unresolved",)
                values.append(ContextualFinding(
                    f"recovery:capacity_proof:{period_id}",
                    ("complete_rest_capacity_proof", "complete_rest_period_accounting", "recovery_daily_placement_context"), (),
                    "allocation_period_capacity_proof", period_dates, classification,
                    "applicable", evidence, "material" if evidence == "material_unknown" else "contextual", rationale,
                ))
        exposure_by_id = {
            str(item.get("exposure_id")): item
            for item in as_mapping(protection).get("developmental_considerations", ())
            if isinstance(item, Mapping)
        }
        if protection:
            def exposure_lineage(exposure_id: str) -> str:
                return next((
                    str(item.get("source_lineage_id")) for item in candidate_ledger.get("exposures", ())
                    if isinstance(item, Mapping) and str(item.get("exposure_id")) == exposure_id
                ), exposure_id)

            def exposure_date(exposure_id: str) -> tuple[date, ...]:
                value = next((
                    item.get("date") for item in candidate_ledger.get("exposures", ())
                    if isinstance(item, Mapping) and str(item.get("exposure_id")) == exposure_id
                ), None)
                return () if not value else (date.fromisoformat(str(value)),)

            for requirement in protection.get("developmental_considerations", ()):
                if not isinstance(requirement, Mapping):
                    continue
                exposure_id = str(requirement.get("exposure_id"))
                source = next((
                    str(item.get("source_lineage_id")) for item in candidate_ledger.get("exposures", ())
                    if isinstance(item, Mapping) and str(item.get("exposure_id")) == exposure_id
                ), exposure_id)
                current_date = next((
                    date.fromisoformat(str(item.get("date"))) for item in candidate_ledger.get("exposures", ())
                    if isinstance(item, Mapping) and str(item.get("exposure_id")) == exposure_id and item.get("date")
                ), None)
                role = str(requirement.get("role") or "unknown")
                consideration = str(requirement.get("consideration") or "role_unknown_not_invented")
                values.append(ContextualFinding(
                    f"protection:developmental:{source}:{consideration}",
                    tuple(sorted({"protection_requirements", *tuple(requirement.get("evidence_provenance", ()))})),
                    (source,), "developmental_protection", () if current_date is None else (current_date,),
                    consideration, "applicable",
                    "not_evaluated" if role == "primary_developmental" else "material_unknown" if role == "unknown" else "nonessential_unknown",
                    "material" if role in {"primary_developmental", "unknown"} else "contextual",
                    ("developmental_importance_is_not_placement_suitability", *tuple(protection.get("limitations", ()))),
                ))
            for guidance in protection.get("race_shadow_guidance", ()):
                if not isinstance(guidance, Mapping):
                    continue
                exposure_id = str(guidance.get("exposure_id"))
                lineage = exposure_lineage(exposure_id)
                classification = str(guidance.get("classification") or guidance.get("status"))
                values.append(ContextualFinding(
                    f"protection:race:{lineage}:{classification}", ("protection_requirements", str(guidance.get("policy_id") or "OP-18")),
                    (lineage,), "competition_protection", exposure_date(exposure_id), classification,
                    "applicable", "material_unknown" if "insufficient" in classification else "not_evaluated", "material",
                    ("competition_protection_is_advisory", "candidate_specific_protection_recomputed"),
                ))
            for assessment in protection.get("assessment_considerations", ()):
                if not isinstance(assessment, Mapping):
                    continue
                exposure_id = str(assessment.get("exposure_id"))
                lineage = exposure_lineage(exposure_id)
                values.append(ContextualFinding(
                    f"protection:assessment:{lineage}:{assessment.get('assessment_id')}",
                    ("protection_requirements", *tuple(assessment.get("policy_ids", ()))), (lineage,),
                    "assessment_protection", exposure_date(exposure_id), "assessment_interaction_consideration",
                    "applicable", "material_unknown" if assessment.get("full_session_duration_status") == "unknown_not_invented" else "not_evaluated", "material",
                    ("assessment_authority_and_timing_not_invented",),
                ))
            for context in protection.get("competition_context", ()):
                if not isinstance(context, Mapping):
                    continue
                exposure_ids = tuple(str(item) for item in context.get("event_ids", ()))
                lineage = tuple(sorted(exposure_lineage(item) for item in exposure_ids))
                dates = tuple(sorted(day for item in exposure_ids for day in exposure_date(item)))
                values.append(ContextualFinding(
                    f"protection:competition_context:{context.get('context_id')}",
                    ("protection_requirements", str(context.get("policy_id") or "OP-19")), lineage,
                    str(context.get("kind") or "competition_context"), dates, "competition_contextual_relationship",
                    "applicable", "not_evaluated", "contextual", ("candidate_specific_protection_recomputed",),
                ))
            current_interactions: dict[str, Mapping[str, Any]] = {}
            for interaction in protection.get("interaction_findings", ()):
                if not isinstance(interaction, Mapping):
                    continue
                rowing_id, strength_id = str(interaction.get("rowing_exposure_id")), str(interaction.get("strength_exposure_id"))
                source_ids = []
                for exposure_id in (rowing_id, strength_id):
                    source_ids.append(next((str(item.get("source_lineage_id")) for item in candidate_ledger.get("exposures", ()) if isinstance(item, Mapping) and str(item.get("exposure_id")) == exposure_id), exposure_id))
                identity = f"protection:interaction:{min(source_ids)}:{max(source_ids)}:{interaction.get('relationship')}"
                current_interactions[identity] = interaction
                dates = tuple(sorted(
                    date.fromisoformat(str(item.get("date"))) for item in candidate_ledger.get("exposures", ())
                    if isinstance(item, Mapping) and str(item.get("exposure_id")) in {rowing_id, strength_id} and item.get("date")
                ))
                status = str(interaction.get("status") or "unresolved_evidence")
                evidence = "material_unknown" if status == "unresolved_evidence" else "supported_concern" if "protect" in status else "not_evaluated"
                supplied_provenance = {
                    str(provenance)
                    for item in candidate_ledger.get("exposures", ())
                    if isinstance(item, Mapping) and str(item.get("exposure_id")) in {rowing_id, strength_id}
                    for provenance in item.get("evidence_provenance", ())
                }
                values.append(ContextualFinding(
                    identity, tuple(sorted({"protection_requirements", *tuple(interaction.get("policy_ids", ()),), *supplied_provenance})), tuple(sorted(source_ids)),
                    str(interaction.get("relationship")), dates, str(interaction.get("consideration")), "applicable",
                    evidence, "material" if evidence in {"material_unknown", "supported_concern"} else "contextual",
                    (status, "candidate_specific_protection_recomputed"),
                ))
            # The original protection inventory defines which prior supported
            # relationship is being matched.  Its absence after an actual
            # candidate rebuild is evidence of non-applicability, not omission.
            for interaction in original_protection.get("interaction_findings", ()):
                if not isinstance(interaction, Mapping):
                    continue
                source_ids = []
                for exposure_id in (str(interaction.get("rowing_exposure_id")), str(interaction.get("strength_exposure_id"))):
                    original = next((item for item in original_demand.get("exposure_characteristics", ()) if isinstance(item, Mapping) and str(item.get("exposure_id")) == exposure_id), {})
                    source_ids.append(str(as_mapping(original).get("source_lineage_id") or exposure_id))
                identity = f"protection:interaction:{min(source_ids)}:{max(source_ids)}:{interaction.get('relationship')}"
                if identity in current_interactions:
                    continue
                dates = tuple(sorted(component_dates[item] for item in source_ids if item in component_dates))
                supplied_provenance = {
                    str(provenance)
                    for item in candidate_ledger.get("exposures", ())
                    if isinstance(item, Mapping) and str(item.get("source_lineage_id")) in set(source_ids)
                    for provenance in item.get("evidence_provenance", ())
                }
                values.append(ContextualFinding(
                    identity, tuple(sorted({"protection_requirements", *tuple(interaction.get("policy_ids", ()),), *supplied_provenance})), tuple(sorted(source_ids)),
                    str(interaction.get("relationship")), dates, str(interaction.get("consideration")),
                    "not_applicable_after_candidate_evaluation", "supported_not_applicable", "contextual",
                    ("candidate_specific_protection_recomputed", "relationship_conditions_not_present"),
                ))
            return tuple(sorted(values, key=lambda item: item.finding_id))

        # Direct R4 callers without the canonical evidence retain the compact
        # component-level fallback.  It intentionally does not claim C.2
        # protection integration that it cannot support.
        for left, right in combinations(components, 2):
            categories = {left.physical_category, right.physical_category}
            if categories != {PhysicalCategory.STRENGTH, PhysicalCategory.ROWING_SPECIFIC}:
                continue
            left_date = component_dates[left.source_lineage_id]
            right_date = component_dates[right.source_lineage_id]
            gap = abs((left_date - right_date).days)
            lineage = tuple(sorted((left.source_lineage_id, right.source_lineage_id)))
            finding_id = f"relationship:{lineage[0]}:{lineage[1]}:strength_rowing_context"
            affected_dates = (left_date, right_date)
            rowing = left if left.physical_category is PhysicalCategory.ROWING_SPECIFIC else right
            rowing_role = _sequence_role(rowing.physical_category, rowing.purpose)
            demanding = rowing_role in {
                TrainingRole.THRESHOLD_AT, TrainingRole.RACE_SPECIFIC_TR,
                TrainingRole.ANAEROBIC_AN, TrainingRole.POWER_PP,
            }
            if gap == 0 and demanding and demanding_double_authorization == "unknown":
                evidence, applicability, materiality, rationale = (
                    "material_unknown", "applicable", "material",
                    ("demanding_double_authorization_unknown", "candidate_pair_evaluated"),
                )
            elif gap <= 1 and demanding:
                evidence, applicability, materiality, rationale = (
                    "supported_concern", "applicable", "material",
                    ("existing_sequence_relationship_evaluated", "candidate_pair_evaluated"),
                )
            elif gap == 0:
                evidence, applicability, materiality, rationale = (
                    "not_evaluated", "applicable", "contextual",
                    ("combination_authorization_not_suitability", "candidate_pair_evaluated"),
                )
            else:
                evidence, applicability, materiality, rationale = (
                    "supported_not_applicable", "not_applicable_after_candidate_evaluation", "contextual",
                    ("candidate_pair_evaluated", "relationship_conditions_not_present"),
                )
            values.append(ContextualFinding(
                finding_id, ("r4_candidate_projection", "existing_sequence_context"), lineage,
                "strength_rowing_relationship", affected_dates,
                "combination_authorization_and_protection", applicability, evidence,
                materiality, rationale,
            ))
        return tuple(sorted(values, key=lambda item: item.finding_id))

    def projected_component_payloads(candidate: TrainingDayPlanResult):
        return tuple(
            {
                "component_id": component.component_id,
                "source_lineage_id": component.source_lineage_id,
                "date": day.date.isoformat(),
                "authority": component.authority.value,
                "physical_category": component.physical_category.value,
                "modality": component.modality.value if component.modality else None,
                "purpose": component.purpose.value,
                "physiological_band": component.physiological_band,
                "duration_minutes": component.duration_minutes,
                "quality_work_minutes": component.quality_work_minutes,
                "developmental_demand_evidence": (
                    dict(attachment.get(component.source_lineage_id, {}))
                ),
            }
            for day in candidate.days for component in day.components
        )

    canonical_ledger = recovery_context.get("exposure_ledger")
    original_projection_ledger: Mapping[str, Any] | None = None
    if isinstance(canonical_ledger, Mapping):
        original_projection_ledger = project_prospective_candidate_exposure_ledger(
            canonical_ledger=canonical_ledger, candidate_id="original",
            components=projected_component_payloads(original),
        )

    def reject(code: str, *, candidate_key: str | None = None) -> None:
        rejection_counts[code] = rejection_counts.get(code, 0) + 1
        search_measurement["hard_ineligible_candidates"] += 1
        if candidate_key is not None:
            candidate_eligibility[candidate_key] = {
                "candidate_id": candidate_key,
                "eligibility": "ineligible",
                "reason": code,
                "guard_reasons": (),
            }

    def candidate_id(mapping: Mapping[str, date]) -> str:
        return "|".join(f"{key}@{mapping[key].isoformat()}" for key in sorted(mapping))

    original_places = {item.component_id: day.date for day in original.days for item in day.components}
    movable = [item for item in original.components if item.authority is ComponentAuthority.GENERATED]
    component_periods = {item.component_id: item.allocation_segment_id for item in movable}
    def record_attempt(component_id: str, depth: int) -> None:
        period = component_periods[component_id]
        generated = search_measurement["generation_attempts_by_allocation_period"]
        generated[period] = generated.get(period, 0) + 1
        search_measurement["attempted_allocation_period_ids"].add(period)
        kinds = search_measurement["operation_types_attempted"]
        kinds[f"move_depth_{depth}"] = kinds.get(f"move_depth_{depth}", 0) + 1
    def record_evaluation(mapping: Mapping[str, date], depth: int) -> None:
        bucket = "first_operation_evaluations" if depth == 1 else "second_operation_evaluations"
        search_measurement[bucket] += 1
        kinds = search_measurement["operation_types_evaluated"]
        kinds[f"move_depth_{depth}"] = kinds.get(f"move_depth_{depth}", 0) + 1
        evaluated = search_measurement["distinct_evaluations_by_allocation_period"]
        for component_id in mapping:
            period = component_periods[component_id]
            evaluated[period] = evaluated.get(period, 0) + 1
            search_measurement["evaluated_allocation_period_ids"].add(period)
    def in_segment(component: TrainingComponent, target: date) -> bool:
        _prefix, start, end = component.allocation_segment_id.split(":", 2)
        return date.fromisoformat(start) <= target <= date.fromisoformat(end)
    def target_is_eligible(component: TrainingComponent, target: TrainingDay) -> bool:
        fact = capacity_by_date[target.date]
        return (
            in_segment(component, target.date)
            and target.date != original_places[component.component_id]
            and target.state not in {TrainingDayState.UNAVAILABLE, TrainingDayState.DESIGNATED_REST}
            and fact.available and not fact.fixed_rest
            and fact.permits(component.physical_category, component.modality)
        )
    def build(mapping: Mapping[str, date]) -> TrainingDayPlanResult | None:
        current_candidate_id = candidate_id(mapping)
        buckets: dict[date, list[TrainingComponent]] = {item.date: [] for item in original.days}
        for old_day in original.days:
            for component in old_day.components:
                buckets[mapping.get(component.component_id, old_day.date)].append(component)
        rebuilt=[]
        for old_day in original.days:
            components=tuple(replace(component, sequence=index + 1) for index, component in enumerate(buckets[old_day.date]))
            fact=capacity_by_date[old_day.date]
            if components and (not fact.available or fact.fixed_rest or sum(item.duration_minutes for item in components) > fact.usable_minutes):
                reject("daily_capacity_or_fixed_rest", candidate_key=current_candidate_id)
                return None
            state=(TrainingDayState.DESIGNATED_REST if fact.fixed_rest else TrainingDayState.UNAVAILABLE if not fact.available else TrainingDayState.PLANNED_TRAINING if components else TrainingDayState.UNUSED_AVAILABLE)
            rebuilt.append(TrainingDay(old_day.date, old_day.available_minutes, components, state, old_day.authority_ids, old_day.compatibility_diagnostics))
        candidate = TrainingDayPlanResult(tuple(rebuilt), original.diagnostics, original.infeasibilities, original.race_events, original.preference_context)
        candidate_ledger: Mapping[str, Any] | None = None
        if original_projection_ledger is not None:
            candidate_ledger = project_prospective_candidate_exposure_ledger(
                canonical_ledger=original_projection_ledger, candidate_id=candidate_id(mapping),
                components=projected_component_payloads(candidate),
            )
            candidate_projections[candidate_id(mapping)] = candidate_ledger["candidate_projection"]
        # This is the same hard combination ceiling R4 applied when it first
        # constructed the calendar.  A candidate must not acquire capacity by
        # bypassing that already-authoritative condition.
        if preferences.maximum_combined_days_per_week is not None:
            combined_by_week: dict[date, int] = {}
            for day in candidate.days:
                week = day.date - timedelta(days=day.date.weekday())
                combined_by_week[week] = combined_by_week.get(week, 0) + int(day.combined_day)
            if any(count > preferences.maximum_combined_days_per_week for count in combined_by_week.values()):
                reject("maximum_combined_days_per_week", candidate_key=current_candidate_id)
                return None
        sequence = recovery_context.get("operational_sequence")
        if sequence is not None:
            projected = ProjectedSequenceState()
            for race_day_text, priority, _event_name, _race_type in sequence.normalized_context.race_context:
                race_day = date.fromisoformat(race_day_text)
                projected = projected.with_item(ProjectedSequenceItem(
                    f"race:{race_day.isoformat()}:{priority}", race_day, TrainingRole.RACE,
                    authoritative=True, source=f"race:{priority}",
                ))
            for day in candidate.days:
                for component in day.components:
                    role = _sequence_role(component.physical_category, component.purpose)
                    if role is None:
                        continue
                    decision = evaluate_sequence_constraint(
                        sequence.normalized_context, sequence.physiological_state,
                        _sequence_need(lineage=component.source_lineage_id, role=role, minutes=component.duration_minutes, candidate_date=day.date),
                        day.date, sequence.policy, projected=projected,
                    )
                    if decision.eligibility is SequenceEligibility.PROHIBITED:
                        reject("continuous_sequence", candidate_key=current_candidate_id)
                        candidate_eligibility[current_candidate_id]["guard_reasons"] = decision.hard_rejection_reasons
                        return None
                    projected = projected.with_item(ProjectedSequenceItem(
                        component.component_id, day.date, role,
                        PhysiologicalCredit(role, 1, component.duration_minutes, True),
                        authoritative=component.authority is ComponentAuthority.AUTHORITATIVE,
                        source="candidate_authoritative" if component.authority is ComponentAuthority.AUTHORITATIVE else "candidate_generated",
                    ))
        candidate_eligibility[current_candidate_id] = {
            "candidate_id": current_candidate_id,
            "eligibility": "eligible",
            "reason": None,
            "guard_reasons": (),
        }
        candidate_contextual_findings[current_candidate_id] = construct_findings(
            candidate, candidate_id=current_candidate_id, candidate_ledger=candidate_ledger,
        )
        return candidate
    def placement_metrics(candidate: TrainingDayPlanResult) -> tuple[int, int, int]:
        """Evidence-qualified comparison inputs, not an implicit dose ranking."""
        by_week: dict[date, list[TrainingDay]] = {}
        for day in candidate.days: by_week.setdefault(day.date - timedelta(days=day.date.weekday()), []).append(day)
        fulfilled=sum(1 for rows in by_week.values() if len(rows) == 7 and sum(not row.components for row in rows) >= requested) if requested else 0
        combined=sum(day.combined_day for day in candidate.days)
        hard_pairings = sum(
            1 for day in candidate.days
            if any(item.physical_category is PhysicalCategory.STRENGTH for item in day.components)
            and any(_sequence_role(item.physical_category, item.purpose) in {
                TrainingRole.THRESHOLD_AT, TrainingRole.RACE_SPECIFIC_TR,
                TrainingRole.ANAEROBIC_AN, TrainingRole.POWER_PP,
            } for item in day.components)
        )
        return fulfilled, combined, hard_pairings
    candidates=[({}, original)]
    candidate_ids={candidate_id({})}
    attempts=0
    # Test-only observation hook for proving that two operation orders reach
    # the same final calendar through the production candidate builder.  It
    # has no effect unless a caller supplies explicit paths.
    for path_name, operations in sorted((candidate_paths or {}).items()):
        mapping: dict[str, date] = {}
        final_candidate: TrainingDayPlanResult | None = None
        for depth, (component_id, target_date) in enumerate(operations, start=1):
            # Explicit test/benchmark paths use the same builder as generated
            # operations.  Count them so retained candidates reconcile with
            # raw-attempt and depth counters; production never supplies paths.
            attempts += 1
            record_attempt(component_id, depth)
            mapping[component_id] = target_date
            final_candidate = build(mapping)
        final_id = candidate_id(mapping)
        candidate_path_observations.append({
            "path": path_name,
            "candidate_id": final_id,
            "eligibility": candidate_eligibility.get(final_id, {}).get("eligibility", "not_evaluated"),
            "guard_reasons": candidate_eligibility.get(final_id, {}).get("guard_reasons", ()),
            "deduplicated": final_id in candidate_ids,
        })
        if final_candidate is not None and final_id not in candidate_ids:
            candidates.append((dict(mapping), final_candidate))
            candidate_ids.add(final_id)
            record_evaluation(mapping, len(operations))
    # First-operation budget is 24 and only uses dates in the existing R3 segment.
    for component in sorted(movable, key=lambda item: item.component_id):
        for target in original.days:
            if attempts >= max_attempts or len(candidates) >= min(max_evaluations, 1 + max_first_operations): break
            if not target_is_eligible(component, target):
                continue
            attempts += 1
            record_attempt(component.component_id, 1)
            mapping={component.component_id: target.date}
            candidate=build(mapping)
            if candidate is not None and candidate_id(mapping) not in candidate_ids:
                candidates.append((mapping, candidate))
                candidate_ids.add(candidate_id(mapping))
                record_evaluation(mapping, 1)
            elif candidate is not None:
                search_measurement["duplicate_generation_attempts"] += 1
        if attempts >= max_attempts or len(candidates) >= min(max_evaluations, 1 + max_first_operations): break
    # A second bounded operation is permitted only after a valid first state.
    # It is intentionally capped at twelve additional full evaluations.
    for first_mapping, _first_candidate in tuple(candidates[1:]):
        if attempts >= max_attempts or len(candidates) >= max_evaluations:
            break
        for component in sorted(movable, key=lambda item: item.component_id):
            if component.component_id in first_mapping:
                continue
            for target in original.days:
                if attempts >= max_attempts or len(candidates) >= max_evaluations:
                    break
                if not target_is_eligible(component, target):
                    continue
                attempts += 1
                record_attempt(component.component_id, 2)
                mapping = {**first_mapping, component.component_id: target.date}
                candidate = build(mapping)
                if candidate is not None and candidate_id(mapping) not in candidate_ids:
                    candidates.append((mapping, candidate))
                    candidate_ids.add(candidate_id(mapping))
                    record_evaluation(mapping, 2)
                elif candidate is not None:
                    search_measurement["duplicate_generation_attempts"] += 1
    candidate_contextual_findings["original"] = construct_findings(
        original, candidate_id="original", candidate_ledger=original_projection_ledger,
    )
    comparison_evidence: dict[str, Mapping[str, Any]] = {}
    for mapping, candidate in candidates[1:]:
        key = candidate_id(mapping)
        comparison_evidence[key] = compare_contextual_findings(
            candidate_contextual_findings["original"], candidate_contextual_findings[key],
        )
    dominated_candidate_ids = {
        candidate_id(left_mapping)
        for left_mapping, _left in candidates[1:]
        if any(
            compare_contextual_findings(
                candidate_contextual_findings[candidate_id(left_mapping)],
                candidate_contextual_findings[candidate_id(right_mapping)],
            )["supported_dominance"]
            for right_mapping, _right in candidates[1:]
            if candidate_id(right_mapping) != candidate_id(left_mapping)
        )
    }
    # A flexible-rest count is a supported preference, not an automatic
    # recovery win.  It can select an alternative only when the existing
    # combined-training evidence is no worse; all other trade-offs retain the
    # original calendar until a richer applicable finding exists.
    original_metrics = placement_metrics(original)
    supported: list[tuple[Mapping[str, date], TrainingDayPlanResult]] = []
    unresolved_tradeoffs = False
    for mapping, candidate in candidates[1:]:
        candidate_metrics = placement_metrics(candidate)
        improves_rest = candidate_metrics[0] > original_metrics[0]
        # A deliberate combination is not a regression when the existing
        # athlete preference explicitly prefers combined days.  Hard
        # strength-plus-quality pairings still never improve this comparison.
        combination_is_no_worse = (
            candidate_metrics[1] >= original_metrics[1]
            if preferences.combined_days == "preferred"
            else candidate_metrics[1] <= original_metrics[1]
        )
        no_supported_regression = combination_is_no_worse and candidate_metrics[2] <= original_metrics[2]
        comparison = comparison_evidence[candidate_id(mapping)]
        if comparison["supported_dominance"] and candidate_id(mapping) not in dominated_candidate_ids:
            supported.append((mapping, candidate))
        elif improves_rest and no_supported_regression and not comparison["unmatched_material"] and candidate_id(mapping) not in dominated_candidate_ids:
            supported.append((mapping, candidate))
        elif improves_rest:
            unresolved_tradeoffs = True
    if supported:
        selected_mapping, selected = min(supported, key=lambda pair: candidate_id(pair[0]))
        # This is a deterministic provisional calendar choice, not a claim
        # that a preference for combination establishes physiological
        # compatibility, demanding-double authorization, or recovery proof.
        selection_status = "supported_dominance_selection" if comparison_evidence[candidate_id(selected_mapping)]["supported_dominance"] else "provisional_contextual_preference_selection"
    else:
        selected_mapping, selected = {}, original
        selection_status = "original_candidate_retained_unresolved_tradeoff" if unresolved_tradeoffs else "original_candidate_retained"
    selected_id=candidate_id(selected_mapping)
    changes=[{"component_id": key, "source_lineage_id": next(item.source_lineage_id for item in original.components if item.component_id == key), "from": original_places[key].isoformat(), "to": value.isoformat()} for key,value in sorted(selected_mapping.items())]
    proof=[]
    if requested:
        by_week: dict[date, list[TrainingDay]]={}
        for day in original.days: by_week.setdefault(day.date-timedelta(days=day.date.weekday()),[]).append(day)
        for week, rows in sorted(by_week.items()):
            if len(rows) != 7: continue
            total=sum(day.total_physical_minutes for day in rows)
            usable=sorted((day.available_minutes for day in rows if not capacity_by_date[day.date].fixed_rest and capacity_by_date[day.date].available), reverse=True)
            # Optimistic upper bound: reserve the lowest-capacity eligible
            # dates for requested complete rest.  A shortfall here is proof;
            # a surplus remains only an upper bound, not placement proof.
            upper=sum(usable) - sum(sorted(usable)[:requested]) if len(usable) >= requested else 0
            proof.append({"week_start":week.isoformat(),"requested_complete_rest":requested,"authorized_physical_minutes":total,"optimistic_capacity_after_rest":upper,"status":"proven_capacity_incompatibility" if upper < total else "capacity_not_proven_incompatible"})
    selected_metrics = placement_metrics(selected)
    termination = "evaluation_cap" if len(candidates) >= max_evaluations else "raw_generation_attempt_cap" if attempts >= max_attempts else "search_space_exhausted"
    search_measurement["distinct_evaluated_candidates"] = len(candidates)
    search_measurement["eligible_evaluated_candidates"] = len(candidates)
    search_measurement["maximum_actual_operation_depth"] = 2 if search_measurement["second_operation_evaluations"] else 1 if search_measurement["first_operation_evaluations"] else 0
    search_measurement["attempted_allocation_period_ids"] = tuple(sorted(search_measurement["attempted_allocation_period_ids"]))
    search_measurement["evaluated_allocation_period_ids"] = tuple(sorted(search_measurement["evaluated_allocation_period_ids"]))
    search_measurement["elapsed_search_ms"] = (perf_counter() - search_started) * 1000 if search_started is not None else None
    payload={"version":"r9f5cdb-placement-1","original_candidate_id":"original","selected_candidate_id":selected_id or "original","placement_changes":changes,"search":{"max_evaluations":max_evaluations,"max_first_operation_alternatives":max_first_operations,"max_second_operation_alternatives":max_second_operations,"max_raw_generation_attempts":max_attempts,"raw_generation_attempts":attempts,"evaluations":len(candidates),"max_depth":2,"termination":termination,"r5_r6_called":False,"deduplicated":True,"candidate_projection_count":len(candidate_projections),"rejection_counts":dict(sorted(rejection_counts.items())),"measurement":search_measurement},"candidate_path_observations":tuple(candidate_path_observations),"candidate_eligibility":tuple(candidate_eligibility[key] for key in sorted(candidate_eligibility)),"candidate_projection_summaries":tuple({"candidate_id": key, **candidate_projections[key]} for key in sorted(candidate_projections)),"candidate_projection":candidate_projections.get(selected_id, {}),"demanding_double_authorization":demanding_double_authorization,"rest_capacity_proof":proof,"selection_status":selection_status,"matched_findings":[{"finding_id":"flexible_rest:calendar","classification":"supported_preference" if selected_metrics[0] > original_metrics[0] else "not_improved","materiality":"contextual","comparison_scope":{"combined_days_preference":preferences.combined_days,"purposeful_combination_is_supported":preferences.combined_days == "preferred"},"original":{"fulfilled_complete_rest_weeks":original_metrics[0],"combined_days":original_metrics[1],"strength_hard_pairings":original_metrics[2]},"selected":{"fulfilled_complete_rest_weeks":selected_metrics[0],"combined_days":selected_metrics[1],"strength_hard_pairings":selected_metrics[2]}},{"finding_id":"demanding_double_authorization","classification":"material_unknown" if demanding_double_authorization == "unknown" else "supported_not_applicable","materiality":"material" if demanding_double_authorization == "unknown" else "contextual","authorization":demanding_double_authorization,"suitability":"not_established"},{"finding_id":"recovery_demand:component_specific","classification":"material_unknown","materiality":"material","reason":"candidate_specific_richer_demand_context_unavailable"}],"unresolved_tradeoffs":["candidate_specific_richer_demand_context_unavailable"] if unresolved_tradeoffs else [],"diagnostic_only":True,"private_readiness_used":False,"prescription_unchanged":True}
    if not benchmark_measurement:
        payload["search"].pop("measurement")
    payload["candidate_contextual_findings"] = {
        key: [item.to_dict() for item in candidate_contextual_findings[key]]
        for key in sorted(candidate_contextual_findings)
    }
    payload["candidate_comparisons"] = {
        key: dict(comparison_evidence[key]) for key in sorted(comparison_evidence)
    }
    payload["dominated_candidate_ids"] = tuple(sorted(dominated_candidate_ids))
    payload["daily_placement_context_by_candidate"] = {
        key: daily_context_by_candidate[key] for key in sorted(daily_context_by_candidate)
    }
    payload["daily_placement_context"] = daily_context_by_candidate.get(selected_id, daily_context_by_candidate.get("original", {}))
    payload["complete_rest_accounting_by_candidate"] = {
        key: complete_rest_accounting_by_candidate[key] for key in sorted(complete_rest_accounting_by_candidate)
    }
    payload["complete_rest_accounting"] = complete_rest_accounting_by_candidate.get(selected_id, complete_rest_accounting_by_candidate.get("original", {}))
    payload["complete_rest_capacity_proof_by_candidate"] = {
        key: complete_rest_capacity_proof_by_candidate[key] for key in sorted(complete_rest_capacity_proof_by_candidate)
    }
    payload["complete_rest_capacity_proof"] = complete_rest_capacity_proof_by_candidate.get(selected_id, complete_rest_capacity_proof_by_candidate.get("original", {}))
    original_component_dates = tuple(sorted(
        (component.component_id, component.source_lineage_id, day.date.isoformat())
        for day in original.days for component in day.components
    ))
    selected_component_dates = tuple(sorted(
        (component.component_id, component.source_lineage_id, day.date.isoformat())
        for day in selected.days for component in day.components
    ))
    conservation = {
        "component_identity_conserved": tuple((item[0], item[1]) for item in original_component_dates) == tuple((item[0], item[1]) for item in selected_component_dates),
        "physical_minutes_original": sum(item.duration_minutes for item in original.components),
        "physical_minutes_selected": sum(item.duration_minutes for item in selected.components),
        "allocation_segments_original": tuple(sorted(item.allocation_segment_id for item in original.components)),
        "allocation_segments_selected": tuple(sorted(item.allocation_segment_id for item in selected.components)),
    }
    public_selected_id = selected_id or "original"
    selected_comparison = as_mapping(comparison_evidence.get(selected_id))
    reconciliation_evidence = []
    for period in payload["complete_rest_capacity_proof"].get("periods", ()):
        if not isinstance(period, Mapping):
            continue
        classification = str(period.get("classification"))
        if classification in {"proven_aggregate_capacity_shortfall", "insufficient_eligible_rest_dates", "unresolved_capacity_or_rest_preference_evidence"}:
            reconciliation_evidence.append({
                "kind": classification,
                "allocation_period_id": period.get("allocation_period_id"),
                "provenance": ("complete_rest_capacity_proof", "complete_rest_period_accounting"),
                "limitations": tuple(period.get("limitations", ())),
                "authority_status": "diagnostic_only_reconciliation_not_started",
            })
    if selected_comparison.get("material_unknowns") or selected_comparison.get("unmatched_material") or selected_comparison.get("incomparable"):
        reconciliation_evidence.append({
            "kind": "material_unresolved_comparative_evidence",
            "candidate_id": public_selected_id,
            "provenance": ("contextual_findings", "compare_contextual_findings"),
            "finding_ids": tuple(sorted(set(
                tuple(selected_comparison.get("material_unknowns", ()))
                + tuple(selected_comparison.get("unmatched_material", ()))
                + tuple(selected_comparison.get("incomparable", ()))
            ))),
            "authority_status": "diagnostic_only_reconciliation_not_started",
        })
    payload["recovery_placement_result"] = {
        "original_candidate_id": "original", "selected_candidate_id": public_selected_id,
        "selection_status": selection_status,
        "original_component_dates": original_component_dates,
        "selected_component_dates": selected_component_dates,
        "conservation": conservation,
        "comparison": dict(selected_comparison),
        "search": payload["search"],
        "evidence_limitations": ("selection_is_not_physiological_recovery_feasibility", "selection_is_not_prescription_acceptance"),
    }
    payload["recovery_reconciliation_evidence"] = tuple(reconciliation_evidence)
    payload["recovery_reconciliation_handoff"] = build_recovery_reconciliation_handoff(placement=payload).to_dict()
    return TrainingDayPlanResult(selected.days, selected.diagnostics, selected.infeasibilities, selected.race_events, {**dict(selected.preference_context), "recovery_placement":payload})


def component_calendar_planversion_fragment(result: TrainingDayPlanResult) -> dict[str, object]:
    """Serialize the additive R4 PlanVersion foundation without a fake session.

    Callers may attach this fragment to a future PlanVersion as ``training_days``
    while the existing ``sessions`` list remains the legacy display/logging
    projection.  R4B intentionally does not attach it to production plans yet.
    """
    def component_payload(component: TrainingComponent) -> dict[str, object]:
        return {
            "component_id": component.component_id,
            "source_lineage_id": component.source_lineage_id,
            "allocation_segment_id": component.allocation_segment_id,
            "physical_category": component.physical_category.value,
            "duration_minutes": component.duration_minutes,
            "purpose": component.purpose.value,
            "sequence": component.sequence,
            "modality": component.modality.value if component.modality else None,
            "permitted_modalities": [item.value for item in component.permitted_modalities],
            "authority": component.authority.value,
            "primary": component.primary,
            "materialization_requirements": list(component.materialization_requirements),
            "rationale_codes": list(component.rationale_codes),
            "constraint_codes": list(component.constraint_codes),
            "quality_requirement_id": component.quality_requirement_id,
            "quality_exposure_id": component.quality_exposure_id,
            "physiological_band": component.physiological_band,
            "quality_work_minutes": component.quality_work_minutes,
            "minimum_quality_work_minutes": component.minimum_quality_work_minutes,
            "maximum_quality_work_minutes": component.maximum_quality_work_minutes,
            "capability_provenance": list(component.capability_provenance),
        }

    return {
        "component_calendar_version": result.schema_version,
        "training_days": [
            {
                "date": day.date.isoformat(),
                "available_minutes": day.available_minutes,
                "total_physical_minutes": day.total_physical_minutes,
                "remaining_capacity_minutes": day.remaining_capacity_minutes,
                "combined_day": day.combined_day,
                "state": day.state.value,
                "authority_ids": list(day.authority_ids),
                "compatibility_diagnostics": list(day.compatibility_diagnostics),
                "components": [component_payload(component) for component in day.components],
            }
            for day in result.days
        ],
    }
