"""Central experiment configuration for the 2-D civilian UAV corridor model.

SI units throughout: seconds, metres, W, J, linear SNR. Angles named *_deg
are degrees. Existing module configurations are composed, not redefined.
No simulation is run on import or when constructing a configuration.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace, asdict
from math import isfinite, isclose
from typing import Iterable

import numpy as np

from corridor import Corridor
from uav import UAV, UAVTraffic
from radar import Radar, RadarConfig, dbm_to_watts, watts_to_dbm
from ekf import EKF
from scanning import Scanner, ScanningConfig, PhysicalScanConfig
from objective import ObjectiveConfig, TrackingScheduler
from optimize import OptimizerConfig, AlternatingBayesianOptimizer


def _finite(value, name, *, positive=False, nonnegative=False):
    value = float(value)
    if (not isfinite(value) or (positive and value <= 0)
            or (nonnegative and value < 0)):
        raise ValueError(f'Invalid {name}: {value!r}.')
    return value


def _seed(value, name):
    if value is not None and (isinstance(value, (bool, np.bool_))
            or not isinstance(value, (int, np.integer)) or value < 0):
        raise ValueError(f'{name} must be a nonnegative integer or None.')
    return None if value is None else int(value)


def _id(value):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError('UAV IDs must be integers or strings.')
    return value


@dataclass(frozen=True)
class CorridorConfig:
    """Example placement; chosen dimensions are 800 m x 40 m."""
    coordinates: tuple[tuple[float, float], tuple[float, float]] = ((100., 900.), (200., 240.))
    radar_x: float = 0.
    radar_y: float = 0.

    def __post_init__(self):
        # Delegate validation to the existing geometry model.
        coords = tuple(tuple(float(x) for x in pair) for pair in self.coordinates)
        object.__setattr__(self, 'coordinates', coords)
        object.__setattr__(self, 'radar_x', _finite(self.radar_x, 'radar_x'))
        object.__setattr__(self, 'radar_y', _finite(self.radar_y, 'radar_y'))
        self.build()

    def build(self) -> Corridor:
        return Corridor(list(self.coordinates), radar_x=self.radar_x, radar_y=self.radar_y)


@dataclass(frozen=True)
class ScheduledUAVConfig:
    """Optional explicit trajectory initial conditions for scheduled traffic."""
    uav_id: int | str
    state: tuple[float, float, float, float]
    entry_time: float = 0.
    q: float = 0.

    def __post_init__(self):
        _id(self.uav_id)
        object.__setattr__(self, 'state', tuple(float(v) for v in self.state))
        object.__setattr__(self, 'entry_time', _finite(self.entry_time, 'entry_time', nonnegative=True))
        object.__setattr__(self, 'q', _finite(self.q, 'scheduled UAV q', nonnegative=True))
        self.build()

    def build(self) -> UAV:
        return UAV(self.uav_id, self.state, entry_time=self.entry_time, q=self.q)


@dataclass(frozen=True)
class TrafficConfig:
    """Choose Poisson (UAV/s) OR scheduled arrivals (seconds or explicit UAVs)."""
    arrival_mode: str
    arrival_rate: float | None = None
    arrival_times: tuple[float, ...] | None = None
    scheduled_uavs: tuple[ScheduledUAVConfig, ...] | None = None
    speed_range: tuple[float, float] = (10., 15.)
    q: float = 0.  # truth acceleration variance for automatically spawned UAVs

    def __post_init__(self):
        if self.arrival_mode not in ('poisson', 'scheduled'):
            raise ValueError('arrival_mode must be poisson or scheduled.')
        speed = tuple(float(v) for v in self.speed_range)
        if len(speed) != 2 or not all(isfinite(v) for v in speed) or not 0 < speed[0] <= speed[1]:
            raise ValueError('Require 0 < speed_min <= speed_max.')
        object.__setattr__(self, 'speed_range', speed)
        object.__setattr__(self, 'q', _finite(self.q, 'traffic q', nonnegative=True))
        if self.arrival_mode == 'poisson':
            if self.arrival_rate is None or self.arrival_times is not None or self.scheduled_uavs is not None:
                raise ValueError('Poisson mode requires arrival_rate only.')
            object.__setattr__(self, 'arrival_rate', _finite(self.arrival_rate, 'arrival_rate', nonnegative=True))
        else:
            if self.arrival_rate is not None or (self.arrival_times is None) == (self.scheduled_uavs is None):
                raise ValueError('Scheduled mode requires exactly one of arrival_times or scheduled_uavs.')
            if self.arrival_times is not None:
                times = tuple(_finite(t, 'arrival time', nonnegative=True) for t in self.arrival_times)
                object.__setattr__(self, 'arrival_times', times)
            else:
                uavs = tuple(self.scheduled_uavs)
                if not all(isinstance(u, ScheduledUAVConfig) for u in uavs):
                    raise TypeError('scheduled_uavs must contain ScheduledUAVConfig objects.')
                if len({u.uav_id for u in uavs}) != len(uavs):
                    raise ValueError('Scheduled UAV IDs must be unique.')
                object.__setattr__(self, 'scheduled_uavs', uavs)

    def build(self, corridor: Corridor, dt: float, seed: int) -> UAVTraffic:
        return UAVTraffic(corridor, arrival_mode=self.arrival_mode,
                          arrival_rate=self.arrival_rate, arrival_times=self.arrival_times,
                          uavs=None if self.scheduled_uavs is None else [u.build() for u in self.scheduled_uavs],
                          dt=dt, speed_range=self.speed_range, q=self.q, seed=seed)


@dataclass(frozen=True)
class EKFConfig:
    """Filter assumptions, independent of ground-truth acceleration variance."""
    q: float = 0.
    initial_velocity: tuple[float, float] = (0., 0.)
    velocity_std: float = 5.

    def __post_init__(self):
        v = tuple(float(x) for x in self.initial_velocity)
        if len(v) != 2 or not all(isfinite(x) for x in v):
            raise ValueError('initial_velocity must contain two finite speeds.')
        object.__setattr__(self, 'initial_velocity', v)
        object.__setattr__(self, 'q', _finite(self.q, 'EKF q', nonnegative=True))
        object.__setattr__(self, 'velocity_std', _finite(self.velocity_std, 'velocity_std', positive=True))

    def track_kwargs(self) -> dict:
        """For Scanner.initialize_track; dt is inherited from RadarConfig.T0."""
        return {'q': self.q, 'initial_velocity': self.initial_velocity,
                'velocity_std': self.velocity_std}


@dataclass(frozen=True)
class SchedulingConfig:
    strategy: str = 'age_aware_weighted'
    default_weight: float = 1.
    # Immutable (ID, weight) pairs; only active tracks are passed to Objective.
    priority_weights: tuple[tuple[int | str, float], ...] = ()

    def __post_init__(self):
        if self.strategy not in TrackingScheduler.STRATEGIES:
            raise ValueError(f'strategy must be one of {TrackingScheduler.STRATEGIES}.')
        object.__setattr__(self, 'default_weight', _finite(self.default_weight, 'default_weight', nonnegative=True))
        entries = tuple((_id(uid), _finite(w, 'priority weight', nonnegative=True))
                        for uid, w in self.priority_weights)
        if len({uid for uid, _ in entries}) != len(entries):
            raise ValueError('Duplicate priority weight IDs.')
        object.__setattr__(self, 'priority_weights', entries)

    def weights_for(self, track_ids: Iterable[int | str]) -> dict:
        overrides = dict(self.priority_weights)
        return {uid: overrides.get(uid, self.default_weight) for uid in track_ids}


@dataclass(frozen=True)
class RunSeeds:
    traffic: int
    radar: int
    scanner: int
    optimizer: int


@dataclass
class SimulationComponents:
    """Fresh runtime objects; one bundle per independent simulation run."""
    corridor: Corridor
    traffic: UAVTraffic
    radar: Radar
    scanner: Scanner
    scheduler: TrackingScheduler
    optimizer: AlternatingBayesianOptimizer
    seeds: RunSeeds


@dataclass(frozen=True)
class SimulationConfig:
    """Complete experiment; required duration, energy budget and arrival inputs.

    radar.T0 is the only revisit interval. optimizer.seed=None inherits an
    independent stream from the master seed; an explicit optimizer seed overrides
    only that stream. seed=None uses fresh entropy; record components.seeds.
    """
    duration: float
    traffic: TrafficConfig
    objective: ObjectiveConfig
    corridor: CorridorConfig = field(default_factory=CorridorConfig)
    radar: RadarConfig = field(default_factory=RadarConfig)
    ekf: EKFConfig = field(default_factory=EKFConfig)
    scanning: ScanningConfig = field(default_factory=ScanningConfig)
    scheduling: SchedulingConfig = field(default_factory=SchedulingConfig)
    optimizer: OptimizerConfig = field(default_factory=lambda: OptimizerConfig(seed=None))
    seed: int | None = 42
    # Metadata ONLY. No UCA array/phase calculation is performed in this model.
    uca_phase_angle_deg: float = 30.

    def __post_init__(self):
        for name, cls in [('traffic', TrafficConfig), ('objective', ObjectiveConfig),
                          ('corridor', CorridorConfig), ('radar', RadarConfig),
                          ('ekf', EKFConfig), ('scanning', ScanningConfig),
                          ('scheduling', SchedulingConfig), ('optimizer', OptimizerConfig)]:
            if not isinstance(getattr(self, name), cls):
                raise TypeError(f'{name} must be {cls.__name__}.')
        duration = _finite(self.duration, 'duration', positive=True)
        object.__setattr__(self, 'duration', duration)
        ratio = duration / self.radar.T0
        if not isfinite(ratio) or round(ratio) < 1 or not isclose(ratio, round(ratio), rel_tol=0., abs_tol=1e-9):
            raise ValueError('duration must be a positive integer multiple of radar.T0.')
        object.__setattr__(self, 'seed', _seed(self.seed, 'seed'))
        _seed(self.optimizer.seed, 'optimizer.seed')
        object.__setattr__(self, 'uca_phase_angle_deg', _finite(self.uca_phase_angle_deg, 'uca_phase_angle_deg'))
        r, o = self.radar, self.objective
        if o.scan_time_min > r.T0:
            raise ValueError('Minimum scanning time exceeds radar.T0.')
        low = r.p_min if o.scan_power_min is None else o.scan_power_min
        high = r.p_max if o.scan_power_max is None else o.scan_power_max
        if not r.p_min <= low <= high <= r.p_max:
            raise ValueError('Scanning power limits must lie within radar limits.')
        # At startup there may be no tracks: the entire slot is scanning.
        if o.energy_max + 1e-12 < low * r.T0:
            raise ValueError('Energy budget cannot support a scan-only revisit at minimum scanning power.')
        corridor = self.corridor.build()
        for u in self.traffic.scheduled_uavs or ():
            if not corridor.contains(*u.state[:2]):
                raise ValueError(f'Scheduled UAV {u.uav_id!r} starts outside the corridor.')

    @property
    def dt(self) -> float:
        return self.radar.T0

    @property
    def n_steps(self) -> int:
        return round(self.duration / self.dt)

    def as_dict(self) -> dict:
        """Nested experiment settings for logging; runtime seeds are separate."""
        return asdict(self)

    def build(self, *, seeds: RunSeeds | None = None) -> SimulationComponents:
        """Construct a fresh run, without predicting, measuring or optimizing.

        Supply recorded seeds to replay a run; these override all seed settings.
        With a fixed master seed, repeated builds are independent but identical.
        """
        if seeds is None:
            children = np.random.SeedSequence(self.seed).spawn(4)
            values = [int(s.generate_state(1, dtype=np.uint64)[0]) for s in children]
            if self.optimizer.seed is not None:
                values[3] = int(self.optimizer.seed)
            seeds = RunSeeds(*values)
        elif not isinstance(seeds, RunSeeds):
            raise TypeError('seeds must be RunSeeds.')
        for name, value in asdict(seeds).items():
            if _seed(value, name) is None:
                raise ValueError('Recorded run seeds must be integers.')
        corridor = self.corridor.build()
        radar = Radar(corridor, self.radar, seed=seeds.radar)
        scanner = Scanner(radar, self.scanning, seed=seeds.scanner)
        traffic = self.traffic.build(corridor, self.dt, seeds.traffic)
        scheduler = TrackingScheduler(self.scheduling.strategy)
        optimizer = AlternatingBayesianOptimizer(replace(self.optimizer, seed=seeds.optimizer))
        return SimulationComponents(corridor, traffic, radar, scanner, scheduler, optimizer, seeds)


if __name__ == '__main__':
    # Demonstration only: duration, traffic and energy budget are not finalized.
    config = SimulationConfig(duration=100.,
                              traffic=TrafficConfig('poisson', arrival_rate=0.1),
                              objective=ObjectiveConfig(energy_max=1.0),
                              scanning=ScanningConfig(beam_spacing_deg=5, pd=0.8, pfa=1e-6),
                              optimizer=OptimizerConfig(initial_samples=1, bo_evaluations=3, candidate_pool=24, max_iterations=1, seed=None))
    run = config.build()
    print(f'Revisits: {config.n_steps}; dt: {config.dt} s')
    print(f'Corridor: {run.corridor.length:g} x {run.corridor.width:g} m')
    print(f'Beam count: {run.scanner.beam_count}; required SNR: {run.scanner.required_snr:.6f}')
    print(f'Scheduler: {run.scheduler.strategy}; capacity: {run.scheduler.capacity(run.scanner, config.objective)}')
    print(f'Reference power: {watts_to_dbm(config.radar.p0):g} dBm; energy budget: {config.objective.energy_max:g} J')
    print(f'Run seeds: {run.seeds}')
