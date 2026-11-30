"""Temporary EXAMPLE simulation: dwell-time-only Joint Bayesian Optimization
for N = 4, 10, 15 UAVs on the corridor radar objective (Lu et al. Eq. (23)).

NOT a research milestone and NOT a change to the research formulation:
- the decision vector for THIS example is a = [tau_1..tau_N] (dimension N);
  transmission power stays fixed at the reference operating condition
  (P~ = 1, the existing reference condition) — the main M10 dwell+power (2N)
  decision vector is untouched;
- Joint BO is the only optimization algorithm executed;
- N = 4 reuses the M8F-M9 registered records (identical configuration:
  budget 40, seeds 0-2, duration 100 s, T0 = 2.5 s, scenario seed 2026);
  N = 10 and N = 15 are run here through the EXISTING framework runner
  (run_config_file) with the existing GP/kernel/acquisition/accounting;
- objective, EKF, motion model, measurement model, constraints, labels and
  limitations are the existing ones, unchanged.

Scope of the production-code change serving this example (documented in
radar_bo/optimization/bo/candidates.py): the candidate generator MAY use an
optional problem-level ``sample_feasible_configuration(rng)`` hook when the
problem provides it. Without the hook (every previously registered problem)
the historical uniform+reject path is bit-identical. The hook is REQUIRED
here because at N = 15 the budget-feasible fraction of the dwell grid is
~3.3e-9 — no rejection budget can reach it (the M8E attempt-headroom raise
covered ~1e-4..1e-2 fractions; N=15 is 6 orders of magnitude beyond).

Outputs (research_results/example_dwell_only_joint_bo/):
  tracking_error_cdf.png/.pdf, scanning_time_vs_population.png/.pdf,
  uavs_scanned_tracked_vs_time_combined.png/.pdf, numerical_data.json,
  simulation_summary.json, execution_log.txt, optimization/ (framework store).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from radar_bo.applications.corridor.radar_objective import (  # noqa: E402
    PAPER_DWELL_ACTION_SET,
    RADAR_IMPL_REFERENCE,
    CorridorRadarObjective,
    RadarObjectiveConfig,
    radar_benchmark_id,
)
from radar_bo.experiments.framework.benchmark_registry import (  # noqa: E402
    BenchmarkRegistry,
    _entry_from_problem,
)
from radar_bo.experiments.framework.checkpointing import RecordRejected  # noqa: E402
from radar_bo.experiments.framework.experiment_config import (  # noqa: E402
    ExperimentConfig,
)
from radar_bo.experiments.run_synthetic_experiment import (  # noqa: E402
    run_config_file,
)
from radar_bo.applications.corridor.radar_objective import (  # noqa: E402
    build_algorithm_registry,
)

OUT_DIR = REPO / "research_results" / "example_dwell_only_joint_bo"
M8F_N4_STORE = REPO / "research_results" / "m8f_radar_objective" / "radar_optimization" / "shared"
CONFIG_PATH = REPO / "configs" / "example_dwell_only_joint_bo.json"
OVERRIDES = {"duration_s": 100.0, "time_step_s": 2.5, "scenario_seed": 2026}
POPULATIONS_RUN = (10, 15)      # freshly executed here (dwell-only, joint BO)
POPULATIONS_REUSE = (4,)        # reused from the M8F-M9 registered records
TRACKED_THRESHOLD_M = 25.0      # existing reporting criterion (2.5 * sigma_r0)

LOG_LINES: list[str] = []


def log(message: str = "") -> None:
    print(message, flush=True)
    LOG_LINES.append(message)


class ExampleDwellOnlyProblem(CorridorRadarObjective):
    """Example-only subclass: adds the OPTIONAL feasible-set sampler hook used
    by the candidate generator (see the generator's documented gate). The
    sampler draws each UAV's dwell sequentially from the paper action set,
    respecting the remaining hard per-slot budget (Theta_max * T0), so every
    returned configuration is feasible by construction. Evaluation, objective,
    constraints, references and all other behavior are INHERITED unchanged."""

    def sample_feasible_configuration(self, rng: np.random.Generator) -> np.ndarray:
        units = [int(round(v / 0.1)) for v in PAPER_DWELL_ACTION_SET]  # 1..10
        capacity = int(round(self.t0 * self.theta_max / 0.1))
        remaining = capacity
        n = self.num_uavs
        out = []
        for i in range(n):
            floors_after = n - 1 - i  # every later UAV needs >= its minimum dwell
            cap = min(units[-1], remaining - floors_after)
            if cap < units[0]:  # defensive; cannot trigger when capacity >= n
                cap = units[0]
            k = int(rng.integers(units[0], cap + 1))
            out.append(float(PAPER_DWELL_ACTION_SET[k - 1]))
            remaining -= k
        return np.asarray(out, dtype=np.float64)


def build_example_registry(population_sizes) -> BenchmarkRegistry:
    registry = BenchmarkRegistry()
    for n in sorted(set(int(v) for v in population_sizes)):
        problem = ExampleDwellOnlyProblem(RadarObjectiveConfig(num_uavs=n, **OVERRIDES))
        registry.register(_entry_from_problem(
            benchmark_id=radar_benchmark_id(n),
            problem=problem,
            factory=lambda d, n=n: ExampleDwellOnlyProblem(RadarObjectiveConfig(num_uavs=n, **OVERRIDES)),
            reference_factory=lambda d, n=n: ExampleDwellOnlyProblem(
                RadarObjectiveConfig(num_uavs=n, **OVERRIDES)).reference_solution(),
            implementation_reference=(
                f"{RADAR_IMPL_REFERENCE} | EXAMPLE OVERLAY: temporary example simulation "
                "(dwell-only Joint BO; N=10/15 executed by this example driver; N=4 reused from "
                "the M8F-M9 registered records); the only difference from the registered "
                "dwell-only problem is the optional feasible-set sampler hook used by the "
                "candidate generator (documented in radar_bo/optimization/bo/candidates.py); "
                "evaluations/objective/references are the registered ones"
            ),
            mathematical_definition=(
                "TEMPORARY EXAMPLE (not a research milestone): the registered dwell-only intended "
                "radar objective (Lu et al. Eq. (23)) for Joint BO only: maximize mean over slots of "
                "U_t = -sum_n w_n c^n_t + beta*Gamma(tau_s); Eq. (14) tracking cost of the corridor "
                "EKF posterior under the Eq. (5)-(6) dwell-dependent SNR noise; Eq. (21) Gamma via "
                "the LABELED SYNTHETIC scanning provider on Eq. (24) remaining scanning time; hard "
                "per-slot dwell budget sum(tau) <= Theta_max*T0 (proposed semantics, labeled). "
                "Decision vector: the N dwell times (transmission power FIXED at the reference "
                "condition P~ = 1 — the M10 complete dwell+power vector is NOT used in this "
                "example). CONDITIONAL NUMERICAL DEMONSTRATION - NOT validated physical radar "
                "performance (physical Eqs. (16)-(20) inactive; SNR0 synthetic-normalization-only; "
                "beta reproduction value)."
            ),
            constraints=(
                "hard per-slot dwell budget sum_i tau_i <= Theta_max * T0 (proposed semantics, "
                "labeled; T0 = 2.5 s paper revisit interval) plus discrete action-set membership"
            ),
            supported_dimensions=(n,),
        ))
    return registry


def load_m8f_n4_joint_runs() -> list[dict]:
    """Reuse the M8F-M9 registered dwell-only Joint BO records for N=4
    (identical configuration: budget 40, seeds 0-2, duration 100 s, T0 2.5 s,
    scenario seed 2026). READ-ONLY: nothing in the M8F-M9 archive is modified."""
    manifest = json.loads((M8F_N4_STORE / "manifest.json").read_text())
    runs = [r for r in manifest["runs"]
            if r.get("benchmark_id") == "radar_objective_n4"
            and r.get("algorithm_id") == "joint_bo"
            and r.get("status") == "completed"]
    out = []
    for entry in sorted(runs, key=lambda r: r.get("seed", 0)):
        record = json.loads((M8F_N4_STORE / "runs" / f"{entry['run_id']}.json").read_text())
        out.append({
            "seed": entry.get("seed"),
            "config": [float(v) for v in record["final_incumbent_config"]],
            "final_objective": float(record["final_objective"]),
            "reference_objective": float(record["reference_objective"]),
            "reference_method": record.get("reference_method"),
            "source": "M8F-M9 registered records (read-only reuse)",
        })
    return out


def run_fresh_populations() -> tuple[dict, list[dict]]:
    config = ExperimentConfig.model_validate_json(CONFIG_PATH.read_text())
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "config.json").write_text(config.model_dump_json(indent=2) + "\n")
    log(f"[config] {CONFIG_PATH.name}: benchmarks={config.benchmark_ids} "
        f"algorithms={config.algorithm_ids} seeds={config.seeds} budget={config.stopping.evaluation_budget} "
        f"design={config.initial_design.mode}/{config.initial_design.size}")
    registry = build_example_registry(POPULATIONS_RUN)
    started = time.perf_counter()
    try:
        result = run_config_file(str(CONFIG_PATH), None, registry, build_algorithm_registry())
    except RecordRejected as exc:
        # The example store was created at the reviewed baseline commit; once the
        # example is committed, cross-commit resume is intentionally rejected
        # (compatibility metadata). The store is already complete, so reload it
        # through the framework's sanctioned read-only path (execute=False).
        log(f"[run] {exc}")
        log("[run] reloading the completed example store read-only (no re-optimization)")
        result = run_config_file(str(CONFIG_PATH), None, registry,
                                 build_algorithm_registry(), execute=False)
    wall = time.perf_counter() - started
    log(f"[run] execution_status={result['execution_status']} wall={wall:.1f}s "
        f"store_valid={result['store_validation']['valid']}")
    runs = []
    for entry in result["runs"]:
        if entry.get("algorithm_id") != "joint_bo" or entry.get("final_objective") is None:
            continue
        runs.append({
            "seed": entry.get("seed"),
            "benchmark_id": entry["benchmark_id"],
            "config": [float(v) for v in entry["final_incumbent_config"]],
            "final_objective": float(entry["final_objective"]),
            "reference_objective": float(entry["reference_objective"]),
            "reference_method": entry.get("reference_method"),
            "source": "fresh example run (this store)",
        })
    return result, runs


def collect_curve_data(populations_runs: dict[int, list[dict]]) -> dict[int, dict]:
    """Per-incumbent estimator breakdowns from the STORED configurations
    (nothing is re-optimized; evaluation is the registered pure evaluator)."""
    curves: dict[int, dict] = {}
    for n, runs in sorted(populations_runs.items()):
        problem = ExampleDwellOnlyProblem(RadarObjectiveConfig(num_uavs=n, **OVERRIDES))
        error_samples: list[float] = []
        scanning_per_seed: list[float] = []
        allocations: list[dict] = []
        scanned_curves, unique_curves, instant_curves, event_curves = [], [], [], []
        tracked_counts_final: list[int] = []
        for run in runs:
            x = np.asarray(run["config"], dtype=np.float64)
            assert x.shape == (n,), f"dimension mismatch for N={n}: {x.shape}"
            # tolerance-consistent with the framework feasibility check
            assert problem.constraint_violation(x) <= 1e-12, "stored incumbent violates the budget"
            breakdown = problem.tracking_cost_breakdown(x)
            errors = np.asarray(breakdown["position_errors_m"])  # (N, T+1)
            error_samples.extend(errors[:, 1:].ravel().tolist())  # slot-0 transient excluded
            scanning_per_seed.append(breakdown["remaining_scanning_time_s"])
            scanned = np.asarray(breakdown["scanned_counts_per_slot"], dtype=float)  # (T+1,)
            tracked = np.asarray(breakdown["tracked_counts_per_slot"], dtype=float)
            ever = np.zeros(n, dtype=bool)
            unique = []
            for t in range(errors.shape[1]):
                newly = (~ever) & (errors[:, t] <= TRACKED_THRESHOLD_M)
                ever |= newly
                unique.append(float(ever.sum()))
            scanned_curves.append(scanned)
            instant_curves.append(tracked)
            unique_curves.append(np.asarray(unique, dtype=float))
            event_curves.append(np.cumsum(scanned))
            allocations.append({
                "seed": run["seed"], "dwell_times_s": run["config"],
                "final_objective": run["final_objective"],
                "closure_final_over_reference": run["final_objective"] / run["reference_objective"],
                "closure_reference_over_final": run["reference_objective"] / run["final_objective"],
            })
            tracked_counts_final.append(int(ever[-1]))
        timestamps = np.asarray(breakdown["timestamps_s"], dtype=float)
        curves[n] = {
            "error_samples": error_samples,
            "scanning_per_seed_s": scanning_per_seed,
            "allocations": allocations,
            "timestamps_s": timestamps.tolist(),
            "scanned_mean": np.mean(scanned_curves, axis=0).tolist(),
            "tracked_unique_mean": np.mean(unique_curves, axis=0).tolist(),
            "tracked_instant_mean": np.mean(instant_curves, axis=0).tolist(),
            "events_mean": np.mean(event_curves, axis=0).tolist(),
            "tracked_unique_final_mean": float(np.mean(tracked_counts_final)),
        }
    return curves


def make_figures(curves: dict[int, dict]) -> dict[str, list[str]]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
        "legend.fontsize": 7.5, "xtick.labelsize": 8, "ytick.labelsize": 8,
        "axes.grid": True, "grid.alpha": 0.3, "figure.dpi": 110,
    })
    populations = sorted(curves)
    colors = {n: c for n, c in zip(populations, plt.rcParams["axes.prop_cycle"].by_key()["color"])}
    written: dict[str, list[str]] = {}

    def save(fig, name: str) -> list[str]:
        paths = []
        for ext in ("png", "pdf"):
            path = OUT_DIR / f"{name}.{ext}"
            fig.savefig(path, dpi=300, bbox_inches="tight")
            paths.append(path.name)
        plt.close(fig)
        return paths

    # ---- Graph 1: tracking-error CDF (per population; slot-0 excluded) ------
    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    percentile_stats = {}
    for n in populations:
        samples = np.asarray(curves[n]["error_samples"], dtype=float)
        samples = samples[samples > 0]
        sorted_x = np.sort(samples)
        ecdf = np.arange(1, sorted_x.size + 1) / sorted_x.size
        med, p90, p95 = np.percentile(samples, [50, 90, 95])
        percentile_stats[n] = {"median_m": float(med), "p90_m": float(p90), "p95_m": float(p95),
                               "n_samples": int(samples.size)}
        ax.plot(sorted_x, ecdf, color=colors[n], lw=1.6,
                label=f"N={n}  (median {med:.1f} m, p90 {p90:.1f} m, p95 {p95:.1f} m)")
        ax.axvline(med, color=colors[n], ls=":", lw=0.9, alpha=0.8)
    ax.set_xscale("log")
    ax.set_xlabel("Tracking position error [m]")
    ax.set_ylabel("Empirical cumulative probability")
    ax.set_title("Tracking-error CDF — dwell-only Joint BO incumbents\n"
                 "(slot-0 initialization transient excluded; criterion: error ≤ 25 m)")
    ax.legend(loc="lower right", frameon=True)
    ax.grid(True, which="both", alpha=0.3)
    written["tracking_error_cdf"] = save(fig, "tracking_error_cdf")

    # ---- Graph 2: scanning time vs population (Joint BO only) ----------------
    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    ns = populations
    means = [float(np.mean(curves[n]["scanning_per_seed_s"])) for n in ns]
    mins = [float(np.min(curves[n]["scanning_per_seed_s"])) for n in ns]
    maxs = [float(np.max(curves[n]["scanning_per_seed_s"])) for n in ns]
    ax.fill_between(ns, mins, maxs, color="#1f77b4", alpha=0.18,
                    label="min–max across optimization seeds")
    ax.plot(ns, means, marker="o", color="#1f77b4", lw=1.6,
            label="Joint BO mean (Eq. (24) remaining scanning time per slot)")
    for n, m in zip(ns, means):
        ax.annotate(f"{m:.2f} s", (n, m), textcoords="offset points", xytext=(6, 6), fontsize=8)
    ax.set_xlabel("Number of UAVs")
    ax.set_ylabel("Mean scanning time per slot [s]")
    ax.set_title("Scanning time vs UAV population — dwell-only Joint BO\n"
                 "(Eq. (24) remaining scanning time; radar scanning time, NOT BO compute time)")
    ax.set_xticks(ns)
    ax.legend(loc="upper right", frameon=True)
    written["scanning_time_vs_population"] = save(fig, "scanning_time_vs_population")

    # ---- Graph 3: combined scanned/tracked vs simulation time ----------------
    fig, ax = plt.subplots(figsize=(9.0, 5.6))
    ax2 = ax.twinx()
    ax2.grid(False)
    for n in populations:
        c = colors[n]
        t = curves[n]["timestamps_s"]
        ax.plot(t, curves[n]["scanned_mean"], ls=":", color=c, lw=1.5,
                label=f"N={n} allocated observations (dwell > 0; NOT physical detections)")
        ax.plot(t, curves[n]["tracked_unique_mean"], ls="-", color=c, lw=1.8,
                label=f"N={n} uniquely tracked (first error ≤ 25 m; saturating)")
        ax.plot(t, curves[n]["tracked_instant_mean"], ls="--", color=c, lw=1.2, alpha=0.9,
                label=f"N={n} instantaneously tracked")
        ax2.plot(t, curves[n]["events_mean"], ls="none", marker=".", ms=2.5,
                 color=c, alpha=0.45,
                 label=f"N={n} cumulative observation events (right axis)")
        ax.axhline(n, color=c, lw=0.9, alpha=0.35)
        ax.text(99.2, n - 0.42, f"population N = {n}", color=c, fontsize=7,
                ha="right", va="bottom", alpha=0.8)
    ax.set_xlabel("Total elapsed simulation time [s]")
    ax.set_ylabel("Number of UAVs (allocated / tracked)")
    ax2.set_ylabel("Cumulative observation events (repeats counted)", fontsize=8)
    ax.set_title("Scanned/tracked UAVs vs simulation time — dwell-only Joint BO\n"
                 "scanned = ALLOCATED observations; the physical detection chain is INACTIVE (DR-06): "
                 "no physical detection counts exist")
    ax.set_xlim(0, 100.0)
    ax.set_ylim(0, max(populations) + 1.2)
    ax.set_xticks([0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    fig.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, 0.005),
               ncol=3, fontsize=6.3, frameon=True, columnspacing=1.2,
               handlelength=1.8, labelspacing=0.35)
    fig.tight_layout(rect=(0, 0.118, 1, 1))
    written["uavs_scanned_tracked_vs_time_combined"] = save(fig, "uavs_scanned_tracked_vs_time_combined")
    return written, percentile_stats


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log("=== Temporary example simulation: dwell-only Joint BO (N=4 reuse, N=10/15 fresh) ===")
    log(f"repository baseline: {json.loads((REPO / '.git' / 'HEAD').read_text().split(': ')[1].strip()) if False else 'see git log'}")
    log(f"scenario: duration 100 s, T0 2.5 s, scenario seed 2026, budget 40, design 8, seeds 0-2")
    log("scope: Joint BO ONLY; decision vector = dwell times only (dimension N); "
        "transmission power fixed at the reference condition (M10 2N vector untouched)")

    # ---- 1. fresh runs (N=10, 15) through the EXISTING framework runner ------
    result, fresh_runs = run_fresh_populations()
    if result["execution_status"] != "completed":
        log(f"[ABORT] framework execution_status={result['execution_status']}")
        return 1

    # ---- 2. reused N=4 records (read-only) -----------------------------------
    reused = load_m8f_n4_joint_runs()
    log(f"[reuse] N=4: {len(reused)} Joint BO records loaded read-only from the M8F-M9 store")

    # ---- 3. curve data from stored configurations ----------------------------
    populations_runs: dict[int, list[dict]] = {}
    for run in fresh_runs:
        populations_runs.setdefault(int(run["benchmark_id"].rsplit("n", 1)[1]), []).append(run)
    for run in reused:
        populations_runs.setdefault(4, []).append(run)
    curves = collect_curve_data(populations_runs)

    # ---- 4. figures -----------------------------------------------------------
    files, percentile_stats = make_figures(curves)
    for name, paths in files.items():
        log(f"[figure] {name}: {paths}")

    # ---- 5. validation (milestone section 10) ---------------------------------
    validation = {}
    validation["only_dwell_times_optimized"] = all(
        len(r["config"]) == n for n, runs in populations_runs.items() for r in runs)
    validation["dimension_equals_n"] = all(
        len(r["config"]) == n for n, runs in populations_runs.items() for r in runs)
    executed_algorithms = sorted({r["algorithm_id"] for e in result["runs"] for r in [e]})
    manifest = json.loads((OUT_DIR / "optimization" / "manifest.json").read_text())
    executed_algorithms = sorted({r["algorithm_id"] for r in manifest["runs"]})
    validation["joint_bo_only"] = executed_algorithms == ["joint_bo"] or set(executed_algorithms) <= {"joint_bo", "reference"}
    budget_ok = True
    for n, runs in populations_runs.items():
        problem = ExampleDwellOnlyProblem(RadarObjectiveConfig(num_uavs=n, **OVERRIDES))
        for r in runs:
            if problem.constraint_violation(np.asarray(r["config"], dtype=np.float64)) > 1e-12:
                budget_ok = False
    validation["time_budget_respected_by_all_incumbents"] = budget_ok
    validation["graphs_from_stored_results"] = all(
        (OUT_DIR / f"{base}.{ext}").exists()
        for base in files for ext in ("png", "pdf"))
    store = json.loads((OUT_DIR / "optimization" / "summary.json").read_text())
    validation["framework_store_valid"] = bool(result["store_validation"]["valid"])
    validation["combined_graph_full_duration"] = all(
        abs(curves[n]["timestamps_s"][-1] - 100.0) < 1e-9 for n in curves)
    from radar_bo.applications.corridor.radar_objective import CorridorDwellPowerObjective, DwellPowerObjectiveConfig
    _m10_probe = CorridorDwellPowerObjective(DwellPowerObjectiveConfig(num_uavs=4, duration_s=40.0))
    validation["m10_dw_power_implementation_intact"] = _m10_probe.dimension == 8
    for name, ok in validation.items():
        log(f"[validate] {name}: {ok}")
    all_ok = all(validation.values())

    # ---- 6. numerical data + summary ------------------------------------------
    numerical = {
        "scope": ("TEMPORARY EXAMPLE SIMULATION - conditional numerical demonstration; "
                  "physical scanning chain INACTIVE (DR-06); no physical radar claims; "
                  "scanned = allocated observations (dwell > 0), not physical detections"),
        "parameters": {
            "populations": sorted(curves), "duration_s": 100.0, "time_step_s": 2.5,
            "scenario_seed": 2026, "evaluation_budget": 40, "initial_design_size": 8,
            "seeds": [0, 1, 2], "algorithm": "joint_bo",
            "decision_vector": "dwell times only (dimension N); power fixed at P~ = 1",
            "tracked_criterion_m": TRACKED_THRESHOLD_M,
            "weights": "approved set {1,3,5}, cycle (5,3,1)",
            "beta": 1e6,
        },
        "tracking_error_percentiles": {f"N={n}": percentile_stats[n] for n in percentile_stats},
        "scanning_time": {f"N={n}": {
            "mean_s": float(np.mean(curves[n]["scanning_per_seed_s"])),
            "min_s": float(np.min(curves[n]["scanning_per_seed_s"])),
            "max_s": float(np.max(curves[n]["scanning_per_seed_s"])),
            "per_seed_s": curves[n]["scanning_per_seed_s"]} for n in curves},
        "optimized_allocations": {f"N={n}": curves[n]["allocations"] for n in curves},
        "curve_data": {f"N={n}": {k: curves[n][k] for k in
                                  ("timestamps_s", "scanned_mean", "tracked_unique_mean",
                                   "tracked_instant_mean", "events_mean")} for n in curves},
    }
    (OUT_DIR / "numerical_data.json").write_text(json.dumps(numerical, indent=2) + "\n")

    summary = {
        "experiment_id": "example_dwell_only_joint_bo",
        "temporary_example": True,
        "not_a_research_milestone": True,
        "overall_status": "completed" if all_ok else "validation_failed",
        "parameters": numerical["parameters"],
        "fresh_runs": {f"N={n}": {
            "execution_status": result["execution_status"],
            "store_validation": result["store_validation"]["valid"],
            "reference_method": fresh_runs[0]["reference_method"],
            "reference_objective": next(r["reference_objective"] for r in fresh_runs
                                        if r["benchmark_id"] == f"radar_objective_n{n}"),
            "per_seed_final": [r["final_objective"] for r in fresh_runs
                               if r["benchmark_id"] == f"radar_objective_n{n}"],
            "per_seed_closure": [r["reference_objective"] / r["final_objective"] for r in fresh_runs
                                 if r["benchmark_id"] == f"radar_objective_n{n}"],
            "gp_fit_fallback_counts": [
                json.loads((OUT_DIR / "optimization" / "runs" / f"{run_id}.json").read_text()).get("gp_fit_fallback_count")
                for run_id in [e["run_id"] for e in manifest["runs"]
                               if e.get("benchmark_id") == f"radar_objective_n{n}"
                               and e.get("algorithm_id") == "joint_bo"]
            ],
        } for n in POPULATIONS_RUN},
        "reused_n4_source": "research_results/m8f_radar_objective (read-only)",
        "reused_n4_per_seed_final": [r["final_objective"] for r in reused],
        "validation": validation,
        "figures": files,
        "labels": ("conditional numerical demonstration; SNR0 synthetic-normalization-only; "
                   "beta reproduction value; scanned = allocated observations, NOT physical "
                   "detections (detection chain inactive, DR-06)"),
    }
    (OUT_DIR / "simulation_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (OUT_DIR / "execution_log.txt").write_text("\n".join(LOG_LINES) + "\n")
    log(f"[done] artifacts in {OUT_DIR}")
    return 0 if all_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
