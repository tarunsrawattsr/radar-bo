"""Single-UAV extended Kalman filter for the civilian corridor simulation.

State [x, y, vx, vy]; measurements [range (m), azimuth (rad)].
One instance per detected UAV. No ground-truth inputs, detection, association,
or resource scheduling. Candidate covariance evaluations never mutate the filter.
"""
from __future__ import annotations

import numpy as np
from radar import Radar, wrap_angle
from uav import motion_matrices


def _vector(value, size, name):
    a = np.array(value, dtype=float, copy=True)
    if a.shape != (size,) or not np.isfinite(a).all():
        raise ValueError(f'{name} must be a finite vector of length {size}.')
    return a


def _covariance(value, size, name):
    a = np.array(value, dtype=float, copy=True)
    if a.shape != (size, size) or not np.isfinite(a).all():
        raise ValueError(f'{name} must be a finite {size}x{size} matrix.')
    if not np.allclose(a, a.T, rtol=1e-10, atol=1e-12):
        raise ValueError(f'{name} must be symmetric.')
    a = (a + a.T) / 2
    scale = max(1., np.linalg.norm(a, ord=2))
    if np.linalg.eigvalsh(a)[0] < -1e-10 * scale:
        raise ValueError(f'{name} must be positive semidefinite.')
    return a


class EKF:
    """Estimate one UAV using an existing Radar object.

    Initial state/covariance are posterior quantities at the initialization
    timestamp. predict() opens a new revisit; update() or skip_update() closes
    it. Candidate evaluations can be repeated while the revisit is open.
    q is the filter's assumed acceleration variance, not the true UAV's q.
    """

    def __init__(self, radar: Radar, initial_state, initial_covariance,
                 q: float = 0.0, dt: float | None = None):
        self.radar = radar
        self.dt = float(radar.config.T0 if dt is None else dt)
        self.q = float(q)
        motion_matrices(self.dt, self.q)
        self._x = _vector(initial_state, 4, 'initial_state')
        self._P = _covariance(initial_covariance, 4, 'initial_covariance')
        radar.h(self._x)  # fail clearly if initialized at the radar location
        self._pending = False

    @classmethod
    def from_measurement(cls, radar: Radar, measurement, dwell_time, power,
                         *, initial_velocity=(0., 0.), velocity_std=5.,
                         q=0., dt=None):
        """Initialize using the first observation, not a ground-truth state.

        R is approximated using the measured range. The position covariance
        is obtained by first-order polar-to-Cartesian transformation.
        initial_velocity and velocity_std encode a prior, not measured velocity.
        velocity_std is a provisional isotropic per-axis standard deviation.
        """
        r, theta = _vector(measurement, 2, 'measurement')
        if r <= 0:
            raise ValueError('Initial measured range must be positive.')
        v = _vector(initial_velocity, 2, 'initial_velocity')
        velocity_std = float(velocity_std)
        if not np.isfinite(velocity_std) or velocity_std <= 0:
            raise ValueError('velocity_std must be finite and positive.')
        c, s = np.cos(theta), np.sin(theta)
        pos = radar.position + r * np.array([c, s])
        R = radar.measurement_covariance(r, dwell_time, power)
        J = np.array([[c, -r*s], [s, r*c]])
        P = np.zeros((4, 4))
        P[:2, :2] = J @ R @ J.T
        P[2:, 2:] = velocity_std**2 * np.eye(2)
        return cls(radar, np.r_[pos, v], P, q=q, dt=dt)

    @property
    def state(self):
        """Current estimate (prior after predict, posterior otherwise)."""
        return self._x.copy()

    @property
    def covariance(self):
        return self._P.copy()

    @property
    def awaiting_update(self):
        return self._pending

    def _require_prediction(self):
        if not self._pending:
            raise RuntimeError('Call predict() before evaluating or updating a revisit.')

    def predict(self, dt=None):
        """Advance once to the next observation timestamp."""
        if self._pending:
            raise RuntimeError('Close previous revisit with update() or skip_update().')
        F, Q = motion_matrices(self.dt if dt is None else float(dt), self.q)
        x = F @ self._x
        P = F @ self._P @ F.T + Q
        self._x = _vector(x, 4, 'predicted state')
        self._P = _covariance((P + P.T) / 2, 4, 'predicted covariance')
        self._pending = True
        return self.state, self.covariance

    def _candidate(self, dwell_time, power):
        self._require_prediction()
        tau, p = float(dwell_time), float(power)
        if not np.isfinite([tau, p]).all() or tau < 0 or p < 0:
            raise ValueError('Dwell time and power must be finite and nonnegative.')
        if tau == 0 or p == 0:
            return None, self._P.copy()
        H = self.radar.jacobian(self._x)
        R = self.radar.predicted_covariance(self._x, tau, p)
        PHt = self._P @ H.T
        S = H @ PHt + R
        # K = PHt @ inv(S), without forming an explicit inverse.
        K = np.linalg.solve(S, PHt.T).T
        A = np.eye(4) - K @ H
        P = A @ self._P @ A.T + K @ R @ K.T
        P = (P + P.T) / 2
        return K, P

    def posterior_covariance(self, dwell_time, power):
        """Expected posterior P for a candidate; no measurements or mutation.

        Zero dwell/power represents no measurement and returns the prior P.
        Resource bounds and global budgets are the scheduler's responsibility.
        """
        return self._candidate(dwell_time, power)[1]

    def candidate_cost(self, dwell_time, power):
        """Predicted positional uncertainty (m^2), for a candidate allocation."""
        return float(np.trace(self.posterior_covariance(dwell_time, power)[:2, :2]))

    def tracking_cost(self):
        """Trace of current positional covariance (prior or posterior), m^2."""
        return float(np.trace(self._P[:2, :2]))

    def update(self, measurement, dwell_time, power):
        """Apply one actual observation and close the revisit.

        Use the same estimated-range R as candidate evaluation, never the
        environment's true range. Azimuth innovation is wrapped to [-pi, pi).
        A missing observation must be handled with skip_update().
        """
        self._require_prediction()
        z = _vector(measurement, 2, 'measurement')
        K, P = self._candidate(dwell_time, power)
        if K is None:
            raise ValueError('No measurement at zero power or dwell; call skip_update().')
        innovation = z - self.radar.h(self._x)
        innovation[1] = wrap_angle(innovation[1])
        x = _vector(self._x + K @ innovation, 4, 'posterior state')
        P = _covariance(P, 4, 'posterior covariance')
        self._x, self._P = x, P
        self._pending = False
        return self.state, self.covariance

    def skip_update(self):
        """Close a revisit without an observation, retaining prior state/P."""
        self._require_prediction()
        self._pending = False
        return self.state, self.covariance


