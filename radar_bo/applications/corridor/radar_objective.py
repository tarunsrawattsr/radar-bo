"""M8F-M9: intended radar objective (Lu et al., ICC 2024, Eq. (23)) integrated
with the UAV corridor simulation.

MATHEMATICAL FORMULATION (verified against the tracked source PDF and the
accepted specification ``docs/MATHEMATICAL_MODEL_SPECIFICATION.md`` §6/§7/§9):

    Eq. (23):  U_t = - sum_n w_n c^n_t + beta * Gamma(tau_s,t)

    Eq. (14):  c^n_t = trace(E P^n_{t|t} E^T) = P[0,0] + P[1,1]   [m^2]
    Eq. (21):  Gamma = S_max / S_0                                [dimensionless]
    Eq. (24):  tau_s = T0 * max(0, 1 - sum_i tau_i / T0)          [s]
    Eq. (5):   SNR_t(tau_t, r_t) = SNR0 * (tau_t/tau_0) * (r_t/r_0)^-4
    Eq. (6):   measurement variance inverse in SNR_t

INTEGRATION (all reused, nothing rewritten): the tracking cost c^n_t is the
EXISTING Eq. (14) cost evaluated on the EXISTING corridor EKF posterior
(``posterior_position_covariance_trace`` recorded per slot by the extended
estimation pass); the measurement chain is the EXISTING Eq. (4)/(5)/(6)
range-azimuth model with dwell-dependent SNR (longer dwell -> higher SNR ->
smaller measurement variance -> lower tracking cost); the scanning term uses
the EXISTING Eq. (21) ``AreaRatioMetric`` fed by the EXISTING labeled
``SyntheticLinearScanningModel`` on the EXISTING Eq. (24) remaining-scanning-
time accounting (``ResourceAccountant``); the decision variables are per-UAV
dwell times on the paper-verified action set {0.1, ..., 1.0} s (DR-14) plus
the CONDITIONAL task-selection action 0.0 (not tracked this slot); the
constraint is the proposed hard-per-slot budget semantics sum_i tau_i <=
Theta_max * T0 (labeled; the paper's Eq. (22) discounted-cumulative semantics
remain implemented and unused here); the objective is maximized through the
EXISTING OptimizationProblem interface, algorithm registry, experiment runner
and figures infrastructure.

CONDITIONAL NUMERICAL DEMONSTRATION — NOT VALIDATED PHYSICAL RESULTS:
* the physical detectable-area chain (paper Eqs. (16)-(20)) remains NOT
  implemented (angular beam spacing and the physical beam-duration inputs are
  UNSUPPLIED — DR-06 inactive); Gamma comes from the labeled synthetic
  provider with its recorded synthetic constants (its own synthetic reference
  area; the approved physical S_0 = 0.1 km^2 is deliberately NOT mixed with a
  synthetic S_max producer — provenance cleanliness);
* SNR0 = 1 is the approved synthetic-normalization-only candidate (labeled),
  not a calibrated physical value; all absolute cost magnitudes are
  normalization-dependent;
* beta = 1e6 is the ICC reproduction value (DR-07; scale-relative — the
  paper's own beta spans the term-dimension gap);
* the weight composition (cycle over the approved non-uniform set {1,3,5})
  is a demonstration instantiation of the PROPOSED DR-02 policy;
* the static per-UAV dwell-allocation policy class, the 0.0 task-selection
  action, the mean-over-slots aggregation and the slot-0 initialization
  exception are labeled conditional demonstration choices.

Ground truth stays inaccessible to the estimator and the optimizer: objective
evaluations re-run the estimation pass on a FROZEN scenario (built once from
the seeded scenario streams) and never modify it; the true states are read
only to synthesize measurements and score errors (guarded by tests).
"""
from __future__ import annotations

from pathlib import Path
from typing import Final

import numpy as np

from radar_bo.config.base import StrictModel
from radar_bo.experiments.framework.checkpointing import atomic_write_json
from radar_bo.config.resource_config import ResourceConfig
from radar_bo.experiments.framework.algorithm_registry import AlgorithmRegistry
from radar_bo.experiments.framework.benchmark_registry import BenchmarkRegistry, _entry_from_problem
from radar_bo.optimization.allocation import ResourceAllocation
from radar_bo.optimization.bo.problem import OptimizationProblem
from radar_bo.optimization.bo.reference_solvers import ReferenceSolution
from radar_bo.optimization.resource_accounting import ResourceAccountant
from radar_bo.radar.scanning_model import SyntheticLinearScanningModel

