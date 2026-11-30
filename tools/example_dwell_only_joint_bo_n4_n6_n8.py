"""Temporary EXAMPLE simulation (revised): dwell-time-only Joint Bayesian
Optimization for N = 4, 6, 8 UAVs with SIMPLIFIED figures.

NOT a research milestone and NOT a change to the research formulation:
- the decision vector for THIS example is a = [tau_1..tau_N] (dimension N);
  transmission power stays fixed at the reference operating condition — the
  main M10 dwell+power (2N) decision vector is untouched;
- Joint BO is the only optimization algorithm; no Alternating/Pairwise/RS;
- ALL three populations reuse the M8F-M9 registered dwell-only Joint BO
  records READ-ONLY (identical configuration: budget 40 = 8 design + 32 BO,
  seeds 0-2, duration 100 s, T0 = 2.5 s, scenario seed 2026). No optimization
  run is executed by this driver; record compatibility is verified first
  (structure, budget, action set, reference identity, objective re-evaluation);
- objective (Eq. 23), EKF, motion model, measurement model, SNR formulation
  and constraints are the existing registered ones, unchanged;
- figures are simplified per the revised spec: Graph 1 = three plain CDF
  curves (no percentile/threshold reference lines), Graph 2 = one Joint BO
  curve with markers (no min-max shading), Graph 3 = three scanned-UAV curves
  only (single axis, no tracked/events curves).

Outputs (research_results/example_dwell_only_joint_bo_n4_n6_n8/):
  tracking_error_cdf.png/.pdf, scanning_time_vs_population.png/.pdf,
  uavs_scanned_vs_time.png/.pdf, numerical_data.json, simulation_summary.json,
  config.json, execution_log.txt, README.md.

The previous N = 4/10/15 example results are preserved untouched.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO), str(REPO / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Reuse the previous example's infrastructure (module import has no side
# effects beyond its constants; its main() only runs under __main__).
import example_dwell_only_joint_bo as base  # noqa: E402
from example_dwell_only_joint_bo import (  # noqa: E402
    ExampleDwellOnlyProblem,
    OVERRIDES,
    collect_curve_data,
)

from radar_bo.applications.corridor.radar_objective import (  # noqa: E402
    PAPER_DWELL_ACTION_SET,
    CorridorDwellPowerObjective,
    DwellPowerObjectiveConfig,
    RadarObjectiveConfig,
    radar_benchmark_id,
)
from radar_bo.experiments.framework.experiment_config import (  # noqa: E402
    ExperimentConfig,
)

OUT_DIR = REPO / "research_results" / "example_dwell_only_joint_bo_n4_n6_n8"
PREV_DIR = REPO / "research_results" / "example_dwell_only_joint_bo"
M8F_STORE = REPO / "research_results" / "m8f_radar_objective" / "radar_optimization" / "shared"
CONFIG_PATH = REPO / "configs" / "example_dwell_only_joint_bo_n4_n6_n8.json"
POPULATIONS = (4, 6, 8)
LINESTYLES = {4: "-", 6: "--", 8: ":"}

LOG_LINES: list[str] = []


def log(message: str = "") -> None:
    print(message, flush=True)
    LOG_LINES.append(message)


# ---------------------------------------------------------------------------
# Read-only reuse of the M8F-M9 registered Joint BO records (with verification)
# ---------------------------------------------------------------------------

def load_and_verify_reused_records() -> tuple[dict[int, list[dict]], dict]:
    """Load the M8F-M9 dwell-only Joint BO records for N = 4, 6, 8 READ-ONLY
    and verify their compatibility with the specified configuration:
    algorithm/architecture, dimension N, budget 40 (8 + 32), initial design 8,
    seeds 0-2, stopping reason, single joint block over dwell variables,
    dwell-action-set membership, hard time budget, reference identity against
    the current registered scenario, and objective re-evaluation of the final
    incumbent. Raises AssertionError on any incompatibility."""
    manifest = json.loads((M8F_STORE / "manifest.json").read_text())
    runs_by_n: dict[int, list[dict]] = {}
    verification: dict = {
        "source_store": str(M8F_STORE.relative_to(REPO)),
        "mode": "read-only reuse; zero optimization runs executed by this example",
        "compatible_configuration": {
            "evaluation_budget": 40, "initial_design_size": 8, "seeds": [0, 1, 2],
            "duration_s": 100.0, "time_step_s": 2.5, "scenario_seed": 2026,
            "algorithm": "joint_bo", "decision_vector": "dwell times only (dimension N)",
        },
        "populations": {},
        "all_checks_passed": True,
    }
    for n in POPULATIONS:
        bid = radar_benchmark_id(n)
        entries = sorted(
            (r for r in manifest["runs"]
             if r.get("benchmark_id") == bid
             and r.get("algorithm_id") == "joint_bo"
             and r.get("status") == "completed"),
            key=lambda r: r.get("seed", -1))
        seeds = [e.get("seed") for e in entries]
        assert seeds == [0, 1, 2], f"N={n}: expected seeds [0,1,2], got {seeds}"

        problem = ExampleDwellOnlyProblem(RadarObjectiveConfig(num_uavs=n, **OVERRIDES))
        ref_value = problem.reference_solution().objective_value
        pop_checks: dict = {"seeds": seeds, "records": []}

        for entry in entries:
            record = json.loads((M8F_STORE / "runs" / f"{entry['run_id']}.json").read_text())
            # -- algorithm / architecture / dimension --------------------------
            assert record["algorithm_id"] == "joint_bo"
            assert record["architecture"] == "joint"
            assert record["dimension"] == n
            bcd = record["block_cycle_diagnostics"]
            assert bcd["search_strategy"] == "joint"
            blocks = bcd["variable_blocks"]
            assert len(blocks) == 1 and blocks[0]["active_indices"] == list(range(n))
            assert all(name.endswith("_dwell_s") for name in blocks[0]["variable_names"])
            # -- budget accounting --------------------------------------------
            ec = record["evaluation_counts"]
            assert record["hyperparameters"]["evaluation_budget"] == 40
            assert ec["n_initial_evaluations"] == 8 and ec["n_bo_evaluations"] == 32
            assert record["stopping_reason"] == "evaluation_budget_exhausted"
            assert record["failures"] == []
            assert len(record["initial_design"]) == 8
            # -- dwell representation + hard time budget -----------------------
            x = np.asarray(record["final_incumbent_config"], dtype=np.float64)
            assert x.shape == (n,)
            assert all(any(abs(v - a) <= 1e-12 for a in PAPER_DWELL_ACTION_SET) for v in x)
            assert problem.constraint_violation(x) <= 1e-12, "incumbent violates the budget"
            # -- scenario identity: reference must match bit-for-bit -----------
            assert abs(record["reference_objective"] - ref_value) <= 1e-12 * max(1.0, abs(ref_value)), \
                f"N={n} seed {record['seed']}: reference mismatch (scenario/config drift)"
            # -- objective identity: final incumbent re-evaluates --------------
            reval = float(problem.objective(x))
            assert abs(reval - record["final_objective"]) <= 1e-9 * max(1.0, abs(record["final_objective"])), \
                f"N={n} seed {record['seed']}: final objective re-evaluation mismatch"
            pop_checks["records"].append({
                "seed": record["seed"],
                "run_id": record["run_id"],
                "budget_40_8plus32": True,
                "single_joint_block_dim_n": True,
                "dwell_action_set_and_budget_ok": True,
                "reference_matches_registered_scenario": True,
                "final_objective_reevaluated": reval,
                "gp_fit_fallback_count": record.get("gp_fit_fallback_count"),
            })
            runs_by_n.setdefault(n, []).append({
                "seed": record["seed"],
                "benchmark_id": record["benchmark_id"],
                "config": [float(v) for v in record["final_incumbent_config"]],
                "final_objective": float(record["final_objective"]),
                "reference_objective": float(record["reference_objective"]),
                "reference_method": record.get("reference_method"),
                "source": "M8F-M9 registered records (read-only reuse)",
            })
        verification["populations"][f"N={n}"] = pop_checks
    return runs_by_n, verification


# ---------------------------------------------------------------------------
# Simplified figures (revised plotting requirements)
# ---------------------------------------------------------------------------

def make_figures(curves: dict[int, dict]) -> tuple[dict[str, list[str]], dict, dict]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
        "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
        "axes.grid": True, "grid.alpha": 0.3, "figure.dpi": 110,
        "figure.facecolor": "white", "axes.facecolor": "white",
    })
    populations = sorted(curves)
    colors = {n: c for n, c in zip(populations, plt.rcParams["axes.prop_cycle"].by_key()["color"])}
    written: dict[str, list[str]] = {}
    fig_stats: dict = {}

    def save(fig, name: str) -> list[str]:
        paths = []
        for ext in ("png", "pdf"):
            path = OUT_DIR / f"{name}.{ext}"
            fig.savefig(path, dpi=300, bbox_inches="tight")
            paths.append(path.name)
        plt.close(fig)
        return paths

    # ---- Graph 1: three plain CDF curves (no reference lines/annotations) ---
    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    percentile_stats: dict = {}
    for n in populations:
        samples = np.asarray(curves[n]["error_samples"], dtype=float)
        samples = samples[samples > 0]
        sorted_x = np.sort(samples)
        ecdf = np.arange(1, sorted_x.size + 1) / sorted_x.size
        med, p90, p95 = np.percentile(samples, [50, 90, 95])
        percentile_stats[n] = {"median_m": float(med), "p90_m": float(p90),
                               "p95_m": float(p95), "n_samples": int(samples.size)}
        ax.plot(sorted_x, ecdf, color=colors[n], ls=LINESTYLES[n], lw=1.6, label=f"N={n}")
    ax.set_xscale("log")
    ax.set_xlabel("Tracking position error [m]")
    ax.set_ylabel("Empirical cumulative probability")
    ax.set_title("Tracking-error CDF — dwell-only Joint BO incumbents\n"
                 "(slot-0 initialization transient excluded)")
    leg1 = ax.legend(loc="lower right", frameon=True)
    ax.grid(True, which="both", alpha=0.3)
    fig_stats["graph1"] = {
        "n_plotted_lines": len(ax.get_lines()),
        "legend_entries": [t.get_text() for t in leg1.get_texts()],
        "n_axes": len(fig.axes),
    }
    written["tracking_error_cdf"] = save(fig, "tracking_error_cdf")

    # ---- Graph 2: single Joint BO curve with markers (no shading) -----------
    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    ns = populations
    means = [float(np.mean(curves[n]["scanning_per_seed_s"])) for n in ns]
    ax.plot(ns, means, marker="o", ms=6, color="#1f77b4", lw=1.6, label="Joint BO")
    ax.set_xlabel("Number of UAVs")
    ax.set_ylabel("Mean scanning time per slot [s]")
    ax.set_title("Scanning time vs UAV population — dwell-only Joint BO\n"
                 "(Eq. (24) remaining scanning time per slot; NOT BO compute time)")
    ax.set_xticks(ns)
    leg2 = ax.legend(loc="best", frameon=True)
    fig_stats["graph2"] = {
        "n_plotted_lines": len(ax.get_lines()),
        "n_shaded_collections": len(ax.collections),
        "legend_entries": [t.get_text() for t in leg2.get_texts()],
        "n_axes": len(fig.axes),
        "means_s": dict(zip(map(str, ns), means)),
    }
    written["scanning_time_vs_population"] = save(fig, "scanning_time_vs_population")

    # ---- Graph 3: scanned (allocated-observation) UAVs only -----------------
    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    n_timestamps = None
    for n in populations:
        t = curves[n]["timestamps_s"]
        n_timestamps = len(t)
        ax.plot(t, curves[n]["scanned_mean"], color=colors[n], ls=LINESTYLES[n],
                lw=1.6, label=f"N={n} scanned (allocated observations)")
    ax.set_xlabel("Total elapsed simulation time [s]")
    ax.set_ylabel("Number of UAVs (allocated observations)")
    g3_title = ("Scanned UAVs vs simulation time — dwell-only Joint BO\n"
                "scanned = UAVs allocated nonzero dwell (NOT physical detections; "
                "detection chain INACTIVE, DR-06)")
    ax.set_title(g3_title)
    ax.set_xlim(0, 100.0)
    ax.set_ylim(0, max(populations) + 1.0)
    ax.set_xticks([0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
    leg3 = ax.legend(loc="lower right", frameon=True)
    ts = np.asarray(curves[populations[0]]["timestamps_s"], dtype=float)
    fig_stats["graph3"] = {
        "n_plotted_lines": len(ax.get_lines()),
        "n_axes_in_figure": len(fig.axes),
        "legend_entries": [t.get_text() for t in leg3.get_texts()],
        "n_timestamps": n_timestamps,
        "t_start_s": float(ts[0]), "t_end_s": float(ts[-1]),
        "uniform_spacing_s": float(np.diff(ts).max()) if ts.size > 1 else None,
        "title": g3_title,
    }
    written["uavs_scanned_vs_time"] = save(fig, "uavs_scanned_vs_time")

    return written, percentile_stats, fig_stats


# ---------------------------------------------------------------------------
# Validation (spec section 9)
# ---------------------------------------------------------------------------

def build_validation(runs_by_n: dict[int, list[dict]], verification: dict,
                     curves: dict[int, dict], files: dict[str, list[str]],
                     fig_stats: dict) -> dict[str, bool]:
    v: dict[str, bool] = {}
    v["populations_exactly_4_6_8"] = sorted(runs_by_n) == [4, 6, 8]
    v["only_dwell_times_optimized"] = all(
        len(r["config"]) == n for n, runs in runs_by_n.items() for r in runs) and all(
        rec["single_joint_block_dim_n"]
        for pop in verification["populations"].values() for rec in pop["records"])
    # The loader asserts algorithm_id == joint_bo / architecture == joint on
    # every record read and requires exactly seeds 0-2 per population, so a
    # completed load with 3 records per population proves Joint BO only.
    v["joint_bo_only"] = bool(
        verification["all_checks_passed"]
        and all(len(runs_by_n[n]) == 3 and sorted(r["seed"] for r in runs_by_n[n]) == [0, 1, 2]
                for n in runs_by_n))
    v["time_budget_respected_by_all_incumbents"] = all(
        rec["dwell_action_set_and_budget_ok"]
        for pop in verification["populations"].values() for rec in pop["records"])
    v["graphs_from_stored_results"] = all(
        (OUT_DIR / f"{base_name}.{ext}").exists()
        for base_name in files for ext in ("png", "pdf"))
    g1, g2, g3 = fig_stats["graph1"], fig_stats["graph2"], fig_stats["graph3"]
    v["graph1_three_cdf_curves_without_percentile_lines"] = bool(
        g1["n_plotted_lines"] == 3
        and g1["legend_entries"] == ["N=4", "N=6", "N=8"]
        and g1["n_axes"] == 1)
    v["graph2_single_curve_without_shading"] = bool(
        g2["n_plotted_lines"] == 1
        and g2["n_shaded_collections"] == 0
        and g2["legend_entries"] == ["Joint BO"]
        and g2["n_axes"] == 1)
    v["graph3_three_scanned_curves"] = bool(
        g3["n_plotted_lines"] == 3
        and g3["n_axes_in_figure"] == 1
        and len(g3["legend_entries"]) == 3
        and all("allocated" in e for e in g3["legend_entries"]))
    v["graph3_covers_complete_simulation_duration"] = bool(
        g3["n_timestamps"] == 41
        and abs(g3["t_start_s"] - 0.0) < 1e-9
        and abs(g3["t_end_s"] - 100.0) < 1e-9
        and abs((g3["uniform_spacing_s"] or -1) - 2.5) < 1e-9)
    v["no_unsupported_physical_detection_claims"] = bool(
        "NOT physical detections" in g3["title"] and "DR-06" in g3["title"])
    probe = CorridorDwellPowerObjective(DwellPowerObjectiveConfig(num_uavs=4, duration_s=40.0))
    v["m10_architecture_unchanged"] = probe.dimension == 8
    prev_figures = [PREV_DIR / f"{b}.{e}" for b in
                    ("tracking_error_cdf", "scanning_time_vs_population",
                     "uavs_scanned_tracked_vs_time_combined") for e in ("png", "pdf")]
    prev_docs = [PREV_DIR / d for d in
                 ("README.md", "numerical_data.json", "simulation_summary.json",
                  "config.json", "execution_log.txt")]
    prev_store_runs = list((PREV_DIR / "optimization" / "runs").glob("*.json"))
    m8f_runs = list((M8F_STORE / "runs").glob("*.json"))
    m10 = REPO / "research_results" / "m10_dw_power" / "radar_dw_power"
    m10_counts = {s: len(list((m10 / s / "runs").glob("*.json")))
                  for s in ("shared", "independent", "baseline_dwell_only")}
    v["previous_results_intact"] = bool(
        all(p.exists() for p in prev_figures + prev_docs)
        and len(prev_store_runs) == 6
        and len(m8f_runs) == 39
        and m10_counts == {"shared": 39, "independent": 9, "baseline_dwell_only": 12})
    return v


# ---------------------------------------------------------------------------

def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    config = ExperimentConfig.model_validate_json(CONFIG_PATH.read_text())
    (OUT_DIR / "config.json").write_text(config.model_dump_json(indent=2) + "\n")

    log("=== Temporary example simulation (revised): dwell-only Joint BO, "
        "N = 4/6/8, simplified figures ===")
    log(f"[config] {CONFIG_PATH.name}: benchmarks={config.benchmark_ids} "
        f"algorithms={config.algorithm_ids} seeds={config.seeds} "
        f"budget={config.stopping.evaluation_budget} "
        f"design={config.initial_design.mode}/{config.initial_design.size}")
    log("scenario: duration 100 s, T0 2.5 s (41 recorded timestamps), "
        "scenario seed 2026, dwell action set {0.1..1.0} s, budget 2.5 s/slot")
    log("scope: Joint BO ONLY; decision vector = dwell times only (dimension N); "
        "transmission power fixed at the reference condition (M10 2N vector untouched)")

    # ---- 1. read-only reuse + compatibility verification --------------------
    runs_by_n, verification = load_and_verify_reused_records()
    for n in POPULATIONS:
        log(f"[reuse] N={n}: {len(runs_by_n[n])} Joint BO records loaded read-only "
            f"from the M8F-M9 store (seeds 0-2); compatibility checks passed "
            f"(budget 40=8+32, joint block dim {n}, action set + budget ok, "
            f"reference + objective re-evaluation identical)")
    log("[verify] zero optimization runs executed by this example (all records reused)")

    # ---- 2. curve data from stored configurations ---------------------------
    curves = collect_curve_data(runs_by_n)

    # ---- 3. simplified figures ----------------------------------------------
    files, percentile_stats, fig_stats = make_figures(curves)
    for name, paths in files.items():
        log(f"[figure] {name}: {paths}")

    # ---- 4. validation (spec section 9) -------------------------------------
    validation = build_validation(runs_by_n, verification, curves, files, fig_stats)
    for name, ok in validation.items():
        log(f"[validate] {name}: {ok}")
    all_ok = all(validation.values())

    # ---- 5. numerical data + summary ----------------------------------------
    numerical = {
        "scope": ("TEMPORARY EXAMPLE SIMULATION - conditional numerical demonstration; "
                  "physical scanning chain INACTIVE (DR-06); no physical radar claims; "
                  "scanned = allocated observations (dwell > 0), not physical detections"),
        "parameters": {
            "populations": list(POPULATIONS), "duration_s": 100.0, "time_step_s": 2.5,
            "recorded_timestamps": 41, "scenario_seed": 2026,
            "evaluation_budget": 40, "initial_design_size": 8,
            "seeds": [0, 1, 2], "algorithm": "joint_bo",
            "decision_vector": "dwell times only (dimension N); power fixed at P~ = 1",
            "dwell_action_set_s": list(PAPER_DWELL_ACTION_SET),
            "dwell_budget_per_slot_s": 2.5,
            "tracked_criterion_m": base.TRACKED_THRESHOLD_M,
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
        "curve_data": {f"N={n}": {
            "timestamps_s": curves[n]["timestamps_s"],
            "scanned_mean": curves[n]["scanned_mean"]} for n in curves},
        "reuse_verification": verification,
    }
    (OUT_DIR / "numerical_data.json").write_text(json.dumps(numerical, indent=2) + "\n")

    summary = {
        "experiment_id": "example_dwell_only_joint_bo_n4_n6_n8",
        "temporary_example": True,
        "not_a_research_milestone": True,
        "overall_status": "completed" if all_ok else "validation_failed",
        "parameters": numerical["parameters"],
        "reused_records": {f"N={n}": {
            "source": "research_results/m8f_radar_objective/radar_optimization/shared (read-only)",
            "n_records": len(runs_by_n[n]),
            "seeds": [r["seed"] for r in runs_by_n[n]],
            "reference_objective": runs_by_n[n][0]["reference_objective"],
            "reference_method": runs_by_n[n][0]["reference_method"],
            "per_seed_final": [r["final_objective"] for r in runs_by_n[n]],
            "per_seed_closure_final_over_reference":
                [r["final_objective"] / r["reference_objective"] for r in runs_by_n[n]],
            "gp_fit_fallback_counts":
                [rec["gp_fit_fallback_count"] for rec in verification["populations"][f"N={n}"]["records"]],
        } for n in POPULATIONS},
        "freshly_executed_runs": [],
        "reuse_verification": verification,
        "validation": validation,
        "figures": files,
        "figure_stats": fig_stats,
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
