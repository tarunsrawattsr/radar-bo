"""M8B-R2/M8C-1 executable synthetic experiment entry point (generic only).

Connects the EXISTING validated framework components into one runnable
workflow — no new algorithms, no physical sensing models, no radar claims:

    validated ExperimentConfig JSON file(s)
      -> ExperimentRunner (registries, authoritative shared designs, existing
         optimization architectures, evaluation accounting, checkpointing,
         atomic result persistence, resume)
      -> persisted-store validation + per-run numerical verification
      -> numerical comparison summary (``demo_summary.json``)
      -> standardized figures generated from the persisted records ONLY.

Usage (from the repository root):

    python -m radar_bo.experiments.run_synthetic_experiment \\
        --config configs/synthetic_demo_shared.json configs/synthetic_demo_independent.json \\
        [--output-dir DIR] [--demo-dir DIR] [--skip-plots]
        [--select-benchmarks id1,id2] [--select-algorithms id1,id2]
        [--regenerate-only]

Exit status distinguishes (M8C-1 4.2):
    0  successfully completed experiment(s), stores valid, verification passed
       (legitimately skipped combinations are reported, not failures)
    2  invalid experiment configuration (unknown ids, malformed JSON, schema)
    3  invalid experiment store (validation issues, incompatible resume)
    4  incomplete experiment (failed/interrupted runs present)
    5  numerical-verification failure (store valid, checks failed)

Failures are visible in the terminal output AND persisted in
``demo_summary.json`` (per-experiment ``execution_status``, issue lists).
Raw records are never modified by this module; ``--regenerate-only`` rebuilds
summaries and figures from stored results only. Generic synthetic numerical
results only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from pydantic import ValidationError

from radar_bo.experiments.framework.algorithm_registry import AlgorithmRegistry
from radar_bo.experiments.framework.archive_integrity import validate_experiment_store
from radar_bo.experiments.framework.benchmark_registry import BenchmarkRegistry
from radar_bo.experiments.framework.checkpointing import CheckpointError, CheckpointStore
from radar_bo.experiments.framework.experiment_config import ExperimentConfig
from radar_bo.experiments.framework.figures import (
    fig_constraint_satisfaction,
    fig_evaluation_counts,
    fig_final_objective_distributions,
    fig_runtime_distributions,
    generate_all_figures,
    load_records_from_store,
)
from radar_bo.experiments.framework.initial_design_store import InitialDesignStore, design_fingerprint
from radar_bo.experiments.framework.metrics import describe
from radar_bo.experiments.framework.reporting import generate_report
from radar_bo.experiments.framework.runner import ExperimentRunner

LABEL = "generic synthetic numerical results (no radar claims)"
# Tolerance policy: comparisons below use STRICT ABSOLUTE tolerances (1e-12 /
# 1e-9) with relative tolerance effectively disabled by pinning values well
# below the magnitudes involved; where pytest.approx is used in the focused
# tests, rel is pinned explicitly alongside abs (M8C-1 §10).
ABS_TOLERANCE = 1e-12
REFERENCE_TOLERANCE = 1e-9


def _load_config(config_path: str | Path, output_override: str | None,
                 select_benchmarks: list[str] | None, select_algorithms: list[str] | None,
                 benchmark_registry: BenchmarkRegistry, algorithm_registry: AlgorithmRegistry) -> ExperimentConfig:
    """Load, validate and (optionally) subset one experiment configuration."""
    path = Path(config_path)
    config = ExperimentConfig.model_validate_json(path.read_text(encoding="utf-8"))
    if select_benchmarks:
        for bid in select_benchmarks:
            benchmark_registry.get(bid)  # registry validation (unknown id -> error)
        config = config.model_copy(update={"benchmark_ids": [
            b for b in config.benchmark_ids if b in select_benchmarks]})
    if select_algorithms:
        for aid in select_algorithms:
            algorithm_registry.get(aid)
        config = config.model_copy(update={"algorithm_ids": [
            a for a in config.algorithm_ids if a in select_algorithms]})
    config = ExperimentConfig.model_validate(config.model_dump())  # re-validate subsetting
    if output_override:
        # External output-location override (the configured output_dir remains
        # the documented default; the override lets users regenerate the demo
        # into a fresh directory without editing the committed config).
        config = config.model_copy(update={"output_dir": output_override})
    return config


def _expected_references(benchmark_registry: BenchmarkRegistry, benchmark_ids: list[str]) -> dict[str, float]:
    """Registry-derived reference values (never hardcoded in this module)."""
    expected: dict[str, float] = {}
    for bid in benchmark_ids:
        entry = benchmark_registry.get(bid)
        dims = list(entry.supported_dimensions)
        values = {entry.reference(d).objective_value for d in dims}
        if len(values) == 1 and next(iter(values)) is not None:
            expected[bid] = float(next(iter(values)))
    return expected


def _is_constrained(benchmark_registry: BenchmarkRegistry, benchmark_id: str) -> bool:
    """A benchmark is treated as constrained when its registered constraint
    description goes beyond box constraints only."""
    return "box constraints only" not in benchmark_registry.get(benchmark_id).constraints


def _attempted_evaluations(record: dict) -> int | None:
    counts = record.get("evaluation_counts") or {}
    if "n_objective_evaluations" in counts:
        return int(counts["n_objective_evaluations"])
    if "n_initial_evaluations" in counts:
        return int(counts.get("n_initial_evaluations", 0) + counts.get("n_bo_evaluations", 0))
    return None


def _rejected_infeasible(record: dict) -> int:
    counts = record.get("evaluation_counts") or {}
    for key in ("pool_rejected_infeasible_total", "n_rejected_infeasible"):
        if counts.get(key) is not None:
            return int(counts[key])
    if record.get("n_rejected_infeasible") is not None:
        return int(record["n_rejected_infeasible"])
    return 0


def _is_bo_record(record: dict) -> bool:
    return "n_initial_evaluations" in (record.get("evaluation_counts") or {})


def _initial_design_extraction(record: dict | None, authoritative_rows: list[list[float]] | None) -> dict:
    """M8C-1 4.1: represent the recorded initial-design observations
    accurately, WITHOUT fabricating history.

    - BO and shared-start random-search records carry ``initial_design``
      entries (config + objective + evaluation_id) — those recorded objectives
      are the initial values; under explicit_shared mode they are additionally
      cross-checked against the authoritative persisted design rows.
    - Plain random search has NO initial phase by identity: the summary states
      that explicitly instead of emitting an ambiguous empty list.
    """
    out = {
        "initial_objective_values": [],
        "initial_configs": None,
        "initial_design_consistency": "no_initial_phase_recorded",
        "n_initial_evaluations": 0,
    }
    if record is None:
        return out
    entries = record.get("initial_design") or []
    counts = record.get("evaluation_counts") or {}
    if entries:
        out["initial_objective_values"] = [float(e["objective"]) for e in entries]
        out["initial_configs"] = [list(map(float, e["config"])) for e in entries]
        out["n_initial_evaluations"] = (
            int(counts.get("n_initial_evaluations", len(entries))) if _is_bo_record(record) else len(entries)
        )
        if authoritative_rows is not None:
            if len(entries) != len(authoritative_rows):
                out["initial_design_consistency"] = (
                    f"mismatch: record has {len(entries)} initial entries; "
                    f"authoritative design has {len(authoritative_rows)} rows"
                )
            else:
                ok = all(
                    all(abs(a - b) <= ABS_TOLERANCE for a, b in zip(e["config"], row))
                    for e, row in zip(entries, authoritative_rows)
                )
                fp_ok = record.get("initial_design_fingerprint") in (
                    None, design_fingerprint([list(map(float, r)) for r in authoritative_rows]),
                )
                out["initial_design_consistency"] = (
                    "verified_against_persisted_design" if (ok and fp_ok) else "mismatch_vs_persisted_design"
                )
        else:
            out["initial_design_consistency"] = "recorded_no_persisted_shared_design_for_run"
    elif _is_bo_record(record):
        # BO records always have an initial phase; absence is a real finding.
        out["initial_design_consistency"] = "unexpected_absence_for_bo_record"
    return out


def _verify_run(record: dict, spec: dict, problem, declared_budget: int,
                expected_reference: float | None, authoritative_rows: list[list[float]] | None) -> dict:
    """M8C-1 §10: the ten numerical-result verification checks for one run.
    Deterministic objectives are verified by recomputation; stochastic
    observations would only receive statistical validation (explicitly
    qualified — the necessary stochastic realization is not available).
    Returns (checks, initial_design_extraction)."""
    observations = record.get("observations") or []
    counts = record.get("evaluation_counts") or {}
    checks: dict = {}
    # 1 decision-vector dimensions
    checks["decision_vector_dimensions_ok"] = bool(observations) and all(
        len(o["config"]) == problem.dimension for o in observations)
    # 2 variable bounds
    checks["variable_bounds_ok"] = bool(observations) and all(
        all(lo - ABS_TOLERANCE <= x <= hi + ABS_TOLERANCE
            for x, lo, hi in zip(o["config"], problem.lower_bounds, problem.upper_bounds))
        for o in observations)
    # 3 discrete-variable membership
    discrete_ok = True
    for o in observations:
        for idx, values in (problem.discrete_values or {}).items():
            if not any(abs(o["config"][idx] - v) <= ABS_TOLERANCE for v in np.asarray(values, dtype=np.float64)):
                discrete_ok = False
                break
    checks["discrete_membership_ok"] = bool(observations) and discrete_ok
    # 4 feasibility (recomputed from stored decision vectors)
    feas = [bool(problem.is_feasible(np.asarray(o["config"], dtype=np.float64))) for o in observations]
    checks["feasibility_ok"] = all(feas) if observations else False
    checks["n_observations_feasibility_checked"] = len(feas)
    # 5 objective-value correspondence (deterministic objectives only)
    if observations and problem.observation_noise_std is None:
        max_dev = max(
            abs(float(o["objective"]) - float(problem.evaluate(np.asarray(o["config"], dtype=np.float64))))
            for o in observations)
        checks["objective_correspondence"] = {
            "mode": "deterministic_recomputation", "max_abs_deviation": max_dev,
            "ok": max_dev <= ABS_TOLERANCE,
        }
    else:
        checks["objective_correspondence"] = {
            "mode": "statistical_validation_only",
            "note": "stochastic observations: exact recomputation not meaningful "
                    "(necessary stochastic realization unavailable)",
            "max_abs_deviation": None, "ok": None,
        }
    # 6 final incumbent membership in the observed dataset (+ bounds/feasibility)
    final_objective = record.get("final_objective")
    incumbent_config = record.get("final_incumbent_config")
    membership_ok = False
    if final_objective is not None and incumbent_config is not None and observations:
        matching = [o for o in observations
                    if all(abs(a - b) <= ABS_TOLERANCE for a, b in zip(o["config"], incumbent_config))]
        in_bounds = all(lo - ABS_TOLERANCE <= x <= hi + ABS_TOLERANCE
                        for x, lo, hi in zip(incumbent_config, problem.lower_bounds, problem.upper_bounds))
        incumbent_feasible = problem.is_feasible(np.asarray(incumbent_config, dtype=np.float64))
        best_observed = (max(o["objective"] for o in observations) if problem.maximize
                         else min(o["objective"] for o in observations))
        membership_ok = bool(matching and in_bounds and incumbent_feasible
                             and abs(best_observed - final_objective) <= REFERENCE_TOLERANCE)
    checks["final_incumbent_membership_ok"] = membership_ok
    # 7 evaluation-count consistency (kind-specific identities; attempted budget)
    attempted = _attempted_evaluations(record)
    if _is_bo_record(record):
        successful = len(observations)
        failures = len(record.get("failures") or [])
        count_ok = (attempted == declared_budget
                    and successful + failures == attempted
                    and int(counts.get("n_failed_attempts", -1)) == failures)
    else:
        count_ok = (attempted == declared_budget
                    and len(observations) == int(counts.get("n_objective_evaluations", -1)))
    checks["evaluation_count_consistency_ok"] = bool(count_ok)
    checks["n_attempted_evaluations"] = attempted
    checks["declared_budget"] = declared_budget
    # 8 initial-design consistency (delegated to the extraction above)
    init = _initial_design_extraction(record, authoritative_rows)
    checks["initial_design_consistency"] = init["initial_design_consistency"]
    # 9 reference-objective consistency (record vs registry value)
    if expected_reference is not None and record.get("reference_objective") is not None:
        checks["reference_consistency_ok"] = (
            abs(float(record["reference_objective"]) - expected_reference) <= REFERENCE_TOLERANCE)
    else:
        checks["reference_consistency_ok"] = None
    # 10 valid completion status
    checks["completion_status_ok"] = spec.get("status") == "completed" and record is not None
    ok_flags = [checks[k] for k in (
        "decision_vector_dimensions_ok", "variable_bounds_ok", "discrete_membership_ok",
        "feasibility_ok", "final_incumbent_membership_ok", "evaluation_count_consistency_ok",
        "completion_status_ok") if checks[k] is not None]
    objective_ok = checks["objective_correspondence"]["ok"]
    if objective_ok is not None:
        ok_flags.append(bool(objective_ok))
    if checks["initial_design_consistency"].startswith("mismatch") or \
            checks["initial_design_consistency"] == "unexpected_absence_for_bo_record":
        ok_flags.append(False)
    if checks["reference_consistency_ok"] is not None:
        ok_flags.append(bool(checks["reference_consistency_ok"]))
    checks["verification_passed"] = all(ok_flags) if ok_flags else False
    return checks, init


def _summarize_run(spec: dict, record: dict | None, problem, store_dir: Path,
                   declared_budget: int, expected_reference: float | None,
                   authoritative_rows: list[list[float]] | None) -> dict:
    """Extract the required numerical comparison fields (M8C-1 §9/§11) for one
    run, entirely from persisted records (plus reproducible recomputation from
    the stored decision vectors on the registered problem definitions)."""
    out: dict = {
        "experiment_id": spec.get("experiment_id"),
        "benchmark_id": spec.get("benchmark_id"),
        "dimension": spec.get("dimension"),
        "algorithm_id": spec.get("algorithm_id"),
        "architecture": spec.get("architecture"),
        "seed": spec.get("seed"),
        "status": spec.get("status"),
        "reason": spec.get("reason"),
        "config_fingerprint": spec.get("config_fingerprint"),
        "initial_design_fingerprint": (record or {}).get("initial_design_fingerprint"),
        "stopping_reason": (record or {}).get("stopping_reason"),
    }
    if record is None:
        out.update({
            "initial_objective_values": None, "initial_configs": None,
            "initial_design_consistency": None, "n_initial_evaluations": None,
            "final_objective": None, "final_objective_verified": None,
            "best_observed_objective_history": None,
            "n_attempted_evaluations": None, "n_successful_evaluations": None,
            "n_failed_evaluations": None, "n_rejected_infeasible_candidates": None,
            "failures": None, "wall_runtime_s": None,
            "final_incumbent_config": None, "final_incumbent_valid": None,
            "observation_feasibility": None,
            "objective_recomputation_max_abs_deviation": None,
            "verification": None, "run_record_file": None,
        })
        return out

    observations = record.get("observations") or []
    counts = record.get("evaluation_counts") or {}
    failures = record.get("failures") or []
    checks, init = _verify_run(record, spec, problem, declared_budget,
                               expected_reference, authoritative_rows)
    incumbent_config = record.get("final_incumbent_config")
    incumbent_valid = checks["final_incumbent_membership_ok"]
    out.update({
        **init,
        "final_objective": record.get("final_objective"),
        "final_objective_verified": bool(checks["verification_passed"]),
        "best_observed_objective_history": record.get("incumbent_history"),
        "n_attempted_evaluations": checks["n_attempted_evaluations"],
        "n_successful_evaluations": len(observations),
        "n_failed_evaluations": int(counts.get("n_failed_attempts", len(failures)) or len(failures)),
        "n_rejected_infeasible_candidates": _rejected_infeasible(record),
        "failures": [{"stage": f.get("stage"), "error": (f.get("error") or "")[:200]} for f in failures],
        "wall_runtime_s": (record.get("runtime_measurements") or {}).get("wall_runtime_s"),
        "final_incumbent_config": incumbent_config,
        "final_incumbent_valid": incumbent_valid,
        "observation_feasibility": {
            "n_checked": checks["n_observations_feasibility_checked"],
            "n_feasible": int(sum(1 for o in observations
                                  if problem.is_feasible(np.asarray(o["config"], dtype=np.float64)))),
        },
        "objective_recomputation_max_abs_deviation":
            checks["objective_correspondence"]["max_abs_deviation"],
        "objective_verification_mode": checks["objective_correspondence"]["mode"],
        "reference_objective": record.get("reference_objective"),
        "reference_method": record.get("reference_method"),
        "verification": checks,
        "run_record_file": str(Path(store_dir) / "runs" / f"{spec.get('run_id')}.json"),
    })
    return out


def _authoritative_rows_for(store_dir: Path, benchmark_id: str, dimension, seed,
                            problem, design_size: int) -> list[list[float]] | None:
    """Load the persisted authoritative design rows for one comparison group
    (read-only; None when the group has no persisted shared design)."""
    if seed is None:
        return None
    try:
        rows, _fp = InitialDesignStore(store_dir).load(
            (benchmark_id, dimension, seed), problem, expected_size=design_size)
        return [list(map(float, r)) for r in rows]
    except (FileNotFoundError, CheckpointError, ValueError):
        return None


def _comparison_group_budgets(runs: list[dict], declared_budget: int) -> dict:
    """M8C-1 4.3: distinguish per-run budget compliance from comparison-group
    budget equivalence (the first does not establish the second). One
    comparison group = (benchmark, dimension, seed) within one declared
    experiment; equivalence means every participating method attempted the
    SAME evaluation count, and compliance means it equals the declared budget."""
    groups: dict[str, dict] = {}
    for run in runs:
        if run.get("algorithm_id") == "reference" or run.get("status") != "completed":
            continue
        key = f"{run['benchmark_id']}|d{run.get('dimension')}|seed{run.get('seed')}"
        entry = groups.setdefault(key, {
            "benchmark_id": run["benchmark_id"], "dimension": run.get("dimension"),
            "seed": run.get("seed"), "attempted_by_method": {}, "per_run_compliant": {},
        })
        attempted = run.get("n_attempted_evaluations")
        entry["attempted_by_method"][run["algorithm_id"]] = attempted
        entry["per_run_compliant"][run["algorithm_id"]] = (attempted == declared_budget)
    for entry in groups.values():
        distinct = sorted({v for v in entry["attempted_by_method"].values() if v is not None})
        entry["group_budget_equivalent"] = len(distinct) <= 1
        entry["all_runs_within_declared_budget"] = all(entry["per_run_compliant"].values())
    return groups


def run_config_file(config_path: str | Path, output_override: str | None,
                    benchmark_registry: BenchmarkRegistry, algorithm_registry: AlgorithmRegistry,
                    select_benchmarks: list[str] | None = None,
                    select_algorithms: list[str] | None = None,
                    execute: bool = True) -> dict:
    """Execute (or reload) one configured experiment through the EXISTING
    runner; validate the persisted store and extract the numerical results
    (workflow steps 1-8; M8C-1 §8: the same entry point supports execution,
    subset selection, resume and regeneration from stored results)."""
    config = _load_config(config_path, output_override, select_benchmarks,
                          select_algorithms, benchmark_registry, algorithm_registry)
    if execute:
        runner = ExperimentRunner(config, benchmark_registry, algorithm_registry)
        runner.execute()  # persists records + summary.json; resume-aware
    store_dir = Path(config.output_dir)
    summary_path = store_dir / "summary.json"
    if not summary_path.exists():
        raise CheckpointError(f"no persisted summary at {summary_path}; run without --regenerate-only first")
    try:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        report_path = generate_report(store_dir)
        records = load_records_from_store(store_dir)
        store_check = validate_experiment_store(
            store_dir,
            expected_reference_by_benchmark=_expected_references(benchmark_registry, config.benchmark_ids),
        )
        store = CheckpointStore(store_dir)
    except json.JSONDecodeError as exc:
        # corrupted persisted record/summary is an INVALID STORE, not an
        # invalid configuration (M8C-1 4.2; the corrupted file stays on disk)
        raise CheckpointError(f"corrupted persisted experiment store at {store_dir}: {exc}") from exc
    design_size = config.initial_design.size

    runs: list[dict] = []
    skipped: list[dict] = []
    verification_failures: list[str] = []
    for spec in store.specs():
        if spec.get("status") == "skipped":
            skipped.append({
                "run_id": spec.get("run_id"), "benchmark_id": spec.get("benchmark_id"),
                "algorithm_id": spec.get("algorithm_id"), "reason": spec.get("reason"),
            })
            continue
        record = None
        if spec.get("status") == "completed":
            record = store.load_run_record(spec["run_id"])
        if spec.get("algorithm_id") == "reference" and spec.get("status") == "completed":
            runs.append({
                "experiment_id": config.experiment_id,
                "benchmark_id": spec.get("benchmark_id"),
                "dimension": spec.get("dimension"),
                "algorithm_id": "reference",
                "seed": None,
                "status": "completed",
                "reference_objective": (record or {}).get("reference_objective"),
                "reference_method": (record or {}).get("reference_method"),
                "run_record_file": str(store_dir / "runs" / f"{spec['run_id']}.json"),
            })
            continue
        problem = benchmark_registry.get(spec["benchmark_id"]).problem(spec.get("dimension"))
        auth_rows = None
        if config.initial_design.mode == "explicit_shared" and record is not None:
            auth_rows = _authoritative_rows_for(
                store_dir, spec["benchmark_id"], spec.get("dimension"), spec.get("seed"),
                problem, design_size)
        run = _summarize_run(spec, record, problem, store_dir,
                             config.stopping.evaluation_budget,
                             _expected_references(benchmark_registry, [spec["benchmark_id"]]).get(spec["benchmark_id"]),
                             auth_rows)
        if record is not None and not run["final_objective_verified"]:
            verification_failures.append(f"{spec['run_id']} ({spec['benchmark_id']}/{spec['algorithm_id']})")
        runs.append(run)

    # status counts recomputed FRESH from the persisted manifest (the stored
    # summary.json may predate external manifest changes, e.g. a discovered
    # failed run at regeneration time)
    status_counts: dict = {}
    for spec in store.specs():
        status_counts[spec["status"]] = status_counts.get(spec["status"], 0) + 1
    non_completed = {k: v for k, v in status_counts.items() if k != "completed" and k != "skipped" and v}
    if not store_check["valid"]:
        execution_status = "invalid_store"
    elif non_completed:
        execution_status = "incomplete"
    elif verification_failures:
        execution_status = "verification_failed"
    else:
        execution_status = "completed"

    verification = summary.get("shared_initialization_verification") or {}
    search_runs = [r for r in runs if r["algorithm_id"] != "reference" and r["status"] == "completed"]
    # M8C-1 4.3: two DISTINCT budget properties.
    per_run_ok = all(r["n_attempted_evaluations"] == config.stopping.evaluation_budget for r in search_runs)
    group_budgets = _comparison_group_budgets(runs, config.stopping.evaluation_budget)
    groups_equivalent_ok = bool(group_budgets) and all(
        g["group_budget_equivalent"] and g["all_runs_within_declared_budget"] for g in group_budgets.values())
    return {
        "experiment_id": config.experiment_id,
        "config_file": str(config_path),
        "output_dir": config.output_dir,
        "config_fingerprint": config.fingerprint(),
        "initial_design_mode": config.initial_design.mode,
        "initial_design_size": design_size,
        "benchmarks": list(config.benchmark_ids),
        "algorithms": list(config.algorithm_ids),
        "seeds": list(config.seeds),
        "evaluation_budget": config.stopping.evaluation_budget,
        "execution_status": execution_status,
        "status_counts": status_counts,
        "store_validation": {"valid": store_check["valid"], "issues": store_check["issues"]},
        "shared_initialization_verification": {
            "verified": verification.get("verified"),
            "audit_objective_evaluations": verification.get("audit_objective_evaluations"),
            "note": ("audit evaluations are separate from optimization objective calls; "
                     "audit values never enter the GP dataset or any run's budget"),
        },
        "budget_accounting": {
            "per_run_budget_compliance": per_run_ok,
            "comparison_group_budget_equivalence_ok": groups_equivalent_ok,
            "comparison_groups": group_budgets,
            "terminology_note": ("per-run compliance (each run attempted exactly its declared budget) is "
                                 "reported SEPARATELY from comparison-group equivalence (methods of one "
                                 "(benchmark, dimension, seed) group used equivalent budgets); the first "
                                 "does not establish the second"),
        },
        "verification_failures": verification_failures,
        "runs": runs,
        "skipped_runs": skipped,
        "records": records,
        "analysis": summary.get("analysis"),
        "report_path": str(report_path),
    }


def _constraint_satisfaction(experiments: list[dict], benchmark_registry: BenchmarkRegistry) -> dict:
    """Per constrained benchmark x method feasibility aggregates, recomputed
    from the stored decision vectors ('where applicable')."""
    out: dict = {}
    for exp in experiments:
        for run in exp["runs"]:
            bid = run.get("benchmark_id")
            if bid is None or run.get("algorithm_id") == "reference":
                continue
            if not _is_constrained(benchmark_registry, bid):
                continue
            feasibility = run.get("observation_feasibility") or {}
            per_method = out.setdefault(bid, {}).setdefault(run["algorithm_id"], {
                "n_runs": 0, "n_observations": 0, "n_feasible_observations": 0,
                "n_failed_evaluations": 0, "n_rejected_infeasible_candidates": 0,
            })
            per_method["n_runs"] += 1
            per_method["n_observations"] += feasibility.get("n_checked", 0) or 0
            per_method["n_feasible_observations"] += feasibility.get("n_feasible", 0) or 0
            per_method["n_failed_evaluations"] += run.get("n_failed_evaluations") or 0
            per_method["n_rejected_infeasible_candidates"] += run.get("n_rejected_infeasible_candidates") or 0
    return out


def _comparative_statistics(experiments: list[dict], benchmark_registry: BenchmarkRegistry) -> dict:
    """M8C-1 §11: per benchmark x method comparative statistics, reusing the
    existing metrics.describe; reference-kind distinctions preserved
    (analytic exact / enumeration exact / numerical approximate)."""
    block: dict[str, dict] = {}
    for exp in experiments:
        for run in exp["runs"]:
            bid = run.get("benchmark_id")
            if bid is None or run.get("algorithm_id") == "reference":
                continue
            sched = block.setdefault(bid, {})
            entry = sched.setdefault(run["algorithm_id"], {
                "n_scheduled": 0, "n_completed": 0, "n_failed": 0, "n_skipped": 0,
                "final_objectives": [], "wall_runtimes_s": [],
                "attempted_evaluations": [], "successful_evaluations": [],
                "reference_objective": run.get("reference_objective"),
                "reference_method": run.get("reference_method"),
            })
            entry["n_scheduled"] += 1
            if run.get("status") == "completed":
                entry["n_completed"] += 1
                if run.get("final_objective") is not None:
                    entry["final_objectives"].append(float(run["final_objective"]))
                if run.get("wall_runtime_s") is not None:
                    entry["wall_runtimes_s"].append(float(run["wall_runtime_s"]))
                if run.get("n_attempted_evaluations") is not None:
                    entry["attempted_evaluations"].append(int(run["n_attempted_evaluations"]))
                if run.get("n_successful_evaluations") is not None:
                    entry["successful_evaluations"].append(int(run["n_successful_evaluations"]))
            elif run.get("status") == "skipped":
                entry["n_skipped"] += 1
            else:
                entry["n_failed"] += 1
    out: dict[str, dict] = {}
    for bid, methods in sorted(block.items()):
        reference_kind = None
        ref = next((m["reference_objective"] for m in methods.values() if m["reference_objective"] is not None), None)
        if ref is not None:
            kinds = {m["reference_method"] for m in methods.values() if m["reference_method"]}
            reference_kind = ", ".join(sorted(kinds))
        out[bid] = {
            "reference_objective": ref,
            "reference_kind": reference_kind,
            "reference_note": ("a numerical_approximate reference is a COMPUTED solver value, not a proven "
                               "global optimum; best observed experimental results are reported separately"),
            "per_method": {
                method: {
                    "n_scheduled": e["n_scheduled"], "n_completed": e["n_completed"],
                    "n_failed": e["n_failed"], "n_skipped": e["n_skipped"],
                    "final_objective": describe(e["final_objectives"]),
                    "runtime_wall_s": describe(e["wall_runtimes_s"]),
                    "attempted_evaluations": describe([float(v) for v in e["attempted_evaluations"]]),
                    "successful_evaluations": describe([float(v) for v in e["successful_evaluations"]]),
                } for method, e in sorted(methods.items())
            },
        }
    return out


def build_demo_summary(experiments: list[dict], figures_dir: Path | None,
                       benchmark_registry: BenchmarkRegistry) -> dict:
    """Machine-readable numerical comparison summary (M8C-1 §9/§11/§18)."""
    search_runs = [
        r for exp in experiments for r in exp["runs"]
        if r.get("algorithm_id") != "reference" and r.get("status") == "completed"
    ]
    statuses = [exp["execution_status"] for exp in experiments]
    overall = "completed"
    if "invalid_store" in statuses:
        overall = "invalid_store"
    elif "incomplete" in statuses:
        overall = "incomplete"
    elif "verification_failed" in statuses:
        overall = "verification_failed"
    return {
        "label": LABEL,
        "generated_by": "radar_bo.experiments.run_synthetic_experiment",
        "note": (
            "Generic synthetic numerical experiments through the existing framework; "
            "no physical sensing models, no operational scenarios, no radar claims. "
            "Per-run budget compliance and comparison-group budget equivalence are "
            "reported separately; audit evaluations are separate from optimization "
            "objective evaluations."
        ),
        "overall_execution_status": overall,
        "experiments": [
            {k: v for k, v in exp.items() if k != "records"} for exp in experiments
        ],
        "cross_experiment_checks": {
            "equal_attempted_budgets_all_experiments": all(
                exp["budget_accounting"]["per_run_budget_compliance"] for exp in experiments
            ),
            "comparison_group_budget_equivalence_all_experiments": all(
                exp["budget_accounting"]["comparison_group_budget_equivalence_ok"]
                for exp in experiments
            ),
            "all_stores_valid": all(exp["store_validation"]["valid"] for exp in experiments),
            "all_verifications_passed": all(exp["execution_status"] == "completed" for exp in experiments),
            "n_completed_search_runs": len(search_runs),
        },
        "constraint_satisfaction": _constraint_satisfaction(experiments, benchmark_registry),
        "comparative_statistics": _comparative_statistics(experiments, benchmark_registry),
        "figures_directory": str(figures_dir) if figures_dir else None,
        "figure_files": (
            sorted(p.name for p in figures_dir.glob("*.png")) if figures_dir and figures_dir.exists() else []
        ),
    }


def _merge_demo_summary(existing_path: Path, new_summary: dict) -> dict:
    """Merge by experiment_id so sequential invocations accumulate into one
    summary (M8C-1 §8: resume + regenerate across invocations)."""
    if not existing_path.exists():
        return new_summary
    try:
        existing = json.loads(existing_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return new_summary
    by_id = {e["experiment_id"]: e for e in new_summary["experiments"]}
    merged = [e for e in existing.get("experiments", []) if e["experiment_id"] not in by_id]
    new_summary["experiments"] = merged + new_summary["experiments"]
    return new_summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m radar_bo.experiments.run_synthetic_experiment",
        description="Executable end-to-end synthetic simulation and optimization workflow "
                    "(existing framework components; generic synthetic numerical results only).",
    )
    parser.add_argument("--config", nargs="+", required=True,
                        help="One or more experiment configuration JSON files.")
    parser.add_argument("--output-dir", default=None,
                        help="Override every configured output_dir (use a fresh directory "
                             "to regenerate from scratch; default: the configured location).")
    parser.add_argument("--demo-dir", default="results/m8b_r2_synthetic_demo",
                        help="Directory for demo_summary.json and figures/ "
                             "(default: results/m8b_r2_synthetic_demo).")
    parser.add_argument("--skip-plots", action="store_true", help="Skip figure generation.")
    parser.add_argument("--regenerate-only", action="store_true",
                        help="Do not execute: rebuild summaries and figures from the stored results.")
    parser.add_argument("--select-benchmarks", default=None,
                        help="Comma-separated subset of the configured benchmark ids (registry-validated). "
                             "Filtered runs change the configuration fingerprint: use a fresh --output-dir.")
    parser.add_argument("--select-algorithms", default=None,
                        help="Comma-separated subset of the configured algorithm ids (registry-validated).")
    args = parser.parse_args(argv)

    benchmark_registry = BenchmarkRegistry()
    algorithm_registry = AlgorithmRegistry()
    select_benchmarks = args.select_benchmarks.split(",") if args.select_benchmarks else None
    select_algorithms = args.select_algorithms.split(",") if args.select_algorithms else None
    experiments: list[dict] = []
    try:
        for config_path in args.config:
            experiments.append(run_config_file(
                config_path, args.output_dir, benchmark_registry, algorithm_registry,
                select_benchmarks=select_benchmarks, select_algorithms=select_algorithms,
                execute=not args.regenerate_only))
    except CheckpointError as exc:
        print(f"ERROR [invalid experiment store]: {exc}", file=sys.stderr)
        return 3
    except ValidationError as exc:
        print(f"ERROR [invalid experiment configuration]: {exc}", file=sys.stderr)
        return 2
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"ERROR [invalid experiment configuration]: {exc}", file=sys.stderr)
        return 2

    demo_dir = Path(args.demo_dir)
    demo_dir.mkdir(parents=True, exist_ok=True)
    figures_dir = None if args.skip_plots else demo_dir / "figures"
    if figures_dir is not None:
        records_all = [r for exp in experiments for r in exp["records"]]
        # Standardized figure set (convergence vs attempted/successful/wall,
        # gap + paired distributions, runtime decomposition, ...) + the demo
        # accounting/constraint/distribution views. All from persisted records.
        generate_all_figures(records_all, figures_dir)
        fig_evaluation_counts(records_all, figures_dir)
        fig_final_objective_distributions(records_all, figures_dir)
        fig_runtime_distributions(records_all, figures_dir)
        # Feasibility flags recomputed from the STORED decision vectors, in the
        # same record order the figure functions use (filter by benchmark,
        # reference records excluded) — so the constraint figure is exactly
        # reproducible from the persisted records.
        feasibility_by_benchmark: dict[str, list[list[bool]]] = {}
        for rec in records_all:
            bid = rec.get("benchmark_id")
            if bid is None or rec.get("algorithm_id") == "reference":
                continue
            problem = benchmark_registry.get(bid).problem(rec.get("dimension"))
            flags = [bool(problem.is_feasible(np.asarray(o["config"], dtype=np.float64)))
                     for o in (rec.get("observations") or [])]
            if flags:
                feasibility_by_benchmark.setdefault(bid, []).append(flags)
        constrained = {bid: flags for bid, flags in feasibility_by_benchmark.items()
                       if _is_constrained(benchmark_registry, bid)}
        fig_constraint_satisfaction(records_all, figures_dir, constrained)

    demo_summary = build_demo_summary(experiments, figures_dir, benchmark_registry)
    summary_path = demo_dir / "demo_summary.json"
    demo_summary = _merge_demo_summary(summary_path, demo_summary)
    summary_path.write_text(json.dumps(demo_summary, indent=2, sort_keys=False), encoding="utf-8")

    print(f"synthetic experiment workflow finished — {LABEL}")
    for exp in experiments:
        print(f"  [{exp['execution_status'].upper()}] {exp['experiment_id']} @ {exp['output_dir']}")
        print(f"      store valid={exp['store_validation']['valid']} "
              f"per-run budget compliant={exp['budget_accounting']['per_run_budget_compliance']} "
              f"fairness verified={exp['shared_initialization_verification']['verified']}")
        if exp["skipped_runs"]:
            print(f"      legitimately skipped combinations: {len(exp['skipped_runs'])} (recorded reasons)")
        if exp["store_validation"]["issues"]:
            print(f"      STORE ISSUES: {exp['store_validation']['issues']}", file=sys.stderr)
        if exp["verification_failures"]:
            print(f"      VERIFICATION FAILURES: {exp['verification_failures']}", file=sys.stderr)
        if exp["execution_status"] not in ("completed",):
            bad = {k: v for k, v in exp["status_counts"].items() if k not in ("completed", "skipped") and v}
            if bad:
                print(f"      INCOMPLETE/FAILED runs: {bad}", file=sys.stderr)
        print(f"      experiment report: {exp['report_path']}")
    if figures_dir is not None:
        print(f"  figures          : {figures_dir} ({len(demo_summary['figure_files'])} png files)")
    print(f"  numerical summary: {summary_path}")

    statuses = [exp["execution_status"] for exp in experiments]
    if "invalid_store" in statuses:
        print("EXIT 3: invalid experiment store", file=sys.stderr)
        return 3
    if "incomplete" in statuses:
        print("EXIT 4: incomplete experiment (failed/interrupted runs present)", file=sys.stderr)
        return 4
    if "verification_failed" in statuses:
        print("EXIT 5: numerical-verification failure", file=sys.stderr)
        return 5
    print("EXIT 0: all experiments completed, stores valid, verification passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
