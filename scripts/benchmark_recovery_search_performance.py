#!/usr/bin/env python3
"""Local D.B.5.3a repeated R4/serialization measurements; no planner changes."""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
from pathlib import Path
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import __version__ as fastapi_version
from fastapi.encoders import jsonable_encoder

from scripts.benchmark_recovery_search import CONFIGS, SCENARIOS, scenario_j
from rowing_plan.training_days import _apply_recovery_aware_placement

CASES = (
    ("A", None, 37), ("B", None, 37), ("F", None, 13), ("F", None, 37),
    ("F", None, 73), ("F", None, 145), ("G", None, 37),
    ("J", 7, 37), ("J", 14, 37), ("J", 28, 13), ("J", 28, 37),
    ("J", 28, 73), ("J", 28, 145), ("K", None, 37), ("K", None, 73),
    ("K", None, 145),
)


def _fixture(scenario: str, horizon_days: int | None):
    original, kwargs, _moved = scenario_j(horizon_days) if scenario == "J" else SCENARIOS[scenario]()
    kwargs = dict(kwargs)
    # Primary performance measurements always exercise ordinary automatic traversal.
    kwargs.pop("candidate_paths", None)
    return original, kwargs


def _limits(config: int):
    evaluations, first, second, attempts = CONFIGS[config]
    return {
        "max_evaluations": evaluations,
        "max_first_operation_alternatives": first,
        "max_second_operation_alternatives": second,
        "max_raw_generation_attempts": attempts,
    }


def _percentile_95(samples):
    ordered = sorted(samples)
    return ordered[min(len(ordered) - 1, max(0, int((len(ordered) - 1) * .95 + .999999)))]


def _summary(samples):
    return {
        "count": len(samples), "min_ns": min(samples), "median_ns": statistics.median(samples),
        "mean_ns": statistics.fmean(samples), "max_ns": max(samples),
        "sample_stdev_ns": statistics.stdev(samples) if len(samples) > 1 else 0,
        "empirical_p95_ns_nearest_rank": _percentile_95(samples),
    }