from radar_bo.applications.corridor.estimation import EstimationDemoConfig, run_estimation_demo
from radar_bo.applications.corridor.scenario import CorridorScenario, CorridorScenarioConfig

RADAR_IMPL_REFERENCE = (
    "radar_bo.applications.corridor.radar_objective.CorridorRadarObjective "
    "(M8F-M9 intended radar objective, Lu et al. Eq. (23), integrated with the corridor "
    "simulation; conditional numerical demonstration - NOT validated physical performance)"
)

PAPER_DWELL_ACTION_SET: Final = tuple(float(v) for v in ResourceConfig().dwell_time_action_set)
DECISION_VALUES: Final = PAPER_DWELL_ACTION_SET  # paper-verified set {0.1, ..., 1.0} s (DR-14)
SLOT_BUDGET_THETA_MAX: Final = 1.0  # Theta_max (paper Eq. (22) symbol; hard-per-slot semantics here)
BETA_REPRODUCTION: Final = 1e6  # DR-07 reproduction value (paper); scale-relative

PROVENANCE_LABELS: Final = {
    "utility_structure": {"category": "paper_lu_2024_eq23",
                          "source": "U = -sum_n w_n c^n_t + beta*Gamma (Eq. (23)); verified against the tracked PDF and docs/MATHEMATICAL_MODEL_SPECIFICATION.md sections 6/7/9"},
    "tracking_cost": {"category": "paper_lu_2024_eq14",
                      "source": "c^n = trace(E P E^T) on the existing corridor EKF posterior (Eq. (14)); implemented in radar_bo.radar.tracking_cost"},
    "measurement_chain": {"category": "paper_reported_with_approved_synthetic_normalization",
                          "source": "Eqs. (4)-(6) with SNR0 = 1 (approved synthetic-normalization-only candidate, labeled; NOT calibrated); dwell-dependent SNR per Eq. (5)"},
    "scanning_term": {"category": "paper_metric_with_labeled_synthetic_provider",
                      "source": "Eq. (21) Gamma = S_max/S_0 via AreaRatioMetric; S_max from SyntheticLinearScanningModel (recorded synthetic constants); physical Eqs. (16)-(20) NOT implemented (DR-06 inactive: angular beam spacing + beam duration unsupplied); approved physical S_0 deliberately not mixed with a synthetic S_max producer"},
    "beta": {"category": "reproduction_value_dr07",
             "source": "beta = 1e6 ICC reproduction value; scale-relative (not dimensionless); no rescaling applied"},
    "dwell_action_set": {"category": "paper_reported_dr14",
                         "source": "tau in {0.1, ..., 1.0} s (ICC paper Section V-A.2 'Action', PDF-verified)"},
    "policy_class": {"category": "conditional_demonstration_choice",
                     "source": "persistent-tracking policy class: every UAV attended at every slot (the paper dwell set applies to tracked targets; task selection deferred; skip-inclusive policies rejected after a recorded sensitivity observation - they span utility orders of magnitude in the initial design and degrade surrogate-based search)"},
    "budget_semantics": {"category": "proposed_semantics_labeled",
                         "source": "hard per-slot sum(tau_i) <= Theta_max * T0 with Theta_max = 1 (proposed BO-configuration semantics; the paper Eq. (22) discounted-cumulative semantics remain implemented and unused here); T0 = tracking.revisit_interval = 2.5 s (paper-reported)"},
    "weights": {"category": "approved_set_with_demonstration_composition",
                "source": "non-uniform set {1,3,5} USER-APPROVED (M8B); per-UAV composition cycle (5,3,1) = demonstration instantiation of the PROPOSED DR-02 policy"},
    "aggregation": {"category": "conditional_demonstration_choice",
                    "source": "objective = mean over slots t>=1 of U_t (slot 0 is the measurement-driven initialization slot and is excluded from the utility mean)"},
    "static_policy": {"category": "conditional_demonstration_choice",
                      "source": "decision vector = static per-UAV dwell allocation applied identically at every slot"},
    "scenario_geometry": {"category": "proposed_scenario_setting",
                          "source": "corridor geometry from the paper-recorded provenance values; UAV speeds/distributions/y-offset = proposed scenario settings (M8D labels preserved)"},
    "velocity_prior": {"category": "proposed_scenario_setting",
                       "source": "measurement-driven initialization velocity prior (0,0) var 25 (M8D labels preserved; approved finite-difference wiring still pending)"},
    "ground_truth_isolation": {"category": "structural_guarantee",
                               "source": "evaluations run the estimation pass on a frozen scenario; truth is read only to synthesize measurements and score errors; evaluations never modify the scenario"},
}


