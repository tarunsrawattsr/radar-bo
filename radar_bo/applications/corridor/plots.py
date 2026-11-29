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
