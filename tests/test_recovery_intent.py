from rowing_plan.recovery_intent import build_recovery_intent, evaluate_recovery_intent_compatibility


def _intent(*, profile=None, sustainable=None, category=None, cycle=None, race=None):
    return build_recovery_intent(
        recovery_demand={"exposure_characteristics": [{"assessment": None}]},
        baseline={}, tolerance={}, development_recommendation={"recommendation_type": "goal_and_season_driven"},
        sustainable_dose=sustainable or {"selected_working_baseline": {"weekly_physical_minutes": 420, "source": "actual", "confidence": "moderate"}, "intended_action": "maintenance"},
        category_progression=category or {"decisions": []}, profile=profile or {},
        authoritative_cycle_context=cycle, next_race_context=race,
    ).to_dict()


def test_unfamiliar_dimension_gets_earlier_review_without_reclassifying_established_athlete_or_changing_dose():
    result = _intent(category={"decisions": [{"training_dimension": "strength_frequency", "intended_action": "confirmed_introduction"}]})
    assert result["overall_intent"] == "maintenance"
    assert result["loading_cycle_template"]["candidate"] == "2:1"
    assert "earlier_dimension_specific_review_for_unfamiliar_stimulus" in result["review_opportunities"]
    assert next(item for item in result["demand_trajectories"] if item["dimension"] == "strength_purpose_and_muscular_demand")["trajectory"] == "review"
    assert result["prescription_unchanged"] is True


def test_extended_template_requires_explicit_relevant_tolerance_and_unknown_history_stays_unknown():
    sparse = _intent(sustainable={"selected_working_baseline": {}, "intended_action": "maintenance"})
    assert sparse["loading_cycle_template"]["candidate"] is None
    assert sparse["cycle_context"]["status"] == "unknown_historical_cycle_context"
    unsupported = _intent(cycle={"identity": "x", "intended_phase": "development_loading"})
    assert unsupported["loading_cycle_template"]["candidate"] == "3:1"
    supported = _intent(cycle={"identity": "x", "intended_phase": "development_loading", "demonstrated_relevant_extended_cycle_tolerance": True, "relevant_dimensions": ["rowing_quality"]})
    assert supported["loading_cycle_template"]["candidate"] == "4:1"
    assert supported["cycle_context"]["status"] == "authoritative"


def test_consolidation_restoration_health_and_taper_remain_distinct_advisory_contexts():
    consolidation = _intent(profile={"training_context": {"planned_consolidation": True}})
    assert consolidation["overall_intent"] == "ordinary_consolidation"
    assert consolidation["advisory_guidance"]["op03"]["ordinary_consolidation"] == {
        "relative_physical_dose_reduction_percent": [10, 25], "policy_id": "OP-03",
    }
    assert consolidation["advisory_guidance"]["selected_midpoint"] is None
    restoration = _intent(profile={"training_context": {"documented_training_interruption": True}})
    assert restoration["overall_intent"] == "restoration"
    assert restoration["resumption_restoration_progression"]["new_progression"] == "requires_separate_evidence_and_authority"
    health = _intent(profile={"training_context": {"health_return_state": "restricted_participation"}})
    assert health["overall_intent"] == "unresolved"
    assert "health_return_not_reclassified_as_ordinary_inactivity" in health["rationale"]
    taper = _intent(race={"days_to_race": 5, "race_count": 1})
    assert taper["overall_intent"] == "taper"
    assert taper["competition_and_assessment_context"]["overlapping_reductions"] == "not_automatically_stacked"


def test_intent_is_independent_of_candidate_workload_and_compatibility_preserves_original_candidate():
    intent = _intent(profile={"training_context": {"planned_consolidation": True}})
    changed_candidate = {"selected_working_baseline": {"weekly_physical_minutes": 420, "source": "actual", "confidence": "moderate"}, "intended_action": "progression", "existing_prescribed_dose": {"physical_minutes": 900}}
    unchanged_candidate = {**changed_candidate, "existing_prescribed_dose": {"physical_minutes": 300}}
    first = _intent(profile={"training_context": {"planned_consolidation": True}}, sustainable=changed_candidate)
    second = _intent(profile={"training_context": {"planned_consolidation": True}}, sustainable=unchanged_candidate)
    assert first["overall_intent"] == second["overall_intent"] == intent["overall_intent"]
    compatibility = evaluate_recovery_intent_compatibility(intent, sustainable_dose=changed_candidate, category_progression={"decisions": []})
    assert compatibility["status"] == "advisory_review"
    assert compatibility["original_proposal_preserved"] is True
    assert compatibility["does_not_change_acceptance"] is True
    assert intent["private_readiness_used"] is False
