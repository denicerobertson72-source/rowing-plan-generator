from rowing_plan.protection_requirements import build_protection_requirements


def test_protection_inventory_reuses_existing_rules_and_keeps_permissions_separate():
    result = build_protection_requirements(
        recovery_demand={"exposure_characteristics": [{"exposure_id": "race:unknown", "purpose": "race"}, {"exposure_id": "assessment:x", "assessment": {"effort_intent": "maximal"}}]},
        recovery_intent={"overall_intent": "maintenance"},
        dated_constraints={"combined_session": {"combined_days": "allowed", "strength_plus_hard_rowing": "avoid"}, "demanding_double_authorization": "unknown"},
        development_recommendation={"primary_emphasis": "aerobic_capacity_development"},
    ).to_dict()
    rules = {item["rule_key"]: item for item in result["existing_guard_inventory"]}
    assert rules["quality_minimum_spacing_days"]["kind"] == "hard"
    assert rules["race_soft_recovery_days_by_priority"]["kind"] == "soft"
    assert result["combined_training_context"]["demanding_double_authorization"] == "unknown"
    assert result["combined_training_context"]["authorization_cannot_bypass_existing_guard"] is True
    assert result["combined_training_context"]["within_day_timing"] == "unknown_date_only_unless_explicitly_recorded"
    assert result["race_shadow_guidance"][0]["status"] == "insufficient_evidence_to_classify_op18_envelope"
    assert result["assessment_context"]["no_duplicate_physical_load"] is True
    assert result["diagnostic_only"] is True and result["private_readiness_used"] is False


def test_protection_inventory_reports_exact_existing_guard_values_and_unknowns_without_creating_a_gate():
    result = build_protection_requirements(
        recovery_demand={"exposure_characteristics": []},
        recovery_intent={"overall_intent": "maintenance"},
        dated_constraints={"demanding_double_authorization": "prohibited"},
        development_recommendation={},
    ).to_dict()
    rules = {item["rule_key"]: item for item in result["existing_guard_inventory"]}
    assert rules["quality_minimum_spacing_days"] == {
        "kind": "hard", "source_symbol": "evaluate_sequence_constraint",
        "rule_key": "quality_minimum_spacing_days", "value": 1,
        "boundary": "same_or_next_day_quality",
    }
    assert rules["strength_minimum_spacing_days"]["value"] == 1
    assert rules["race_recovery_days_by_priority"]["value"] == {"A": 3, "B": 2, "C": 1}
    assert rules["race_soft_recovery_days_by_priority"]["value"] == {"A": 5, "B": 3, "C": 2}
    assert rules["multiple_race_load_additional_recovery_day"]["value"] == 1
    assert result["developmental_considerations"][0]["role"] == "unknown"
    assert result["developmental_considerations"][0]["consideration"] == "role_unknown_not_invented"
    assert result["combined_training_context"]["demanding_double_authorization"] == "prohibited"
    assert "no_new_spacing_or_acceptance_gate" in result["limitations"]


def _exposure(identifier, *, category="rowing_specific", purpose="easy_aerobic", band=None, date="2026-09-07", **extra):
    return {"exposure_id": identifier, "physical_category": category, "purpose": purpose,
            "physiological_band": band, "date": date, "status": "completed_actual",
            "observation_kind": "historical_observation", "provenance": ["measured"], **extra}


