"""M8D: corridor integration stages and executable entry point.

Three independently testable stages over the EXISTING components:

1. scenario  - configurable N-UAV corridor simulation (existing planar CV model);
2. estimation - EKF demonstration with measurement-driven initialization over
   controlled synthetic range/azimuth observations (existing components);
3. optimization - population-dependent ABSTRACT resource allocation through the
   existing experiment runner (registry-extended at runtime; all five existing
   architectures; explicit_shared authoritative designs for the shared-mode
   methods, default seeded-sampler mode for the independent random-search
   control; equal declared budgets across methods within each population size).

Persisted outputs (scope-labeled): scenario truth, estimation results,
optimization stores + numerical summary + figures. Exit status: 0 completed,
2 invalid configuration, 3 invalid store, 4 incomplete experiment,
5 numerical-verification failure.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from pydantic import ValidationError

from radar_bo.applications.corridor.estimation import EstimationDemoConfig, run_estimation_demo
from radar_bo.applications.corridor.plots import (
    plot_estimation_results,
    plot_performance_vs_population,
    plot_scenario_trajectories,
)
from radar_bo.applications.corridor.registry import build_algorithm_registry, build_corridor_benchmark_registry
from radar_bo.applications.corridor.scenario import CorridorScenario, CorridorScenarioConfig
from radar_bo.config.m8b_parameter_profile import M8BParameterProfile
from radar_bo.experiments.framework.checkpointing import CheckpointError, atomic_write_json
from radar_bo.applications.corridor.radar_objective import (radar_benchmark_id,
                                                            dw_power_benchmark_id)
from radar_bo.experiments.framework.experiment_config import (
    ExperimentConfig,
    InitialDesignSettings,
    StoppingSettings,
)
from radar_bo.experiments.framework.figures import (
    fig_evaluation_counts,
    fig_final_objective_distributions,
    fig_runtime_distributions,
    generate_all_figures,
    load_records_from_store,
)
from radar_bo.experiments.framework.runner import ExperimentRunner
from radar_bo.experiments.run_synthetic_experiment import (
    LABEL as WORKFLOW_LABEL,
    _is_constrained,
    build_demo_summary,
    run_config_file,
)

SCENARIO_LABEL = "M8D UAV corridor scenario simulation (planar, computer-based; no radar claims)"
OPTIMIZATION_LABEL = ("M8D population-dependent ABSTRACT resource-allocation demonstration; "
                      "synthetic performance provider; generic synthetic numerical results "
                      "(no radar claims, no physical sensing)")


def load_tracking_config():
    """M8B-approved parameter profile (unchanged); SNR0 = 1 synthetic
    normalization candidate (labeled) resolves the Eq. (5) noise model."""
    return M8BParameterProfile().to_tracking_config()


def run_scenario_stage(config: CorridorScenarioConfig, output_dir: Path, skip_plots: bool = False) -> dict:
    """Stage 1: simulate the corridor scenario and persist truth + config."""
    tracking = load_tracking_config()
    scenario = CorridorScenario(config, tracking)
    result = scenario.simulate()
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    atomic_write_json(out / "scenario_result.json", result)
    if not skip_plots:
        plot_scenario_trajectories(result, out)
    return result


def run_estimation_stage(scenario_result: dict, est_config: EstimationDemoConfig,
                         output_dir: Path, skip_plots: bool = False) -> dict:
    """Stage 2: estimation demonstration over the simulated scenario."""
    tracking = load_tracking_config()
    result = run_estimation_demo(scenario_result, est_config, tracking)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    atomic_write_json(out / "estimation_result.json", result)
    if not skip_plots:
        plot_estimation_results(scenario_result, result, out)
    return result


def _default_optimization_config(population_sizes: list[int], seeds: list[int],
                                 evaluation_budget: int, experiment_id: str,
                                 algorithms: list[str], mode: str, output_dir: str) -> ExperimentConfig:
    return ExperimentConfig(
        experiment_id=experiment_id,
        description=("M8D population-dependent abstract corridor resource allocation "
                     f"(2N dimensions; tasks = corridor UAVs; mode={mode})"),
        result_label=OPTIMIZATION_LABEL,
        benchmark_ids=[f"corridor_allocation_n{n}" for n in population_sizes],
        algorithm_ids=algorithms,
        seeds=seeds,
        dimensions=[],
        initial_design=InitialDesignSettings(size=8, mode=mode),
        stopping=StoppingSettings(evaluation_budget=evaluation_budget),
        output_dir=output_dir,
    )


def run_optimization_stage(population_sizes: list[int], optimization_config_paths: list[str] | None,
                           output_dir: Path, evaluation_budget: int, seeds: list[int],
                           select_algorithms: list[str] | None, select_benchmarks: list[str] | None,
                           regenerate_only: bool, skip_plots: bool) -> dict:
    """Stage 3: abstract allocation optimization through the existing runner.

    ``optimization_config_paths`` (externally configurable definitions) take
    precedence; otherwise two configurations are GENERATED from the CLI
    settings: explicit_shared (BO architectures + shared-start random search +
    reference) and default seeded-sampler mode (independent random search),
    both with the same declared budget per population size.
    """
    out = Path(output_dir) / "corridor_optimization"
    out.mkdir(parents=True, exist_ok=True)
    benchmark_registry = build_corridor_benchmark_registry(population_sizes)
    algorithm_registry = build_algorithm_registry()

    if optimization_config_paths:
        config_paths = list(optimization_config_paths)
        for path in config_paths:
            raw = json.loads(Path(path).read_text(encoding="utf-8"))
            for bid in raw.get("benchmark_ids", []):
                if bid.startswith("corridor_allocation_"):
                    try:
                        benchmark_registry.get(bid)
                    except Exception as exc:
                        raise ValueError(
                            f"optimization config {path} requests benchmark '{bid}' which is not "
                            f"registered for population sizes {sorted(set(population_sizes))}; "
                            "pass --population-sizes covering it."
                        ) from exc
    else:
        shared = _default_optimization_config(
            population_sizes, seeds, evaluation_budget, "m8d_corridor_allocation_shared",
            ["joint_bo", "alternating_bo", "pairwise_bo", "random_search_shared_start", "reference"],
            "explicit_shared", str(out / "shared"))
        independent = _default_optimization_config(
            population_sizes, seeds, evaluation_budget, "m8d_corridor_allocation_independent",
            ["random_search"], "seeded_sampler", str(out / "independent"))
        config_paths = []
        for cfg in (shared, independent):
            path = out / f"{cfg.experiment_id}.config.json"
            path.write_text(cfg.model_dump_json(), encoding="utf-8")
            config_paths.append(str(path))

    experiments = []
    statuses = []
    for config_path in config_paths:
        experiments.append(run_config_file(
            config_path, None, benchmark_registry, algorithm_registry,
            select_benchmarks=select_benchmarks, select_algorithms=select_algorithms,
            execute=not regenerate_only))
        statuses.append(experiments[-1]["execution_status"])

    figures_dir = None if skip_plots else out / "figures"
    if figures_dir is not None:
        records_all = [r for exp in experiments for r in exp["records"]]
        generate_all_figures(records_all, figures_dir)
        fig_evaluation_counts(records_all, figures_dir)
        fig_final_objective_distributions(records_all, figures_dir)
        fig_runtime_distributions(records_all, figures_dir)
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
        from radar_bo.experiments.framework.figures import fig_constraint_satisfaction
        fig_constraint_satisfaction(records_all, figures_dir, constrained)
        # corridor-specific: performance vs population size (from persisted summary)
        per_size = []
        for n in sorted(set(population_sizes)):
            bid = f"corridor_allocation_n{n}"
            entry = {"num_tasks": n, "reference": None, "per_method_mean_final": {}, "n_runs_per_method": {}}
            comp = (experiments[0].get("analysis") or {}).get(bid, {}) if experiments else {}
            per_method = {}
            for exp in experiments:
                block = (exp.get("analysis") or {}).get(bid, {})
                per_method.update(block.get("per_method", {}))
            for method, stats in sorted(per_method.items()):
                finals = stats.get("final_objective", {})
                if finals.get("n"):
                    entry["per_method_mean_final"][method] = finals["mean"]
                    entry["n_runs_per_method"][method] = finals["n"]
            ref = next((r.get("reference_objective") for r in experiments[0]["runs"]
                        if r.get("benchmark_id") == bid and r.get("algorithm_id") == "reference"), None)
            entry["reference"] = ref
            per_size.append(entry)
        plot_performance_vs_population([e for e in per_size if e["reference"] is not None], figures_dir)

    demo_summary = build_demo_summary(experiments, figures_dir, benchmark_registry)
    demo_summary["scope"] = OPTIMIZATION_LABEL
    demo_summary["population_sizes"] = sorted(set(population_sizes))
    atomic_write_json(out / "demo_summary.json", _merge(out / "demo_summary.json", demo_summary))

    worst = "completed"
    for s in statuses:
        if s == "invalid_store":
            worst = "invalid_store"
        elif s == "incomplete" and worst != "invalid_store":
            worst = "incomplete"
        elif s == "verification_failed" and worst == "completed":
            worst = "verification_failed"
    return {
        "execution_status": worst,
        "output_dir": str(out),
        "demo_summary_path": str(out / "demo_summary.json"),
        "per_config_status": dict(zip((e["experiment_id"] for e in experiments), statuses)),
    }


def run_radar_objective_stage(population_sizes: list[int], radar_config_paths: list[str] | None,
                              output_dir: Path, evaluation_budget: int, seeds: list[int],
                              select_algorithms: list[str] | None, select_benchmarks: list[str] | None,
                              regenerate_only: bool, skip_plots: bool, duration_s: float,
                              time_step_s: float, scenario_seed: int,
                              architecture: str = "dwell_only") -> dict:
    """M8F-M9/M10 stage: intended radar objective (Lu et al. Eq. (23))
    integrated with the corridor simulation.

    architecture="dwell_only" (default): the M8F-M9 dwell-only decision vector
    (historical behavior, bit-identical stage semantics).
    architecture="dwell_power": the M10 COMPLETE dwell+power decision vector
    x = [tau_1..tau_N, P_1..P_N] (dimension 2N) with the resource-type block
    architectures (joint / alternating / pairwise) plus the separately
    identified dwell-only baseline family (both registered; the baseline is
    the P~ = 1 slice of the SAME objective).

    All methods evaluate the SAME frozen per-population scenario (identical
    conditions); objective evaluations are pure (the estimation pass is
    re-run per candidate; the scenario is never modified). The reference for
    each population is the PROVEN exact discrete optimum (separable dynamic
    programming; enumeration_exact).
    """
    from radar_bo.applications.corridor.radar_objective import (
        build_radar_objective_registry, radar_populations_reporting)
    overrides = {"duration_s": float(duration_s), "time_step_s": float(time_step_s),
                 "scenario_seed": int(scenario_seed)}
    if architecture == "dwell_power":
        # M10: complete dwell+power (2N) decision vector + the separately
        # identified dwell-only baseline family (both registered).
        from radar_bo.applications.corridor.radar_objective import build_dw_power_registry
        out = Path(output_dir) / "radar_dw_power"
        out.mkdir(parents=True, exist_ok=True)
        benchmark_registry = build_dw_power_registry(population_sizes, overrides)
    elif architecture == "dwell_only":
        out = Path(output_dir) / "radar_objective"
        out.mkdir(parents=True, exist_ok=True)
        benchmark_registry = build_radar_objective_registry(population_sizes, overrides)
    else:
        raise ValueError(f"unknown radar architecture {architecture!r} "
                         "(supported: dwell_only, dwell_power)")
    algorithm_registry = build_algorithm_registry()

    if radar_config_paths:
        config_paths = list(radar_config_paths)
        for path in config_paths:
            raw = json.loads(Path(path).read_text(encoding="utf-8"))
            for bid in raw.get("benchmark_ids", []):
                if bid.startswith(("radar_objective_", "radar_dw_pw_")):
                    try:
                        benchmark_registry.get(bid)
                    except Exception as exc:
                        raise ValueError(
                            f"radar-objective config {path} requests benchmark '{bid}' which is not "
                            f"registered for population sizes {sorted(set(population_sizes))}; "
                            "pass --population-sizes covering it."
                        ) from exc
    else:
        if architecture == "dwell_power":
            shared = _default_radar_config(
                population_sizes, seeds, evaluation_budget, "m10_dw_power_shared",
                ["joint_bo", "alternating_bo", "pairwise_bo", "random_search_shared_start", "reference"],
                "explicit_shared", str(out / "shared"))
            shared = shared.model_copy(update={
                "benchmark_ids": sorted(dw_power_benchmark_id(n) for n in population_sizes),
                "description": "M10 complete dwell+power (2N) comparative study on the corridor "
                               "simulation; conditional numerical demonstration",
                "result_label": "M10 dwell+power 2N comparative study; power carries the Lu et al. Eq. (17) "
                                "linearity under the labeled synthetic reference-SNR normalization; "
                                "physical Eqs. (16)-(20) inactive; no radar claims"})
            independent = _default_radar_config(
                population_sizes, seeds, evaluation_budget, "m10_dw_power_independent",
                ["random_search"], "seeded_sampler", str(out / "independent"))
            independent = independent.model_copy(update={"benchmark_ids": sorted(dw_power_benchmark_id(n) for n in population_sizes)})
            baseline = _default_radar_config(
                population_sizes, seeds, evaluation_budget, "m10_dw_power_baseline_dwell_only",
                ["joint_bo", "reference"], "explicit_shared", str(out / "baseline_dwell_only"))
            baseline = baseline.model_copy(update={
                "benchmark_ids": sorted(radar_benchmark_id(n) for n in population_sizes),
                "description": "M10 SEPARATELY IDENTIFIED dwell-only baseline (P~ = 1 slice of the same "
                               "objective; N-dimensional subspace; not part of the equal-dimension group)"})
            generated = (shared, independent, baseline)
        else:
            shared = _default_radar_config(
                population_sizes, seeds, evaluation_budget, "m8f_radar_objective_shared",
                ["joint_bo", "alternating_bo", "pairwise_bo", "random_search_shared_start", "reference"],
                "explicit_shared", str(out / "shared"))
            independent = _default_radar_config(
                population_sizes, seeds, evaluation_budget, "m8f_radar_objective_independent",
                ["random_search"], "seeded_sampler", str(out / "independent"))
            generated = (shared, independent)
        config_paths = []
        for cfg in generated:
            path = out / f"{cfg.experiment_id}.config.json"
            path.write_text(cfg.model_dump_json(), encoding="utf-8")
            config_paths.append(str(path))

    experiments = []
    statuses = []
    for config_path in config_paths:
        experiments.append(run_config_file(
            config_path, None, benchmark_registry, algorithm_registry,
            select_benchmarks=select_benchmarks, select_algorithms=select_algorithms,
            execute=not regenerate_only))
        statuses.append(experiments[-1]["execution_status"])

    figures_dir = None if skip_plots else out / "figures"
    if figures_dir is not None:
        records_all = [r for exp in experiments for r in exp["records"]]
        generate_all_figures(records_all, figures_dir)
        fig_evaluation_counts(records_all, figures_dir)
        fig_final_objective_distributions(records_all, figures_dir)
        fig_runtime_distributions(records_all, figures_dir)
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
        from radar_bo.experiments.framework.figures import fig_constraint_satisfaction
        fig_constraint_satisfaction(records_all, figures_dir, feasibility_by_benchmark)
        radar_populations_reporting(experiments, benchmark_registry, population_sizes,
                                    seeds, figures_dir, out)

    demo_summary = build_demo_summary(experiments, figures_dir, benchmark_registry)
    demo_summary["scope"] = (
        "M8F-M9 intended radar objective (Lu et al. Eq. (23)) integrated with the corridor "
        "simulation; CONDITIONAL NUMERICAL DEMONSTRATION - physical scanning chain (Eqs. (16)-(20)) "
        "INACTIVE, SNR0 synthetic-normalization-only, beta reproduction value; NOT validated "
        "physical radar performance")
    demo_summary["population_sizes"] = sorted(set(population_sizes))
    demo_summary["scenario_settings"] = {"duration_s": float(duration_s), "time_step_s": float(time_step_s),
                                         "scenario_seed": int(scenario_seed)}
    atomic_write_json(out / "demo_summary.json", demo_summary)

    worst = "completed"
    for st in statuses:
        if st == "invalid_store":
            worst = "invalid_store"
        elif st == "incomplete" and worst != "invalid_store":
            worst = "incomplete"
        elif st == "verification_failed" and worst == "completed":
            worst = "verification_failed"
    return {
        "execution_status": worst,
        "output_dir": str(out),
        "demo_summary_path": str(out / "demo_summary.json"),
        "per_config_status": dict(zip((e["experiment_id"] for e in experiments), statuses)),
    }


def _default_radar_config(population_sizes: list[int], seeds: list[int], evaluation_budget: int,
                          experiment_id: str, algorithm_ids: list[str], design_mode: str,
                          output_dir: str):
    from radar_bo.experiments.framework.experiment_config import (
        ExperimentConfig, InitialDesignSettings, StoppingSettings)
    return ExperimentConfig(
        experiment_id=experiment_id,
        description=("M8F-M9 intended radar objective (Eq. (23)) on the corridor simulation; "
                     "conditional numerical demonstration"),
        result_label=("M8F-M9 intended radar objective comparative study; conditional numerical "
                      "demonstration; physical scanning chain INACTIVE; no radar performance claims"),
        benchmark_ids=[radar_benchmark_id(int(n)) for n in sorted(set(population_sizes))],
        algorithm_ids=list(algorithm_ids),
        seeds=list(seeds),
        dimensions=[],
        initial_design=InitialDesignSettings(size=8, mode=design_mode),
        stopping=StoppingSettings(evaluation_budget=int(evaluation_budget)),
        output_dir=output_dir,
    )


def _merge(existing_path: Path, new_summary: dict) -> dict:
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
    import argparse

    parser = argparse.ArgumentParser(
        prog="python -m radar_bo.applications.corridor",
        description="M8D UAV corridor scenario development and simulation integration "
                    "(planar synthetic simulation, EKF estimation demonstration, abstract "
                    "population-dependent allocation optimization; no physical sensing models).",
    )
    parser.add_argument("--config", default=None, help="Scenario configuration JSON (optional; defaults apply).")
    parser.add_argument("--num-uavs", type=int, default=None, help="UAV population N (overrides the config).")
    parser.add_argument("--duration-s", type=float, default=None, help="Simulation duration in seconds (overrides the config).")
    parser.add_argument("--time-step-s", type=float, default=None, help="Simulation time step in seconds (overrides the config).")
    parser.add_argument("--seed", type=int, default=None, help="Scenario seed (overrides the config).")
    parser.add_argument("--output-dir", default="results/m8d_corridor_integration",
                        help="Output directory (default: results/m8d_corridor_integration).")
    parser.add_argument("--population-sizes", default="2,4,8",
                        help="Comma-separated abstract-allocation population sizes (default: 2,4,8 -> dimensions 4,8,16).")
    parser.add_argument("--evaluation-budget", type=int, default=40,
                        help="Attempted objective evaluations per optimization run (default 40).")
    parser.add_argument("--seeds", default="0,1,2", help="Optimization seeds (default: 0,1,2).")
    parser.add_argument("--select-algorithms", default=None,
                        help="Comma-separated subset of optimization architectures (registry-validated).")
    parser.add_argument("--select-benchmarks", default=None,
                        help="Comma-separated subset of optimization benchmarks (registry-validated).")
    parser.add_argument("--optimization-config", nargs="*", default=None,
                        help="Explicit optimization ExperimentConfig JSON files (override generated defaults).")
    parser.add_argument("--skip-scenario", action="store_true")
    parser.add_argument("--skip-estimation", action="store_true")
    parser.add_argument("--skip-optimization", action="store_true")
    parser.add_argument("--radar-objective-config", nargs="*", default=None,
                        help="M8F-M9: external radar-objective experiment configs (shared + independent); "
                             "runs the intended-objective stage when provided.")
    parser.add_argument("--radar-duration-s", type=float, default=100.0,
                        help="M8F-M9: corridor simulation duration in seconds (default 100).")
    parser.add_argument("--radar-time-step-s", type=float, default=2.5,
                        help="M8F-M9: slot duration T0 in seconds (default 2.5 = the paper revisit interval).")
    parser.add_argument("--radar-architecture", choices=["dwell_only", "dwell_power"], default="dwell_only",
                        help="M10: dwell_only = the M8F dwell-only vector (historical, default); "
                             "dwell_power = the complete 2N decision vector [tau_1..tau_N, P_1..P_N] with "
                             "joint/alternating/pairwise resource-type architectures + the separately "
                             "identified dwell-only baseline family.")
    parser.add_argument("--radar-scenario-seed", type=int, default=None,
                        help="M8F-M9: scenario seed for the frozen radar-objective scenarios (default: --seed or 2026).")
    parser.add_argument("--skip-plots", action="store_true")
    parser.add_argument("--regenerate-only", action="store_true",
                        help="Optimization stage: rebuild summaries/figures from stored results without executing.")
    args = parser.parse_args(argv)

    output_dir = Path(args.output_dir)
    try:
        config = (CorridorScenarioConfig.model_validate_json(Path(args.config).read_text(encoding="utf-8"))
                  if args.config else CorridorScenarioConfig())
        overrides = {k: v for k, v in (
            ("num_uavs", args.num_uavs), ("duration_s", args.duration_s),
            ("time_step_s", args.time_step_s), ("seed", args.seed)) if v is not None}
        if overrides:
            config = config.model_copy(update=overrides)
            config = CorridorScenarioConfig.model_validate(config.model_dump())
        population_sizes = [int(v) for v in args.population_sizes.split(",")]
        seeds = [int(v) for v in args.seeds.split(",")]
        select_algorithms = args.select_algorithms.split(",") if args.select_algorithms else None
        select_benchmarks = args.select_benchmarks.split(",") if args.select_benchmarks else None
    except (ValidationError, ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"ERROR [invalid experiment configuration]: {exc}", file=sys.stderr)
        return 2

    report: dict = {"scope": SCENARIO_LABEL, "output_dir": str(output_dir)}
    try:
        if not args.skip_scenario:
            scenario_result = run_scenario_stage(config, output_dir / "corridor_scenario", args.skip_plots)
            report["scenario"] = {
                "num_uavs": scenario_result["num_uavs"], "num_steps": scenario_result["num_steps"],
                "result_file": str(output_dir / "corridor_scenario" / "scenario_result.json")}
            if not args.skip_estimation:
                est = run_estimation_stage(
                    scenario_result, EstimationDemoConfig(), output_dir / "corridor_estimation", args.skip_plots)
                report["estimation"] = {
                    "num_uavs": est["num_uavs"],
                    "population_position_error_stats": est["population_position_error_stats"],
                    "population_velocity_error_stats": est["population_velocity_error_stats"],
                    "result_file": str(output_dir / "corridor_estimation" / "estimation_result.json")}
        if not args.skip_optimization:
            opt = run_optimization_stage(
                population_sizes, args.optimization_config, output_dir,
                args.evaluation_budget, seeds, select_algorithms, select_benchmarks,
                args.regenerate_only, args.skip_plots)
            report["optimization"] = opt
        if args.radar_objective_config is not None:
            radar_seed = (args.radar_scenario_seed if args.radar_scenario_seed is not None
                          else (args.seed if args.seed is not None else 2026))
            radar = run_radar_objective_stage(
                population_sizes, args.radar_objective_config, output_dir,
                args.evaluation_budget, seeds, select_algorithms, select_benchmarks,
                args.regenerate_only, args.skip_plots,
                duration_s=args.radar_duration_s, time_step_s=args.radar_time_step_s,
                scenario_seed=radar_seed, architecture=args.radar_architecture)
            report["radar_objective"] = radar
    except CheckpointError as exc:
        print(f"ERROR [invalid experiment store]: {exc}", file=sys.stderr)
        return 3
    except (ValidationError, ValueError, OSError) as exc:
        print(f"ERROR [invalid experiment configuration]: {exc}", file=sys.stderr)
        return 2

    atomic_write_json(output_dir / "corridor_run_report.json", report)
    print(f"M8D corridor integration finished — {SCENARIO_LABEL}")
    if "scenario" in report:
        print(f"  scenario  : N={report['scenario']['num_uavs']} steps={report['scenario']['num_steps']} -> {report['scenario']['result_file']}")
    if "estimation" in report:
        stats = report["estimation"]["population_position_error_stats"]
        print(f"  estimation: mean position error {stats.get('mean'):.2f} m -> {report['estimation']['result_file']}")
    if "optimization" in report:
        print(f"  optimization: [{report['optimization']['execution_status'].upper()}] -> {report['optimization']['demo_summary_path']}")
    if "radar_objective" in report:
        print(f"  radar objective: [{report['radar_objective']['execution_status'].upper()}] -> {report['radar_objective']['demo_summary_path']}")
    stage_statuses = [report.get(k, {}).get("execution_status", "completed")
                      for k in ("optimization", "radar_objective")]
    opt_status = "invalid_store" if "invalid_store" in stage_statuses else (
        "incomplete" if "incomplete" in stage_statuses else (
            "verification_failed" if "verification_failed" in stage_statuses else "completed"))
    if opt_status == "invalid_store":
        print("EXIT 3: invalid experiment store", file=sys.stderr)
        return 3
    if opt_status == "incomplete":
        print("EXIT 4: incomplete experiment", file=sys.stderr)
        return 4
    if opt_status == "verification_failed":
        print("EXIT 5: numerical-verification failure", file=sys.stderr)
        return 5
    print("EXIT 0: corridor integration completed (scenario + estimation + optimization)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
