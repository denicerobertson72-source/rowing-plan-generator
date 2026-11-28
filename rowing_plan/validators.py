"""Input and generated-plan validation with user-facing messages."""
from __future__ import annotations
from datetime import date
from .recurring_activities import validate_recurring_activities

_DATED_CATEGORIES={"rowing_specific","strength","general_aerobic","other"}
_DATED_MODALITIES={"erg","on_water","bike","elliptical","stair_climber","running","strength"}

_ASSESSMENT_FIELDS={
    "seven_stroke_peak":{"peak_watts","average_watts"},
    "twenty_second_optional":{"average_watts"},
    "sixty_second":{"average_watts","distance_meters","average_split_seconds"},
    "two_k":{"time_seconds","average_watts","average_split_seconds"},
    "thirty_min_rate_capped_optional":{"distance_meters","average_watts","average_split_seconds"},
}
_MAX_REVIEW_VALUES={"average_watts":2000,"peak_watts":3000,"distance_meters":20000,"time_seconds":7200,"average_split_seconds":1200}

def _assessment_errors(profile: dict, preserved_ids: set[str] | None = None) -> list[str]:
    errors=[]
    blocks=profile.get("tests",{}).get("testing_blocks",[]) if isinstance(profile.get("tests"),dict) else []
    for block in blocks if isinstance(blocks,list) else []:
        if not isinstance(block,dict): continue
        for row in block.get("performance_tests",[]) if isinstance(block.get("performance_tests"),list) else []:
            if not isinstance(row,dict): continue
            if row.get("id") in (preserved_ids or set()): continue
            protocol=row.get("protocol")
            allowed=_ASSESSMENT_FIELDS.get(protocol)
            if not allowed: continue
            present=[field for field in allowed if row.get(field) is not None]
            if len(present) != 1:
                errors.append(f"{protocol} needs exactly one compatible primary measurement.")
                continue
            field=present[0]; value=row[field]
            if not isinstance(value,(int,float)) or isinstance(value,bool) or value <= 0 or value != value or value in (float("inf"),float("-inf")):
                errors.append(f"{protocol} {field} must be a positive finite number.")
            elif value > _MAX_REVIEW_VALUES[field]:
                errors.append(f"{protocol} {field} is outside this app's data-entry review range; check the measurement type and units before saving.")
            if protocol=="thirty_min_rate_capped_optional":
                if row.get("duration_seconds") not in (None,1800): errors.append("30-minute R20 duration must be 1800 seconds.")
                if row.get("rate_cap_spm") not in (None,20): errors.append("30-minute R20 rate cap must be 20 spm.")
    return errors

