"""Production-shaped coverage for existing recurring-profile constraints."""
from __future__ import annotations

from datetime import date

from rowing_plan.dated_constraints import (
    characterize_dated_training_constraints,
    evaluate_controlled_dated_constraints,
)
from rowing_plan.diagnostic_v3 import generate_v3_diagnostic_report
from services.api.tests.disposable_browser_fixture import synthetic_profile


WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def _profile() -> dict:
    profile = synthetic_profile()
    profile["season"] = {
        "start_date": "2026-11-30", "end_date": "2026-12-27",
        "current_weekly_endurance_minutes": 180, "target_peak_weekly_endurance_minutes": 270,
    }
    profile["weekly_availability"] = [
        {"weekday": day, "available": True,
         "max_training_minutes": 90 if day in {"saturday", "sunday"} else 70,
         "rowing_modes": ["erg"]}
        for day in WEEKDAYS
    ]
    profile["races"] = []
    profile["recurring_activities"] = [
        {"activity_id": "lift", "activity_type": "strength", "sessions_per_week": 3,
         "scheduling_status": "flexible", "fixed_days": [], "preferred_days": [],
         "allowed_days": ["monday", "tuesday", "wednesday", "thursday", "friday", "sunday"],
         "prohibited_days": ["saturday"], "same_day_rules": {"rowing_allowed": True}},
        {"activity_id": "rest", "activity_type": "rest", "sessions_per_week": 1,
         "scheduling_status": "flexible", "fixed_days": [], "preferred_days": [],
         "allowed_days": [], "prohibited_days": []},
    ]
    profile["training_context"] = {"current_strength_sessions_per_week": 3, "typical_strength_duration_minutes": 45}
    profile["planning_goals"] = {"primary_goal": "develop_strength"}
    profile["training_preferences"] = {
        "combined_days": "allowed", "strength_plus_easy_aerobic": "allowed",
        "strength_plus_hard_rowing": "avoid", "maximum_combined_days_per_week": None,
    }
    profile["cross_training"] = {"modalities": {"bike": {"enabled": True, "preference": "neutral"}}}
    return profile


def _constraints(profile: dict) -> dict:
    return characterize_dated_training_constraints(
        profile, planning_start=date(2026, 11, 30), planning_end=date(2026, 12, 27),
    )


def test_legacy_strength_weekday_eligibility_is_canonical_hard_constraint_with_provenance():
    constraints = _constraints(_profile())
    monday = next(item for item in constraints["effective_dates"] if item["date"] == "2026-11-30")
    saturday = next(item for item in constraints["effective_dates"] if item["date"] == "2026-12-05")

    assert monday["category_availability"]["strength"] == "unknown"
    assert monday["category_constraint_sources"]["strength"] == ["recurring_activities.strength.allowed_days_eligibility"]
    assert saturday["category_availability"]["strength"] == "prohibited"
    assert saturday["category_constraint_sources"]["strength"] == ["recurring_activities.strength.prohibited_days"]
    assert constraints["operational_sources"]["legacy_strength_weekday_eligibility"] == "recurring_activities.strength.allowed_days_preferred_days_and_prohibited_days"
    assert constraints["combined_session"] == {
        "combined_days": "allowed", "strength_plus_easy_aerobic": "allowed",
        "strength_plus_hard_rowing": "avoid", "maximum_combined_days_per_week": None,
        "within_day_separation": "unknown_date_only_scheduling",
    }
    assert constraints["demanding_double_authorization"] == "unknown"


def test_explicit_weekly_conflict_stays_visible_and_prohibited_strength_is_independently_detected():
    profile = _profile()
    saturday = next(item for item in profile["weekly_availability"] if item["weekday"] == "saturday")
    saturday["category_permissions"] = {"strength": True}
    constraints = _constraints(profile)
    effective = next(item for item in constraints["effective_dates"] if item["date"] == "2026-12-05")
    assert effective["category_availability"]["strength"] == "unknown"
    assert effective["conflicting_category_constraints"] == ["strength"]
    unresolved = evaluate_controlled_dated_constraints(constraints, calendar=[{
        "date": "2026-12-05", "components": [{"category": "strength", "modality": "strength", "purpose": "strength"}],
    }])
    assert unresolved["known_feasible"] is None
    assert unresolved["all_violations"][0]["code"] == "conflicting_category_constraints"

    prohibited = _constraints(_profile())
    invalid = evaluate_controlled_dated_constraints(prohibited, calendar=[{
        "date": "2026-12-05", "components": [{"category": "strength", "modality": "strength", "purpose": "strength"}],
    }])
    assert invalid["known_feasible"] is False
    assert invalid["hard_restriction_violations"] == [{
        "type": "hard_restriction", "date": "2026-12-05", "code": "category_prohibited", "category": "strength",
    }]

    compatible = _profile()
    compatible["dated_training_constraints"] = [{"date": "2026-12-05", "category_permissions": {"strength": False}}]
    effective = next(item for item in _constraints(compatible)["effective_dates"] if item["date"] == "2026-12-05")
    assert effective["category_availability"]["strength"] == "prohibited"
    assert effective["category_constraint_sources"]["strength"] == [
        "recurring_activities.strength.prohibited_days", "persisted_profile_dated_training_constraints",
    ]


def test_production_shaped_diagnostic_respects_legacy_strength_eligibility_without_rewriting_prescription():
    report = generate_v3_diagnostic_report(_profile(), planning_date=date(2026, 11, 30))
    strength_dates = [
        day["date"] for day in report["calendar"]
        if any(component["category"] == "strength" for component in day["components"])
    ]

    assert strength_dates and all(date.fromisoformat(value).weekday() != 5 for value in strength_dates)
    assert report["conservation"]["pass"] is True
    assert report["dated_constraint_validation"]["known_feasible"] is None
    assert any(item["code"] == "general_aerobic_modality_authorization_unknown"
               for item in report["dated_constraint_validation"]["all_violations"])
    assert report["training_preferences"] == {
        "combined_days": "allowed", "strength_plus_easy_aerobic": "allowed",
        "strength_plus_hard_rowing": "avoid", "maximum_combined_days_per_week": None,
    }
    assert report["dated_training_constraints"]["combined_session"] == {
        **report["training_preferences"], "within_day_separation": "unknown_date_only_scheduling",
    }
    assert report["r2"]["recommended_physical_minutes"] == report["r3"]["recommended_physical_minutes"]
    assert report["category_progression"]["restriction_evidence"]["dated_category_restriction_contract"] == "r9h0_controlled_dated_constraint_validation"
