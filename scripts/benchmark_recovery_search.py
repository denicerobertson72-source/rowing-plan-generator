#!/usr/bin/env python3
"""Diagnostic-only D.B.5 benchmark harness; production R4 limits are untouched."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

# Permit direct execution from the repository without requiring installation.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from fastapi.encoders import jsonable_encoder

from rowing_plan.planning_domain import (PhysicalCategory, TrainingAllocation, TrainingAllocationSegment,
    TrainingComponentPurpose, TrainingDayPlanResult, TrainingDayState)
from rowing_plan.physiological_evidence import build_physiological_evidence_profile
from rowing_plan.protection_requirements import build_protection_requirements
from rowing_plan.recovery_demand import build_recovery_demand_context
from rowing_plan.training_days import DailyTrainingCapacity, _apply_recovery_aware_placement, generate_training_days_v3
from rowing_plan.training_exposure_ledger import project_prospective_candidate_exposure_ledger

CONFIGS = {13: (13, 8, 4, 52), 37: (37, 24, 12, 240), 73: (73, 48, 24, 292), 145: (145, 96, 48, 580)}
START = date(2026, 1, 5)

def encoded_size(value):
    return len(json.dumps(jsonable_encoder(value), sort_keys=True, separators=(",", ":")).encode("utf-8"))

def scenario_a():
    segment = TrainingAllocationSegment(START, START + timedelta(days=2), 65, 20, 45, 0, 0, 0, 1, 0, 1, 45, rationale_codes=("benchmark",))
    allocation = TrainingAllocation(START, START + timedelta(days=2), (segment,), 65, 20, 45, 0, 0, 1, rationale_codes=("benchmark",), confidence="high")
    generated = generate_training_days_v3(allocation, tuple(DailyTrainingCapacity(START + timedelta(days=i), value) for i, value in enumerate((65, 45, 45))))
    strength = next(x for x in generated.components if x.physical_category is PhysicalCategory.STRENGTH)
    rowing = next(x for x in generated.components if x.physical_category is PhysicalCategory.ROWING_SPECIFIC)
    original = TrainingDayPlanResult(tuple(
        replace(day, available_minutes=65, components=tuple(
            replace(x, purpose=TrainingComponentPurpose.POWER, physiological_band="PP", quality_work_minutes=20,
                    quality_requirement_id="benchmark-pp", quality_exposure_id="benchmark-pp")
            if x.component_id == rowing.component_id else x for x in day.components))
        for day in generated.days), generated.diagnostics, generated.infeasibilities, generated.race_events, generated.preference_context)
    supplied = {strength.source_lineage_id: {"strength_purpose_subtype": "explosive_strength", "explosive_strength": True, "neuromuscular_demand_qualification": "known", "evidence_provenance": ["benchmark_coach"], "uncertainty": ["within_day_timing_unknown"]}}
    def components(plan):
        return [{"component_id": x.component_id, "source_lineage_id": x.source_lineage_id, "date": day.date.isoformat(), "physical_category": x.physical_category.value, "modality": x.modality.value if x.modality else None, "purpose": x.purpose.value, "physiological_band": x.physiological_band, "duration_minutes": x.duration_minutes, "quality_work_minutes": x.quality_work_minutes, "developmental_demand_evidence": supplied.get(x.source_lineage_id, {})} for day in plan.days for x in day.components]
    canonical = {"version": "benchmark", "exposures": ()}
    ledger = project_prospective_candidate_exposure_ledger(canonical_ledger=canonical, candidate_id="scenario-a-original", components=components(original))
    demand = build_recovery_demand_context(exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    protection = build_protection_requirements(recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={}, evaluation_stage="post_materialization_candidate").to_dict()
    context = {"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 3}}, "prospective_developmental_demand_evidence": supplied, "exposure_ledger": canonical, "recovery_demand": demand, "protection_requirements": protection}
    return original, {"capacity_by_date": {d.date: DailyTrainingCapacity(d.date, 65) for d in original.days}, "recovery_context": context, "candidate_paths": {"separate_explosive_strength": ((strength.component_id, original.days[2].date),)}}, strength.component_id


def scenario_d():
    """Natural flexible/planned-rest improvement from the accepted runtime test."""
    generated = generate_training_days_v3(
        TrainingAllocation(START, START + timedelta(days=6), (
            TrainingAllocationSegment(START, START + timedelta(days=6), 20, 20, 0, 0, 0, 0, 0, 0, 0, 0, rationale_codes=("benchmark",)),
        ), 20, 20, 0, 0, 0, 0, rationale_codes=("benchmark",), confidence="high"),
        tuple(DailyTrainingCapacity(START + timedelta(days=i), 60) for i in range(7)),
    )
    component = generated.components[0]
    original_day = next(day.date for day in generated.days if component in day.components)
    target = next(day.date for day in generated.days if day.date != original_day)
    constraints = {"rest_intent": {"flexible_sessions_per_week": 1}, "planned_complete_rest_dates": (original_day.isoformat(),), "daily_capacity_accounting": {day.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for day in generated.days}}
    return generated, {"capacity_by_date": {day.date: DailyTrainingCapacity(day.date, 60) for day in generated.days}, "recovery_context": {"dated_constraints": constraints, "exposure_ledger": {"version": "benchmark", "exposures": ()}}, "candidate_paths": {"free_planned_rest": ((component.component_id, target),)}}, component.component_id


def scenario_e():
    """The accepted 501-minute, 41-minute proven aggregate-shortfall reference."""
    days = 7
    capacity = tuple(DailyTrainingCapacity(START + timedelta(i), value) for i, value in enumerate((70, 70, 70, 70, 70, 90, 90)))
    allocation = TrainingAllocation(START, START + timedelta(days - 1), (
        TrainingAllocationSegment(START, START + timedelta(days - 1), 501, 501, 0, 0, 0, 0, 0, 0, 0, 0, rationale_codes=("benchmark",)),
    ), 501, 501, 0, 0, 0, 0, rationale_codes=("benchmark",), confidence="high")
    original = generate_training_days_v3(allocation, capacity)
    dated = {"rest_intent": {"flexible_sessions_per_week": 1}, "daily_capacity_accounting": {day.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for day in original.days}}
    return original, {"capacity_by_date": {item.date: item for item in capacity}, "recovery_context": {"dated_constraints": dated, "exposure_ledger": {"version": "benchmark", "exposures": ()}}, "candidate_paths": {}}, original.components[0].component_id


def scenario_g():
    """Mixed authority/history fixture from daily-context isolation regression."""
    generated = generate_training_days_v3(
        TrainingAllocation(START, START + timedelta(days=2), (
            TrainingAllocationSegment(START, START + timedelta(days=2), 65, 20, 45, 0, 0, 0, 1, 0, 1, 45, rationale_codes=("benchmark",)),
        ), 65, 20, 45, 0, 0, 1, rationale_codes=("benchmark",), confidence="high"),
        tuple(DailyTrainingCapacity(START + timedelta(i), value) for i, value in enumerate((65, 45, 65))),
    )
    original = TrainingDayPlanResult(tuple(replace(day, available_minutes=65) for day in generated.days), generated.diagnostics, generated.infeasibilities, generated.race_events, generated.preference_context)
    strength = next(item for item in original.components if item.physical_category is PhysicalCategory.STRENGTH)
    target = original.days[2].date
    supplied = {strength.source_lineage_id: {"strength_purpose_subtype": "explosive_strength", "explosive_strength": True, "neuromuscular_demand_qualification": "known", "evidence_provenance": ["benchmark_coach"], "uncertainty": ["within_day_timing_unknown"]}}
    canonical = {"version": "benchmark", "exposures": (
        {"exposure_id": "fixed-authority", "source_lineage_id": "authority:fixed", "date": original.days[1].date.isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": 30, "purpose": "coached"},
        {"exposure_id": "unknown-authority", "source_lineage_id": "authority:unknown", "date": target.isoformat(), "status": "authoritative_commitment", "physical_duration_minutes": None, "purpose": "coached"},
        {"exposure_id": "historical-completed", "source_lineage_id": "history:completed", "date": (START - timedelta(days=1)).isoformat(), "status": "completed_actual", "physical_duration_minutes": 40},
        {"exposure_id": "historical-plan", "source_lineage_id": "history:planned", "date": (START - timedelta(days=2)).isoformat(), "status": "planned_uncompleted", "physical_duration_minutes": 20, "developmental_role": "historical_only"},
        {"exposure_id": "assessment:two-k", "source_lineage_id": "two-k", "date": (START - timedelta(days=1)).isoformat(), "status": "completed_actual", "assessment_exposure": True, "physical_duration_minutes": None},
    )}
    evidence = build_physiological_evidence_profile({"tests": {"testing_blocks": [{"id": "benchmark", "performance_tests": [{"id": "two-k", "protocol": "two_k", "test_date": (START - timedelta(days=1)).isoformat(), "time_seconds": 480, "valid_for_profile": True}]}]}}, as_of=START)
    payload = lambda plan: [{"component_id": item.component_id, "source_lineage_id": item.source_lineage_id, "date": day.date.isoformat(), "authority": item.authority.value, "physical_category": item.physical_category.value, "modality": item.modality.value if item.modality else None, "purpose": item.purpose.value, "physiological_band": item.physiological_band, "duration_minutes": item.duration_minutes, "quality_work_minutes": item.quality_work_minutes, "developmental_demand_evidence": supplied.get(item.source_lineage_id, {})} for day in plan.days for item in day.components]
    demand = build_recovery_demand_context(exposure_ledger=project_prospective_candidate_exposure_ledger(canonical_ledger=canonical, candidate_id="original", components=payload(original)), evaluation_stage="post_materialization_candidate", physiological_evidence=evidence).to_dict()
    protection = build_protection_requirements(recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={}, evaluation_stage="post_materialization_candidate").to_dict()
    accounting = {day.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for day in original.days}
    context = {"dated_constraints": {"daily_capacity_accounting": accounting, "rest_intent": {"flexible_sessions_per_week": 0}}, "exposure_ledger": canonical, "recovery_demand": demand, "protection_requirements": protection, "physiological_evidence": evidence, "prospective_developmental_demand_evidence": supplied}
    return original, {"capacity_by_date": {day.date: DailyTrainingCapacity(day.date, 65) for day in original.days}, "recovery_context": context, "candidate_paths": {"move-strength": ((strength.component_id, target),)}}, strength.component_id


def scenario_h():
    """Accepted competing rest benefit / primary-easy material uncertainty fixture."""
    generated = generate_training_days_v3(
        TrainingAllocation(START, START + timedelta(days=2), (TrainingAllocationSegment(START, START + timedelta(days=2), 65, 20, 45, 0, 0, 0, 1, 0, 1, 45, rationale_codes=("benchmark",)),), 65, 20, 45, 0, 0, 1, rationale_codes=("benchmark",), confidence="high"),
        tuple(DailyTrainingCapacity(START + timedelta(i), 65) for i in range(3)),
    )
    easy = next(item for item in generated.components if item.physical_category is PhysicalCategory.ROWING_SPECIFIC)
    strength = next(item for item in generated.components if item.physical_category is PhysicalCategory.STRENGTH)
    original = TrainingDayPlanResult(tuple(replace(day, available_minutes=65, state=TrainingDayState.PLANNED_TRAINING if index in {0, 1} else TrainingDayState.UNUSED_AVAILABLE, components=(replace(easy, primary=True, physiological_band="UT2"),) if index == 0 else (strength,) if index == 1 else ()) for index, day in enumerate(generated.days)), generated.diagnostics, generated.infeasibilities, generated.race_events, generated.preference_context)
    canonical = {"version": "benchmark", "exposures": ()}
    payload = [{"component_id": item.component_id, "source_lineage_id": item.source_lineage_id, "date": day.date.isoformat(), "physical_category": item.physical_category.value, "modality": item.modality.value if item.modality else None, "purpose": item.purpose.value, "physiological_band": item.physiological_band, "duration_minutes": item.duration_minutes} for day in original.days for item in day.components]
    demand = build_recovery_demand_context(exposure_ledger=project_prospective_candidate_exposure_ledger(canonical_ledger=canonical, candidate_id="original", components=payload), evaluation_stage="post_materialization_candidate").to_dict()
    protection = build_protection_requirements(recovery_demand=demand, recovery_intent={}, dated_constraints={}, development_recommendation={}, developmental_roles={f"component:{easy.component_id}": "primary_developmental"}, evaluation_stage="post_materialization_candidate").to_dict()
    constraints = {"rest_intent": {"flexible_sessions_per_week": 1}, "planned_complete_rest_dates": (original.days[1].date.isoformat(),), "daily_capacity_accounting": {day.date.isoformat(): {"semantics": "gross_available_before_candidate_accounting"} for day in original.days}}
    context = {"dated_constraints": constraints, "exposure_ledger": canonical, "recovery_demand": demand, "protection_requirements": protection}
    return original, {"capacity_by_date": {day.date: DailyTrainingCapacity(day.date, 65) for day in original.days}, "recovery_context": context, "candidate_paths": {"combine_on_primary_easy": ((strength.component_id, original.days[0].date),)}}, strength.component_id


def scenario_f():
    """Legitimate high-branching generated calendar; duplicates arise canonically."""
    days, strength_exposures, rowing = 7, 2, 180
    total = rowing + strength_exposures * 45
    allocation = TrainingAllocation(START, START + timedelta(days=days - 1), (
        TrainingAllocationSegment(START, START + timedelta(days=days - 1), total, rowing, strength_exposures * 45, 0, 0, 0, strength_exposures, 0, strength_exposures, 45, rationale_codes=("benchmark",)),
    ), total, rowing, strength_exposures * 45, 0, 0, strength_exposures, rationale_codes=("benchmark",), confidence="high")
    original = generate_training_days_v3(allocation, tuple(DailyTrainingCapacity(START + timedelta(index), 90) for index in range(days)))
    return original, {"capacity_by_date": {day.date: DailyTrainingCapacity(day.date, 90) for day in original.days}, "recovery_context": {"dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}}}}, original.components[0].component_id


def scenario_b():
    """Depth-two extension of H: day three permits rowing but not strength."""
    original, kwargs, moved = scenario_h()
    kwargs = dict(kwargs)
    kwargs["capacity_by_date"] = {
        day.date: DailyTrainingCapacity(
            day.date, 65,
            prohibited_categories=(PhysicalCategory.STRENGTH,) if day.date == original.days[2].date else (),
        ) for day in original.days
    }
    return original, kwargs, moved


def _multi_period_peak_power_calendar(*, periods, days_per_period, concern_periods):
    """Build an automatic-search fixture with real components in every period.

    Each period owns one rowing and one strength component.  Only supplied
    peak-power rowing/explicit explosive-strength evidence creates a supported
    same-day concern; the other periods still contain ordinary movable work.
    """
    segments = []
    for index in range(periods):
        start = START + timedelta(days=index * days_per_period)
        end = start + timedelta(days=days_per_period - 1)
        segments.append(TrainingAllocationSegment(
            start, end, 65, 20, 45, 0, 0, 0, 1, 0, 1, 45,
            rationale_codes=("benchmark_multi_period",),
        ))
    end = segments[-1].end_date
    allocation = TrainingAllocation(
        START, end, tuple(segments), 65 * periods, 20 * periods, 45 * periods,
        0, 0, periods, rationale_codes=("benchmark_multi_period",), confidence="high",
    )
    capacity = tuple(DailyTrainingCapacity(START + timedelta(days=index), 65)
                     for index in range(periods * days_per_period))
    generated = generate_training_days_v3(allocation, capacity)
    concern_period_ids = {
        f"r3:{segments[index].start_date.isoformat()}:{segments[index].end_date.isoformat()}"
        for index in concern_periods
    }
    original = TrainingDayPlanResult(tuple(
        replace(day, available_minutes=65, components=tuple(
            replace(component, purpose=TrainingComponentPurpose.POWER,
                    physiological_band="PP", quality_work_minutes=20,
                    quality_requirement_id=f"benchmark-pp-{component.allocation_segment_id}",
                    quality_exposure_id=f"benchmark-pp-{component.allocation_segment_id}")
            if component.physical_category is PhysicalCategory.ROWING_SPECIFIC
            and component.allocation_segment_id in concern_period_ids else component
            for component in day.components
        )) for day in generated.days
    ), generated.diagnostics, generated.infeasibilities, generated.race_events,
       generated.preference_context)
    supplied = {
        component.source_lineage_id: {
            "strength_purpose_subtype": "explosive_strength",
            "explosive_strength": True,
            "neuromuscular_demand_qualification": "known",
            "evidence_provenance": ["benchmark_coach"],
            "uncertainty": ["within_day_timing_unknown"],
        }
        for component in original.components
        if component.physical_category is PhysicalCategory.STRENGTH
        and component.allocation_segment_id in concern_period_ids
    }
    def payload(plan):
        return [{
            "component_id": component.component_id,
            "source_lineage_id": component.source_lineage_id,
            "date": day.date.isoformat(),
            "physical_category": component.physical_category.value,
            "modality": component.modality.value if component.modality else None,
            "purpose": component.purpose.value,
            "physiological_band": component.physiological_band,
            "duration_minutes": component.duration_minutes,
            "quality_work_minutes": component.quality_work_minutes,
            "developmental_demand_evidence": supplied.get(component.source_lineage_id, {}),
        } for day in plan.days for component in day.components]
    canonical = {"version": "benchmark", "exposures": ()}
    ledger = project_prospective_candidate_exposure_ledger(
        canonical_ledger=canonical, candidate_id="multi-period-original", components=payload(original))
    demand = build_recovery_demand_context(
        exposure_ledger=ledger, evaluation_stage="post_materialization_candidate").to_dict()
    protection = build_protection_requirements(
        recovery_demand=demand, recovery_intent={}, dated_constraints={},
        development_recommendation={}, evaluation_stage="post_materialization_candidate").to_dict()
    context = {
        "dated_constraints": {"rest_intent": {"flexible_sessions_per_week": 0}},
        "prospective_developmental_demand_evidence": supplied,
        "exposure_ledger": canonical,
        "recovery_demand": demand,
        "protection_requirements": protection,
    }
    moved = next(component.component_id for component in original.components
                 if component.physical_category is PhysicalCategory.STRENGTH
                 and component.allocation_segment_id in concern_period_ids)
    return original, {
        "capacity_by_date": {day.date: DailyTrainingCapacity(day.date, 65) for day in original.days},
        "recovery_context": context,
    }, moved


def scenario_c():
    # Three real periods; the supported concern is deliberately in the final one.
    return _multi_period_peak_power_calendar(periods=3, days_per_period=3, concern_periods=(2,))


def scenario_j(horizon_days):
    periods = {7: 1, 14: 2, 28: 4}[horizon_days]
    return _multi_period_peak_power_calendar(
        periods=periods, days_per_period=7, concern_periods=(periods - 1,))


def scenario_k():
    # Four independent, evidence-supported concerns.  Depth two cannot represent
    # a hypothetical all-four correction; the harness reports actual coverage.
    return _multi_period_peak_power_calendar(periods=4, days_per_period=3,
                                              concern_periods=(0, 1, 2, 3))


SCENARIOS = {"A": scenario_a, "B": scenario_b, "C": scenario_c, "D": scenario_d,
             "E": scenario_e, "F": scenario_f, "G": scenario_g, "H": scenario_h,
             "K": scenario_k}

def _finding_periods(finding, period_ids):
    """Associate a finding only with periods named by its stable lineage."""
    return sorted(period_id for period_id in period_ids
                  if any(period_id in lineage for lineage in finding.get("component_lineage", ())))


def run(scenario, config, *, automatic_only=False, horizon_days=None):
    original, kwargs, moved_component_id = (scenario_j(horizon_days) if scenario == "J"
                                             else SCENARIOS[scenario]())
    if automatic_only:
        kwargs = dict(kwargs)
        kwargs.pop("candidate_paths", None)
    e, first, second, attempts = CONFIGS[config]
    limits = {"max_evaluations": e, "max_first_operation_alternatives": first, "max_second_operation_alternatives": second, "max_raw_generation_attempts": attempts}
    plain = _apply_recovery_aware_placement(original, **kwargs, search_limits=limits)
    result = _apply_recovery_aware_placement(original, **kwargs, search_limits=limits, benchmark_measurement=True)
    ordinary = plain.preference_context["recovery_placement"]
    p, search = result.preference_context["recovery_placement"], result.preference_context["recovery_placement"]["search"]
    selected = p["selected_candidate_id"]
    original_findings = {x["finding_id"]: x for x in p["candidate_contextual_findings"]["original"]}
    selected_findings = {x["finding_id"]: x for x in p["candidate_contextual_findings"][selected]}
    original_concerns = [finding for finding in original_findings.values()
                         if finding["evidence_status"] == "supported_concern"]
    matched_selected_findings = [selected_findings[finding["finding_id"]] for finding in original_concerns if finding["finding_id"] in selected_findings]
    period_ids = sorted({component.allocation_segment_id for component in original.components})
    candidate_findings = p["candidate_contextual_findings"]
    concern_coverage = []
    for finding in original_concerns:
        finding_id = finding["finding_id"]
        finding_periods = _finding_periods(finding, period_ids)
        measurement = search.get("measurement", {})
        attempted_by_period = measurement.get("generation_attempts_by_allocation_period", {})
        evaluated_by_period = measurement.get("distinct_evaluations_by_allocation_period", {})
        states = {candidate_id: values["evidence_status"] for candidate_id, values in candidate_findings.items()
                  if any(value["finding_id"] == finding_id for value in values)
                  for values in [next(value for value in values if value["finding_id"] == finding_id)]}
        resolved = sorted(candidate_id for candidate_id, state in states.items()
                          if state in {"supported_favorable", "supported_not_applicable"})
        evaluated = sorted(candidate_id for candidate_id in states if candidate_id != "original")
        selected_state = states.get(selected, "missing_or_unmatched")
        concern_coverage.append({
            "finding_id": finding_id,
            "allocation_period_ids": finding_periods,
            "generation_attempts_in_concern_period": sum(attempted_by_period.get(period_id, 0) for period_id in finding_periods),
            "distinct_evaluation_events_in_concern_period": sum(evaluated_by_period.get(period_id, 0) for period_id in finding_periods),
            "original_state": finding["evidence_status"],
            "evaluated_candidate_ids": evaluated,
            "resolved_by_evaluated_candidate_ids": resolved,
            "selected_state": selected_state,
            "resolved_in_selected_candidate": selected_state in {"supported_favorable", "supported_not_applicable"},
        })
    authority_evidence = {}
    for candidate_id, context in p["daily_placement_context_by_candidate"].items():
        days = context["days"]
        authority_evidence[candidate_id] = {
            "fixed_commitment_exposure_ids": sorted({exposure_id for day in days for exposure_id in day["active_exposure_ids"] if exposure_id.startswith(("fixed-", "unknown-"))}),
            "unknown_duration_physical_dates": [day["date"] for day in days if day["unknown_duration_physical_occurrence"]],
            "historical_uncompleted_audit_ids": sorted({exposure_id for day in days for exposure_id in day["historical_uncompleted_exposure_ids"]}),
            "active_physical_minutes_complete": {day["date"]: day["active_physical_minutes_complete"] for day in days},
        }
    return {
        "scenario": scenario, "subcase": f"{horizon_days}_days" if scenario == "J" else None,
        "execution_classification": "automatic_only" if automatic_only else ("explicit_path_and_automatic" if kwargs.get("candidate_paths") else "automatic_only"), "fixture": {
            "A": "natural_explosive_strength_peak_power", "B": "depth_two_rest_and_primary_easy_resolution",
            "C": "later_period_peak_power_explosive_strength_overlap",
            "D": "candidate_specific_recovery_contextual_findings", "E": "complete_rest_proven_capacity_shortfall",
            "F": "duplicate_heavy_generated_calendar", "G": "daily_context_authority_isolation", "H": "competing_rest_and_primary_easy_uncertainty",
            "J": "horizon_scaled_multi_period_peak_power_reference",
            "K": "four_independent_peak_power_explosive_strength_concerns",
        }[scenario],
        "config": {"evaluations": e, "first_operations": first, "second_operations": second, "raw_attempts": attempts, "depth": 2},
        "original_candidate_id": "original", "selected_candidate_id": selected,
        "original_component_dates": p["recovery_placement_result"]["original_component_dates"],
        "selected_component_dates": p["recovery_placement_result"]["selected_component_dates"],
        "search": jsonable_encoder(search),
        "hard_ineligible_representative_reasons": jsonable_encoder(search["rejection_counts"]),
        "original_concerns": original_concerns,
        "matched_selected_findings": matched_selected_findings,
        "concern_coverage": concern_coverage,
        "calendar_structure": {"calendar_days": len(original.days), "allocation_period_ids": period_ids,
                               "allocation_period_count": len(period_ids), "generated_component_count": len(original.components)},
        "remaining_material_findings": [
            finding for finding in selected_findings.values()
            if finding["materiality"] == "material" and finding["evidence_status"] != "supported_favorable"
        ],
        "unresolved_tradeoffs": jsonable_encoder(p["unresolved_tradeoffs"]),
        "comparison": p["candidate_comparisons"].get(selected, {}),
        "selection_status": p["selection_status"],
        "selection_rationale": {
            "selection_status": p["selection_status"],
            "comparison": p["candidate_comparisons"].get(selected, {}),
            "evidence_limitations": p["recovery_placement_result"]["evidence_limitations"],
        },
        "candidate_path_observations": jsonable_encoder(p["candidate_path_observations"]),
        "candidate_comparisons": jsonable_encoder(p["candidate_comparisons"]) if scenario == "B" else None,
        "conservation": p["recovery_placement_result"]["conservation"],
        "complete_rest_capacity_proof": p["complete_rest_capacity_proof"],
        "authority_evidence": authority_evidence,
        "r5_r6_called": search["r5_r6_called"],
        "ordinary_output_has_benchmark_measurement": "measurement" in ordinary["search"],
        "ordinary_bytes": encoded_size(ordinary), "instrumented_bytes": encoded_size(p),
        "moved_component_id": moved_component_id,
    }

def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--scenario", choices=tuple(SCENARIOS) + ("J",), required=True); parser.add_argument("--horizon-days", type=int, choices=(7, 14, 28)); parser.add_argument("--config", default="all"); parser.add_argument("--automatic-only", action="store_true"); parser.add_argument("--output", required=True); args = parser.parse_args()
    if args.scenario == "J" and args.horizon_days is None:
        parser.error("--horizon-days is required for scenario J")
    if args.scenario != "J" and args.horizon_days is not None:
        parser.error("--horizon-days only applies to scenario J")
    configs = sorted(CONFIGS) if args.config == "all" else [int(args.config)]
    records = []
    output = Path(args.output)
    for config in configs:
        records.append(run(args.scenario, config, automatic_only=args.automatic_only,
                           horizon_days=args.horizon_days))
        # Retain every completed configuration if a later measurement fails.
        output.write_text(json.dumps(jsonable_encoder(records), indent=2, sort_keys=True) + "\n")

if __name__ == "__main__": main()
