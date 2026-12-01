from dataclasses import FrozenInstanceError
from datetime import date

import pytest

from rowing_plan.training_days import ContextualFinding, compare_contextual_findings, normalize_prospective_developmental_demand_evidence


def _finding(*, evidence_status="supported_concern"):
    return ContextualFinding(
        "relationship:component-a:component-b:context",
        ("sequence", "projection", "sequence"),
        ("component-b", "component-a", "component-a"),
        "strength_rowing_relationship",
        (date(2026, 1, 7), date(2026, 1, 5), date(2026, 1, 7)),
        "combination_authorization_and_protection",
        "applicable",
        evidence_status,
        "material",
        ("candidate_pair_evaluated", "candidate_pair_evaluated"),
    )


def test_contextual_finding_is_deeply_normalized_immutable_and_deterministic():
    finding = _finding()
    assert finding.provenance == ("projection", "sequence")
    assert finding.component_lineage == ("component-a", "component-b")
    assert finding.affected_dates == (date(2026, 1, 5), date(2026, 1, 7))
    assert finding.rationale == ("candidate_pair_evaluated",)
    with pytest.raises(FrozenInstanceError):
        finding.materiality = "nonessential"
    with pytest.raises(AttributeError):
        finding.affected_dates.append(date(2026, 1, 8))
    first, second = finding.to_dict(), finding.to_dict()
    assert first == second
    first["provenance"].append("mutated-output")
    assert "mutated-output" not in finding.provenance


@pytest.mark.parametrize("evidence_status", (
    "supported_favorable", "supported_concern", "material_unknown",
    "nonessential_unknown", "supported_not_applicable", "not_evaluated",
    "missing_or_unmatched",
))
def test_contextual_finding_accepts_each_contract_evidence_state(evidence_status):
    assert _finding(evidence_status=evidence_status).evidence_status == evidence_status


def test_contextual_finding_rejects_unknown_evidence_state_and_separates_dimensions():
    with pytest.raises(ValueError, match="contextual_finding_evidence_status_invalid"):
        _finding(evidence_status="favorable_enough")
    finding = _finding(evidence_status="material_unknown")
    assert finding.applicability == "applicable"
    assert finding.evidence_status == "material_unknown"
    assert finding.materiality == "material"


def test_comparator_requires_supported_improvement_and_preserves_material_uncertainty():
    concern = _finding(evidence_status="supported_concern")
    removed = ContextualFinding(
        concern.finding_id, concern.provenance, concern.component_lineage, concern.relationship,
        concern.affected_dates, concern.consideration, "not_applicable_after_candidate_evaluation",
        "supported_not_applicable", "material", concern.rationale,
    )
    comparison = compare_contextual_findings((concern,), (removed,))
    assert comparison["supported_improvements"] == (concern.finding_id,)
    assert comparison["supported_dominance"] is True
    unknown = ContextualFinding(
        concern.finding_id, concern.provenance, concern.component_lineage, concern.relationship,
        concern.affected_dates, concern.consideration, "applicable", "material_unknown", "material", concern.rationale,
    )
    comparison = compare_contextual_findings((concern,), (unknown,))
    assert comparison["supported_dominance"] is False
    assert comparison["material_unknowns"] == (concern.finding_id,)


def test_comparator_does_not_rank_missing_or_not_evaluated_as_improvement():
    concern = _finding(evidence_status="supported_concern")
    skipped = ContextualFinding(
        concern.finding_id, concern.provenance, concern.component_lineage, concern.relationship,
        concern.affected_dates, concern.consideration, "applicable", "not_evaluated", "material", concern.rationale,
    )
    assert compare_contextual_findings((concern,), (skipped,))["supported_dominance"] is False
    assert compare_contextual_findings((concern,), ())["unmatched_material"] == (concern.finding_id,)


