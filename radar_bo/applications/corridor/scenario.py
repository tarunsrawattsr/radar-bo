"""M8D: configurable civilian UAV corridor scenario (planar simulation).

Reuses the EXISTING planar constant-velocity motion model (Eqs. (1)-(3)) and
the 4-D state representation ``[x, y, vx, vy]`` (m, m/s). Corridor GEOMETRY
values are taken from the provenance register's paper-recorded corridor
literature (Benzaghta 2023 / Karimi 2023+2025 / Rawat 2026); settings that are
NOT recorded in any accepted source are explicitly labeled
``proposed_scenario_setting`` (they require approval and are never presented
as paper values or physically calibrated quantities).

Ground-truth states live here; the estimator never receives them
(ground-truth isolation is structural: :meth:`CorridorScenario.simulate`
returns truth only, and estimation consumes observations generated elsewhere).
"""

from __future__ import annotations

import numpy as np
from pydantic import Field, model_validator

from radar_bo.config.base import StrictModel
from radar_bo.environment.motion_model import ConstantVelocityMotionModel
from radar_bo.environment.target_state import TargetState

# Corridor-literature parameters RECORDED in the provenance register
# (paper-reported; register snapshot provenance_register.json):
PAPER_RECORDED_GEOMETRY = {
    "corridor_length_m": {
        "value": 750.0,
        "category": "paper_reported",
        "source": "paper_karimi_2023 + paper_karimi_2025 (comm_scenario_k23/k25.case_study_geometry.ground_extent_m = 750)",
    },
    "corridor_width_m": {
        "value": 500.0,
        "category": "paper_reported_mapping",
        "source": "paper_benzaghta_2023 ISD = 500 m mapped to the planar cross-track extent (axis mapping itself is a proposed scenario setting)",
    },
    "corridor_altitudes_m": {
        "value": [150.0, 120.0],
        "category": "paper_reported",
        "source": "paper_benzaghta_2023 / paper_karimi_2023 corridor heights (recorded as scenario metadata; NOT simulated - planar 2D representation preserved)",
    },
    "reference_uav_population": {
        "value": [5, 10, 50],
        "category": "paper_reported",
        "source": "Rawat 2026 corridor UAV counts (5, 10) and Benzaghta 2023 uav_per_corridor (50); the simulated N is externally configurable",
    },
}
PROPOSED_DEFAULTS = {
    "duration_s": "simulation duration",
    "time_step_s": "discrete simulation time step",
    "speed_range_mps": "UAV speed range (along-track)",
    "cross_track_speed_range_mps": "cross-track velocity perturbation range",
    "corridor_y_offset_m": "cross-track corridor offset from the radar origin",
    "seed": "demonstration scenario seed",
    "initial_position_distribution": "uniform over the corridor rectangle (proposal)",
    "initial_heading_model": "equally likely +/- along-track direction (proposal)",
}


class CorridorScenarioConfig(StrictModel):
    """Externally configurable N-UAV corridor scenario definition."""

    num_uavs: int = Field(default=5, ge=1, description="UAV population N (externally configurable).")
    corridor_length_m: float = Field(default=750.0, gt=0.0, description="Along-track corridor extent (paper-recorded ground extent).")
    corridor_width_m: float = Field(default=500.0, gt=0.0, description="Cross-track corridor extent (paper-recorded ISD mapping).")
    corridor_y_offset_m: float = Field(default=250.0, gt=0.0, description="Cross-track offset of the corridor's lower edge from the radar at the origin (proposed setting; keeps measurement geometry well conditioned).")
    corridor_altitudes_m: list[float] = Field(default_factory=lambda: [150.0, 120.0], description="Paper-recorded corridor altitudes: scenario METADATA only (planar 2D simulation).")
    duration_s: float = Field(default=100.0, gt=0.0, description="Simulated duration (proposed scenario setting).")
    time_step_s: float = Field(default=1.0, gt=0.0, description="Discrete simulation time step (proposed scenario setting).")
    speed_range_mps: tuple[float, float] = Field(default=(5.0, 15.0), description="Along-track speed range (proposed scenario setting; not recorded in any accepted source).")
    cross_track_speed_range_mps: tuple[float, float] = Field(default=(-1.0, 1.0), description="Cross-track velocity perturbation range (proposed scenario setting).")
    seed: int = Field(default=2026, ge=0, description="Scenario random seed (independently recorded; per-UAV streams derived from it).")

    @model_validator(mode="after")
    def _validate_ranges(self) -> "CorridorScenarioConfig":
        lo, hi = self.speed_range_mps
        if not (np.isfinite(lo) and np.isfinite(hi) and 0.0 < lo <= hi):
            raise ValueError(f"speed_range_mps must satisfy 0 < min <= max; got {self.speed_range_mps!r}.")
        clo, chi = self.cross_track_speed_range_mps
        if not (np.isfinite(clo) and np.isfinite(chi) and clo <= chi):
            raise ValueError(f"cross_track_speed_range_mps must be finite with min <= max; got {self.cross_track_speed_range_mps!r}.")
        if not all(np.isfinite(a) and a > 0.0 for a in self.corridor_altitudes_m):
            raise ValueError(f"corridor_altitudes_m must be positive; got {self.corridor_altitudes_m!r}.")
        if self.time_step_s > self.duration_s:
            raise ValueError(f"time_step_s ({self.time_step_s}) must not exceed duration_s ({self.duration_s}).")
        return self

    def provenance_labels(self) -> dict:
        """Explicit parameter-category labels (instruction section 5)."""
        labels = {name: dict(spec) for name, spec in PAPER_RECORDED_GEOMETRY.items()}
        labels["corridor_y_offset_m"] = {"value": self.corridor_y_offset_m, "category": "proposed_scenario_setting",
                                         "source": "axis-mapping choice; requires approval"}
        for name in ("duration_s", "time_step_s", "speed_range_mps", "cross_track_speed_range_mps", "seed"):
            labels[name] = {"value": getattr(self, name), "category": "proposed_scenario_setting",
                            "source": f"{PROPOSED_DEFAULTS[name]}; not recorded in any accepted source; requires approval"}
        labels["motion_model"] = {"value": "planar constant-velocity, Eqs. (1)-(3) (existing component)",
                                  "category": "paper_reported", "source": "Lu et al. ICC 2024 (workspace PDF-verified)"}
        labels["spatial_representation"] = {"value": "2D planar (x, y); 4-D state [x, y, vx, vy]",
                                            "category": "established_model_decision", "source": "M1-M8 accepted planar representation"}
        return labels


