"""Ground-truth UAV motion and scheduled or Poisson traffic in a 2D corridor.

State order: [x, y, vx, vy]. SI units throughout. No radar detection or EKF
estimation is performed here. The traffic manager owns true UAV states.
"""
from collections import deque
from dataclasses import dataclass, field
from math import isfinite, inf

import numpy as np

from corridor import Corridor


def motion_matrices(dt: float, q: float = 0.0):
    """Return F and Q for independent per-step Gaussian acceleration.

    q is the acceleration variance in (m/s^2)^2, not standard deviation.
    """
    if not isfinite(dt) or dt <= 0:
        raise ValueError("dt must be finite and positive.")
    if not isfinite(q) or q < 0:
        raise ValueError("q must be finite and nonnegative.")
    F = np.array([[1, 0, dt, 0],
                  [0, 1, 0, dt],
                  [0, 0, 1, 0],
                  [0, 0, 0, 1]], dtype=float)
    G = np.array([[dt**2 / 2, 0],
                  [0, dt**2 / 2],
                  [dt, 0],
                  [0, dt]], dtype=float)
    Q = q * (G @ G.T)
    return F, Q


@dataclass
class UAV:
    """A single UAV's true state initialized at its entry time.

    q=0 gives deterministic constant velocity. Positive q introduces
    independent Gaussian acceleration in x and y at each propagation step.
    """
    uav_id: int | str
    state: np.ndarray
    entry_time: float = 0.0
    q: float = 0.0
    exit_time: float | None = field(default=None, init=False)

    def __post_init__(self):
        self.state = np.array(self.state, dtype=float, copy=True)
        if self.state.shape != (4,) or not np.isfinite(self.state).all():
            raise ValueError("state must contain four finite values [x, y, vx, vy].")
        if not isfinite(self.entry_time) or self.entry_time < 0:
            raise ValueError("entry_time must be finite and nonnegative.")
        if not isfinite(self.q) or self.q < 0:
            raise ValueError("q must be finite and nonnegative.")

    @property
    def position(self):
        return self.state[:2].copy()

    @property
    def velocity(self):
        return self.state[2:].copy()

    @property
    def speed(self):
        return float(np.linalg.norm(self.velocity))

    def is_inside(self, corridor: Corridor):
        return corridor.contains(*self.position)

    def propagate(self, dt: float, rng: np.random.Generator | None = None):
        """Advance true state by dt and return a copy of the new state.

        Sample the two acceleration components directly instead of sampling
        the singular 4x4 covariance Q. Both methods have the same distribution.
        """
        F, _ = motion_matrices(dt, self.q)
        self.state = F @ self.state
        if self.q > 0:
            if rng is None:
                rng = np.random.default_rng()
            a = rng.normal(0.0, np.sqrt(self.q), size=2)
            self.state[:2] += 0.5 * dt**2 * a
            self.state[2:] += dt * a
        return self.state.copy()