def radar_benchmark_id(num_uavs: int) -> str:
    return f"radar_objective_n{num_uavs}"


class RadarObjectiveConfig(StrictModel):
    """Externally configurable intended-objective demonstration settings."""

    num_uavs: int
    duration_s: float = 100.0
    time_step_s: float = 2.5
    scenario_seed: int = 2026
    weight_cycle: tuple[float, ...] = (5.0, 3.0, 1.0)
    beta: float = BETA_REPRODUCTION
    synthetic_area_rate_m2_per_s: float = 2000.0
    synthetic_reference_area_m2: float = 4000.0
    tracked_error_threshold_m: float = 25.0
    estimation: EstimationDemoConfig = EstimationDemoConfig()

    def provenance_labels(self) -> dict:
        labels = dict(PROVENANCE_LABELS)
        labels["scenario"] = {
            "num_uavs": self.num_uavs, "duration_s": self.duration_s,
            "time_step_s": self.time_step_s, "scenario_seed": self.scenario_seed,
            "note": "slot duration = one resource slot; T0 = time_step_s = tracking.revisit_interval (paper-reported 2.5 s)",
        }
        labels["tracked_error_threshold_m"] = {
            "value": self.tracked_error_threshold_m,
            "category": "conditional_demonstration_choice",
            "source": "successfully-tracked criterion for reporting: position error <= 2.5 * sigma_r0 "
                      "(sigma_r0 = 10 m from the paper-reported sigma^2_r0 = 100 m^2); reporting only, not part of the objective",
        }
        return labels


