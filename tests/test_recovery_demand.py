from types import SimpleNamespace

from rowing_plan.recovery_demand import build_recovery_demand_context


def _exposure(identifier, *, status="completed_actual", category="rowing_specific", band=None,
              duration=60, purpose="easy_aerobic", assessment=False, strength=False):
    return {
        "exposure_id": identifier, "source_lineage_id": identifier.removeprefix("assessment:"),
        "date": "2026-09-07", "status": status, "source": "test",
        "provenance": ["measured" if status == "completed_actual" else "prescribed"],
        "physical_category": category, "modality": "erg", "purpose": purpose,
        "physiological_band": band, "physical_duration_minutes": duration,
        "known_work_duration_minutes": None, "strength_exposure": strength,
        "race_exposure": False, "assessment_exposure": assessment,
        "recovery_or_technical_purpose": purpose == "technical", "uncertainty": [], "limitations": [],
    }


def _context(stage, *, demand=None, evidence=None):
    ledger = {
        "version": "ledger-test-v1",
        "exposures": [
            _exposure("historical:ut2", band="UT2", duration=120),
            _exposure("historical:pp", band="PP", duration=5, purpose="quality"),
            _exposure("historical:strength", category="strength", duration=45, purpose="strength", strength=True),
            _exposure("historical:mobility", category="strength", duration=20, purpose="mobility", strength=True),
            _exposure("assessment:rate-capped", category=None, duration=None, purpose="assessment", assessment=True),
            _exposure("component:future", status="generated_future", duration=40),
        ],
    }
    return build_recovery_demand_context(
        exposure_ledger=ledger, evaluation_stage=stage,
        demand_characterization=demand, physiological_evidence=evidence,
    ).to_dict()


def test_preplacement_characterizes_existing_evidence_without_generated_candidate_or_fatigue_score():
    context = _context("pre_placement_evidence")
    records = {item["exposure_id"]: item for item in context["exposure_characteristics"]}
    assert "component:future" not in records
    assert records["historical:ut2"]["dimensions"]["cardiovascular"]["descriptors"] == [
        "endurance_band_recorded", "low_or_steady_intended_intensity",
    ]
    assert "short_duration_does_not_establish_low_demand" in records["historical:pp"]["dimensions"]["neuromuscular"]["descriptors"]
    assert records["historical:strength"]["dimensions"]["muscular"]["status"] == "unknown"
    assert "strength_purpose:strength" in records["historical:strength"]["dimensions"]["muscular"]["descriptors"]
    assert records["historical:mobility"]["dimensions"]["muscular"]["status"] == "not_substantial_by_default"
    assert context["diagnostic_only"] is True
    assert context["private_readiness_used"] is False
    assert "descriptive_only_no_fatigue_score" in context["limitations"]


def test_assessment_protocol_and_materialized_candidate_refinement_preserve_unknown_full_duration():
    measurement = SimpleNamespace(
        measurement_id="rate-capped", protocol="thirty_min_rate_capped_maximal",
        effort_intent="maximal", duration_seconds=1800,
    )
    demand = {
        "version": "demand-test-v1",
        "daily": [{"components": [{
            "component_id": "future", "materialization_status": "matched",
            "prescribed_work_minutes": 12, "recovery_interval_minutes": 8,
        }]}],
    }
    context = _context("post_materialization_candidate", demand=demand, evidence=SimpleNamespace(measurements=(measurement,)))
    records = {item["exposure_id"]: item for item in context["exposure_characteristics"]}
    assessment = records["assessment:rate-capped"]
    assert assessment["assessment"] == {
        "measurement_id": "rate-capped", "protocol": "thirty_min_rate_capped_maximal",
        "effort_intent": "maximal", "duration_seconds": 1800, "rate_capped": True,
    }
    assert "measured_assessment_work_is_not_full_session_physical_duration" in assessment["limitations"]
    future = records["component:future"]
    assert future["observation_kind"] == "anticipated_prescribed_or_authoritative"
    assert future["materialization_refinement"]["prescribed_work_minutes"] == 12
    assert "anticipated_demand_is_not_completed_training" in future["limitations"]
    projected = [item for item in records.values() if item["exposure_id"] == "component:future"]
    assert len(projected) == 1 and projected[0]["physical_duration_minutes"] == 40
    assert context["coverage"]["historical_observation_count"] == 5
    assert context["coverage"]["anticipated_exposure_count"] == 1


def test_assessment_intent_remains_distinct_for_maximal_submaximal_and_unspecified_protocols():
    ledger = {"version": "ledger-test-v1", "exposures": [
        _exposure("assessment:max", category=None, duration=None, purpose="assessment", assessment=True),
        _exposure("assessment:sub", category=None, duration=None, purpose="assessment", assessment=True),
        _exposure("assessment:unknown", category=None, duration=None, purpose="assessment", assessment=True),
    ]}
    evidence = SimpleNamespace(measurements=(
        SimpleNamespace(measurement_id="max", protocol="two_k", effort_intent="maximal", duration_seconds=480),
        SimpleNamespace(measurement_id="sub", protocol="steady_state", effort_intent="submaximal", duration_seconds=1200),
        SimpleNamespace(measurement_id="unknown", protocol="unspecified", effort_intent=None, duration_seconds=None),
    ))
    result = build_recovery_demand_context(
        exposure_ledger=ledger, evaluation_stage="pre_placement_evidence", physiological_evidence=evidence,
    ).to_dict()
    records = {item["exposure_id"]: item for item in result["exposure_characteristics"]}
    assert records["assessment:max"]["dimensions"]["neuromuscular"]["descriptors"] == ["maximal_assessment_intent"]
    assert records["assessment:sub"]["dimensions"]["cardiovascular"]["descriptors"] == ["submaximal_assessment_intent"]
    assert records["assessment:unknown"]["dimensions"]["neuromuscular"]["descriptors"] == ["assessment_intent_unknown"]
    assert "measured_assessment_work_is_not_full_session_physical_duration" in records["assessment:max"]["limitations"]
