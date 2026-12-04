"""Recovery-relevant demand evidence for the diagnostic-only F.5c.A slice.

This adapter reads canonical ledger/evidence facts; it neither creates a ledger
nor assigns fatigue, recovery time, feasibility, or prescription outcomes.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping


RECOVERY_DEMAND_CONTEXT_VERSION = "r9f5c-a-recovery-demand-context-v1"
RECOVERY_DEMAND_POLICY_IDS = (
    "F02", "F03", "F04", "F05", "F18", "F20", "F26", "F33", "F34", "F36",
    "F47", "F48", "F52", "F54", "OP-08", "OP-09", "OP-13", "OP-17", "OP-34", "OP-35",
)
_PROSPECTIVE = frozenset({"authoritative_commitment", "generated_future", "planned_uncompleted"})


@dataclass(frozen=True)
class RecoveryDemandContext:
    version: str
    evaluation_stage: str
    policy_ids: tuple[str, ...]
    exposure_characteristics: tuple[Mapping[str, Any], ...]
    coverage: Mapping[str, Any]
    summary_references: Mapping[str, Any]
    limitations: tuple[str, ...]
    diagnostic_only: bool = True
    private_readiness_used: bool = False

    def __post_init__(self) -> None:
        if self.evaluation_stage not in {"pre_placement_evidence", "post_materialization_candidate"}:
            raise ValueError("recovery_demand_context_stage_invalid")
        object.__setattr__(self, "policy_ids", tuple(sorted(set(self.policy_ids))))
        object.__setattr__(self, "exposure_characteristics", tuple(
            MappingProxyType(dict(item)) for item in sorted(self.exposure_characteristics, key=lambda item: str(item["exposure_id"]))
        ))
        object.__setattr__(self, "coverage", MappingProxyType(dict(self.coverage)))
        object.__setattr__(self, "summary_references", MappingProxyType(dict(self.summary_references)))
        object.__setattr__(self, "limitations", tuple(sorted(set(self.limitations))))

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "evaluation_stage": self.evaluation_stage,
            "applicable_policy_ids": list(self.policy_ids),
            "exposure_characteristics": [dict(item) for item in self.exposure_characteristics],
            "coverage": dict(self.coverage),
            "summary_references": dict(self.summary_references),
            "limitations": list(self.limitations),
            "diagnostic_only": self.diagnostic_only,
            "private_readiness_used": self.private_readiness_used,
            "prescription_behavior": "unchanged",
        }


def _assessment_index(physiological_evidence: Any | None) -> dict[str, Any]:
    return {
        str(item.measurement_id): item
        for item in getattr(physiological_evidence, "measurements", ())
    }


def _dimension(status: str, *descriptors: str) -> dict[str, Any]:
    return {"status": status, "descriptors": sorted(set(descriptors))}


def _dimensions(exposure: Mapping[str, Any], assessment: Any | None) -> dict[str, Any]:
    band = str(exposure.get("physiological_band") or "").upper()
    category = exposure.get("physical_category")
    purpose = str(exposure.get("strength_purpose_subtype") or exposure.get("purpose") or "").lower()
    duration = exposure.get("physical_duration_minutes")
    cardiovascular = _dimension("unknown")
    metabolic = _dimension("unknown")
    muscular = _dimension("unknown")
    neuromuscular = _dimension("unknown")
    mechanical = _dimension("unknown")
    technical = _dimension("not_applicable")
    accumulated = _dimension("known" if duration is not None else "unknown", "known_physical_duration" if duration is not None else "physical_duration_unknown")
    if band in {"UT2", "UT3", "UT1"}:
        cardiovascular = _dimension("known", "endurance_band_recorded", "low_or_steady_intended_intensity")
        metabolic = _dimension("known", "aerobic_endurance_characteristic")
    elif band in {"AT", "TR", "AN", "RACE"}:
        cardiovascular = _dimension("known", "demanding_endurance_band_recorded")
        metabolic = _dimension("known", "demanding_work_characteristic")
    elif band == "PP":
        neuromuscular = _dimension("known", "peak_power_or_force_characteristic", "short_duration_does_not_establish_low_demand")
        mechanical = _dimension("unknown", "force_characteristics_not_quantified")
    if category == "strength" or exposure.get("strength_exposure"):
        if any(value in purpose for value in ("mobility", "stability", "reduced_demand")):
            muscular = _dimension("not_substantial_by_default", "purpose_recorded_without_resistance_load", f"strength_purpose:{purpose}")
        else:
            muscular = _dimension("unknown", "strength_duration_does_not_establish_load", f"strength_purpose:{purpose}" if purpose else "strength_purpose_unknown")
        neuromuscular = _dimension("unknown", "strength_type_or_load_not_established")
        mechanical = _dimension("unknown", "eccentric_or_repetitive_loading_not_recorded")
        supplied_muscular = exposure.get("muscular_demand_qualification")
        supplied_neuromuscular = exposure.get("neuromuscular_demand_qualification")
        if supplied_muscular in {"known", "unknown", "not_applicable", "not_substantial_by_default"}:
            muscular = _dimension(str(supplied_muscular), "explicit_strength_muscular_demand_qualification")
        if supplied_neuromuscular in {"known", "unknown", "not_applicable"}:
            neuromuscular = _dimension(str(supplied_neuromuscular), "explicit_strength_neuromuscular_demand_qualification")
    if exposure.get("recovery_or_technical_purpose") or "technical" in purpose:
        technical = _dimension("known", "technical_or_execution_purpose_recorded")
    if assessment is not None:
        intent = assessment.effort_intent
        protocol = assessment.protocol
        technical = _dimension("known", "assessment_protocol_recorded")
        if intent == "maximal":
            neuromuscular = _dimension("known", "maximal_assessment_intent")
        elif intent == "submaximal":
            cardiovascular = _dimension("known", "submaximal_assessment_intent")
        else:
            neuromuscular = _dimension("unknown", "assessment_intent_unknown")
        if "rate_capped" in protocol:
            technical = _dimension("known", "rate_capped_protocol", f"protocol:{protocol}")
    return {
        "cardiovascular": cardiovascular, "metabolic": metabolic, "muscular": muscular,
        "neuromuscular": neuromuscular, "mechanical": mechanical,
        "accumulated_overall_exposure": accumulated, "technical_cognitive": technical,
    }


def _materialized_components(demand_characterization: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    records: dict[str, Mapping[str, Any]] = {}
    for day in (demand_characterization or {}).get("daily", ()):
        for item in day.get("components", ()):
            records[str(item.get("component_id"))] = item
    return records


def build_recovery_demand_context(
    *, exposure_ledger: Mapping[str, Any], evaluation_stage: str,
    demand_characterization: Mapping[str, Any] | None = None,
    physiological_evidence: Any | None = None,
) -> RecoveryDemandContext:
    """Describe canonical evidence before placement or refine a materialized candidate.

    ``pre_placement_evidence`` intentionally excludes generated/planned calendar
    work, so it can be built from history, authority and assessment evidence alone.
    ``post_materialization_candidate`` includes prospective candidate components but
    labels them anticipated and never completed.
    """
    if evaluation_stage not in {"pre_placement_evidence", "post_materialization_candidate"}:
        raise ValueError("recovery_demand_context_stage_invalid")
    assessments = _assessment_index(physiological_evidence)
    components = _materialized_components(demand_characterization)
    records: list[dict[str, Any]] = []
    for raw in exposure_ledger.get("exposures", ()):
        exposure = dict(raw)
        status = str(exposure.get("status"))
        if evaluation_stage == "pre_placement_evidence" and status in {"generated_future", "planned_uncompleted"}:
            continue
        exposure_id = str(exposure.get("exposure_id"))
        component = components.get(exposure_id.removeprefix("component:")) if evaluation_stage == "post_materialization_candidate" else None
        assessment = assessments.get(str(exposure.get("source_lineage_id"))) if exposure.get("assessment_exposure") else None
        prospective = status in _PROSPECTIVE
        # Canonical planned-uncompleted records remain auditable, but never gain
        # active demand/recovery credit merely by being retained in the ledger.
        historical_uncompleted = status == "planned_uncompleted"
        limitations = list(exposure.get("limitations", ()))
        if prospective:
            limitations.append("anticipated_demand_is_not_completed_training")
        if component and component.get("materialization_status") != "matched":
            limitations.append("materialization_structure_not_available_for_refinement")
        if assessment is not None and assessment.duration_seconds is not None and exposure.get("physical_duration_minutes") is None:
            limitations.append("measured_assessment_work_is_not_full_session_physical_duration")
        records.append({
            "exposure_id": exposure_id,
            "source_lineage_id": exposure.get("source_lineage_id"),
            "date": exposure.get("date"), "status": status,
            "observation_kind": "historical_uncompleted_prescription" if historical_uncompleted else "anticipated_prescribed_or_authoritative" if prospective else "historical_observation",
            "active_demand_eligible": not historical_uncompleted,
            "physical_category": exposure.get("physical_category"), "modality": exposure.get("modality"),
            "purpose": exposure.get("purpose"), "physiological_band": exposure.get("physiological_band"),
            # Preserve competition evidence for downstream diagnostic adapters.
            # It is intentionally descriptive: protection/sequence owners
            # retain all taper and post-event enforcement authority.
            "race_exposure": exposure.get("race_exposure") is True,
            "race_demand": exposure.get("race_demand"),
            "episode_id": exposure.get("episode_id"),
            "priority": exposure.get("priority"),
            "physical_duration_minutes": exposure.get("physical_duration_minutes"),
            "known_work_duration_minutes": exposure.get("known_work_duration_minutes"),
            "assessment": None if assessment is None else {
                "measurement_id": assessment.measurement_id, "protocol": assessment.protocol,
                "effort_intent": assessment.effort_intent, "duration_seconds": assessment.duration_seconds,
                "rate_capped": "rate_capped" in assessment.protocol,
            },
            "materialization_refinement": None if component is None else {
                "component_id": component.get("component_id"), "materialization_status": component.get("materialization_status"),
                "prescribed_work_minutes": component.get("prescribed_work_minutes"),
                "recovery_interval_minutes": component.get("recovery_interval_minutes"),
            },
            "dimensions": _dimensions(exposure, assessment),
            "provenance": list(exposure.get("provenance", ())),
            "strength_familiar": exposure.get("strength_familiar"),
            "explosive_strength": exposure.get("explosive_strength"),
            "developmental_role": exposure.get("developmental_role"),
            "strength_purpose_subtype": exposure.get("strength_purpose_subtype"),
            "relative_loading": exposure.get("relative_loading"),
            "muscular_demand_qualification": exposure.get("muscular_demand_qualification"),
            "neuromuscular_demand_qualification": exposure.get("neuromuscular_demand_qualification"),
            "evidence_provenance": list(exposure.get("evidence_provenance", ())),
            "uncertainty": list(exposure.get("uncertainty", ())),
            "limitations": sorted(set(limitations)),
        })
    observed = sum(item["observation_kind"] == "historical_observation" for item in records)
    # Retained planned-but-uncompleted prescriptions are audit evidence, not
    # active anticipated demand.  Keep their count explicit rather than
    # silently folding them into either active demand or completed history.
    historical_uncompleted = sum(item["observation_kind"] == "historical_uncompleted_prescription" for item in records)
    prospective = sum(item["observation_kind"] == "anticipated_prescribed_or_authoritative" for item in records)
    return RecoveryDemandContext(
        RECOVERY_DEMAND_CONTEXT_VERSION, evaluation_stage, RECOVERY_DEMAND_POLICY_IDS, tuple(records),
        {"exposure_count": len(records), "historical_observation_count": observed,
         "anticipated_exposure_count": prospective,
         "historical_uncompleted_audit_count": historical_uncompleted,
         "missing_completed_records_are_not_rest": True,
         "reported_aggregate_baseline_is_not_dated_exposure": True},
        {"exposure_ledger_version": exposure_ledger.get("version"),
         "demand_characterization_version": (demand_characterization or {}).get("version"),
         "daily_and_rolling_summaries_reused_by_reference": demand_characterization is not None},
        ("descriptive_only_no_fatigue_score", "no_recovery_clearance_or_required_recovery_time",
         "no_private_readiness", "unknown_characteristics_are_not_zero_demand"),
    )
