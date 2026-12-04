from datetime import date

import pytest

from rowing_plan.recovery_feasibility import (
    RecoveryFeasibility,
    RecoveryFeasibilityCoverage,
    RecoveryFeasibilityFinding,
    aggregate_recovery_feasibility,
)


def _coverage(*, required=("required:quality",), evaluated=("required:quality",), complete=True, structural="passed"):
    return RecoveryFeasibilityCoverage("selected-materialized", required, evaluated, complete, structural)


def _finding(
    finding_id="quality-opportunity", *, requirement_id="required:quality", authority="required",
    applicability="applicable", disposition="supported_feasible_opportunity", sufficiency="sufficient",
    acceptance_requirement=None, **overrides,
):
    values = {
        "finding_id": finding_id, "candidate_id": "selected", "prescription_fingerprint": "r2-r5:exact",
        "evaluation_scope_id": "selected-materialized", "relationship": "quality-with-surrounding-demand",
        "requirement_id": requirement_id, "requirement_authority": authority,
        "applicability": applicability, "disposition": disposition, "evidence_sufficiency": sufficiency,
        "affected_dates": (date(2026, 12, 7),), "exposure_ids": ("component:quality",),
        "component_ids": ("quality",), "allocation_period_ids": ("r3:one",),
        "evidence_references": ("protection:quality",), "provenance": ("protection_requirements",),
        "limitations": (), "uncertainty": (), "acceptance_requirement": acceptance_requirement,
    }
    values.update(overrides)
    return RecoveryFeasibilityFinding(**values)


def test_supported_relationship_and_complete_scope_aggregate_positive():
    finding = _finding()
    aggregate = aggregate_recovery_feasibility(findings=(finding,), coverage=_coverage())
    assert aggregate.disposition == "supported_feasible_opportunity"
    assert aggregate.applicable_required_finding_ids == ("quality-opportunity",)
    assert aggregate.unevaluated_requirement_ids == ()


def test_empty_or_incomplete_coverage_never_establishes_feasibility():
    assert aggregate_recovery_feasibility(findings=(), coverage=_coverage(required=(), evaluated=(), complete=True)).disposition == "not_evaluated"
    incomplete = aggregate_recovery_feasibility(
        findings=(_finding(),), coverage=_coverage(complete=False),
    )
    assert incomplete.disposition == "not_evaluated"
    assert "declared_evaluation_coverage_incomplete" in incomplete.limitations


def test_complete_coverage_cannot_omit_declared_required_evaluation():
    with pytest.raises(ValueError, match="complete_coverage_requires_all_declared_requirements"):
        _coverage(required=("required:quality", "required:rest"), evaluated=("required:quality",), complete=True)


def test_hard_or_required_finding_must_be_declared_in_coverage():
    undeclared = _finding(requirement_id="required:rest", disposition="material_unresolved_feasibility", sufficiency="insufficient")
    with pytest.raises(ValueError, match="required_finding_not_declared_in_coverage"):
        aggregate_recovery_feasibility(findings=(undeclared,), coverage=_coverage())


def test_unevaluated_or_materially_unresolved_required_evidence_blocks_positive_aggregation():
    unevaluated = _finding(disposition="not_evaluated", sufficiency="not_evaluated")
    assert aggregate_recovery_feasibility(findings=(unevaluated,), coverage=_coverage()).disposition == "not_evaluated"
    unresolved = _finding(disposition="material_unresolved_feasibility", sufficiency="insufficient")
    assert aggregate_recovery_feasibility(findings=(unresolved,), coverage=_coverage()).disposition == "material_unresolved_feasibility"


def test_nonessential_uncertainty_does_not_cancel_supported_complete_required_scope():
    result = aggregate_recovery_feasibility(
        findings=(
            _finding(),
            _finding("optional-timing", requirement_id=None, authority="advisory", applicability="unknown",
                     disposition="nonessential_uncertainty", sufficiency="insufficient", uncertainty=("timing_unknown",)),
        ), coverage=_coverage(),
    )
    assert result.disposition == "supported_feasible_opportunity"
    assert result.nonessential_uncertainty_finding_ids == ("optional-timing",)


def test_required_failure_is_preserved_and_favorable_finding_cannot_cancel_it():
    failed = _finding("hard-conflict", requirement_id="required:rest", disposition="established_applicable_infeasibility")
    positive = _finding("quality-opportunity", requirement_id="required:quality")
    coverage = _coverage(required=("required:quality", "required:rest"), evaluated=("required:quality", "required:rest"))
    result = aggregate_recovery_feasibility(findings=(positive, failed), coverage=coverage)
    assert result.disposition == "established_applicable_infeasibility"
    assert result.established_infeasibility_finding_ids == ("hard-conflict",)


def test_preference_and_advisory_limitations_remain_separate_from_required_failure():
    preference = _finding("rest-preference", requirement_id="preference:rest", authority="preference",
                          disposition="established_applicable_infeasibility")
    result = aggregate_recovery_feasibility(findings=(preference,), coverage=_coverage(required=(), evaluated=()))
    assert result.disposition == "not_evaluated"
    assert result.preference_or_advisory_limitation_ids == ("rest-preference",)


def test_supported_required_scope_remains_positive_alongside_flexible_rest_preference_shortfall():
    preference = _finding(
        "rest-preference", requirement_id="preference:rest", authority="preference",
        disposition="established_applicable_infeasibility",
        evidence_references=("complete_rest_capacity_proof:42",),
    )
    result = aggregate_recovery_feasibility(findings=(_finding(), preference), coverage=_coverage())
    assert result.disposition == "supported_feasible_opportunity"
    assert result.preference_or_advisory_limitation_ids == ("rest-preference",)


