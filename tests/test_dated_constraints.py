from datetime import date

from rowing_plan.dated_constraints import characterize_dated_training_constraints, evaluate_controlled_dated_constraints
from rowing_plan.validators import validate_profile


def _profile(**updates):
    profile = {
        "athlete": {"timezone": "America/New_York"},
        "weekly_availability": [{"weekday": day, "available": True, "max_training_minutes": 90,
                                   "rowing_modes": ["erg", "on_water"], "fixed_rest": day == "sunday"}
                                for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")],
        "training_preferences": {"combined_days": "allowed", "strength_plus_easy_aerobic": "allowed", "strength_plus_hard_rowing": "avoid"},
        "recurring_activities": [{"activity_type": "rest", "scheduling_status": "flexible", "sessions_per_week": 1}],
        "cross_training": {"modalities": {"bike": {"enabled": True, "preference": "neutral"}}},
        "training_context": {},
    }
    profile.update(updates)
    return profile


def _result(profile=None):
    return characterize_dated_training_constraints(profile or _profile(), planning_start=date(2026, 11, 28), planning_end=date(2026, 12, 4))


def _day(result, value):
    return next(item for item in result["effective_dates"] if item["date"] == value)


def test_recurring_category_modality_rest_combined_and_timezone_contracts_are_explicit():
    result = _result()
    saturday = _day(result, "2026-11-28")
    sunday = _day(result, "2026-11-29")
    assert saturday["category_availability"]["rowing_specific"] == "available"
    assert saturday["modality_availability"] == {"erg": "available", "on_water": "available"}
    assert sunday["fixed_rest"] and sunday["overall_availability"] == "prohibited"
    assert result["rest_intent"]["flexible_sessions_per_week"] == 1
    assert result["combined_session"]["strength_plus_hard_rowing"] == "avoid"
    assert result["combined_session"]["within_day_separation"] == "unknown_date_only_scheduling"
    assert result["timezone"] == {"value": "America/New_York", "status": "explicit"}


def test_dated_category_modality_and_overall_prohibitions_remain_independent():
    profile = _profile(dated_training_constraints=[
        {"date": "2026-11-28", "category_permissions": {"strength": False}},
        {"date": "2026-11-29", "available": False},
        {"date": "2026-11-30", "modality_permissions": {"on_water": False}},
        {"date": "2026-12-01", "fixed_rest": True},
    ])
    result = _result(profile)
    assert _day(result, "2026-11-28")["category_availability"]["strength"] == "prohibited"
    assert _day(result, "2026-11-28")["category_availability"]["rowing_specific"] == "available"
    assert _day(result, "2026-11-29")["overall_availability"] == "prohibited"
    monday = _day(result, "2026-11-30")
    assert monday["modality_availability"]["on_water"] == "prohibited"
    assert monday["modality_availability"]["erg"] == "available"
    assert _day(result, "2026-12-01")["fixed_rest"] is True


def test_temporary_exceptions_expire_and_hard_restriction_precedes_availability_increase():
    profile = _profile(training_context={"hard_training_restriction": True}, dated_training_constraints=[
        {"start_date": "2026-11-28", "end_date": "2026-11-28", "available": True},
    ])
    result = _result(profile)
    assert _day(result, "2026-11-28")["overall_availability"] == "prohibited"
    assert _day(result, "2026-11-30")["exception_ids"] == []


def test_dated_daily_capacity_ceiling_is_explicit_inclusive_and_conflicts_require_review():
    profile = _profile(dated_training_constraints=[
        {"start_date": "2026-11-28", "end_date": "2026-11-29", "max_training_minutes": 30},
        {"date": "2026-11-29", "max_training_minutes": 45},
    ])
    result = _result(profile)
    assert _day(result, "2026-11-28")["available_minutes"] == 30
    assert _day(result, "2026-11-29")["available_minutes"] == 45
    assert _day(result, "2026-11-29")["conflicting_capacity_constraints"] is True
    review = evaluate_controlled_dated_constraints(result, calendar=[{"date": "2026-11-29", "components": []}])
    assert review["known_feasible"] is None
    assert review["all_violations"] == [{"type": "material_constraint_unresolved", "date": "2026-11-29", "code": "conflicting_authoritative_dated_exception"}]


def test_permission_preference_unknown_and_weather_substitution_are_not_conflated():
    result = _result()
    bike = result["modality_permissions"]["bike"]
    assert bike["availability"] == "available"
    assert bike["routine_standalone_permission"] == "unknown"
    assert bike["weather_substitution_permission"] == "not_equivalent_to_routine_standalone_permission"
    assert result["demanding_double_authorization"] == "unknown"


def test_conflicts_missing_contracts_and_output_are_deterministic():
    profile = _profile(dated_training_constraints=[
        {"date": "2026-12-01", "category_permissions": {"strength": True}},
        {"date": "2026-12-01", "category_permissions": {"strength": False}},
    ])
    first, second = _result(profile), _result(profile)
    assert first == second
    assert _day(first, "2026-12-01")["conflicting_category_constraints"] == ["strength"]
    fallback = _result(_profile(athlete={}))
    assert fallback["timezone"]["status"] == "unavailable_existing_date_only_fallback"
    assert fallback["private_readiness_used"] is False
    assert _result(_profile(recurring_activities=None))["rest_intent"]["flexible_sessions_per_week"] is None


def test_unknown_category_availability_is_not_prohibition_and_low_priority_is_not_opt_out():
    result = _result(_profile(training_context={"strength_priority": "not_a_current_priority"}))
    saturday = _day(result, "2026-11-28")
    assert saturday["category_availability"]["strength"] == "unknown"
    assert "category_specific_availability_contract_unavailable" in result["unresolved_constraints"]


def test_demanding_double_commitment_and_partial_week_contracts_preserve_unknowns_without_duplication():
    class Commitment:
        def to_dict(self):
            return {"id": "coach-1", "date": "2026-12-01", "type": "fixed_coaching", "authority": "coach"}
    class Context:
        authoritative_commitments = (Commitment(),)
    result = characterize_dated_training_constraints(
        _profile(training_context={"demanding_double_authorized": True}),
        planning_start=date(2026, 11, 28), planning_end=date(2026, 12, 1), normalized_context=Context(),
    )
    assert result["demanding_double_authorization"] == "permitted"
    assert len(result["effective_dates"]) == 4
    assert [item["weekday"] for item in result["effective_dates"]] == ["saturday", "sunday", "monday", "tuesday"]
    assert result["fixed_commitments"] == [{"id": "coach-1", "date": "2026-12-01", "type": "fixed_coaching", "authority": "coach", "duration_known": False, "demand_known": False}]


def test_operational_profile_contract_is_validated_and_category_opt_out_is_date_local():
    profile = _profile(
        training_preferences={"combined_days": "allowed", "strength_plus_easy_aerobic": "allowed", "strength_plus_hard_rowing": "avoid", "category_opt_outs": ["general_aerobic"]},
        weekly_availability=[{"weekday": "saturday", "available": True, "max_training_minutes": 90,
                              "rowing_modes": ["erg"], "category_permissions": {"strength": False}}],
        dated_training_constraints=[{"constraint_id": "travel", "start_date": "2026-11-28", "end_date": "2026-11-29",
                                     "available": True, "category_permissions": {"strength": False},
                                     "modality_permissions": {"on_water": False}}],
    )
    assert validate_profile({**profile, "season": {"start_date": "2026-11-01", "end_date": "2026-12-31"}}) == []
    result = _result(profile)
    saturday = _day(result, "2026-11-28")
    assert saturday["category_availability"]["strength"] == "prohibited"
    assert saturday["category_availability"]["general_aerobic"] == "prohibited"
    assert saturday["modality_availability"]["on_water"] == "prohibited"
    assert result["dated_exceptions"][0]["source"] == "persisted_profile_dated_training_constraints"


def test_controlled_validation_preserves_original_candidate_and_reports_hard_conflict_without_redistribution():
    constraints = _result(_profile(dated_training_constraints=[{"date": "2026-11-28", "category_permissions": {"strength": False}}]))
    result = evaluate_controlled_dated_constraints(constraints, calendar=[{
        "date": "2026-11-28", "components": [{"category": "strength", "modality": "strength", "purpose": "strength"}],
    }])
    assert result["known_feasible"] is False
    assert result["hard_restriction_violations"] == [{"type": "hard_restriction", "date": "2026-11-28", "code": "category_prohibited", "category": "strength"}]
    assert result["original_candidate_preserved"] and result["no_automatic_redistribution"]


def test_controlled_flexible_rest_is_not_prorated_for_partial_week_and_soft_preferences_do_not_hard_block():
    constraints = _result()
    result = evaluate_controlled_dated_constraints(constraints, calendar=[{
        "date": "2026-11-28", "components": [
            {"category": "strength", "modality": "strength", "purpose": "strength"},
            {"category": "rowing_specific", "modality": "erg", "purpose": "threshold"},
        ],
    }])
    assert result["known_feasible"] is True
    assert result["preference_deviations"] == [{"type": "soft_preference", "date": "2026-11-28", "code": "strength_plus_hard_rowing_avoided"}]
    assert result["flexible_rest_fulfillment"][0]["status"] == "not_prorated_partial_week"


def test_unused_unknown_modality_is_nonblocking_but_proposed_general_aerobic_requires_its_own_authorization():
    constraints = _result(_profile(cross_training={"modalities": {"bike": {"enabled": True, "preference": "neutral"}}}))
    unused = evaluate_controlled_dated_constraints(constraints, calendar=[])
    assert unused["known_feasible"] is True
    proposed = evaluate_controlled_dated_constraints(constraints, calendar=[{
        "date": "2026-11-28", "components": [{"category": "general_aerobic", "modality": "bike", "purpose": "easy_aerobic"}],
    }])
    assert proposed["known_feasible"] is None
    assert proposed["all_violations"][-1]["code"] == "general_aerobic_modality_authorization_unknown"


def test_fixed_commitment_on_fixed_rest_is_explicit_conflict_and_unknown_commitment_demand_is_not_fabricated():
    class Commitment:
        def to_dict(self):
            return {"id": "coach-1", "date": "2026-11-29", "type": "fixed_coaching", "authority": "coach"}
    class Context:
        authoritative_commitments = (Commitment(),)
    constraints = characterize_dated_training_constraints(
        _profile(), planning_start=date(2026, 11, 28), planning_end=date(2026, 12, 4), normalized_context=Context(),
    )
    result = evaluate_controlled_dated_constraints(constraints, calendar=[])
    assert result["known_feasible"] is False
    assert result["fixed_commitment_conflicts"] == [{"commitment_id": "coach-1", "date": "2026-11-29", "code": "fixed_commitment_conflicts_with_fixed_rest"}]
    assert constraints["fixed_commitments"][0]["duration_known"] is False
