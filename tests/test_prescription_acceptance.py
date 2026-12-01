from rowing_plan.prescription_acceptance import build_prescription_acceptance_decision


def _dose(*, action="maintenance", status="provisional", authorization="no_explicit_progression_authorization_contract"):
    return {"intended_action": action, "decision_status": status, "evidence_sufficiency": "fixture", "authorization_status": authorization}


def _decision(*, status="provisional", action="maintenance", applicable=True, needs=(), authorization="no_explicit_category_progression_authorization_contract"):
    return {"physical_category": "rowing_specific", "training_dimension": "weekly_physical_minutes", "decision_status": status, "intended_action": action, "participates_in_aggregate_acceptance": applicable, "applicable_to_current_prescription": applicable, "unresolved_evidence_needs": list(needs), "authorization_status": authorization}


def _category(*decisions):
    return {"original_proposal": {"physical_minutes": 500, "rowing_specific_minutes": 300, "strength_minutes": 150, "general_aerobic_minutes": 50}, "restriction_evidence": {"global_hard_restriction": False}, "decisions": list(decisions)}


def _build(*, dose=None, category=None, scheduling=None, materialization=None, proposal_context=None, recovery_handoff=None):
    return build_prescription_acceptance_decision(
        sustainable_dose=dose or _dose(), category_progression=category or _category(_decision()),
        scheduling_feasibility=scheduling, workout_materialization_feasibility=materialization,
        proposal_context=proposal_context,
        recovery_reconciliation_handoff=recovery_handoff,
    ).to_dict()


def test_credible_unchanged_maintenance_is_provisional_without_progression_authorization_or_favorable_tolerance():
    result = _build()
    assert (result["acceptance_pathway"], result["acceptance_status"], result["candidate_acceptance"]) == (
        "provisional_maintenance_acceptance", "provisional", "provisional_continuation_pending_downstream_validation"
    )
    assert result["authorization"]["overall"] == "no_explicit_progression_authorization_contract"


def test_material_category_or_dimension_change_cannot_hide_under_overall_maintenance():
    category = _category(_decision(status="review_required", action="progression", needs=("category_specific_tolerance_or_authorized_review",)))
    result = _build(category=category)
    assert (result["acceptance_pathway"], result["acceptance_status"]) == ("review_required", "review_required")
    assert "category_specific_tolerance_or_authorized_review" in result["material_unresolved_requirements"]


def test_supported_progression_requires_relevant_evidence_and_authorization_but_is_not_final_prescription_acceptance():
    result = _build(
        dose=_dose(action="progression", status="supported", authorization="explicit_athlete_or_coach_authorization_present"),
        category=_category(_decision(status="supported", action="progression", authorization="explicit_athlete_or_coach_authorization_present")),
        scheduling={"status": "known_physical_category_feasible", "known_feasible": True},
        materialization={"status": "known_materialization_feasible", "known_feasible": True},
        proposal_context={"developmental_benefit": "aerobic_capacity_development"},
    )
    assert (result["acceptance_pathway"], result["acceptance_status"]) == ("evidence_supported_acceptance", "supported")
    assert result["final_dated_prescription_acceptance"] == "preliminary_candidate_only_final_disposition_owned_by_controlled_integration"
    assert "controlled_integration_owns_final_dated_prescription_disposition" in result["required_downstream_validation"]


def test_approval_hard_restriction_and_downstream_infeasibility_take_precedence():
    approval = _build(dose=_dose(action="progression", status="approval_required"))
    blocked = _build(dose=_dose(action="progression", status="supported"), category=_category(_decision(status="blocked", action="restricted_allocation_requires_revision")))
    infeasible = _build(scheduling={"status": "known_infeasible", "known_feasible": False})
    assert approval["acceptance_status"] == "approval_required"
    assert blocked["acceptance_status"] == "blocked"
    assert infeasible["acceptance_status"] == "infeasible"


def test_foundational_introduction_and_restoration_are_distinct_provisional_pathways():
    introduction = _build(dose=_dose(), category=_category(_decision(status="provisional", action="confirmed_introduction")))
    restoration = _build(dose=_dose(action="restoration", status="provisional"), category=_category(_decision(status="provisional", action="restoration")))
    assert introduction["acceptance_pathway"] == "provisional_foundational_introduction"
    assert restoration["acceptance_pathway"] == "evidence_qualified_restoration"