class UAVTraffic:
    """Manage scheduled or homogeneous Poisson UAV arrivals.

    Select arrival_mode="poisson" with arrival_rate (UAVs/s), or
    arrival_mode="scheduled" with either arrival_times (seconds) or uavs
    (individual UAV objects with explicit entry_time and initial state).
    If arrival_mode is omitted, infer it from the supplied arguments.
    Scheduled times may be unsorted or repeated; time-zero arrivals are
    available immediately in initial_entries and active. Custom UAVs are
    copied so the same input scenario can be reused in separate simulations.

    Automatically generated UAVs enter at x_min with uniform y and positive
    x velocity from speed_range (m/s), zero lateral velocity, and variance q.
    Both arrival modes use the same propagation and departure logic. New
    UAVs propagate only for the elapsed time since their continuous entry.
    Exits are recorded at the first revisit outside the corridor, not at
    the exact boundary-crossing instant. No collision avoidance, lane
    keeping, detection or capacity limit is used.
    """

    def __init__(self, corridor: Corridor, arrival_rate: float | None = None,
                 dt: float = 2.5, speed_range=(10.0, 15.0),
                 q: float = 0.0, seed: int | None = None, *,
                 arrival_mode: str | None = None, arrival_times=None,
                 uavs=None):
        motion_matrices(dt, q)
        if arrival_mode is None:
            arrival_mode = ("scheduled" if arrival_times is not None or
                            uavs is not None else "poisson")
        if arrival_mode not in ("scheduled", "poisson"):
            raise ValueError("arrival_mode must be 'scheduled' or 'poisson'.")
        if arrival_mode == "poisson":
            if arrival_times is not None or uavs is not None:
                raise ValueError("Poisson mode does not accept a schedule.")
            if arrival_rate is None or not isfinite(arrival_rate) or arrival_rate < 0:
                raise ValueError("arrival_rate must be finite and nonnegative (UAVs/s).")
        else:
            if arrival_rate is not None:
                raise ValueError("Scheduled mode does not accept arrival_rate.")
            if (arrival_times is None) == (uavs is None):
                raise ValueError("Scheduled mode requires exactly one of arrival_times or uavs.")
        try:
            v_min, v_max = map(float, speed_range)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("speed_range must contain two speeds in m/s.") from exc
        if not (isfinite(v_min) and isfinite(v_max) and 0 < v_min <= v_max):
            raise ValueError("speed_range must satisfy 0 < v_min <= v_max.")

        self.corridor = corridor
        self.dt = float(dt)
        self.arrival_mode = arrival_mode
        self.arrival_rate = None if arrival_rate is None else float(arrival_rate)
        self.speed_range = (v_min, v_max)
        self.q = float(q)

        # Independent streams prevent motion or spawn draws from changing
        # the arrival sequence when comparing different motion parameters.
        arrival_seed, spawn_seed, motion_seed = np.random.SeedSequence(seed).spawn(3)
        self.arrival_rng = np.random.default_rng(arrival_seed)
        self.spawn_rng = np.random.default_rng(spawn_seed)
        self.rng = np.random.default_rng(motion_seed)

        self.slot = 0
        self.active: dict[int | str, UAV] = {}
        self.departed: dict[int | str, UAV] = {}
        self.initial_entries: list[UAV] = []
        self.total_arrivals = 0
        self._next_id = 1
        self._schedule = deque()
        if self.arrival_mode == "poisson":
            self._next_arrival_time = self._sample_interarrival()
        else:
            if arrival_times is not None:
                try:
                    times = [float(t) for t in arrival_times]
                except (TypeError, ValueError, OverflowError) as exc:
                    raise ValueError("arrival_times must be an iterable of times in seconds.") from exc
                if not all(isfinite(t) and t >= 0 for t in times):
                    raise ValueError("Scheduled times must be finite and nonnegative.")
                events = [(t, None) for t in times]
            else:
                events = []
                ids = set()
                for original in uavs:
                    if not isinstance(original, UAV):
                        raise ValueError("uavs must contain UAV objects.")
                    if not isinstance(original.uav_id, (int, str)):
                        raise ValueError("UAV IDs must be integers or strings.")
                    if original.uav_id in ids:
                        raise ValueError("Scheduled UAV IDs must be unique.")
                    ids.add(original.uav_id)
                    # Revalidate state in case the supplied UAV was modified.
                    uav = UAV(original.uav_id, original.state,
                              entry_time=original.entry_time, q=original.q)
                    if not uav.is_inside(self.corridor):
                        raise ValueError("Scheduled UAV initial positions must be inside the corridor.")
                    events.append((uav.entry_time, uav))
            self._schedule = deque(sorted(events, key=lambda event: event[0]))
            self._next_arrival_time = self._schedule[0][0] if self._schedule else inf
            # A scheduled UAV entering at t=0 must be visible before step().
            self._process_arrivals(self.initial_entries, [])

    @property
    def time(self):
        return self.slot * self.dt

    def _sample_interarrival(self):
        """Exponential waiting time with mean 1 / arrival_rate seconds."""
        if self.arrival_rate == 0:
            return inf
        return float(self.arrival_rng.exponential(1.0 / self.arrival_rate))

    def _spawn(self, entry_time):
        y = self.spawn_rng.uniform(self.corridor.y_min, self.corridor.y_max)
        vx = self.spawn_rng.uniform(*self.speed_range)
        uav = UAV(self._next_id, [self.corridor.x_min, y, vx, 0.0],
                  entry_time=entry_time, q=self.q)
        self._next_id += 1
        self.total_arrivals += 1
        return uav

    def _remove_if_outside(self, uav, departed):
        if not uav.is_inside(self.corridor):
            uav.exit_time = self.time
            self.departed[uav.uav_id] = self.active.pop(uav.uav_id)
            departed.append(uav)

    def step(self):
        """Advance one revisit; return (entered UAVs, departed UAVs).

        An entered UAV's entry_time is its actual continuous arrival time;
        its state is propagated to the current revisit. If it has already
        left by this revisit, it appears in both event lists, not in active.
        """
        self.slot += 1
        entered, departed = [], []

        for uav in list(self.active.values()):
            uav.propagate(self.dt, self.rng)
            self._remove_if_outside(uav, departed)

        self._process_arrivals(entered, departed)
        return entered, departed

    def _process_arrivals(self, entered, departed):
        """Activate all due events using a common path for both modes."""
        while self._next_arrival_time <= self.time:
            entry_time = self._next_arrival_time
            if self.arrival_mode == "scheduled":
                _, uav = self._schedule.popleft()
                if uav is None:
                    uav = self._spawn(entry_time)
                else:
                    self.total_arrivals += 1
                self._next_arrival_time = (self._schedule[0][0]
                                           if self._schedule else inf)
            else:
                uav = self._spawn(entry_time)
                self._next_arrival_time = entry_time + self._sample_interarrival()

            self.active[uav.uav_id] = uav
            entered.append(uav)
            elapsed = self.time - entry_time
            if elapsed > 0:
                uav.propagate(elapsed, self.rng)
            self._remove_if_outside(uav, departed)

    def snapshot(self):
        """Return independent copies of current true states, keyed by ID."""
        return {uav_id: uav.state.copy() for uav_id, uav in self.active.items()}


if __name__ == "__main__":
    # Example parameters only; arrival times, rate and speeds are configurable.
    corridor = Corridor([(100, 900), (200, 240)])
    common = dict(dt=2.5, speed_range=(10.0, 15.0), q=0.0, seed=42)
    scenarios = [
        UAVTraffic(corridor, arrival_mode="scheduled",
                   arrival_times=[0, 20, 40, 60, 80], **common),
        UAVTraffic(corridor, arrival_mode="poisson", arrival_rate=0.05, **common),
    ]
    for traffic in scenarios:
        print(f"\nMode: {traffic.arrival_mode}")
        print(f"t={traffic.time:.1f} s | active={len(traffic.active)} | "
              f"entered={[(u.uav_id, u.entry_time) for u in traffic.initial_entries]}")
        for _ in range(40):
            entered, departed = traffic.step()
            if entered or departed:
                print(f"t={traffic.time:.1f} s | active={len(traffic.active)} | "
                      f"entered={[(u.uav_id, round(u.entry_time, 3)) for u in entered]} | "
                      f"departed={[u.uav_id for u in departed]}")
        print(f"Total arrivals: {traffic.total_arrivals}")