def test_comparator_records_competing_advantages_as_incomparable_without_a_priority_order():
    concern_a = _finding(evidence_status="supported_concern")
    concern_b = ContextualFinding(
        "relationship:component-c:component-d:context", concern_a.provenance, ("component-c", "component-d"),
        concern_a.relationship, concern_a.affected_dates, concern_a.consideration, "applicable", "supported_concern", "material", concern_a.rationale,
    )
    remove_a = ContextualFinding(concern_a.finding_id, concern_a.provenance, concern_a.component_lineage, concern_a.relationship, concern_a.affected_dates, concern_a.consideration, "not_applicable_after_candidate_evaluation", "supported_not_applicable", "material", concern_a.rationale)
    remove_b = ContextualFinding(concern_b.finding_id, concern_b.provenance, concern_b.component_lineage, concern_b.relationship, concern_b.affected_dates, concern_b.consideration, "not_applicable_after_candidate_evaluation", "supported_not_applicable", "material", concern_b.rationale)
    left_to_right = compare_contextual_findings((remove_a, concern_b), (concern_a, remove_b))
    assert left_to_right["supported_dominance"] is False
    assert left_to_right["supported_improvements"] == (concern_b.finding_id,)
    assert left_to_right["incomparable"] == (concern_a.finding_id,)


def test_comparator_is_deterministic_and_tolerates_supported_nonessential_uncertainty():
    baseline = _finding(evidence_status="supported_concern")
    improved = ContextualFinding(baseline.finding_id, baseline.provenance, baseline.component_lineage, baseline.relationship, baseline.affected_dates, baseline.consideration, "not_applicable_after_candidate_evaluation", "supported_not_applicable", "material", baseline.rationale)
    optional = ContextualFinding("optional", (), (), "optional", (), "optional", "applicable", "nonessential_unknown", "nonessential")
    first = compare_contextual_findings((baseline, optional), (improved, optional))
    second = compare_contextual_findings((baseline, optional), (improved, optional))
    assert first == second
    assert first["supported_dominance"] is True


def test_comparator_distinguishes_shared_new_and_changed_material_uncertainty():
    unknown = _finding(evidence_status="material_unknown")
    unchanged = compare_contextual_findings((unknown,), (unknown,))
    assert unchanged["material_unknowns"] == ()
    concern = _finding(evidence_status="supported_concern")
    introduced = compare_contextual_findings((concern,), (unknown,))
    assert introduced["material_unknowns"] == (concern.finding_id,)
    changed = ContextualFinding(
        unknown.finding_id, unknown.provenance, unknown.component_lineage, unknown.relationship,
        unknown.affected_dates, unknown.consideration, "not_applicable_after_candidate_evaluation",
        "material_unknown", "material", unknown.rationale,
    )
    assert compare_contextual_findings((unknown,), (changed,))["incomparable"] == (unknown.finding_id,)


def test_prospective_attachment_validates_freezes_and_canonicalizes():
    assert dict(normalize_prospective_developmental_demand_evidence(None, lineages=("lineage",))) == {}
    value = normalize_prospective_developmental_demand_evidence({"lineage": {"relative_loading":"unknown", "evidence_provenance":["b","a"], "uncertainty":["u"]}}, lineages=("lineage",))
    assert value["lineage"]["evidence_provenance"] == ("a", "b")
    with pytest.raises(TypeError): value["lineage"]["relative_loading"] = "low"
    with pytest.raises(ValueError, match="unmatched_lineage"): normalize_prospective_developmental_demand_evidence({"other": {}}, lineages=("lineage",))
    with pytest.raises(ValueError, match="field_unsupported"): normalize_prospective_developmental_demand_evidence({"lineage":{"bad":1}}, lineages=("lineage",))
    with pytest.raises(ValueError, match="value_unsupported"): normalize_prospective_developmental_demand_evidence({"lineage":{"relative_loading":"maximal"}}, lineages=("lineage",))
    with pytest.raises(ValueError, match="conflicting_descriptors"): normalize_prospective_developmental_demand_evidence({"lineage":{"strength_purpose_subtype":"explosive_strength","explosive_strength":False}}, lineages=("lineage",))
    high_mobility = normalize_prospective_developmental_demand_evidence({"lineage":{"strength_purpose_subtype":"mobility","relative_loading":"high"}}, lineages=("lineage",))
    assert high_mobility["lineage"]["relative_loading"] == "high"
    first = normalize_prospective_developmental_demand_evidence({"lineage":{"uncertainty":["b","a"],"relative_loading":"unknown"}}, lineages=("lineage",))
    second = normalize_prospective_developmental_demand_evidence({"lineage":{"relative_loading":"unknown","uncertainty":["a","b"]}}, lineages=("lineage",))
    assert first == second
    with pytest.raises(TypeError): first["lineage"]["uncertainty"] += ("new",)
