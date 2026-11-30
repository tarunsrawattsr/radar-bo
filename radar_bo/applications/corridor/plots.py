"""M8D: corridor demonstration figures (trajectory, estimation error, performance).

All figures are generated from the persisted numerical results, carry explicit
generic-synthetic/abstract labels, and never imply operational sensing
performance.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from radar_bo.experiments.framework.checkpointing import atomic_write_json

LABEL = "M8D corridor demonstration: planar synthetic simulation / abstract allocation (no radar claims)"


def plot_scenario_trajectories(scenario_result: dict, out_dir: Path) -> Path:
    """True UAV trajectories with the corridor rectangle (planar view)."""
    cfg = scenario_result["scenario_config"]
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.add_patch(plt.Rectangle(
        (-cfg["corridor_length_m"] / 2.0, cfg["corridor_y_offset_m"]),
        cfg["corridor_length_m"], cfg["corridor_width_m"],
        fill=False, edgecolor="k", linestyle="--", linewidth=1.2, label="corridor rectangle"))
    for uav in scenario_result["uavs"]:
        states = np.asarray(uav["true_state_history"], dtype=np.float64)
        ax.plot(states[:, 0], states[:, 1], linewidth=0.9, alpha=0.85, label=uav["uav_id"])
        ax.plot(states[0, 0], states[0, 1], "k^", markersize=5)
    ax.plot(0.0, 0.0, "k*", markersize=12, label="radar origin")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title(f"Simulated UAV trajectories (N = {cfg['num_uavs']}, "
                 f"duration = {cfg['duration_s']} s, dt = {cfg['time_step_s']} s)\n{LABEL}", fontsize=9)
    ax.legend(fontsize=7, ncol=2)
    ax.set_aspect("equal", adjustable="datalim")
    fig.tight_layout()
    path = out_dir / "corridor_trajectories.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_estimation_results(scenario_result: dict, estimation_result: dict, out_dir: Path) -> list[Path]:
    """True vs estimated trajectories + estimation errors + covariance traces."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    cfg = scenario_result["scenario_config"]
    t = np.asarray(estimation_result["timestamps_s"], dtype=np.float64)

    # 1) trajectories: true vs estimated for every UAV
    fig, ax = plt.subplots(figsize=(7, 6))
    for uav_s, uav_e in zip(scenario_result["uavs"], estimation_result["uavs"]):
        true = np.asarray(uav_s["true_state_history"], dtype=np.float64)
        est = np.asarray(uav_e["estimated_state_history"], dtype=np.float64)
        ax.plot(true[:, 0], true[:, 1], linewidth=1.0, alpha=0.9, label=f"{uav_s['uav_id']} true")
        ax.plot(est[:, 0], est[:, 1], linestyle="--", linewidth=0.9, alpha=0.8, label=f"{uav_s['uav_id']} EKF")
    ax.add_patch(plt.Rectangle(
        (-cfg["corridor_length_m"] / 2.0, cfg["corridor_y_offset_m"]),
        cfg["corridor_length_m"], cfg["corridor_width_m"],
        fill=False, edgecolor="k", linestyle=":", linewidth=1.0))
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title(f"True vs EKF-estimated trajectories (measurement-driven initialization)\n{LABEL}", fontsize=9)
    ax.legend(fontsize=6, ncol=2)
    ax.set_aspect("equal", adjustable="datalim")
    fig.tight_layout()
    p = out_dir / "estimation_trajectories.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    paths.append(p)

    # 2) estimation errors + covariance traces (population level)
    fig, axes = plt.subplots(3, 1, figsize=(7, 9), sharex=True)
    for uav_e in estimation_result["uavs"]:
        axes[0].plot(t, uav_e["position_error_m"], linewidth=0.9, alpha=0.8, label=uav_e["uav_id"])
        axes[1].plot(t, uav_e["velocity_error_mps"], linewidth=0.9, alpha=0.8, label=uav_e["uav_id"])
        axes[2].plot(t, uav_e["posterior_position_covariance_trace"], linewidth=0.9, alpha=0.8)
    axes[0].set_ylabel("position error (m)")
    axes[1].set_ylabel("velocity error (m/s)")
    axes[2].set_ylabel("posterior position-covariance trace (m$^2$)")
    axes[2].set_xlabel("simulation time (s)")
    axes[0].legend(fontsize=7, ncol=2)
    pos_stats = estimation_result["population_position_error_stats"]
    vel_stats = estimation_result["population_velocity_error_stats"]
    axes[0].set_title(
        f"Estimation errors and posterior covariance traces (population N = {estimation_result['num_uavs']})\n"
        f"position error mean {pos_stats.get('mean'):.2f} m, velocity error mean {vel_stats.get('mean'):.3f} m/s — {LABEL}",
        fontsize=8)
    fig.tight_layout()
    p = out_dir / "estimation_errors.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    paths.append(p)
    return paths