def test_supported_nonapplicability_is_not_unknown_applicability():
    nonapplicable = _finding(requirement_id="required:race", applicability="not_applicable",
                             disposition="supported_not_applicable", sufficiency="sufficient")
    assert aggregate_recovery_feasibility(
        findings=(nonapplicable,), coverage=_coverage(required=("required:race",), evaluated=("required:race",)),
    ).disposition == "supported_not_applicable"
    with pytest.raises(ValueError, match="nonapplicability_requires_supported_evidence"):
        _finding(applicability="unknown", disposition="supported_not_applicable")


def test_structural_failure_preserves_independent_local_evidence():
    positive = _finding()
    failed = _finding("known-hard-conflict", requirement_id="required:fixed", disposition="established_applicable_infeasibility")
    coverage = _coverage(required=("required:quality", "required:fixed"), evaluated=("required:quality", "required:fixed"), structural="failed")
    result = aggregate_recovery_feasibility(findings=(positive, failed), coverage=coverage)
    assert result.disposition == "structural_failure_prevents_meaningful_evaluation"
    assert result.established_infeasibility_finding_ids == ("known-hard-conflict",)


@pytest.mark.parametrize("kwargs", [
    {"disposition": "supported_feasible_opportunity", "applicability": "applicable", "sufficiency": "insufficient"},
    {"disposition": "established_applicable_infeasibility", "applicability": "unknown"},
    {"disposition": "not_evaluated", "sufficiency": "insufficient"},
    {"disposition": "material_unresolved_feasibility", "sufficiency": "sufficient"},
])
def test_contradictory_typed_states_are_rejected(kwargs):
    with pytest.raises(ValueError):
        _finding(**kwargs)


def test_stable_identity_ordering_deduplication_and_nested_evidence_immutability():
    later = _finding("z-finding")
    first = _finding("a-finding")
    coverage = _coverage()
    aggregate = aggregate_recovery_feasibility(findings=(later, first), coverage=coverage)
    value = RecoveryFeasibility(
        "selected", "r2-r5:exact", coverage, (later, first), aggregate,
        structural_validation={"passed": True, "nested": {"source": "r4-r5"}},
        conservation_evidence={"pass": True}, materialization_evidence={"status": "matched"},
        r6_evidence={"scope": "quality-envelope", "known_feasible": None},
    )
    assert [item.finding_id for item in value.findings] == ["a-finding", "z-finding"]
    with pytest.raises(TypeError):
        value.structural_validation["nested"] = {}
    with pytest.raises(TypeError):
        value.structural_validation["nested"]["source"] = "changed"
    assert value.to_dict()["structural_validation"] == {"nested": {"source": "r4-r5"}, "passed": True}
    with pytest.raises(ValueError, match="identity_not_unique"):
        aggregate_recovery_feasibility(findings=(first, first), coverage=coverage)


def test_acceptance_reference_can_only_repeat_existing_authority_without_creating_a_decision():
    finding = _finding(
        requirement_id="required:demanding-double", disposition="material_unresolved_feasibility",
        sufficiency="insufficient", acceptance_requirement="required_demanding_double_authorization",
    )
    aggregate = aggregate_recovery_feasibility(
        findings=(finding,), coverage=_coverage(required=("required:demanding-double",), evaluated=("required:demanding-double",)),
    )
    value = RecoveryFeasibility("selected", "r2-r5:exact", _coverage(required=("required:demanding-double",), evaluated=("required:demanding-double",)), (finding,), aggregate)
    assert value.to_dict()["acceptance_decision_created"] is False
    with pytest.raises(ValueError, match="acceptance_requirement_not_established"):
        _finding(acceptance_requirement="new_recovery_acceptance_rule")


def test_capacity_and_search_evidence_remain_distinct_without_duplicate_arithmetic_or_hard_failure():
    capacity = _finding("capacity-proof", requirement_id="preference:rest", authority="preference",
                        disposition="established_applicable_infeasibility", evidence_references=("complete_rest_capacity_proof:42",),
                        limitations=("complete_calendar_week", "mathematical_bound_not_dose_action"))
    partial = _finding("partial-week", requirement_id="required:calendar-week-applicability", authority="required",
                       applicability="unknown", disposition="material_unresolved_feasibility", sufficiency="insufficient",
                       limitations=("partial_calendar_week", "remaining_rest_obligation_unresolved"))
    search = _finding("bounded-search", requirement_id=None, authority="advisory", applicability="unknown",
                      disposition="nonessential_uncertainty", sufficiency="insufficient",
                      limitations=("bounded_search_not_global_optimum",))
    result = aggregate_recovery_feasibility(
        findings=(capacity, partial, search),
        coverage=_coverage(required=("required:calendar-week-applicability",), evaluated=("required:calendar-week-applicability",)),
    )
    assert result.disposition == "material_unresolved_feasibility"
    assert result.preference_or_advisory_limitation_ids == ("capacity-proof",)
    assert result.material_unresolved_finding_ids == ("partial-week",)


def test_supported_developmental_concern_is_preserved_without_becoming_required_infeasibility():
    concern = _finding("peak-power-concern", requirement_id=None, authority="advisory",
                       disposition="supported_developmental_concern", applicability="applicable", sufficiency="sufficient",
                       limitations=("timing_unknown",))
    positive = _finding("independent-supported")
    result = aggregate_recovery_feasibility(findings=(concern, positive), coverage=_coverage())
    assert result.disposition == "supported_feasible_opportunity"
    assert result.supported_developmental_concern_finding_ids == ("peak-power-concern",)
    with pytest.raises(ValueError, match="supported_concern_requires"):
        _finding("unsupported-concern", requirement_id=None, authority="advisory",
                 disposition="supported_developmental_concern", applicability="unknown", sufficiency="insufficient")