def test_nonapplicable_capability_gaps_do_not_influence_acceptance_and_original_proposal_is_preserved():
    category = _category(
        _decision(),
        _decision(status="review_required", action="capability_inventory_only", applicable=False, needs=("unused_modality_familiarity",)),
    )
    first = _build(category=category)
    second = _build(category=category)
    assert first["acceptance_status"] == "provisional"
    assert first["nonapplicable_evidence_gaps"][0]["intended_action"] == "capability_inventory_only"
    assert first["original_proposal"] == category["original_proposal"]
    assert first == second
    assert first["diagnostic_only"] is True and first["prescription_unchanged"] is True


def test_recovery_reconciliation_evidence_uses_existing_acceptance_materiality_pathway():
    material = {"records": ({
        "problem_id": "recovery:authority", "classification": "material_unresolved_evidence",
        "materiality": "material", "applicability": "selected_candidate_evidence",
        "acceptance_requirement": "required_demanding_double_authorization",
        "provenance": ("fixture",), "limitations": ("authorization_unknown",),
    },)}
    result = _build(recovery_handoff=material)
    assert result["acceptance_status"] == "review_required"
    assert "recovery_reconciliation_review:required_demanding_double_authorization" in result["material_unresolved_requirements"]
    assert "applicable_material_recovery_reconciliation_evidence_requires_review" in result["rationale_codes"]


def test_recovery_shortfall_preference_and_search_evidence_are_informational_to_acceptance():
    handoff = {"records": (
        {"problem_id": "recovery:shortfall", "classification": "proven_aggregate_capacity_shortfall", "materiality": "material", "applicability": "selected_candidate_evidence"},
        {"problem_id": "recovery:search", "classification": "bounded_search_limitation", "materiality": "contextual", "applicability": "selected_candidate_evidence"},
        {"problem_id": "recovery:optional", "classification": "nonessential_uncertainty", "materiality": "nonessential", "applicability": "selected_candidate_evidence"},
    )}
    result = _build(recovery_handoff=handoff)
    assert result["acceptance_status"] == "provisional"
    assert not result["material_unresolved_requirements"]
    assert {item["problem_id"] for item in result["nonapplicable_evidence_gaps"] if "problem_id" in item} == {"recovery:shortfall", "recovery:search", "recovery:optional"}


def test_comparative_material_uncertainty_requires_an_established_acceptance_requirement():
    handoff = {"records": ({
        "problem_id": "recovery:comparative", "classification": "material_unresolved_comparative_evidence",
        "materiality": "material", "applicability": "selected_candidate_evidence",
    },)}
    result = _build(recovery_handoff=handoff)
    assert result["acceptance_status"] == "provisional"
    assert not result["material_unresolved_requirements"]
    assert result["nonapplicable_evidence_gaps"][0]["problem_id"] == "recovery:comparative"


def test_private_readiness_and_assessment_are_explicitly_excluded():
    result = _build()
    assert result["private_readiness_used"] is False
    assert "private_readiness_excluded" in result["uncertainty"]
    assert "assessment_performance_not_used_as_tolerance_evidence" in result["uncertainty"]


def test_developmental_prescription_below_capacity_or_original_dose_is_not_rejected_when_intentional():
    category = _category(_decision(status="supported", action="maintenance", authorization="explicit_athlete_or_coach_authorization_present"))
    result = build_prescription_acceptance_decision(
        sustainable_dose=_dose(status="supported", authorization="explicit_athlete_or_coach_authorization_present"),
        category_progression=category,
        proposed_developmental_prescription={**category["original_proposal"], "physical_minutes": 420},
        proposal_context={"workload_change_reason": "intentional_developmental_reduction", "developmental_change": "improve_technical_specificity"},
    ).to_dict()
    assert result["workload_relationship"]["intentional_lower_dose"] is True
    assert result["acceptance_status"] == "supported"
    assert "intentional_lower_dose_not_rejected_for_failing_to_fill_original_or_capacity_minutes" in result["rationale_codes"]