class CorridorScenario:
    """N-UAV corridor scenario generator over the EXISTING planar CV model.

    Per-UAV random streams are derived from the single recorded scenario seed
    (``default_rng([seed, uav_index])``) and reported with the results, so the
    scenario is reproducible and the streams are independently identified.
    """

    def __init__(self, config: CorridorScenarioConfig, tracking_config) -> None:
        self.config = config
        # Paper-reported maneuverability noise through the EXISTING resolver.
        self.motion = ConstantVelocityMotionModel.from_config(tracking_config)

    def _initial_state(self, uav_index: int) -> TargetState:
        c = self.config
        rng = np.random.default_rng([c.seed, uav_index])
        x = float(rng.uniform(-c.corridor_length_m / 2.0, c.corridor_length_m / 2.0))
        y = float(rng.uniform(c.corridor_y_offset_m, c.corridor_y_offset_m + c.corridor_width_m))
        speed = float(rng.uniform(c.speed_range_mps[0], c.speed_range_mps[1]))
        direction = 1.0 if rng.integers(0, 2) == 0 else -1.0  # equally likely +/- along-track
        cross = float(rng.uniform(c.cross_track_speed_range_mps[0], c.cross_track_speed_range_mps[1]))
        return TargetState(
            vector=np.array([x, y, direction * speed, cross], dtype=np.float64),
            target_id=f"uav_{uav_index}",
        )

    def simulate(self) -> dict:
        """Propagate all N UAVs with the existing stochastic CV model.

        Returns ground truth ONLY. With constant-velocity dynamics UAVs may
        leave the corridor rectangle at late times (no maneuver model is
        introduced); this is a recorded property of the scenario, not a bug.
        """
        c = self.config
        n_steps = int(round(c.duration_s / c.time_step_s))
        timestamps = [round(k * c.time_step_s, 9) for k in range(n_steps + 1)]
        uavs = []
        for i in range(c.num_uavs):
            state = self._initial_state(i)
            rng_truth = np.random.default_rng([c.seed, i, 0])
            history = [[float(v) for v in state.vector]]
            for _ in range(n_steps):
                state = self.motion.propagate_stochastic(state, c.time_step_s, rng_truth)
                history.append([float(v) for v in state.vector])
            uavs.append({
                "uav_id": f"uav_{i}",
                "seed_entropy": [c.seed, i, 0],
                "initial_state": history[0],
                "true_state_history": history,
            })
        return {
            "scope": "M8D configurable civilian UAV corridor scenario; planar computer-based simulation; no radar claims",
            "scenario_config": c.model_dump(),
            "parameter_provenance": c.provenance_labels(),
            "motion_model": {
                "class": "radar_bo.environment.motion_model.ConstantVelocityMotionModel",
                "process_noise_variance_multiplier": self.motion.process_noise_variance,
                "note": "paper-reported sigma_w via the existing maneuverability-interpretation resolver",
            },
            "num_uavs": c.num_uavs,
            "num_steps": n_steps,
            "timestamps_s": timestamps,
            "uavs": uavs,
            "notes": [
                "True states are the ground truth; estimation modules never receive them.",
                "Constant-velocity dynamics do not enforce corridor containment: UAVs may exit the rectangle at late times.",
                "Corridor altitudes are recorded metadata (paper-reported); the planar simulation does not model altitude.",
            ],
        }