def plot_runtime_vs_population(per_size_results: list[dict], out_dir: Path) -> Path:
    """Measured mean wall-clock runtime per run vs population size, per method
    (assembled from persisted comparative statistics; never re-measured)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4.8))
    methods = sorted({m for entry in per_size_results for m in entry["per_method_mean_runtime_s"]})
    colors = plt.rcParams["axes.prop_cycle"].by_key().get("color", ["#1f77b4"])
    for mi, method in enumerate(methods):
        xs, ys, ns = [], [], []
        for entry in per_size_results:
            if method in entry["per_method_mean_runtime_s"]:
                xs.append(entry["num_tasks"])
                ys.append(entry["per_method_mean_runtime_s"][method])
                ns.append(entry["n_runs_per_method"].get(method, 0))
        if xs:
            color = colors[mi % len(colors)]
            ax.plot(xs, ys, marker="s", color=color, label=method)
            for x, y, n in zip(xs, ys, ns):
                ax.annotate(f"n={n}", (x, y), textcoords="offset points", xytext=(0, 5),
                            fontsize=6, color=color)
    ax.set_xlabel("population size N (abstract allocation tasks; optimization dimension 2N)")
    ax.set_ylabel("mean wall-clock runtime per run (seconds, measured)")
    ax.set_title(f"Computational runtime vs population size (equal budgets per size)\n{LABEL}", fontsize=9)
    ax.set_xticks(sorted({e["num_tasks"] for e in per_size_results}))
    ax.legend(fontsize=7)
    fig.tight_layout()
    path = out_dir / "runtime_vs_population.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_performance_vs_population(per_size_results: list[dict], out_dir: Path) -> Path:
    """Final-objective closure (final / reference) vs population size per method.

    ``per_size_results``: one dict per population size with
    ``{"num_tasks": N, "reference": float, "per_method_mean_final": {...},
    "n_runs_per_method": {...}}`` assembled from the persisted optimization
    summary (never from re-evaluation).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4.8))
    methods = sorted({m for entry in per_size_results for m in entry["per_method_mean_final"]})
    colors = plt.rcParams["axes.prop_cycle"].by_key().get("color", ["#1f77b4"])  # default cycle
    for mi, method in enumerate(methods):
        xs, ys, ns = [], [], []
        for entry in per_size_results:
            if method in entry["per_method_mean_final"]:
                xs.append(entry["num_tasks"])
                ys.append(entry["per_method_mean_final"][method] / entry["reference"])
                ns.append(entry["n_runs_per_method"].get(method, 0))
        if xs:
            color = colors[mi % len(colors)]
            ax.plot(xs, ys, marker="o", color=color, label=method)
            for x, y, n in zip(xs, ys, ns):
                ax.annotate(f"n={n}", (x, y), textcoords="offset points", xytext=(0, 5), fontsize=6, color=color)
    ax.set_xlabel("population size N (abstract allocation tasks; optimization dimension 2N)")
    ax.set_ylabel("mean final objective / reference (dimensionless)")
    ax.set_title(f"Abstract allocation performance vs population size (budget fixed per size)\n{LABEL}", fontsize=9)
    ax.axhline(1.0, color="k", linestyle="--", linewidth=1, label="reference (KKT, numerical_approximate)")
    ax.legend(fontsize=7)
    ax.set_xticks(sorted({e["num_tasks"] for e in per_size_results}))
    fig.tight_layout()
    path = out_dir / "performance_vs_population.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


# ---- M8F-M9: intended radar objective reporting figures ---------------------