def test_contextual_roles_interactions_and_assessments_are_advisory_and_preserve_unknowns():
    result = build_protection_requirements(
        recovery_demand={"exposure_characteristics": [
            _exposure("easy", developmental_role="primary_developmental"),
            _exposure("optional", purpose="quality", band="AT", developmental_role="optional_supplemental"),
            _exposure("strength", category="strength", purpose="maintenance_strength", strength_familiar=True),
            _exposure("mobility", category="strength", purpose="mobility"),
            _exposure("pp", purpose="quality", band="PP"),
            _exposure("explosive", category="strength", purpose="explosive_strength", explosive_strength=True),
            _exposure("test", category=None, purpose="assessment", assessment={"measurement_id":"test", "effort_intent":"maximal", "duration_seconds":480}, physical_duration_minutes=None, dimensions={"neuromuscular":{"status":"known"}}),
        ]}, recovery_intent={"overall_intent":"maintenance"}, dated_constraints={"demanding_double_authorization":"prohibited"}, development_recommendation={"primary_emphasis":"aerobic"},
    ).to_dict()
    roles = {item["exposure_id"]: item for item in result["developmental_considerations"]}
    assert roles["easy"]["consideration"] == "protect_key_developmental_stimulus"
    assert roles["optional"]["role"] == "optional_supplemental"
    codes = {item["consideration"] for item in result["interaction_findings"]}
    assert "easy_endurance_with_familiar_maintenance_strength" in codes
    assert "technical_with_mobility_or_stability" in codes
    assert "peak_power_with_explosive_strength_neuromuscular_overlap" in codes
    assessment = result["assessment_considerations"][0]
    assert assessment["effort_intent"] == "maximal"
    assert assessment["full_session_duration_status"] == "unknown_not_invented"
    assert result["combined_training_context"]["demanding_double_authorization"] == "prohibited"


def test_supported_op18_classes_competition_context_and_post_stage_are_purely_advisory():
    races = [
        _exposure("controlled", purpose="race", race_demand={"controlled_developmental":True, "priority":"A"}),
        _exposure("sprint", purpose="race", date="2026-09-08", race_demand={"event_type":"sprint", "effort_intent":"maximal", "event_count":1, "priority":"C"}),
        _exposure("head", purpose="race", date="2026-09-09", race_demand={"event_type":"head", "effort_intent":"maximal", "event_count":1, "priority":"C"}),
        _exposure("sprints", purpose="race", date="2026-09-10", race_demand={"event_type":"sprint", "effort_intent":"maximal", "event_count":2, "priority":"B"}),
        _exposure("heads", purpose="race", date="2026-09-11", race_demand={"event_type":"head", "effort_intent":"maximal", "event_count":2, "priority":"B"}),
        _exposure("multi", purpose="race", date="2026-09-20", race_demand={"event_type":"head", "effort_intent":"maximal", "event_count":3, "multi_day":True, "priority":"A"}),
        _exposure("unknown", purpose="race", date="2026-10-01"),
    ]
    result = build_protection_requirements(recovery_demand={"exposure_characteristics":races}, recovery_intent={}, dated_constraints={}, development_recommendation={}, evaluation_stage="post_materialization_candidate").to_dict()
    ranges = {item["classification"]: item["candidate_protected_days"] for item in result["race_shadow_guidance"] if item["status"] == "classified_shadow_only"}
    assert ranges == {"controlled_developmental":[0,1], "single_maximal_sprint":[1,2], "single_maximal_head_race":[1,3], "multiple_maximal_sprints":[1,3], "multiple_maximal_head_races":[2,4], "demanding_multi_day":[2,5]}
    assert next(item for item in result["race_shadow_guidance"] if item["exposure_id"] == "sprints")["existing_guard_days"]["multiple_race_extension_accounted"] is True
    assert next(item for item in result["race_shadow_guidance"] if item["exposure_id"] == "unknown")["status"] == "insufficient_evidence_to_classify_op18_envelope"
    assert result["competition_context"][0]["kind"] == "connected_within_7_days"
    assert any(item["kind"] == "interaction_review_8_to_14_days" for item in result["competition_context"])
    assert result["evaluation_stage"] == "post_materialization_candidate"
    assert result["prescription_unchanged"] is True


def test_interactions_require_same_day_guard_context_or_explicit_relationship():
    distant = build_protection_requirements(
        recovery_demand={"exposure_characteristics": [
            _exposure("row", date="2026-09-01"),
            _exposure("strength", category="strength", purpose="unknown", date="2026-09-20"),
        ]}, recovery_intent={}, dated_constraints={}, development_recommendation={},
    ).to_dict()
    assert distant["interaction_findings"] == []
    adjacent = build_protection_requirements(
        recovery_demand={"exposure_characteristics": [
            _exposure("quality", purpose="quality", band="AT", date="2026-09-01"),
            _exposure("strength", category="strength", purpose="unknown", date="2026-09-02"),
        ]}, recovery_intent={}, dated_constraints={}, development_recommendation={},
    ).to_dict()
    assert adjacent["interaction_findings"][0]["relationship"] == "adjacent_existing_guard_context"