def validate_profile(profile: dict, preserved_assessment_ids: set[str] | None = None) -> list[str]:
    errors=[]
    try:
        if date.fromisoformat(profile["season"]["end_date"]) < date.fromisoformat(profile["season"]["start_date"]): errors.append("Season end date must be after the start date.")
    except (KeyError, ValueError): errors.append("Season dates are required and must use YYYY-MM-DD.")
    for r in profile.get("races",[]):
        if not r.get("event_name") or not r.get("start_date") or not r.get("end_date"):
            errors.append("Each race needs a name, start date, and end date.")
            continue
        if r.get("start_date","") > r.get("end_date",""): errors.append(f"Race {r.get('event_name','')} ends before it starts.")
        if r.get("priority") not in ("A","B","C"): errors.append(f"Race {r.get('event_name','')} needs an A, B, or C priority.")
        if "race_dates" in r and not r["race_dates"]: errors.append(f"Race {r.get('event_name','')} needs at least one actual competition date.")
        for race_date in r.get("race_dates", []):
            if not isinstance(race_date, str) or not r["start_date"] <= race_date <= r["end_date"]: errors.append(f"Race date for {r.get('event_name','')} must be inside its event dates.")
        for practice in r.get("practice_sessions", []):
            practice_date=practice.get("date") if isinstance(practice,dict) else None
            if not isinstance(practice_date, str) or not r["start_date"] <= practice_date <= r["end_date"]: errors.append(f"Practice date for {r.get('event_name','')} must be inside its event dates.")
    for t in (profile.get("tests",{}).get("multi_duration_power_tests") or {}).values():
        if isinstance(t,dict) and t.get("value_watts") is not None and t["value_watts"] <= 0: errors.append("Test watts must be positive.")
    athlete=profile.get("athlete",{})
    errors.extend(_assessment_errors(profile, preserved_assessment_ids))
    for key in ("current_rowing_sessions_per_week","desired_rowing_sessions_per_week","longest_comfortable_continuous_row_minutes","current_approx_weekly_rowing_minutes","current_weekly_training_minutes"):
        if athlete.get(key) is not None and (not isinstance(athlete[key],int) or athlete[key] < 0): errors.append(f"{key.replace('_',' ').capitalize()} must be a non-negative whole number.")
    if athlete.get("recent_training_consistency") not in (None,"consistent","building","inconsistent","returning"): errors.append("Recent training consistency must be consistent, building, inconsistent, or returning.")
    context=profile.get("training_context", {})
    if context is not None and not isinstance(context, dict):
        errors.append("Training context must be an object.")
    elif isinstance(context, dict):
        strength_sessions=context.get("current_strength_sessions_per_week")
        if strength_sessions is not None and (not isinstance(strength_sessions, int) or not 0 <= strength_sessions <= 7):
            errors.append("Current strength sessions per week must be a whole number from 0 to 7.")
        if context.get("strength_experience") not in (None,"none","beginner","intermediate","advanced"):
            errors.append("Strength experience must be none, beginner, intermediate, or advanced.")
        if context.get("strength_priority") not in (None,"maintenance","support_rowing","develop_strength","not_a_current_priority"):
            errors.append("Strength priority is invalid.")
        if context.get("current_strength_state") not in (None,"none","occasional","regular"):
            errors.append("Current strength state is invalid.")
        duration=context.get("typical_strength_duration_minutes")
        if duration is not None and (not isinstance(duration, int) or duration < 0 or duration > 360):
            errors.append("Typical strength workout duration must be a whole number from 0 to 360.")
        override=context.get("strength_override")
        if override is not None:
            if not isinstance(override, dict) or override.get("mode", "none") not in ("none","preferred_target","minimum","fixed_commitment"):
                errors.append("Strength override is invalid.")
            elif override.get("sessions_per_week") is not None and (not isinstance(override["sessions_per_week"], int) or not 0 <= override["sessions_per_week"] <= 7):
                errors.append("Strength override sessions per week must be a whole number from 0 to 7.")
            elif override.get("expected_duration_minutes") is not None and (not isinstance(override["expected_duration_minutes"], int) or not 1 <= override["expected_duration_minutes"] <= 360):
                errors.append("Strength override expected duration must be a whole number from 1 to 360.")
            elif override.get("mode") in ("minimum", "fixed_commitment") and override.get("sessions_per_week") is None:
                errors.append("Minimum or fixed strength override requires sessions per week.")
        if context.get("training_restriction_source", "none") not in ("none","athlete","coach","clinician"):
            errors.append("Training restriction source must be none, athlete, coach, or clinician.")
        equipment=context.get("strength_equipment_access", [])
        allowed_equipment={"full_gym","barbell_rack","dumbbells","machines_cables","kettlebells","bands_bodyweight","home_gym","other"}
        if not isinstance(equipment, list) or any(item not in allowed_equipment for item in equipment):
            errors.append("Strength equipment access contains an invalid option.")
        for key in ("strength_limitations", "training_restriction_summary"):
            if key in context and (not isinstance(context[key], str) or len(context[key]) > 1000):
                errors.append(f"{key.replace('_',' ').capitalize()} must be text of 1000 characters or fewer.")
    cross_training=profile.get("cross_training")
    if cross_training is not None:
        if not isinstance(cross_training, dict) or not isinstance(cross_training.get("modalities", {}), dict):
            errors.append("Cross-training options must be an object.")
        else:
            allowed={"bike","elliptical","stair_climber","running"}
            for mode, value in cross_training.get("modalities", {}).items():
                if mode not in allowed or not isinstance(value, dict): errors.append("Cross-training modality is invalid."); continue
                if not isinstance(value.get("enabled"), bool): errors.append(f"Cross-training {mode} enabled must be true or false.")
                if value.get("familiarity") not in (None,"new","some_experience","regular"): errors.append(f"Cross-training {mode} familiarity is invalid.")
                if value.get("preference", "neutral") not in ("prefer","neutral","avoid"): errors.append(f"Cross-training {mode} preference is invalid.")
                for key in ("routine_standalone_authorized", "supplemental_aerobic_authorized", "weather_substitution_authorized"):
                    if value.get(key) is not None and not isinstance(value.get(key), bool): errors.append(f"Cross-training {mode} {key.replace('_',' ')} must be true or false.")
    current=profile.get("current_training_state")
    if current is not None:
        if not isinstance(current, dict):
            errors.append("Current training state must be an object.")
        else:
            if current.get("consistency") not in (None,"returning","building","regular","variable"):
                errors.append("Current training consistency is invalid.")
            for key in ("approximate_total_physical_minutes","approximate_rowing_minutes","rowing_exposures","strength_exposures","typical_strength_duration_minutes","longest_comfortable_row_minutes"):
                if current.get(key) is not None and (not isinstance(current[key], int) or current[key] < 0):
                    errors.append(f"Current training state {key.replace('_',' ')} must be a non-negative whole number.")
    goals=profile.get("planning_goals")
    if goals is not None:
        valid_goals={"build_endurance","develop_strength","improve_2k","improve_sprint_power","technical_development","race_preparation","build_consistency"}
        if not isinstance(goals, dict) or goals.get("primary_goal") not in valid_goals or (goals.get("secondary_goal") is not None and goals.get("secondary_goal") not in valid_goals):
            errors.append("Planning goals are invalid.")
        elif goals.get("context_note") is not None and (not isinstance(goals["context_note"], str) or len(goals["context_note"]) > 1000):
            errors.append("Planning goal context must be text of 1000 characters or fewer.")
    preferences=profile.get("training_preferences")
    if preferences is not None:
        if not isinstance(preferences, dict):
            errors.append("Training preferences must be an object.")
        else:
            for key in ("combined_days","strength_plus_easy_aerobic"):
                if preferences.get(key, "allowed") not in ("avoid","allowed","preferred"):
                    errors.append(f"Training preference {key.replace('_',' ')} is invalid.")
            if preferences.get("strength_plus_hard_rowing", "avoid") not in ("avoid","allowed"):
                errors.append("Training preference strength plus hard rowing is invalid.")
            maximum=preferences.get("maximum_combined_days_per_week")
            if maximum is not None and (not isinstance(maximum, int) or not 0 <= maximum <= 7):
                errors.append("Maximum combined days per week must be a whole number from 0 to 7.")
            opt_outs=preferences.get("category_opt_outs")
            if opt_outs is not None and (not isinstance(opt_outs, list) or any(item not in _DATED_CATEGORIES for item in opt_outs)):
                errors.append("Category opt-outs must be a list of supported training categories.")
    for index, item in enumerate(profile.get("weekly_availability", [])):
        if not isinstance(item, dict):
            continue
        permissions=item.get("category_permissions")
        if permissions is not None and (not isinstance(permissions, dict) or any(key not in _DATED_CATEGORIES or not isinstance(value, bool) for key, value in permissions.items())):
            errors.append(f"Weekly availability category permissions at row {index + 1} are invalid.")
    constraints=profile.get("dated_training_constraints")
    if constraints is not None:
        if not isinstance(constraints, list):
            errors.append("Dated training constraints must be a list.")
        else:
            for index, item in enumerate(constraints):
                label=f"Dated training constraint {index + 1}"
                if not isinstance(item, dict):
                    errors.append(f"{label} must be an object."); continue
                start=item.get("start_date") or item.get("date")
                end=item.get("end_date") or item.get("date")
                try:
                    if not isinstance(start, str) or not isinstance(end, str) or date.fromisoformat(end) < date.fromisoformat(start):
                        errors.append(f"{label} needs an inclusive valid date range.")
                except ValueError:
                    errors.append(f"{label} needs an inclusive valid date range.")
                if item.get("available") is not None and not isinstance(item.get("available"), bool):
                    errors.append(f"{label} availability must be true or false.")
                limit=item.get("max_training_minutes")
                if limit is not None and (not isinstance(limit, int) or isinstance(limit, bool) or limit < 0):
                    errors.append(f"{label} maximum training minutes must be a non-negative whole number.")
                if item.get("fixed_rest") is not None and not isinstance(item.get("fixed_rest"), bool):
                    errors.append(f"{label} fixed rest must be true or false.")
                for field, allowed in (("category_permissions", _DATED_CATEGORIES), ("modality_permissions", _DATED_MODALITIES)):
                    values=item.get(field)
                    if values is not None and (not isinstance(values, dict) or any(key not in allowed or not isinstance(value, bool) for key, value in values.items())):
                        errors.append(f"{label} {field.replace('_',' ')} are invalid.")
    if isinstance(context, dict) and context.get("demanding_double_authorized") is not None and not isinstance(context.get("demanding_double_authorized"), bool):
        errors.append("Demanding double authorization must be true or false.")
    dose_override=profile.get("planning_dose_override")
    if dose_override is not None:
        keys=("preferred_physical_minutes", "minimum_physical_minutes", "maximum_physical_minutes", "fixed_physical_minutes")
        if not isinstance(dose_override, dict):
            errors.append("Planning dose override must be an object.")
        else:
            supplied=[key for key in keys if dose_override.get(key) is not None]
            if len(supplied) != 1 or not isinstance(dose_override.get(supplied[0]), int) or dose_override[supplied[0]] < 0:
                errors.append("Planning dose override must provide exactly one non-negative physical-minute value.")
    errors.extend(validate_recurring_activities(profile))
    return errors

def hard_constraint_errors(plan: dict, profile: dict) -> list[str]:
    availability={x["weekday"]:x for x in profile.get("weekly_availability",[])}; errors=[]
    for s in plan.get("sessions",[]):
        a=availability.get(s.get("day","").lower(),{})
        if s.get("mode") in ("erg","on_water") and a.get("heavy_lifting") and not a.get("row_on_lifting_day",True): errors.append(f"Rowing is prohibited on {s['date']}.")
        if s.get("mode") in ("erg","on_water") and (a.get("fixed_rest") or not a.get("available",True)): errors.append(f"Training is prohibited on {s['date']}.")
    return errors