def plot_tracking_error_cdf(per_method_errors: dict, out_dir: Path) -> Path:
    """Graph 1: empirical CDF of position tracking error per optimization method.

    ``per_method_errors`` maps method id -> pooled position-error samples (m).
    Missing-observation handling is documented in the figure note: skipped
    (dwell = 0) slots carry prediction-only estimates and are INCLUDED with
    their (larger) errors; the slot-0 initialization transient is EXCLUDED.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4.8))
    percentiles = {}
    for mi, (method, samples) in enumerate(sorted(per_method_errors.items())):
        values = np.sort(np.asarray(samples, dtype=np.float64))
        cdf = np.arange(1, values.size + 1) / values.size
        color = colors_for(mi)
        ax.plot(values, cdf, label=method, color=color)
        percentiles[method] = {
            "median_m": float(np.percentile(values, 50)),
            "p90_m": float(np.percentile(values, 90)),
            "p95_m": float(np.percentile(values, 95)),
            "n_samples": int(values.size),
        }
        ax.axvline(percentiles[method]["median_m"], color=color, linestyle=":", linewidth=0.8)
    ax.set_xscale("log")
    ax.set_xlabel("position tracking error (m, log scale)")
    ax.set_ylabel("empirical cumulative probability")
    ax.set_title("Tracking error CDF per optimization method (best allocation per seed, pooled)\n"
                 + LABEL, fontsize=9)
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path = out_dir / "tracking_error_cdf.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    atomic_write_json(out_dir / "tracking_error_percentiles.json", percentiles)
    return path


def colors_for(index: int) -> str:
    cycle = plt.rcParams["axes.prop_cycle"].by_key().get("color", ["#1f77b4"])
    return cycle[index % len(cycle)]


def plot_scanning_time_vs_population(per_size_results: list[dict], out_dir: Path,
                                       suffix: str = "") -> Path:
    """Graph 2: mean remaining scanning time per slot (Eq. (24), s) vs number of
    UAVs, per method, with cross-seed min-max bands; the mean total dwell
    (tracking time per slot) is overlaid dashed. Optimization COMPUTE time is
    never on this axis (it is reported in the runtime figures separately)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4.8))
    methods = sorted({m for e in per_size_results for m in e["per_method_scanning_s"]})
    for mi, method in enumerate(methods):
        xs, means, lows, highs, track = [], [], [], [], []
        for e in sorted(per_size_results, key=lambda v: v["num_uavs"]):
            stats = e["per_method_scanning_s"].get(method)
            if stats:
                xs.append(e["num_uavs"])
                means.append(stats["mean"]); lows.append(stats["min"]); highs.append(stats["max"])
                track.append(e["per_method_tracking_s"].get(method, {}).get("mean"))
        color = colors_for(mi)
        ax.plot(xs, means, marker="o", color=color, label=f"{method} (scanning)")
        ax.fill_between(xs, lows, highs, color=color, alpha=0.15)
        if any(t is not None for t in track):
            ax.plot(xs, track, linestyle="--", color=color, alpha=0.7,
                    label=f"{method} (tracking dwell)")
    ax.set_xlabel("number of UAVs")
    ax.set_ylabel("time per slot (s)")
    ax.set_title("Scanning time vs number of UAVs (mean per slot, Eq. (24); band = seed min-max;\n"
                 "dashed = tracking dwell time; optimization compute time reported separately)\n" + LABEL, fontsize=9)
    ax.legend(fontsize=6)
    ax.set_xticks(sorted({e["num_uavs"] for e in per_size_results}))
    fig.tight_layout()
    path = out_dir / f"scanning_time_vs_population{suffix}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_uavs_scanned_tracked_vs_time(time_s: list[float], per_method: dict, out_dir: Path,
                                       suffix: str = "") -> Path:
    """Graph 3: number of UAVs successfully scanned / tracked vs cumulative
    simulated time. Two panels: scanning (dwell-allocated UAVs per slot) and
    tracking (error <= documented threshold). Unique-UAV counts (first time
    each UAV meets the criterion; saturating) are plotted against cumulative
    observation events (repeated observations counted as events, clearly
    labeled) so repeated observations are never read as new detections."""
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for mi, (method, series) in enumerate(sorted(per_method.items())):
        color = colors_for(mi)
        axes[0].plot(time_s, series["scanned_mean"], color=color, marker=".", label=method)
        axes[1].plot(time_s, series["tracked_unique_mean"], color=color, marker=".", label=f"{method} (unique)")
        axes[1].plot(time_s, series["tracked_instant_mean"], color=color, linestyle=":", alpha=0.7)
    axes[0].set_title("Successfully scanned UAVs per slot\n(dwell > 0; conditional: detection chain inactive)", fontsize=8)
    axes[1].set_title("Successfully tracked UAVs\n(solid = unique cumulative; dotted = instant count)", fontsize=8)
    for ax in axes:
        ax.set_xlabel("cumulative simulated time (s)")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("number of UAVs")
    axes[0].legend(fontsize=6)
    fig.suptitle("UAVs scanned / tracked vs total simulation time (mean across optimization seeds)\n" + LABEL, fontsize=9)
    fig.tight_layout()
    path = out_dir / f"uavs_scanned_tracked_vs_time{suffix}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_utility_vs_time(time_s: list[float], per_method: dict, out_dir: Path,
                         suffix: str = "") -> Path:
    """Supplementary: per-slot total utility U_t (Eq. (23)) vs simulation time
    per method (best allocation per seed, mean across seeds)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4.8))
    for mi, (method, series) in enumerate(sorted(per_method.items())):
        ax.plot(time_s, series["utility_mean"], color=colors_for(mi), marker=".", label=method)
    ax.set_xlabel("cumulative simulated time (s)")
    ax.set_ylabel("per-slot utility U_t (Eq. (23))")
    ax.set_title("Objective utility vs simulation time (best allocation per seed, mean)\n" + LABEL, fontsize=9)
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path = out_dir / f"utility_vs_time{suffix}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_utility_contributions(per_method_contributions: dict, out_dir: Path,
                               suffix: str = "") -> Path:
    """Supplementary: tracking-term vs scanning-term (beta*Gamma) contribution
    to the total utility per method (mean over slots and seeds)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    methods = sorted(per_method_contributions)
    tracking = [per_method_contributions[m]["tracking_term_mean"] for m in methods]
    scanning = [per_method_contributions[m]["scanning_term_mean"] for m in methods]
    xs = np.arange(len(methods))
    fig, ax = plt.subplots(figsize=(7, 4.8))
    ax.bar(xs - 0.2, tracking, width=0.4, label="tracking term (-sum w_n c^n)")
    ax.bar(xs + 0.2, scanning, width=0.4, label="scanning term (beta * Gamma)")
    ax.set_xticks(xs)
    ax.set_xticklabels(methods, fontsize=7)
    ax.set_ylabel("mean contribution per slot (utility units)")
    ax.set_title("Tracking vs scanning contributions to total utility (Eq. (23) terms)\n" + LABEL, fontsize=9)
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    path = out_dir / f"utility_contributions{suffix}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_allocation_distributions(allocation_samples: dict[str, dict], out_dir: Path,
                                  suffix: str = "") -> Path:
    """M10 supplementary graph: allocation-variable distributions at the final
    incumbents. One figure per population/family: one panel per resource type
    (dwell times in seconds; transmission powers in dimensionless P~ units),
    one box per method across seeds and UAVs. Shows HOW each architecture
    distributes each resource, complementing the objective-based graphs."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from radar_bo.applications.corridor.plots import colors_for
    methods = sorted(allocation_samples.keys())
    colors = {m: colors_for(i) for i, m in enumerate(methods)}
    resources = [("dwell", "Dwell time per UAV [s]"),
                 ("power", "Transmission power per UAV [dimensionless P~ = Pt/P_ref]")]
    available = [(key, label) for key, label in resources
                 if any(allocation_samples[m].get(key) for m in methods)]
    fig, axes = plt.subplots(1, len(available), figsize=(5.2 * len(available), 3.8), squeeze=False)
    for ax, (key, label) in zip(axes[0], available):
        data = [allocation_samples[m].get(key) or [0.0] for m in methods]
        boxes = ax.boxplot(data, tick_labels=methods, patch_artist=True, showmeans=True)
        for patch, m in zip(boxes["boxes"], methods):
            patch.set_facecolor(colors[m])
            patch.set_alpha(0.6)
        ax.set_ylabel(label, fontsize=8)
        ax.tick_params(axis="x", labelsize=7, rotation=20)
        ax.tick_params(axis="y", labelsize=7)
        ax.grid(axis="y", alpha=0.3)
    fig.suptitle("Allocation-variable distributions at final incumbents "
                 "(all seeds and UAVs pooled)", fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    path = out_dir / f"allocation_distributions{suffix}.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path
