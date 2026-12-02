"""Per-revisit utility and hard resource constraints for civilian UAV corridors.

Inputs: dwell times in seconds, powers in watts, energy in joules.
Only predicted EKF information and deterministic scanning geometry are used.
Construct a fresh Objective after predicting all tracks at each revisit.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from math import floor, isfinite
from typing import Mapping

import numpy as np
from ekf import EKF
from scanning import Scanner, ScanMetrics


@dataclass(frozen=True)
class ObjectiveConfig:
    """Energy budget must be explicitly supplied; other bounds are configurable."""
    energy_max: float
    beta: float = 1e6
    theta_max: float = 1.0
    tau_min: float = 0.1
    tau_max: float = 1.0
    scan_time_min: float = 0.0
    scan_power_min: float | None = None
    scan_power_max: float | None = None

    def __post_init__(self):
        for name in ('energy_max', 'beta', 'theta_max', 'tau_min', 'tau_max',
                     'scan_time_min', 'scan_power_min', 'scan_power_max'):
            value = getattr(self, name)
            if value is None and name.startswith('scan_power_'):
                continue
            value = float(value)
            if not isfinite(value) or value < 0:
                raise ValueError(f'{name} must be finite and nonnegative.')
            object.__setattr__(self, name, value)
        if self.energy_max <= 0:
            raise ValueError('energy_max must be positive.')
        if self.theta_max > 1:
            raise ValueError('theta_max must lie in [0, 1].')
        if not 0 < self.tau_min <= self.tau_max:
            raise ValueError('Require 0 < tau_min <= tau_max.')
        for name in ('scan_power_min', 'scan_power_max'):
            value = getattr(self, name)
            if value is not None and value <= 0:
                raise ValueError(f'{name} must be positive.')
        if (self.scan_power_min is not None and self.scan_power_max is not None
                and self.scan_power_min > self.scan_power_max):
            raise ValueError('scan_power_min exceeds scan_power_max.')


def _resource_limits(scanner, config):
    radar = scanner.radar.config
    scan_min = radar.p_min if config.scan_power_min is None else config.scan_power_min
    scan_max = radar.p_max if config.scan_power_max is None else config.scan_power_max
    if not radar.p_min <= scan_min <= scan_max <= radar.p_max:
        raise ValueError('Scanning power bounds must lie within radar power bounds.')
    if config.scan_time_min > radar.T0:
        raise ValueError('Minimum scanning time exceeds revisit interval.')
    max_time = min(config.theta_max * radar.T0, radar.T0 - config.scan_time_min)
    return scan_min, scan_max, max_time


def _validated_weights(tracks, weights):
    if weights is None:
        weights = dict.fromkeys(tracks, 1.0)
    if set(weights) != set(tracks):
        raise ValueError('weights must contain exactly the tracked UAV IDs.')
    result = {uid: float(weights[uid]) for uid in tracks}
    if not all(isfinite(w) and w >= 0 for w in result.values()):
        raise ValueError('Weights must be finite and nonnegative.')
    return result


@dataclass(frozen=True)
class Allocation:
    """Tracking vectors follow Objective.track_ids; scan power is separate."""
    tracking_dwells: tuple[float, ...]
    tracking_powers: tuple[float, ...]
    scan_power: float


@dataclass(frozen=True)
class ConstraintReport:
    feasible: bool
    violations: tuple[str, ...]
    tracking_time: float
    scan_time: float
    tracking_energy: float
    scan_energy: float
    total_energy: float
    time_slack: float  # allowed tracking time minus used tracking time
    energy_slack: float
    scan_time_slack: float


@dataclass(frozen=True)
class ObjectiveResult:
    utility: float
    tracking_cost: float  # weighted aggregate, m^2
    scanning_performance: float
    tracking_costs: dict  # individual unweighted costs, keyed by UAV ID
    scan_metrics: ScanMetrics
    constraints: ConstraintReport
    # Costs of deferred tracks are included in tracking_cost and tracking_costs.
    deferred_track_ids: tuple = ()


class InfeasibleAllocationError(ValueError):
    def __init__(self, report: ConstraintReport):
        self.report = report
        super().__init__('Infeasible allocation: ' + '; '.join(report.violations))


class Objective:
    """Freeze predicted tracks and weights for one optimization interval.

    All tracks must already have called predict(). With selected_ids, only
    those IDs have decision variables; the others contribute their prior cost.
    No predict/update/measure/
    scan calls are made here. Candidate evaluations do not mutate live tracks
    or random streams. The shared radar/corridor configuration must be kept
    fixed for the duration of the optimization.
    """
    _TOL = 1e-12  # absolute floating-point tolerance for comparisons (SI units)

    def __init__(self, scanner: Scanner, tracks: Mapping, config: ObjectiveConfig,
                 weights: Mapping | None = None, *, selected_ids=None):
        self.scanner = scanner
        self.config = config
        self.all_track_ids = tuple(tracks)
        selected = self.all_track_ids if selected_ids is None else tuple(selected_ids)
        if len(set(selected)) != len(selected) or not set(selected).issubset(tracks):
            raise ValueError('selected_ids must be unique IDs from tracks.')
        # Stable vector order follows the input track mapping, not ranking order.
        selected_set = set(selected)
        self.track_ids = tuple(uid for uid in tracks if uid in selected_set)
        self.deferred_track_ids = tuple(uid for uid in tracks if uid not in selected_set)
        self.n_tracks = len(self.track_ids)
        radar = scanner.radar
        c = radar.config
        self.T0 = c.T0
        self.p_min, self.p_max = c.p_min, c.p_max
        self.scan_power_min, self.scan_power_max, _ = _resource_limits(scanner, config)
        self._all_weights = _validated_weights(tracks, weights)
        self._weights = tuple(self._all_weights[uid] for uid in self.track_ids)
        frozen = {}
        deferred = {}
        for uid, track in tracks.items():
            if not isinstance(track, EKF) or track.radar is not radar:
                raise ValueError(f'Track {uid!r} must be an EKF using the scanner radar.')
            if not track.awaiting_update:
                raise RuntimeError(f'Predict track {uid!r} before constructing Objective.')
            if uid in selected_set:
                frozen[uid] = deepcopy(track, {id(radar): radar})
            else:
                # A deferred track receives no observation; its posterior is its prior.
                deferred[uid] = track.tracking_cost()
        self._tracks = tuple(frozen[uid] for uid in self.track_ids)
        self._deferred_costs = deferred
        self._check_global_feasibility()

    @property
    def dimension(self):
        return 2 * self.n_tracks + 1

    @property
    def max_tracking_time(self):
        return min(self.config.theta_max * self.T0,
                   self.T0 - self.config.scan_time_min)

    def _minimum_energy_tracking_time(self):
        lower = self.n_tracks * self.config.tau_min
        upper = min(self.n_tracks * self.config.tau_max, self.max_tracking_time)
        return lower if self.p_min >= self.scan_power_min else upper

    def _check_global_feasibility(self):
        if self.n_tracks * self.config.tau_min > self.max_tracking_time + self._TOL:
            raise ValueError('Too many tracks for mandatory minimum dwell times and scanning reserve.')
        t = self._minimum_energy_tracking_time()
        min_energy = self.p_min * t + self.scan_power_min * (self.T0 - t)
        if min_energy > self.config.energy_max + self._TOL:
            raise ValueError(f'Energy budget infeasible: minimum possible energy is {min_energy:.12g} J.')

    def _vectors(self, tracking_dwells, tracking_powers, scan_power):
        tau = np.asarray(tracking_dwells, dtype=float)
        p = np.asarray(tracking_powers, dtype=float)
        ps = float(scan_power)
        if tau.shape != (self.n_tracks,) or p.shape != (self.n_tracks,):
            raise ValueError(f'Expected {self.n_tracks} tracking dwells and powers in track_ids order.')
        if not np.isfinite(tau).all() or not np.isfinite(p).all() or not isfinite(ps):
            raise ValueError('Allocation must contain only finite numbers.')
        return tau, p, ps

    def check_constraints(self, tracking_dwells, tracking_powers, scan_power):
        """Return a feasibility report without calling EKF or scanning evaluation.

        Negative remaining scan time for invalid candidates is reported, not
        interpreted as a real transmission or allowed to cancel energy use.
        Malformed vectors/nonfinite inputs raise ValueError.
        """
        tau, p, ps = self._vectors(tracking_dwells, tracking_powers, scan_power)
        c, tol = self.config, self._TOL
        t = float(tau.sum())
        ts = self.T0 - t
        et = float(tau @ p)
        es = max(0., ts) * ps
        e = et + es
        if not all(isfinite(v) for v in (t, ts, et, es, e)):
            raise ValueError('Allocation arithmetic overflowed.')
        violations = []
        if t > c.theta_max * self.T0 + tol:
            violations.append('C1: tracking time exceeds budget')
        if ts < -tol:
            violations.append('C2: negative scanning time')
        if np.any(tau < c.tau_min - tol) or np.any(tau > c.tau_max + tol):
            violations.append('C3: tracking dwell outside bounds')
        if np.any(p < self.p_min - tol) or np.any(p > self.p_max + tol):
            violations.append('C4: tracking power outside bounds')
        if ps < self.scan_power_min - tol or ps > self.scan_power_max + tol:
            violations.append('C5: scanning power outside bounds')
        if e > c.energy_max + tol:
            violations.append('C6: energy budget exceeded')
        if ts < c.scan_time_min - tol:
            violations.append('C7: scanning time below minimum')
        return ConstraintReport(not violations, tuple(violations), t, ts, et, es, e,
                                c.theta_max * self.T0 - t, c.energy_max - e,
                                ts - c.scan_time_min)

    def is_feasible(self, tracking_dwells, tracking_powers, scan_power):
        return self.check_constraints(tracking_dwells, tracking_powers, scan_power).feasible

    def evaluate(self, tracking_dwells, tracking_powers, scan_power):
        """Compute full utility breakdown; reject infeasible allocations."""
        tau, p, ps = self._vectors(tracking_dwells, tracking_powers, scan_power)
        report = self.check_constraints(tau, p, ps)
        if not report.feasible:
            raise InfeasibleAllocationError(report)
        costs = {uid: track.candidate_cost(t, power)
                 for uid, track, t, power in zip(self.track_ids, self._tracks, tau, p)}
        costs.update(self._deferred_costs)
        costs = {uid: costs[uid] for uid in self.all_track_ids}
        weighted = float(sum(self._all_weights[uid] * cost for uid, cost in costs.items()))
        # Only clamp round-off at time endpoints, not a genuine violation.
        scan = self.scanner.evaluate(min(self.T0, max(0., report.scan_time)), ps)
        value = -weighted + self.config.beta * scan.coverage
        if not isfinite(value):
            raise ValueError('Nonfinite utility.')
        return ObjectiveResult(value, weighted, scan.coverage, costs, scan, report,
                               self.deferred_track_ids)

    def utility(self, tracking_dwells, tracking_powers, scan_power):
        """Scalar to maximize; raises InfeasibleAllocationError on violation."""
        return self.evaluate(tracking_dwells, tracking_powers, scan_power).utility

    def unpack(self, vector):
        """Split flat [tau_1,...,tau_N,p_1,...,p_N,p_s] in track_ids order."""
        a = np.asarray(vector, dtype=float)
        if a.shape != (self.dimension,) or not np.isfinite(a).all():
            raise ValueError(f'Expected finite vector of length {self.dimension}.')
        n = self.n_tracks
        return Allocation(tuple(a[:n]), tuple(a[n:2*n]), float(a[-1]))

    def evaluate_vector(self, vector):
        a = self.unpack(vector)
        return self.evaluate(a.tracking_dwells, a.tracking_powers, a.scan_power)

    def minimum_energy_allocation(self):
        """Feasible starting point using minimum power, not optimal utility."""
        n = self.n_tracks
        dwell = self._minimum_energy_tracking_time() / n if n else 0.
        return Allocation((dwell,) * n, (self.p_min,) * n, self.scan_power_min)


class TrackingScheduler:
    """Stateful, deterministic overload scheduling across revisits.

    Use only radar-side tracks after predict(), never ground truth. Select the
    largest feasible number using one of two strategies:

    age_aware_weighted (default): descending waiting age, then descending
        weighted prior position uncertainty, then input order.
    priority_based: descending tracking weight, then descending prior position
        uncertainty, then input order. Waiting age does not affect this ranking.

    Age is in completed revisit slots, not seconds, and is recorded in both
    strategies so it remains available when switching policies between revisits.

    plan() freezes an Objective, complete() records service after every live
    EKF has closed its revisit. A selected track counts as an attempted service
    even if its observation was missed. Candidate evaluations never change age.
    Keep one scheduler per simulation run; call complete before adding new tracks.
    """
    STRATEGIES = ("age_aware_weighted", "priority_based")

    def __init__(self, strategy: str = "age_aware_weighted"):
        self._wait_slots = {}
        self._pending = None
        self._live_tracks = None
        self.set_strategy(strategy)

    @property
    def strategy(self):
        """Current scheduling strategy (change with set_strategy)."""
        return self._strategy

    def set_strategy(self, strategy: str):
        """Switch policy between revisits without resetting waiting ages."""
        if strategy not in self.STRATEGIES:
            raise ValueError(f'Strategy must be one of {self.STRATEGIES}.')
        if self._pending is not None:
            raise RuntimeError('Complete or cancel the previous scheduling plan before changing strategy.')
        self._strategy = strategy

    @property
    def wait_slots(self):
        return self._wait_slots.copy()

    @staticmethod
    def capacity(scanner: Scanner, config: ObjectiveConfig):
        """Maximum feasible count at minimum powers and mandatory scan reserve.

        Since scan minimum power is at least tracking minimum power, assigning
        more tracking time can reduce minimum total energy. Check that condition
        by finding the feasible tracking-time interval rather than assuming an
        energy cost per UAV independent of scanning. No feasible count is an error.
        """
        scan_min, _, max_time = _resource_limits(scanner, config)
        c = scanner.radar.config
        tol = Objective._TOL
        # Use the same minimum-energy model and tolerance as Objective.
        upper = floor((max_time + tol) / config.tau_min)
        t = min(upper * config.tau_max, max_time) if c.p_min < scan_min else upper * config.tau_min
        min_energy = c.p_min * t + scan_min * (c.T0 - t)
        if min_energy > config.energy_max + tol:
            raise ValueError('No feasible tracking/scanning schedule for the energy budget.')
        return upper

    def plan(self, scanner: Scanner, tracks: Mapping, config: ObjectiveConfig,
             weights: Mapping | None = None):
        """Return an Objective for selected tracks; deferred tracks stay present."""
        if self._pending is not None:
            raise RuntimeError('Complete or cancel the previous scheduling plan first.')
        weights = _validated_weights(tracks, weights)
        for uid, track in tracks.items():
            if not isinstance(track, EKF) or track.radar is not scanner.radar:
                raise ValueError(f'Track {uid!r} must be an EKF using the scanner radar.')
            if not track.awaiting_update:
                raise RuntimeError(f'Predict track {uid!r} before scheduling.')
        limit = min(len(tracks), self.capacity(scanner, config))
        prior_costs = {uid: track.tracking_cost() for uid, track in tracks.items()}
        if self.strategy == "priority_based":
            ranked = sorted(tracks, key=lambda uid: (
                -weights[uid], -prior_costs[uid]))
        else:
            ranked = sorted(tracks, key=lambda uid: (
                -self._wait_slots.get(uid, 0),
                -weights[uid] * prior_costs[uid]))
        objective = Objective(scanner, tracks, config, weights,
                              selected_ids=ranked[:limit])
        self._pending = objective
        self._live_tracks = dict(tracks)
        return objective

    def complete(self, objective: Objective):
        """Commit one completed revisit, after update/skip_update on every track."""
        if objective is not self._pending or self._pending is None:
            raise RuntimeError('Objective is not the outstanding scheduling plan.')
        if any(track.awaiting_update for track in self._live_tracks.values()):
            raise RuntimeError('Close every predicted track before completing the plan.')
        selected = set(objective.track_ids)
        self._wait_slots = {uid: (0 if uid in selected else self._wait_slots.get(uid, 0) + 1)
                            for uid in objective.all_track_ids}
        self.cancel()

    def cancel(self):
        """Discard outstanding plan without changing service ages or EKF states."""
        self._pending = None
        self._live_tracks = None


if __name__ == '__main__':
    from corridor import Corridor
    from radar import Radar, RadarConfig
    from scanning import ScanningConfig

    radar = Radar(Corridor([(100, 900), (200, 240)]), RadarConfig(), seed=42)
    scanner = Scanner(radar, ScanningConfig(beam_spacing_deg=5, pd = 0.8, pfa = 1e-6), seed=42)
    # Illustrative prior estimates, not ground-truth information.
    tracks = {1: EKF(radar, [300, 220, 12, 0], np.diag([25.,25.,4.,4.])),
              2: EKF(radar, [650, 230, 10, 0], np.diag([25.,25.,4.,4.]))}
    for track in tracks.values():
        track.predict()
    # Example energy budget only; not a finalized project parameter.
    objective = Objective(scanner, tracks, ObjectiveConfig(energy_max=1.0))
    p = radar.config.p0
    result = objective.evaluate([.5,.5], [p,p], p)
    print('Track order:', objective.track_ids)
    print('Decision dimension:', objective.dimension)
    print('Tracking cost (m^2):', result.tracking_cost)
    print('Scanning performance:', result.scanning_performance)
    print('Scan time (s):', result.constraints.scan_time)
    print('Total energy (J):', result.constraints.total_energy)
    print('Joint utility:', result.utility)
    print('Feasible:', result.constraints.feasible)
