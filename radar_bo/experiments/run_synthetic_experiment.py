"""M8B-R2 executable synthetic experiment entry point (generic synthetic only).

Connects the EXISTING validated framework components into one runnable
workflow — no new algorithms, no physical sensing models, no radar claims:

    validated ExperimentConfig JSON file(s)
      -> ExperimentRunner (registries, authoritative shared designs, existing
         optimization architectures, evaluation accounting, checkpointing,
         atomic result persistence, resume)
      -> persisted-store validation
      -> numerical comparison summary (``demo_summary.json``)
      -> standardized figures generated from the persisted records ONLY.

Usage (from the repository root):

    python -m radar_bo.experiments.run_synthetic_experiment \\
        --config configs/synthetic_demo_shared.json configs/synthetic_demo_independent.json \\
        [--output-dir DIR] [--demo-dir DIR] [--skip-plots]

Every experimental setting is externally configurable through the config JSON
files (registered benchmark/algorithm ids, seeds, budgets, initial-design
size/mode, output locations); ``--output-dir`` overrides the configured output
location (use a fresh directory to regenerate the demonstration from scratch).
Generic synthetic numerical results only.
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
    generate_all_figures,
    load_records_from_store,
)
from radar_bo.experiments.framework.reporting import generate_report
from radar_bo.experiments.framework.runner import ExperimentRunner

LABEL = "generic synthetic numerical results (no radar claims)"
INCUMBENT_TOLERANCE = 1e-9


def _load_config(config_path: str | Path, output_override: str | None) -> ExperimentConfig:
    """Load and validate one experiment configuration JSON file."""
    path = Path(config_path)
    config = ExperimentConfig.model_validate_json(path.read_text(encoding="utf-8"))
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


def _summarize_run(spec: dict, record: dict | None, problem, store_dir: Path) -> dict:
    """Extract the required numerical comparison fields (instruction §7) for
    one run, entirely from persisted records (no re-evaluation except the
    reproducible feasibility/objective recomputation from stored decision
    vectors on the registered deterministic problem definitions)."""
    out: dict = {
        "experiment_id": spec.get("experiment_id"),
        "benchmark_id": spec.get("benchmark_id"),
        "dimension": spec.get("dimension"),
        "algorithm_id": spec.get("algorithm_id"),
        "seed": spec.get("seed"),
        "status": spec.get("status"),
        "reason": spec.get("reason"),
    }
    if record is None:
        out.update({
            "initial_objective_values": None,
            "final_objective": None,
            "final_objective_verified": None,
            "best_observed_objective_history": None,
            "n_attempted_evaluations": None,
            "n_successful_evaluations": None,
            "n_failed_evaluations": None,
            "n_rejected_infeasible_candidates": None,
            "failures": None,
            "wall_runtime_s": None,
            "final_incumbent_config": None,
            "final_incumbent_valid": None,
            "observation_feasibility": None,
            "objective_recomputation_max_abs_deviation": None,
            "run_record_file": None,
        })
        return out

    observations = record.get("observations") or []
    counts = record.get("evaluation_counts") or {}
    n_initial = int(counts.get("n_initial_evaluations", 0) or 0)
    attempted = _attempted_evaluations(record)
    failures = record.get("failures") or []

    # Reproducible recomputation from the STORED decision vectors.
    feasible_flags = [bool(problem.is_feasible(np.asarray(o["config"], dtype=np.float64))) for o in observations]
    max_dev = None
    if observations and problem.observation_noise_std is None:
        max_dev = max(
            abs(float(o["objective"]) - float(problem.evaluate(np.asarray(o["config"], dtype=np.float64))))
            for o in observations
        )

    final_objective = record.get("final_objective")
    incumbent_config = record.get("final_incumbent_config")
    incumbent_valid = None
    if final_objective is not None and incumbent_config is not None and observations:
        in_bounds = all(
            lo - 1e-12 <= x <= hi + 1e-12
            for x, lo, hi in zip(incumbent_config, problem.lower_bounds, problem.upper_bounds)
        )
        best_observed = max(o["objective"] for o in observations) if problem.maximize else min(
            o["objective"] for o in observations
        )
        incumbent_valid = bool(
            in_bounds
            and problem.is_feasible(np.asarray(incumbent_config, dtype=np.float64))
            and abs(best_observed - final_objective) <= INCUMBENT_TOLERANCE
        )

    out.update({
        "initial_objective_values": [float(o["objective"]) for o in observations[:n_initial]] if n_initial else [],
        "final_objective": final_objective,
        "final_objective_verified": bool(
            incumbent_valid is True and all(feasible_flags)
            and (max_dev is None or max_dev <= INCUMBENT_TOLERANCE)
        ),
        "best_observed_objective_history": record.get("incumbent_history"),
        "n_attempted_evaluations": attempted,
        "n_successful_evaluations": len(observations),
        "n_failed_evaluations": int(counts.get("n_failed_attempts", len(failures)) or len(failures)),
        "n_rejected_infeasible_candidates": _rejected_infeasible(record),
        "failures": [
            {"stage": f.get("stage"), "error": (f.get("error") or "")[:200]} for f in failures
        ],
        "wall_runtime_s": (record.get("runtime_measurements") or {}).get("wall_runtime_s"),
        "final_incumbent_config": incumbent_config,
        "final_incumbent_valid": incumbent_valid,
        "observation_feasibility": {
            "n_checked": len(observations),
            "n_feasible": int(sum(feasible_flags)),
        },
        "objective_recomputation_max_abs_deviation": max_dev,
        "run_record_file": str(Path(store_dir) / "runs" / f"{spec.get('run_id')}.json"),
    })
    return out


def run_config_file(config_path: str | Path, output_override: str | None,
                    benchmark_registry: BenchmarkRegistry, algorithm_registry: AlgorithmRegistry) -> dict:
    """Execute one configured experiment through the EXISTING runner and
    validate the persisted store (workflow steps 1-8 of the instruction)."""
    config = _load_config(config_path, output_override)
    runner = ExperimentRunner(config, benchmark_registry, algorithm_registry)
    summary = runner.execute()  # persists records + summary.json; resume-aware
    store_dir = Path(config.output_dir)
    report_path = generate_report(store_dir)
    records = load_records_from_store(store_dir)
    store_check = validate_experiment_store(
        store_dir,
        expected_reference_by_benchmark=_expected_references(benchmark_registry, config.benchmark_ids),
    )
    store = CheckpointStore(store_dir)

    runs: list[dict] = []
    skipped: list[dict] = []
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
        runs.append(_summarize_run(spec, record, problem, store_dir))

    verification = summary.get("shared_initialization_verification") or {}
    search_runs = [r for r in runs if r["algorithm_id"] != "reference" and r["status"] == "completed"]
    return {
        "experiment_id": config.experiment_id,
        "config_file": str(config_path),
        "output_dir": config.output_dir,
        "config_fingerprint": config.fingerprint(),
        "initial_design_mode": config.initial_design.mode,
        "benchmarks": list(config.benchmark_ids),
        "algorithms": list(config.algorithm_ids),
        "seeds": list(config.seeds),
        "evaluation_budget": config.stopping.evaluation_budget,
        "status_counts": summary.get("status_counts"),
        "store_validation": {"valid": store_check["valid"], "issues": store_check["issues"]},
        "shared_initialization_verification": {
            "verified": verification.get("verified"),
            "audit_objective_evaluations": verification.get("audit_objective_evaluations"),
        },
        "equal_attempted_budgets": all(
            r["n_attempted_evaluations"] == config.stopping.evaluation_budget for r in search_runs
        ),
        "runs": runs,
        "skipped_runs": skipped,
        "records": records,
        "report_path": str(report_path),
    }


def _constraint_satisfaction(experiments: list[dict], benchmark_registry: BenchmarkRegistry) -> dict:
    """Per constrained benchmark x method feasibility aggregates, recomputed
    from the stored decision vectors (instruction §8, 'where applicable')."""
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


def build_demo_summary(experiments: list[dict], figures_dir: Path | None) -> dict:
    """Machine-readable numerical comparison summary (instruction §7)."""
    search_runs = [
        r for exp in experiments for r in exp["runs"]
        if r.get("algorithm_id") != "reference" and r.get("status") == "completed"
    ]
    return {
        "label": LABEL,
        "generated_by": "radar_bo.experiments.run_synthetic_experiment",
        "note": (
            "Generic synthetic numerical demonstration through the existing framework; "
            "no physical sensing models, no operational scenarios, no radar claims. "
            "Equal attempted evaluation budgets across the compared methods."
        ),
        "experiments": [
            {k: v for k, v in exp.items() if k != "records"} for exp in experiments
        ],
        "cross_experiment_checks": {
            "equal_attempted_budgets_all_experiments": all(
                exp["equal_attempted_budgets"] for exp in experiments
            ),
            "all_stores_valid": all(exp["store_validation"]["valid"] for exp in experiments),
            "n_completed_search_runs": len(search_runs),
        },
        "constraint_satisfaction": _constraint_satisfaction(experiments, BenchmarkRegistry()),
        "figures_directory": str(figures_dir) if figures_dir else None,
        "figure_files": (
            sorted(p.name for p in figures_dir.glob("*.png")) if figures_dir and figures_dir.exists() else []
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m radar_bo.experiments.run_synthetic_experiment",
        description="Executable end-to-end synthetic simulation and optimization demonstration "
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
    args = parser.parse_args(argv)

    benchmark_registry = BenchmarkRegistry()
    algorithm_registry = AlgorithmRegistry()
    experiments: list[dict] = []
    try:
        for config_path in args.config:
            experiments.append(run_config_file(config_path, args.output_dir,
                                               benchmark_registry, algorithm_registry))
    except (ValidationError, ValueError, CheckpointError, json.JSONDecodeError, OSError) as exc:
        # Graceful handling of invalid configurations / ids / stores: a clean,
        # single-line diagnosis instead of a traceback (instruction §9).
        print(f"ERROR: invalid experiment configuration or store: {exc}", file=sys.stderr)
        return 2

    demo_dir = Path(args.demo_dir)
    demo_dir.mkdir(parents=True, exist_ok=True)
    figures_dir = None if args.skip_plots else demo_dir / "figures"
    if figures_dir is not None:
        records_all = [r for exp in experiments for r in exp["records"]]
        # Standardized figure set (convergence vs evaluation count, runtime,
        # final-gap comparison, ...) + the demo accounting/constraint views.
        generate_all_figures(records_all, figures_dir)
        fig_evaluation_counts(records_all, figures_dir)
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

    demo_summary = build_demo_summary(experiments, figures_dir)
    summary_path = demo_dir / "demo_summary.json"
    summary_path.write_text(json.dumps(demo_summary, indent=2, sort_keys=False), encoding="utf-8")

    print(f"M8B-R2 synthetic demonstration complete — {LABEL}")
    for exp in experiments:
        print(f"  experiment store : {exp['output_dir']} ({exp['experiment_id']}, "
              f"store valid={exp['store_validation']['valid']}, equal budgets={exp['equal_attempted_budgets']})")
        print(f"  experiment report: {exp['report_path']}")
    if figures_dir is not None:
        print(f"  figures          : {figures_dir} ({len(demo_summary['figure_files'])} png files)")
    print(f"  numerical summary: {summary_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
