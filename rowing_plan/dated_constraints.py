"""Diagnostic-only canonical characterization of dated training constraints.

It inventories current profile/normalized authority facts.  It deliberately
does not alter R2--R6 or live placement behavior.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Mapping

from .training_days import combined_day_preferences_from_profile


DATED_CONSTRAINTS_VERSION = "r9h0-dated-constraints-v2"
_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_CATEGORIES = ("rowing_specific", "strength", "general_aerobic", "other")


def _date(value: Any) -> date | None:
    try:
        return value if isinstance(value, date) else date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def _state(value: Any, *, missing: str = "unknown") -> str:
    if value is True:
        return "permitted"
    if value is False:
        return "prohibited"
    return missing


def _exceptions(profile: Mapping[str, Any], start: date, end: date) -> tuple[list[dict[str, Any]], list[str]]:
    """Read the additive persisted date-range contract without a migration."""
    raw = profile.get("dated_training_constraints", ())
    if not isinstance(raw, (list, tuple)):
        return [], ["dated_constraint_contract_unavailable"]
    values, unresolved = [], []
    for index, item in enumerate(raw):
        if not isinstance(item, Mapping):
            unresolved.append(f"invalid_dated_constraint:{index}")
            continue
        begins, ends = _date(item.get("start_date") or item.get("date")), _date(item.get("end_date") or item.get("date"))
        if begins is None or ends is None or ends < begins:
            unresolved.append(f"invalid_dated_constraint_dates:{index}")
            continue
        if ends < start or begins > end:
            continue
        values.append({"constraint_id": str(item.get("constraint_id") or f"typed-seam:{index}"),
                       "start_date": begins.isoformat(), "end_date": ends.isoformat(),
                       "overall_availability": _state(item.get("available")),
                       # This is a ceiling, not a requested workload.  Keep None
                       # distinct from zero so legacy profiles do not acquire a
                       # fabricated daily limit merely by being characterized.
                       "available_minutes": item.get("max_training_minutes") if isinstance(item.get("max_training_minutes"), int) and not isinstance(item.get("max_training_minutes"), bool) else None,
                       "category_permissions": dict(item.get("category_permissions") or {}),
                       "modality_permissions": dict(item.get("modality_permissions") or {}),
                       "fixed_rest": item.get("fixed_rest") is True,
                       "hard_restriction": item.get("hard_restriction") is True,
                       "source": "persisted_profile_dated_training_constraints", "authority": str(item.get("authority") or "athlete")})
    return sorted(values, key=lambda item: (item["start_date"], item["end_date"], item["constraint_id"])), unresolved


def _legacy_strength_weekday_contract(activities: list[Mapping[str, Any]]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Translate only hard legacy strength weekday exclusions to categories.

    ``allowed_days`` and ``preferred_days`` are recurring-card placement
    eligibility/scoring inputs, not a profile-wide category prohibition for an
    unrelated controlled candidate.  ``prohibited_days`` is the unambiguous
    hard restriction and is the only legacy field consumed by R4 eligibility.
    Strength frequency alone is deliberately not a weekday authorization.
    """
    states = {weekday: "unknown" for weekday in _WEEKDAYS}
    sources = {weekday: [] for weekday in _WEEKDAYS}
    cards = [item for item in activities if item.get("activity_type") == "strength"]
    if len(cards) != 1:
        return states, sources
    card = cards[0]
    prohibited = {str(day) for day in card.get("prohibited_days", ()) if str(day) in _WEEKDAYS}
    allowed = {str(day) for day in card.get("allowed_days", ()) if str(day) in _WEEKDAYS}
    preferred = {str(day) for day in card.get("preferred_days", ()) if str(day) in _WEEKDAYS}
    for weekday in _WEEKDAYS:
        if weekday in prohibited:
            states[weekday] = "prohibited"
            sources[weekday].append("recurring_activities.strength.prohibited_days")
        elif weekday in allowed:
            sources[weekday].append("recurring_activities.strength.allowed_days_eligibility")
        elif weekday in preferred:
            sources[weekday].append("recurring_activities.strength.preferred_days_soft")
    return states, sources