def _one_observation(scenario: str, horizon_days: int | None, config: int):
    limits = _limits(config)
    ordinary_original, ordinary_kwargs = _fixture(scenario, horizon_days)
    started = perf_counter_ns()
    ordinary_result = _apply_recovery_aware_placement(
        ordinary_original, **ordinary_kwargs, search_limits=limits)
    ordinary_search_ns = perf_counter_ns() - started
    instrumented_original, instrumented_kwargs = _fixture(scenario, horizon_days)
    started = perf_counter_ns()
    instrumented_result = _apply_recovery_aware_placement(
        instrumented_original, **instrumented_kwargs, search_limits=limits,
        benchmark_measurement=True)
    instrumented_search_ns = perf_counter_ns() - started
    ordinary = ordinary_result.preference_context["recovery_placement"]
    instrumented = instrumented_result.preference_context["recovery_placement"]
    started = perf_counter_ns()
    ordinary_normalized = jsonable_encoder(ordinary)
    ordinary_normalization_ns = perf_counter_ns() - started
    started = perf_counter_ns()
    ordinary_bytes = len(json.dumps(ordinary_normalized, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    ordinary_serialization_ns = perf_counter_ns() - started
    started = perf_counter_ns()
    instrumented_normalized = jsonable_encoder(instrumented)
    instrumented_normalization_ns = perf_counter_ns() - started
    started = perf_counter_ns()
    instrumented_bytes = len(json.dumps(instrumented_normalized, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    instrumented_serialization_ns = perf_counter_ns() - started
    ordinary_search = ordinary["search"]
    instrumented_search = instrumented["search"]
    assert "measurement" not in ordinary_search
    assert "measurement" in instrumented_search
    assert ordinary["selected_candidate_id"] == instrumented["selected_candidate_id"]
    assert ordinary["recovery_placement_result"]["selected_component_dates"] == instrumented["recovery_placement_result"]["selected_component_dates"]
    assert ordinary_search["evaluations"] == instrumented_search["evaluations"]
    assert ordinary_search["raw_generation_attempts"] == instrumented_search["raw_generation_attempts"]
    assert ordinary_search["termination"] == instrumented_search["termination"]
    assert instrumented_search["r5_r6_called"] is False
    assert instrumented["recovery_placement_result"]["conservation"]["component_identity_conserved"]
    return {
        "ordinary_search_ns": ordinary_search_ns,
        "instrumented_search_ns": instrumented_search_ns,
        "ordinary_normalization_ns": ordinary_normalization_ns,
        "ordinary_serialization_utf8_ns": ordinary_serialization_ns,
        "instrumented_normalization_ns": instrumented_normalization_ns,
        "instrumented_serialization_utf8_ns": instrumented_serialization_ns,
        "ordinary_bytes": ordinary_bytes, "instrumented_bytes": instrumented_bytes,
        "additional_instrumentation_bytes": instrumented_bytes - ordinary_bytes,
        "selected_candidate_id": ordinary["selected_candidate_id"],
        "selected_component_dates": ordinary["recovery_placement_result"]["selected_component_dates"],
        "selection_status": ordinary["selection_status"],
        "search": {
            "evaluations": ordinary_search["evaluations"],
            "raw_generation_attempts": ordinary_search["raw_generation_attempts"],
            "termination": ordinary_search["termination"],
            "r5_r6_called": ordinary_search["r5_r6_called"],
            **{key: instrumented_search["measurement"][key] for key in (
                "duplicate_generation_attempts", "hard_ineligible_candidates",
                "first_operation_evaluations", "second_operation_evaluations",
                "maximum_actual_operation_depth",
            )},
        },
        "affected_periods": instrumented_search["measurement"]["evaluated_allocation_period_ids"],
    }


def measure_case(scenario: str, horizon_days: int | None, config: int, repetitions: int):
    unwarmed = _one_observation(scenario, horizon_days, config)
    for _ in range(2):
        _one_observation(scenario, horizon_days, config)
    observations = [_one_observation(scenario, horizon_days, config) for _ in range(repetitions)]
    baseline = observations[0]
    for observation in observations[1:]:
        for key in ("selected_candidate_id", "selected_component_dates", "selection_status", "search", "affected_periods"):
            assert observation[key] == baseline[key], key
    return {
        "scenario": scenario, "horizon_days": horizon_days, "configuration": {**dict(zip(("evaluations", "first_operations", "second_operations", "raw_attempts"), CONFIGS[config])), "depth": 2},
        "fixture_construction_outside_timed_scope": True,
        "unwarmed_observation": unwarmed,
        "warmup_runs": 2, "measured_repetitions": repetitions,
        "observations": observations,
        "summaries": {key: _summary([item[key] for item in observations]) for key in (
            "ordinary_search_ns", "instrumented_search_ns", "ordinary_normalization_ns",
            "ordinary_serialization_utf8_ns", "instrumented_normalization_ns",
            "instrumented_serialization_utf8_ns",
        )},
        "byte_ranges": {key: {"min": min(item[key] for item in observations), "max": max(item[key] for item in observations)} for key in ("ordinary_bytes", "instrumented_bytes", "additional_instrumentation_bytes")},
        "deterministic_correctness": {"ordinary_instrumented_selection_equal": True, "ordinary_has_no_measurement": True, "conserved": True, "r5_r6_called": False},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", action="append", help="case as A:37 or J-28:37; repeatable")
    parser.add_argument("--repetitions", type=int, default=10)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    requested = []
    labels = {f"{scenario}{'-' + str(horizon) if horizon else ''}:{config}": (scenario, horizon, config)
              for scenario, horizon, config in CASES}
    for label in args.case or labels:
        if label not in labels:
            parser.error(f"unknown case: {label}")
        requested.append(labels[label])
    output = Path(args.output)
    document = json.loads(output.read_text()) if output.exists() else {
        "version": "D.B.5.3a", "runtime_environment": {
            "python": sys.version, "platform": platform.platform(), "machine": platform.machine(),
            "fastapi": fastapi_version, "execution": "local process; not hosted/API latency",
        },
        "timing_boundaries": {
            "search": "perf_counter_ns immediately around _apply_recovery_aware_placement; fixture construction excluded",
            "normalization": "perf_counter_ns around fastapi.encoders.jsonable_encoder of recovery_placement",
            "serialization_utf8": "perf_counter_ns around json.dumps(sort_keys=True,separators=(',',':')) plus UTF-8 encoding",
        },
        "records": [], "unmeasured": {"memory": "not measured; no low-perturbation existing facility selected"},
    }
    existing = {(row["scenario"], row["horizon_days"], row["configuration"]["evaluations"]) for row in document["records"]}
    for scenario, horizon, config in requested:
        key = (scenario, horizon, config)
        if key not in existing:
            document["records"].append(measure_case(scenario, horizon, config, args.repetitions))
            document["records"].sort(key=lambda row: (row["scenario"], row["horizon_days"] or 0, row["configuration"]["evaluations"]))
            output.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