class CorridorRadarObjective(OptimizationProblem):
    """Intended radar objective (Eq. (23)) evaluated on the corridor simulation.

    Decision vector: one dwell value per UAV, members of the paper-verified
    action set {0.1, ..., 1.0} s (static persistent-tracking allocation policy
    applied at every slot; labeled conditional policy-class choice).
    Maximization.
    """

    _REFERENCE_CACHE: dict[tuple, ReferenceSolution] = {}

    def __init__(self, config: RadarObjectiveConfig) -> None:
        self.config = config
        n = int(config.num_uavs)
        if n < 1:
            raise ValueError(f"num_uavs must be >= 1; got {n}.")
        t0 = float(config.time_step_s)
        if not (np.isfinite(t0) and t0 > 0.0):
            raise ValueError(f"time_step_s (slot duration T0) must be finite and > 0; got {t0!r}.")
        if n * PAPER_DWELL_ACTION_SET[0] > t0 * SLOT_BUDGET_THETA_MAX:
            raise ValueError(
                f"population N={n} cannot be fully attended within one slot "
                f"(N * min dwell {n * PAPER_DWELL_ACTION_SET[0]} s > Theta_max * T0 "
                f"{t0 * SLOT_BUDGET_THETA_MAX} s); reduce the population or enlarge the slot."
            )
        if any(w not in (1.0, 3.0, 5.0) for w in config.weight_cycle) or len(config.weight_cycle) == 0:
            raise ValueError(
                f"weight_cycle values must come from the approved non-uniform set {{1,3,5}}; got {config.weight_cycle!r}."
            )
        self.num_uavs = n
        self.weights = tuple(float(config.weight_cycle[i % len(config.weight_cycle)]) for i in range(n))
        self.t0 = t0
        self.theta_max = float(SLOT_BUDGET_THETA_MAX)
        self.scanning_model = SyntheticLinearScanningModel(
            synthetic_area_rate_m2_per_s=config.synthetic_area_rate_m2_per_s,
            synthetic_reference_area_m2=config.synthetic_reference_area_m2,
        )
        self.resource_config = ResourceConfig()
        self._tracking_config = None  # built lazily (kept identical across evaluations)
        # FROZEN scenario: built once from the seeded streams; evaluations never
        # modify it (purity is asserted by tests).
        self._scenario = CorridorScenario(
            CorridorScenarioConfig(num_uavs=n, duration_s=config.duration_s,
                                 time_step_s=t0, seed=config.scenario_seed),
            self._get_tracking_config(),
        ).simulate()
        self._scenario_fingerprint = (
            n, float(config.duration_s), t0, int(config.scenario_seed),
            float(config.synthetic_area_rate_m2_per_s), float(config.synthetic_reference_area_m2),
            float(config.beta), tuple(config.weight_cycle),
        )
        self._memo: dict[tuple, float] = {}
        names = tuple(f"uav{i}_dwell_s" for i in range(n))
        super().__init__(
            problem_id=radar_benchmark_id(n),
            variable_names=names,
            variable_types=tuple(["discrete"] * n),
            lower_bounds=tuple([DECISION_VALUES[0]] * n),
            upper_bounds=tuple([DECISION_VALUES[-1]] * n),
            discrete_values={i: np.asarray(DECISION_VALUES, dtype=np.float64) for i in range(n)},
            maximize=True,
            observation_noise_std=None,
        )

    def _get_tracking_config(self):
        if self._tracking_config is None:
            from radar_bo.applications.corridor.simulation import load_tracking_config  # noqa: PLC0415 (avoids import cycle)
            self._tracking_config = load_tracking_config()
        return self._tracking_config

    # ---- Eq. (24) accounting + Eq. (21) scanning term (reused) ---------------
    def remaining_scanning_time_s(self, dwells: list[float]) -> float:
        attended = [float(v) for v in dwells if float(v) > 0.0]
        if not attended:
            return float(self.t0)  # nothing tracked: the whole slot is scanning time
        allocation = ResourceAllocation.from_dwell_indices(
            dwell_indices=[int(round(v / 0.1)) - 1 for v in attended],
            action_set=list(PAPER_DWELL_ACTION_SET),
        )  # attended dwells only: untracked slots would contribute nothing (not used by the registered problem)
        usage = ResourceAccountant(self.resource_config, revisit_interval_s=self.t0).account(allocation)
        return float(usage.remaining_scanning_time_s_paper_eq24)

    def scanning_gamma(self, tau_s: float) -> float:
        return float(self.scanning_model.evaluate(tau_s).gamma)

    # ---- Eq. (23) objective ---------------------------------------------------
    def objective(self, x: np.ndarray) -> float:
        dwells = self._snap(np.asarray(x, dtype=np.float64))
        key = tuple(dwells)
        if key in self._memo:
            return self._memo[key]
        estimation = run_estimation_demo(
            self._scenario, self.config.estimation, self._get_tracking_config(),
            per_uav_dwell_s=list(dwells))
        # Eq. (14) per slot: the estimation pass records trace(E P E^T) as the
        # posterior position-block trace per slot (identical quantity; identity
        # asserted by tests). Aggregation: mean over slots t >= 1.
        costs = []
        for uav in estimation["uavs"]:
            traces = uav["posterior_position_covariance_trace"]
            costs.append(float(np.mean(traces[1:])))
        tracking_term = -float(np.sum(np.asarray(self.weights) * np.asarray(costs)))
        gamma = self.scanning_gamma(self.remaining_scanning_time_s(dwells))
        value = float(tracking_term + self.config.beta * gamma)
        self._memo[key] = value
        return value

    def tracking_cost_breakdown(self, x: np.ndarray) -> dict:
        """Per-slot Eq. (23) components for one allocation (reporting helper)."""
        dwells = self._snap(np.asarray(x, dtype=np.float64))
        estimation = run_estimation_demo(
            self._scenario, self.config.estimation, self._get_tracking_config(),
            per_uav_dwell_s=list(dwells))
        timestamps = estimation["timestamps_s"]
        weights = np.asarray(self.weights)
        cost_matrix = np.asarray([uav["posterior_position_covariance_trace"] for uav in estimation["uavs"]])  # (N, T+1)
        per_slot_tracking_term = -np.sum(weights[:, None] * cost_matrix, axis=0)  # (T+1,)
        gamma = self.scanning_gamma(self.remaining_scanning_time_s(list(dwells)))
        scanning_term = self.config.beta * gamma
        errors = np.asarray([uav["position_error_m"] for uav in estimation["uavs"]])  # (N, T+1)
        return {
            "dwells_s": [float(v) for v in dwells],
            "timestamps_s": timestamps,
            "per_slot_tracking_term": per_slot_tracking_term.tolist(),
            "per_slot_total_utility": (per_slot_tracking_term + scanning_term).tolist(),
            "scanning_term_beta_gamma": float(scanning_term),
            "gamma": float(gamma),
            "remaining_scanning_time_s": self.remaining_scanning_time_s(list(dwells)),
            "total_dwell_time_s": float(np.sum(dwells)),
            "mean_utility_slots_ge1": float(np.mean((per_slot_tracking_term + scanning_term)[1:])),
            "position_errors_m": errors.tolist(),
            "tracked_counts_per_slot": [
                int(np.sum(errors[:, t] <= self.config.tracked_error_threshold_m))
                for t in range(errors.shape[1])
            ],
            "scanned_counts_per_slot": [int(np.sum(np.asarray(dwells) > 0.0))] * errors.shape[1],
            "per_uav_mean_cost_slots_ge1": [float(np.mean(cost_matrix[i, 1:])) for i in range(cost_matrix.shape[0])],
        }

    def _snap(self, arr: np.ndarray) -> list[float]:
        if arr.shape != (self.num_uavs,):
            raise ValueError(f"decision vector must have dimension {self.num_uavs}; got shape {arr.shape}.")
        values = []
        for v in arr:
            distances = np.abs(np.asarray(DECISION_VALUES) - float(v))
            idx = int(np.argmin(distances))
            if distances[idx] > 1e-9:
                raise ValueError(f"value {v!r} is not a member of the decision set {DECISION_VALUES}.")
            values.append(float(DECISION_VALUES[idx]))
        return values

    def constraint_violation(self, x: np.ndarray) -> float:
        """Hard-per-slot budget violation (>= 0; 0 = feasible); labeled
        proposed semantics (the paper Eq. (22) discounted-cumulative semantics
        are implemented in the framework and deliberately unused here)."""
        arr = np.asarray(x, dtype=np.float64)
        return float(max(0.0, float(np.sum(arr)) / self.t0 - self.theta_max))

    @property
    def recommended_blocks(self) -> dict[str, list[list[int]]]:
        n = self.num_uavs
        return {
            "alternating": [list(range(0, n, 2)), list(range(1, n, 2))],
            "pairwise": [[2 * j, 2 * j + 1] for j in range(n // 2)]
                        + ([[n - 1]] if n % 2 else []),
        }

    def weight_composition_record(self) -> dict:
        return {
            "approved_set": [1.0, 3.0, 5.0],
            "composition": "cycle (5, 3, 1) over UAVs (demonstration instantiation of the PROPOSED DR-02 policy)",
            "weights": [float(w) for w in self.weights],
        }

    # ---- Reference: exact separable structure + dynamic programming ----------
    def per_uav_cost_table(self) -> dict[int, dict[float, float]]:
        """Eq. (14) mean posterior tracking cost per UAV per dwell value.

        The estimation pass is run ONCE per dwell value with ALL UAVs at that
        dwell: the per-UAV EKF chains are mutually independent (separate noise
        streams, separate truth), so c^n(d) obtained this way is exactly the
        cost of UAV n under any allocation in which UAV n receives dwell d.
        This EXACT SEPARABILITY is asserted by focused tests (same value in a
        mixed allocation) and is the basis of the complete-search reference.
        """
        table: dict[int, dict[float, float]] = {}
        for dwell in PAPER_DWELL_ACTION_SET:
            estimation = run_estimation_demo(
                self._scenario, self.config.estimation, self._get_tracking_config(),
                per_uav_dwell_s=[float(dwell)] * self.num_uavs)
            for n, uav in enumerate(estimation["uavs"]):
                traces = uav["posterior_position_covariance_trace"]
                table.setdefault(n, {})[float(dwell)] = float(np.mean(traces[1:]))
        return table

    def _separable_reference(self) -> tuple[list[float], float]:
        """Complete search over the finite discrete feasible set.

        U(tau) = -sum_n w_n c^n(tau_n) + beta * Gamma(T0 - sum_n tau_n) is
        EXACTLY separable given the total dwell sum, so optimizing over all
        feasible combinations is a budgeted assignment problem solved exactly
        by dynamic programming over the sum (units of 0.1 s). Every feasible
        combination is implicitly evaluated exactly once -> the result is the
        PROVEN global optimum of the discrete problem (enumeration_exact).
        """
        table = self.per_uav_cost_table()
        unit = 0.1
        capacity = int(round(self.t0 * self.theta_max / unit))  # budget in 0.1 s units
        values = np.asarray(PAPER_DWELL_ACTION_SET)
        neg_inf = -np.inf
        # f[n][b] = best -sum w c over the first n UAVs with total units exactly <= b
        f = [[neg_inf] * (capacity + 1) for _ in range(self.num_uavs + 1)]
        choice: list[list[list[int]]] = [[[] for _ in range(capacity + 1)]
                                         for _ in range(self.num_uavs + 1)]
        f[0][0] = 0.0
        for n in range(1, self.num_uavs + 1):
            w = self.weights[n - 1]
            for b in range(1, capacity + 1):
                best_val, best_k = neg_inf, -1
                for k, dwell in enumerate(values):
                    units = int(round(dwell / unit))
                    if units > b:
                        continue
                    prev = f[n - 1][b - units]
                    if prev == neg_inf:
                        continue
                    val = prev - w * table[n - 1][float(dwell)]
                    if val > best_val:
                        best_val, best_k = val, k
                f[n][b] = best_val
                if best_k >= 0:
                    prev_b = b - int(round(values[best_k] / unit))
                    choice[n][b] = choice[n - 1][prev_b] + [best_k]
        best_total, best_b, best_config = neg_inf, None, None
        for b in range(self.num_uavs, capacity + 1):  # every UAV attends (>= 1 unit each)
            if f[self.num_uavs][b] == neg_inf:
                continue
            tau_s = self.t0 - unit * b
            total = f[self.num_uavs][b] + self.config.beta * self.scanning_gamma(tau_s)
            if total > best_total:
                best_total, best_b = total, b
                best_config = [float(values[k]) for k in choice[self.num_uavs][b]]
        if best_config is None:
            raise RuntimeError("no feasible allocation exists for the separable reference search")
        return best_config, float(best_total)

    def reference_solution(self) -> ReferenceSolution:
        key = self._scenario_fingerprint
        cached = CorridorRadarObjective._REFERENCE_CACHE.get(key)
        if cached is not None:
            return cached
        config_star, dp_value = self._separable_reference()
        value = self.objective(np.asarray(config_star, dtype=np.float64))
        if abs(value - dp_value) > 1e-6 * max(1.0, abs(dp_value)):
            raise RuntimeError(
                f"separable reference consistency failure: DP {dp_value!r} vs objective {value!r}")
        reference = ReferenceSolution(
            problem_id=self.problem_id,
            config=[float(v) for v in config_star],
            objective_value=float(value),
            feasible=self.constraint_violation(np.asarray(config_star, dtype=np.float64)) == 0.0,
            verification_method="enumeration_exact",
            solver="separable_cost_table+dp_complete_search",
            notes=(
                "PROVEN global optimum of the discrete feasible set: the intended objective is EXACTLY "
                "separable (per-UAV Eq. (14) costs depend only on that UAV's dwell - mutual EKF "
                "independence, asserted by tests) and Gamma depends only on the total dwell sum "
                "(Eq. (24)), so dynamic programming over the sum implicitly evaluates EVERY feasible "
                "dwell combination exactly once (complete search, like the M5 enumeration reference). "
                "Conditional numerical demonstration - no physical interpretation."
            ),
        )
        CorridorRadarObjective._REFERENCE_CACHE[key] = reference
        return reference


def build_radar_objective_registry(population_sizes: list[int],
                                   config_overrides: dict | None = None) -> BenchmarkRegistry:
    """Runtime registry extension: radar-objective benchmarks for the requested
    populations (the framework registry module itself is NOT modified)."""
    registry = BenchmarkRegistry()
    overrides = dict(config_overrides or {})
    for n in sorted(set(int(v) for v in population_sizes)):
        config = RadarObjectiveConfig(num_uavs=n, **overrides)
        problem = CorridorRadarObjective(config)
        registry.register(_entry_from_problem(
            benchmark_id=radar_benchmark_id(n),
            problem=problem,
            factory=lambda d, n=n, ov=overrides: CorridorRadarObjective(RadarObjectiveConfig(num_uavs=n, **ov)),
            reference_factory=lambda d, n=n, ov=overrides: CorridorRadarObjective(
                RadarObjectiveConfig(num_uavs=n, **ov)).reference_solution(),
            implementation_reference=RADAR_IMPL_REFERENCE,
            mathematical_definition=(
                "INTENDED RADAR OBJECTIVE (Lu et al. Eq. (23)): maximize mean over slots of "
                "U_t = -sum_n w_n c^n_t + beta * Gamma(tau_s) where c^n_t is the Eq. (14) tracking "
                "cost of the corridor EKF posterior under dwell-dependent SNR measurement noise "
                "(Eqs. (5)-(6)), tau_s is the Eq. (24) remaining scanning time under the hard-per-slot "
                "budget, and Gamma is the Eq. (21) area ratio fed by the LABELED SYNTHETIC scanning "
                "provider. Decision vector: static per-UAV dwell allocation on the paper-verified set "
                "{0.1, ..., 1.0} s (persistent-tracking policy class; labeled conditional choice). "
                "CONDITIONAL NUMERICAL DEMONSTRATION - NOT validated physical radar performance "
                "(physical Eqs. (16)-(20) inactive; SNR0 synthetic-normalization-only; beta "
                "reproduction value)."
            ),
            constraints=(
                "hard per-slot dwell budget sum_i tau_i <= Theta_max * T0 (proposed semantics, labeled; "
                "T0 = 2.5 s paper revisit interval) plus discrete action-set membership"
            ),
            supported_dimensions=(n,),
        ))
    return registry


def build_algorithm_registry() -> AlgorithmRegistry:
    """The EXISTING algorithm registry (all five architectures), unchanged."""
    return AlgorithmRegistry()


def radar_populations_reporting(experiments: list[dict], benchmark_registry, population_sizes: list[int],
                                seeds: list[int], figures_dir, out_dir) -> dict:
    """M8F-M9 reporting: best allocations per method/seed -> tracking/scanning
    statistics + all required comparative graphs (reproducible from the
    persisted run records; nothing re-optimized)."""
    import numpy as np

    from radar_bo.applications.corridor.plots import (
        plot_performance_vs_population, plot_runtime_vs_population, plot_scanning_time_vs_population,
        plot_tracking_error_cdf, plot_uavs_scanned_tracked_vs_time, plot_utility_contributions,
        plot_utility_vs_time)

    out_dir = Path(out_dir) if not isinstance(out_dir, Path) else out_dir
    figures_dir = Path(figures_dir)
    reporting: dict = {"documentation": {
        "missing_observations": ("slots with dwell = 0 carry prediction-only estimates (no measurement, no "
                                 "update); they are INCLUDED in all statistics with their (larger) errors; "
                                 "no estimate is ever unavailable because measurement-driven initialization "
                                 "provides an estimate at slot 0 and prediction-only propagation maintains one"),
        "cdf_exclusion": "the slot-0 initialization transient is EXCLUDED from the CDF and percentiles",
        "tracked_criterion": ("successfully tracked at slot t: position error <= 25.0 m = 2.5 * sigma_r0 "
                              "(sigma_r0 = 10 m from the paper-reported sigma^2_r0 = 100 m^2; conditional "
                              "demonstration criterion, reporting only)"),
        "scanned_criterion": ("successfully scanned at slot t: dwell > 0 allocated to that UAV (a measurement "
                              "is synthesized; CONDITIONAL: the physical detection chain is inactive)"),
        "unique_vs_events": ("unique UAV counts count each UAV once (first criterion satisfaction); cumulative "
                             "observation events count every measured slot (repeated observations are events, "
                             "never new detections)"),
    }}
    per_size: list[dict] = []
    contributions_all: dict[str, dict] = {}
    cdf_all: dict[str, list] = {}  # combined tracking-error CDF data (population-labeled)
    for n in sorted(set(int(v) for v in population_sizes)):
        bid = radar_benchmark_id(n)
        entry = benchmark_registry.get(bid)
        problem = entry.problem(n)
        # summary run entries (not raw records: raw records carry no execution status;
        # the summary entries merge the manifest status with the incumbent config)
        runs = [r for exp in experiments for r in exp.get("runs", exp.get("records", []))
                if r.get("benchmark_id") == bid and r.get("algorithm_id") != "reference"
                and r.get("status") == "completed" and r.get("final_incumbent_config")]
        per_method_errors: dict[str, list] = {}
        per_method_scanning: dict[str, list] = {}
        per_method_tracking: dict[str, list] = {}
        series: dict[str, dict] = {}
        contributions: dict[str, dict] = {}
        for rec in sorted(runs, key=lambda r: (r["algorithm_id"], r.get("seed", 0))):
            method = rec["algorithm_id"]
            dwells = [float(v) for v in rec["final_incumbent_config"]]
            if len(dwells) != n:
                continue
            breakdown = problem.tracking_cost_breakdown(np.asarray(dwells, dtype=np.float64))
            errors = np.asarray(breakdown["position_errors_m"])[:, 1:]  # exclude slot 0
            per_method_errors.setdefault(method, []).extend(errors.ravel().tolist())
            per_method_scanning.setdefault(method, []).append(breakdown["remaining_scanning_time_s"])
            per_method_tracking.setdefault(method, []).append(breakdown["total_dwell_time_s"])
            tracked_instant = np.asarray(breakdown["tracked_counts_per_slot"])[1:]
            scanned = np.asarray(breakdown["scanned_counts_per_slot"])[1:]
            errors_full = np.asarray(breakdown["position_errors_m"])
            ever = np.zeros(n, dtype=bool)
            unique, events = [], []
            cum_events = 0
            for t in range(1, errors_full.shape[1]):
                newly = (~ever) & (errors_full[:, t] <= problem.config.tracked_error_threshold_m)
                ever |= newly
                unique.append(int(ever.sum()))
                cum_events += int(scanned[t - 1])
                events.append(cum_events)
            ut = np.asarray(breakdown["per_slot_total_utility"])[1:]
            s = series.setdefault(method, {"scanned": [], "tracked_instant": [], "tracked_unique": [],
                                           "utility": [], "events": []})
            s["scanned"].append(scanned.tolist())
            s["tracked_instant"].append(tracked_instant.tolist())
            s["tracked_unique"].append(unique)
            s["utility"].append(ut.tolist())
            s["events"].append(events)
            contributions.setdefault(method, {"tracking": [], "scanning": []})
            contributions[method]["tracking"].append(float(np.mean(breakdown["per_slot_tracking_term"][1:])))
            contributions[method]["scanning"].append(breakdown["scanning_term_beta_gamma"])
        # figures for this population (per-population files; the tracking-error
        # CDF is combined across populations with population-labeled methods)
        suffix = f"_n{n}"
        for m, v in per_method_errors.items():
            cdf_all[f"{m} (N={n})"] = v
        plot_uavs_scanned_tracked_vs_time(problem._scenario["timestamps_s"][1:],
                                          {m: {"scanned_mean": np.mean(v["scanned"], axis=0).tolist(),
                                               "tracked_instant_mean": np.mean(v["tracked_instant"], axis=0).tolist(),
                                               "tracked_unique_mean": np.mean(v["tracked_unique"], axis=0).tolist()}
                                           for m, v in series.items()}, figures_dir, suffix=suffix)
        plot_utility_vs_time(problem._scenario["timestamps_s"][1:],
                             {m: {"utility_mean": np.mean(v["utility"], axis=0).tolist()}
                              for m, v in series.items()}, figures_dir, suffix=suffix)
        contributions_all.update({
            f"{bid}:{m}": {"tracking_term_mean": float(np.mean(v["tracking"])),
                           "scanning_term_mean": float(np.mean(v["scanning"])),
                           "num_seeds": len(v["tracking"])}
            for m, v in contributions.items()})
        plot_utility_contributions({m: {"tracking_term_mean": float(np.mean(v["tracking"])),
                                        "scanning_term_mean": float(np.mean(v["scanning"]))}
                                    for m, v in contributions.items()}, figures_dir, suffix=suffix)
        per_size.append({
            "num_uavs": n,
            "per_method_scanning_s": {m: {"mean": float(np.mean(v)), "min": float(np.min(v)),
                                          "max": float(np.max(v)), "n_seeds": len(v)}
                                      for m, v in per_method_scanning.items()},
            "per_method_tracking_s": {m: {"mean": float(np.mean(v)), "n_seeds": len(v)}
                                      for m, v in per_method_tracking.items()},
        })
    plot_tracking_error_cdf(cdf_all, figures_dir)  # combined, population-labeled
    plot_scanning_time_vs_population(per_size, figures_dir)
    # cross-population closure + runtime figures from the persisted summaries
    per_size_perf = []
    for exp in experiments:
        for bid_block in (exp.get("analysis") or {}).items():
            bid, block = bid_block
            if not bid.startswith("radar_objective_"):
                continue
            n = int(bid.rsplit("n", 1)[1])
            e = next((x for x in per_size_perf if x["num_tasks"] == n), None)
            if e is None:
                e = {"num_tasks": n, "reference": block.get("reference_objective"),
                     "per_method_mean_final": {}, "per_method_mean_runtime_s": {}, "n_runs_per_method": {}}
                per_size_perf.append(e)
            for m, st in block.get("per_method", {}).items():
                if st.get("final_objective", {}).get("n"):
                    e["per_method_mean_final"][m] = st["final_objective"]["mean"]
                    e["per_method_mean_runtime_s"][m] = st.get("runtime_wall_s", {}).get("mean")
                    e["n_runs_per_method"][m] = st["final_objective"]["n"]
    plot_performance_vs_population([e for e in per_size_perf if e["reference"]], figures_dir)
    plot_runtime_vs_population([e for e in per_size_perf if any(e["per_method_mean_runtime_s"].values())],
                               figures_dir)
    reporting["per_size"] = per_size
    reporting["contributions"] = contributions_all
    reporting["figure_files"] = sorted(p.name for p in figures_dir.glob("*.png"))
    atomic_write_json(Path(out_dir) / "radar_reporting.json", reporting)
    return reporting