def characterize_dated_training_constraints(
    profile: Mapping[str, Any], *, planning_start: date, planning_end: date,
    normalized_context: Any | None = None,
) -> dict[str, Any]:
    """Return deterministic source/effective-constraint evidence; never enforce it."""
    weekly = {str(item.get("weekday", "")).lower(): item for item in profile.get("weekly_availability", ()) if isinstance(item, Mapping)}
    preferences = profile.get("training_preferences", {}) if isinstance(profile.get("training_preferences"), Mapping) else {}
    raw_activities = profile.get("recurring_activities")
    activities = [item for item in raw_activities if isinstance(item, Mapping)] if isinstance(raw_activities, (list, tuple)) else []
    legacy_strength_states, legacy_strength_sources = _legacy_strength_weekday_contract(activities)
    context = profile.get("training_context", {}) if isinstance(profile.get("training_context"), Mapping) else {}
    athlete = profile.get("athlete", {}) if isinstance(profile.get("athlete"), Mapping) else {}
    exceptions, unresolved = _exceptions(profile, planning_start, planning_end)
    recurring = []
    for weekday in _WEEKDAYS:
        item = weekly.get(weekday, {})
        modes = tuple(sorted(str(mode) for mode in item.get("rowing_modes", ()) if mode in {"erg", "on_water"}))
        category_permissions = item.get("category_permissions", {}) if isinstance(item.get("category_permissions"), Mapping) else {}
        fixed_rest = bool(item.get("fixed_rest") or weekday in set(preferences.get("fixed_rest_weekdays", ()) or ()))
        weekly_strength = _state(category_permissions.get("strength"))
        legacy_strength = legacy_strength_states[weekday]
        strength_conflict = weekly_strength != "unknown" and legacy_strength != "unknown" and weekly_strength != legacy_strength
        strength_state = "unknown" if strength_conflict else weekly_strength if weekly_strength != "unknown" else legacy_strength
        recurring.append({"weekday": weekday, "overall_availability": "unavailable" if item and item.get("available") is False else "available" if item else "unknown",
                          "available_minutes": item.get("max_training_minutes") if item else None,
                          "fixed_rest": fixed_rest,
                          "category_availability": {category: (strength_state if category == "strength" else _state(category_permissions.get(category), missing=("available" if category == "rowing_specific" and modes else "unknown"))) for category in _CATEGORIES},
                          "modality_availability": {mode: "available" for mode in modes},
                          "category_constraint_sources": {"strength": [*legacy_strength_sources[weekday], *(["weekly_availability.category_permissions"] if weekly_strength != "unknown" else [])]},
                          "conflicting_category_constraints": ["strength"] if strength_conflict else [],
                          "source": "weekly_availability" if item else "missing_weekly_availability"})
    flexible_rest = (sum(int(item.get("sessions_per_week", 0) or 0) for item in activities if item.get("activity_type") == "rest" and item.get("scheduling_status") == "flexible") if isinstance(raw_activities, (list, tuple)) else None)
    opt_outs = set(preferences.get("category_opt_outs", ()) if isinstance(preferences.get("category_opt_outs"), (list, tuple)) else ())
    commitments = []
    if normalized_context is not None:
        for item in getattr(normalized_context, "authoritative_commitments", ()):
            payload = item.to_dict()
            commitments.append({"id": payload.get("id"), "date": payload.get("date"), "type": payload.get("type"), "authority": payload.get("authority"), "duration_known": payload.get("duration_minutes") is not None, "demand_known": payload.get("physical_category") is not None})
    current = planning_start
    effective = []
    while current <= planning_end:
        weekday = current.strftime("%A").lower()
        base = next(item for item in recurring if item["weekday"] == weekday)
        matched = [item for item in exceptions if item["start_date"] <= current.isoformat() <= item["end_date"]]
        hard = bool(context.get("hard_training_restriction") is True or any(item["hard_restriction"] for item in matched))
        fixed_rest = bool(base["fixed_rest"] or any(item["fixed_rest"] for item in matched))
        availability = "prohibited" if hard or fixed_rest else next((item["overall_availability"] for item in reversed(matched) if item["overall_availability"] != "unknown"), base["overall_availability"])
        matched_limits = [item["available_minutes"] for item in matched if item["available_minutes"] is not None]
        available_minutes = base["available_minutes"] if not matched_limits else matched_limits[-1]
        categories = dict(base["category_availability"])
        category_sources = {key: list(value) for key, value in base.get("category_constraint_sources", {}).items()}
        for category in opt_outs:
            if category in _CATEGORIES:
                categories[category] = "prohibited"
        modalities = dict(base["modality_availability"])
        for item in matched:
            categories.update({str(key): _state(value) for key, value in item["category_permissions"].items()})
            modalities.update({str(key): _state(value) for key, value in item["modality_permissions"].items()})
            for key in item["category_permissions"]:
                category_sources.setdefault(str(key), []).append("persisted_profile_dated_training_constraints")
        if hard or fixed_rest:
            categories = {key: "prohibited" for key in categories}
            modalities = {key: "prohibited" for key in modalities}
        conflicting = sorted(set(base.get("conflicting_category_constraints", ())) | ({key for key in set().union(*(set(item["category_permissions"]) for item in matched)) if len({_state(item["category_permissions"].get(key)) for item in matched if key in item["category_permissions"]}) > 1} if matched else set()))
        conflicting_availability = len({item["overall_availability"] for item in matched if item["overall_availability"] != "unknown"}) > 1
        conflicting_capacity = len(set(matched_limits)) > 1
        effective.append({"date": current.isoformat(), "weekday": weekday, "overall_availability": availability,
                          "available_minutes": available_minutes, "fixed_rest": fixed_rest, "hard_restriction": hard,
                          "category_availability": categories, "modality_availability": modalities,
                          "category_constraint_sources": category_sources,
                          "conflicting_category_constraints": conflicting,
                          "conflicting_overall_availability": conflicting_availability,
                          "conflicting_capacity_constraints": conflicting_capacity,
                          "exception_ids": [item["constraint_id"] for item in matched], "recurring_source": base["source"]})
        current += timedelta(days=1)
    combined = combined_day_preferences_from_profile(profile).to_dict()
    cross = profile.get("cross_training", {}) if isinstance(profile.get("cross_training"), Mapping) else {}
    modalities = cross.get("modalities", {}) if isinstance(cross.get("modalities"), Mapping) else {}
    modality_permissions = {str(name): {
        "availability": "available" if item.get("enabled") is True else "unavailable" if item.get("enabled") is False else "unknown",
        "familiarity": item.get("familiarity") or "unknown",
        "preference": item.get("preference") or "unknown",
        "routine_standalone_permission": _state(item.get("routine_standalone_authorized")),
        "supplemental_aerobic_permission": _state(item.get("supplemental_aerobic_authorized")),
        "weather_substitution_permission": (_state(item.get("weather_substitution_authorized")) if item.get("weather_substitution_authorized") is not None else "not_equivalent_to_routine_standalone_permission"),
    } for name, item in modalities.items() if isinstance(item, Mapping)}
    return {"version": DATED_CONSTRAINTS_VERSION, "planning_start": planning_start.isoformat(), "planning_end": planning_end.isoformat(),
            "timezone": {"value": athlete.get("timezone") or profile.get("timezone"), "status": "explicit" if athlete.get("timezone") or profile.get("timezone") else "unavailable_existing_date_only_fallback"},
            "recurring_availability": recurring, "dated_exceptions": exceptions, "effective_dates": effective,
            "rest_intent": {"fixed_recurring_weekdays": [item["weekday"] for item in recurring if item["fixed_rest"]], "fixed_dated_dates": [item["date"] for item in effective if item["fixed_rest"]], "flexible_sessions_per_week": flexible_rest, "planner_managed_rest": flexible_rest is not None and flexible_rest > 0},
            "combined_session": {**combined, "within_day_separation": "unknown_date_only_scheduling"}, "demanding_double_authorization": _state(context.get("demanding_double_authorized")),
            "modality_permissions": modality_permissions, "fixed_commitments": commitments,
            "operational_sources": {"dated_exceptions": "persisted_profile_dated_training_constraints" if "dated_training_constraints" in profile else "unavailable", "weekly_category_permissions": "weekly_availability.category_permissions", "legacy_strength_weekday_eligibility": "recurring_activities.strength.allowed_days_preferred_days_and_prohibited_days", "category_opt_outs": "training_preferences.category_opt_outs", "combined_permissions": "training_preferences", "demanding_double": "training_context.demanding_double_authorized", "modality_authorizations": "cross_training.modalities"},
            "unresolved_constraints": sorted(set(unresolved + (["category_specific_availability_contract_unavailable"] if not exceptions and not any(isinstance(item.get("category_permissions"), Mapping) for item in weekly.values()) else []))),
            "diagnostic_only": True, "live_planner_unchanged": True, "private_readiness_used": False}