def test_unjustified_loss_is_distinct_from_intentional_revision_and_unsupported_same_minute_intensity_change():
    category = _category(_decision(status="supported", action="maintenance"))
    unexplained = build_prescription_acceptance_decision(
        sustainable_dose=_dose(), category_progression=category,
        proposed_developmental_prescription={**category["original_proposal"], "physical_minutes": 420},
    ).to_dict()
    intensity = _build(category=_category(_decision(status="review_required", action="intensity_change", needs=("relevant_intensity_evidence",))))
    assert unexplained["acceptance_status"] == "review_required"
    assert "lower_workload_requires_developmental_or_recovery_rationale" in unexplained["material_unresolved_requirements"]
    assert intensity["acceptance_status"] == "review_required"


def test_maintenance_volume_can_still_support_an_evidence_qualified_developmental_change_without_new_volume():
    result = build_prescription_acceptance_decision(
        sustainable_dose=_dose(status="supported", authorization="explicit_athlete_or_coach_authorization_present"),
        category_progression=_category(_decision(status="supported", action="specificity_change", authorization="explicit_athlete_or_coach_authorization_present")),
        proposal_context={"developmental_change": "race_specific_execution"},
    ).to_dict()
    assert (result["acceptance_pathway"], result["acceptance_status"]) == ("evidence_supported_acceptance", "supported")


def test_favorable_tolerance_does_not_obligate_or_by_itself_accept_unjustified_volume_progression():
    result = _build(
        dose=_dose(action="progression", status="supported", authorization="explicit_athlete_or_coach_authorization_present"),
        category=_category(_decision(status="supported", action="progression", authorization="explicit_athlete_or_coach_authorization_present")),
    )
    assert result["acceptance_status"] == "review_required"
    assert "developmental_benefit_for_increased_workload" in result["material_unresolved_requirements"]


def test_production_shaped_acceptance_scenarios_keep_overall_and_category_evidence_independent():
    proposal = {"physical_minutes": 2429, "rowing_specific_minutes": 1709, "strength_minutes": 585, "general_aerobic_minutes": 135}
    credible_maintenance = build_prescription_acceptance_decision(
        sustainable_dose=_dose(),
        category_progression={"original_proposal": proposal, "restriction_evidence": {}, "decisions": [
            _decision(status="provisional", action="maintenance"),
            {**_decision(status="provisional", action="maintenance"), "physical_category": "strength", "training_dimension": "weekly_exposure_frequency"},
        ]},
    ).to_dict()
    rowing_progression = build_prescription_acceptance_decision(
        sustainable_dose=_dose(),
        category_progression={"original_proposal": proposal, "restriction_evidence": {}, "decisions": [
            _decision(status="review_required", action="progression", needs=("category_specific_tolerance_or_authorized_review",)),
            {**_decision(status="review_required", action="frequency_change_or_unresolved"), "training_dimension": "weekly_exposure_frequency", "unresolved_evidence_needs": ["category_frequency_baseline"]},
            {**_decision(status="review_required", action="session_duration_change_or_unresolved"), "training_dimension": "maximum_session_duration", "unresolved_evidence_needs": ["observed_comparable_session_duration_history"]},
            {**_decision(status="review_required", action="capability_inventory_only", applicable=False, needs=("unused_modality_familiarity",)), "physical_category": "general_aerobic", "training_dimension": "modality:bike"},
        ]},
    ).to_dict()
    unknown_strength_volume = build_prescription_acceptance_decision(
        sustainable_dose=_dose(),
        category_progression={"original_proposal": proposal, "restriction_evidence": {}, "decisions": [
            {**_decision(status="review_required", action="introduction_or_unresolved", needs=("category_specific_baseline_or_tolerance",)), "physical_category": "strength", "training_dimension": "weekly_physical_minutes"},
            {**_decision(status="provisional", action="maintenance"), "physical_category": "strength", "training_dimension": "weekly_exposure_frequency"},
        ]},
    ).to_dict()
    assert (credible_maintenance["acceptance_pathway"], credible_maintenance["acceptance_status"]) == ("provisional_maintenance_acceptance", "provisional")
    assert rowing_progression["acceptance_status"] == "review_required"
    assert "category_specific_tolerance_or_authorized_review" in rowing_progression["material_unresolved_requirements"]
    assert rowing_progression["nonapplicable_evidence_gaps"][0]["training_dimension"] == "modality:bike"
    assert unknown_strength_volume["acceptance_status"] == "review_required"
    assert unknown_strength_volume["original_proposal"] == proposal