if __name__ == '__main__':
    from corridor import Corridor
    from radar import RadarConfig
    from uav import UAV

    corridor = Corridor([(100, 900), (200, 240)])
    radar = Radar(corridor, RadarConfig(), seed=42)
    uav = UAV(1, [100, 220, 12, 0])
    tau, p = 0.5, radar.config.p0
    z = radar.measure(uav.state, tau, p)
    # Known association and available observation are assumed in this demo.
    ekf = EKF.from_measurement(radar, z, tau, p, q=0.)
    print(' time(s) | prior cost | posterior cost | position error (m)')
    errors = []
    for slot in range(1, 21):
        uav.propagate(ekf.dt)
        ekf.predict()
        prior = ekf.tracking_cost()
        candidate = ekf.candidate_cost(tau, p)
        z = radar.measure(uav.state, tau, p)
        ekf.update(z, tau, p)
        error = np.linalg.norm(uav.position - ekf.state[:2])
        errors.append(error)
        assert np.isclose(candidate, ekf.tracking_cost())
        if slot in (1, 2, 4, 8, 12, 16, 20):
            print(f'{slot*ekf.dt:8.1f} | {prior:10.5f} | {ekf.tracking_cost():14.5f} | {error:18.5f}')
    print(f'Position RMSE: {np.sqrt(np.mean(np.square(errors))):.6f} m')