def evaluate_controlled_dated_constraints(
    constraints: Mapping[str, Any], *, calendar: tuple[Mapping[str, Any], ...] | list[Mapping[str, Any]],
) -> dict[str, Any]:
    """Evaluate an already-materialized diagnostic candidate against constraints.

    It deliberately does not move, remove, substitute, or regenerate work.  That
    preserves R2--R6 authority while making constraint incompatibilities and the
    required upstream reconciliation visible to controlled acceptance.
    """
    by_date = {str(item.get("date")): item for item in constraints.get("effective_dates", ()) if isinstance(item, Mapping)}
    violations: list[dict[str, Any]] = []
    preference_deviations: list[dict[str, Any]] = []
    physical_dates: set[str] = set()
    for day in calendar:
        if not isinstance(day, Mapping):
            continue
        value = str(day.get("date") or "")
        effective = by_date.get(value)
        components = [item for item in day.get("components", ()) if isinstance(item, Mapping)]
        if components:
            physical_dates.add(value)
        if effective is None:
            continue
        if effective.get("conflicting_overall_availability") or effective.get("conflicting_capacity_constraints"):
            violations.append({"type": "material_constraint_unresolved", "date": value, "code": "conflicting_authoritative_dated_exception"})
        if effective.get("conflicting_category_constraints"):
            violations.append({"type": "material_constraint_unresolved", "date": value, "code": "conflicting_category_constraints", "categories": effective["conflicting_category_constraints"]})
        if components and (effective.get("overall_availability") == "prohibited" or effective.get("fixed_rest")):
            violations.append({"type": "hard_restriction", "date": value, "code": "physical_training_on_unavailable_or_fixed_rest_date"})
        for component in components:
            category = str(component.get("category") or "")
            modality = str(component.get("modality") or "")
            if effective.get("category_availability", {}).get(category) == "prohibited":
                violations.append({"type": "hard_restriction", "date": value, "code": "category_prohibited", "category": category})
            if modality and effective.get("modality_availability", {}).get(modality) == "prohibited":
                violations.append({"type": "hard_restriction", "date": value, "code": "modality_prohibited", "modality": modality})
            if category == "general_aerobic" and modality:
                capability = constraints.get("modality_permissions", {}).get(modality, {})
                permission = capability.get("supplemental_aerobic_permission")
                if permission == "prohibited":
                    violations.append({"type": "permission_requirement", "date": value, "code": "general_aerobic_modality_not_authorized", "modality": modality})
                elif permission == "unknown":
                    violations.append({"type": "material_constraint_unresolved", "date": value, "code": "general_aerobic_modality_authorization_unknown", "modality": modality})
        categories = {str(item.get("category")) for item in components}
        purposes = {str(item.get("purpose")) for item in components}
        combined = constraints.get("combined_session", {}) if isinstance(constraints.get("combined_session"), Mapping) else {}
        if len(categories) > 1 and combined.get("combined_days") == "avoid":
            preference_deviations.append({"type": "soft_preference", "date": value, "code": "combined_day_avoided"})
        if "strength" in categories and "rowing_specific" in categories and any(purpose in {"threshold", "race_specific", "anaerobic", "power"} for purpose in purposes):
            if combined.get("strength_plus_hard_rowing") != "allowed":
                preference_deviations.append({"type": "soft_preference", "date": value, "code": "strength_plus_hard_rowing_avoided"})
    fixed_dates = set(constraints.get("rest_intent", {}).get("fixed_dated_dates", ()) if isinstance(constraints.get("rest_intent"), Mapping) else ())
    flexible = constraints.get("rest_intent", {}).get("flexible_sessions_per_week") if isinstance(constraints.get("rest_intent"), Mapping) else None
    date_values = sorted(by_date)
    weeks: dict[str, list[str]] = {}
    for value in date_values:
        parsed = _date(value)
        if parsed:
            monday = (parsed - timedelta(days=parsed.weekday())).isoformat()
            weeks.setdefault(monday, []).append(value)
    rest_fulfillment = []
    if isinstance(flexible, int) and flexible > 0:
        for week, values in sorted(weeks.items()):
            if len(values) < 7:
                rest_fulfillment.append({"week_start": week, "status": "not_prorated_partial_week", "requested": flexible, "fulfilled": None})
                continue
            fulfilled = sum(value not in physical_dates for value in values)
            status = "fulfilled" if fulfilled >= flexible else "unfulfilled"
            rest_fulfillment.append({"week_start": week, "status": status, "requested": flexible, "fulfilled": fulfilled})
            if status == "unfulfilled":
                violations.append({"type": "rest_intent", "date": week, "code": "flexible_rest_unfulfilled"})
    hard = [item for item in violations if item["type"] in {"hard_restriction", "permission_requirement"}]
    unresolved = [item for item in violations if item["type"] == "material_constraint_unresolved"]
    unresolved.extend({"code": item} for item in constraints.get("unresolved_constraints", ()) if item in {"dated_constraint_contract_unavailable"})
    commitment_conflicts = [
        {"commitment_id": item.get("id"), "date": item.get("date"), "code": "fixed_commitment_conflicts_with_fixed_rest"}
        for item in constraints.get("fixed_commitments", ()) if isinstance(item, Mapping)
        and item.get("date") in fixed_dates
    ]
    if commitment_conflicts:
        hard.extend({"type": "commitment_conflict", **item} for item in commitment_conflicts)
    return {"status": "infeasible" if hard else "review_required" if unresolved else "feasible",
            "known_feasible": False if hard else None if unresolved else True,
            "scope": "controlled_dated_constraint_validation_only",
            "hard_restriction_violations": hard,
            "all_violations": violations,
            "preference_deviations": preference_deviations,
            "fixed_commitment_conflicts": commitment_conflicts,
            "flexible_rest_fulfillment": rest_fulfillment,
            "required_reconciliation": ["preserve_original_candidate_and_reconcile_applicable_dated_constraints"] if hard else [],
            "original_candidate_preserved": True,
            "no_automatic_redistribution": True,
            "physical_demand_counted_once": True,
            "diagnostic_only": True}
