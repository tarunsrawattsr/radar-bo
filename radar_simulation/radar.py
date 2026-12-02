"""Range/azimuth measurement model for a 2-D civilian UAV traffic simulation.

SI units; azimuth in radians, SNR in linear units. No scanning, track
association, filtering, scheduling or resource optimization is done here.
Default reference SNR and power limits are configurable project parameters.
Power values used in calculations are in watts (effective dwell averages).
"""
from dataclasses import dataclass
from math import isfinite

import numpy as np

from corridor import Corridor


def _positive(value, name):
    value = float(value)
    if not isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive.")
    return value


def _nonnegative(value, name):
    value = float(value)
    if not isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and nonnegative.")
    return value


def db_to_linear(snr_db):
    """Convert a finite SNR in dB to a positive linear ratio."""
    snr_db = float(snr_db)
    if not isfinite(snr_db):
        raise ValueError("snr_db must be finite.")
    with np.errstate(over='ignore', under='ignore'):
        return _positive(np.power(10.0, snr_db / 10.0), 'linear SNR')


def dbm_to_watts(power_dbm):
    """Convert finite power in dBm to watts."""
    power_dbm = float(power_dbm)
    if not isfinite(power_dbm):
        raise ValueError('power_dbm must be finite.')
    with np.errstate(over='ignore', under='ignore'):
        return _positive(np.power(10.0, (power_dbm - 30.0) / 10.0), 'power (W)')


def watts_to_dbm(power_w):
    """Convert strictly positive power in watts to dBm."""
    return float(10.0 * np.log10(_positive(power_w, 'power (W)')) + 30.0)


def wrap_angle(angle):
    """Map azimuth to [-pi, pi), for measurement and EKF residuals."""
    return (angle + np.pi) % (2 * np.pi) - np.pi


@dataclass(frozen=True)
class RadarConfig:
    """Tracking parameters; reference SNR is linear, reference power in W.

    The paper supplies r0, tau0, sigma_r0_sq, sigma_theta0_sq and T0.
    snr0, p0, p_min and p_max default to the project-selected values.
    T0 is metadata for the common revisit; traffic and scheduler must use
    the same value. Power limits are exposed for the future scheduler;
    the SNR equation remains independent of resource feasibility.
    """
    snr0: float = 3.5  # linear, approximately 5.44 dB
    p0: float = dbm_to_watts(23.0)
    r0: float = 3000.0
    tau0: float = 1.0
    sigma_r0_sq: float = 100.0
    sigma_theta0_sq: float = 4e-4
    T0: float = 2.5
    p_min: float = dbm_to_watts(6.0)
    p_max: float = dbm_to_watts(46.0)

    def __post_init__(self):
        for name in ('snr0', 'p0', 'r0', 'tau0', 'sigma_r0_sq',
                     'sigma_theta0_sq', 'T0', 'p_min', 'p_max'):
            object.__setattr__(self, name, _positive(getattr(self, name), name))
        if self.p_min > self.p_max:
            raise ValueError('p_min must not exceed p_max.')

    def is_power_feasible(self, power):
        """Check active-task power (W); zero denotes no transmission."""
        p = _nonnegative(power, 'power')
        return self.p_min <= p <= self.p_max


class Radar:
    """Stationary monostatic radar, located at the corridor's radar position.

    The measurement functions accept a state [x, y, vx, vy] in the same
    Cartesian frame as Corridor and UAV. Only x and y enter measurements.
    Deterministic methods accept true or estimated states as appropriate;
    measure() is called with truth only by the environment, not the optimizer.
    """
    def __init__(self, corridor: Corridor, config: RadarConfig,
                 seed: int | None = None):
        self.corridor = corridor
        self.config = config
        self.rng = np.random.default_rng(seed)

    @property
    def position(self):
        return np.array([self.corridor.radar_x, self.corridor.radar_y], dtype=float)

    def _geometry(self, state):
        state = np.asarray(state, dtype=float)
        if state.shape != (4,) or not np.isfinite(state).all():
            raise ValueError('state must contain four finite values [x, y, vx, vy].')
        dx, dy = state[:2] - self.position
        r = _positive(np.hypot(dx, dy), 'range (radar and target must not coincide)')
        return dx, dy, r

    def h(self, state):
        """Ideal measurement [range (m), azimuth (rad)]."""
        dx, dy, r = self._geometry(state)
        return np.array([r, wrap_angle(np.arctan2(dy, dx))])

    def jacobian(self, state):
        """2x4 measurement Jacobian, normally evaluated at predicted state."""
        dx, dy, r = self._geometry(state)
        return np.array([[dx / r, dy / r, 0.0, 0.0],
                         [-dy / r / r, dx / r / r, 0.0, 0.0]])

    def snr(self, range_m, dwell_time, power):
        """Linear tracking SNR; zero resource gives zero SNR.

        power is effective dwell-averaged transmission power (W), and
        dwell_time is in seconds. No interference is modeled.
        For allocation feasibility, use config.is_power_feasible(power).
        """
        r = _positive(range_m, 'range_m')
        tau = _nonnegative(dwell_time, 'dwell_time')
        p = _nonnegative(power, 'power')
        if tau == 0 or p == 0:
            return 0.0
        c = self.config
        with np.errstate(over='ignore', under='ignore', invalid='ignore'):
            value = c.snr0 * (p / c.p0) * (tau / c.tau0) * np.power(c.r0 / r, 4)
        return _positive(value, 'computed SNR')

    def measurement_covariance(self, range_m, dwell_time, power):
        """Return the 2x2 noise covariance R without sampling any noise.

        A zero-power or zero-dwell task has no measurement: the caller
        must skip the EKF update rather than use an infinite covariance.
        """
        snr = self.snr(range_m, dwell_time, power)
        if snr == 0:
            raise ValueError('No measurement covariance for zero power or dwell time.')
        c = self.config
        with np.errstate(over='ignore', under='ignore'):
            vr = np.divide(c.sigma_r0_sq, snr)
            va = np.divide(c.sigma_theta0_sq, snr)
        return np.diag([_positive(vr, 'range variance'), _positive(va, 'angle variance')])

    def predicted_covariance(self, predicted_state, dwell_time, power):
        """Deterministic R computed using estimated range, for EKF/BO."""
        r = self._geometry(predicted_state)[2]
        return self.measurement_covariance(r, dwell_time, power)

    def measure(self, true_state, dwell_time, power):
        """Generate one noisy [range, azimuth] observation using true range.

        This conditional measurement model assumes an observation exists;
        it is not a detection/missed-detection model. Gaussian range noise
        is left unclipped to preserve the assumed distribution; azimuth is
        wrapped. The true covariance is not returned to the estimator.
        """
        z = self.h(true_state)
        R = self.measurement_covariance(z[0], dwell_time, power)
        z += self.rng.normal(0.0, np.sqrt(np.diag(R)), size=2)
        z[1] = wrap_angle(z[1])
        return z


if __name__ == '__main__':
    from uav import UAV

    corridor = Corridor([(100, 900), (200, 240)])
    # Project-selected reference parameters; not a calibrated radar model.
    config = RadarConfig()
    radar = Radar(corridor, config, seed=42)
    uav = UAV(uav_id=1, state=[500, 220, 12, 0])
    dwell_time, power = 0.5, config.p0
    print(f'Reference SNR: {config.snr0:g} ({10*np.log10(config.snr0):.6f} dB)')
    print(f'Power limits (W): [{config.p_min:.9g}, {config.p_max:.9g}]')
    print(f'Reference power (W): {config.p0:.9g}')
    ideal = radar.h(uav.state)
    print('Radar position:', radar.position)
    print('True UAV state:', uav.state)
    print('Ideal range and azimuth:', ideal)
    print('SNR (linear):', radar.snr(ideal[0], dwell_time, power))
    print('Measurement covariance:\n', radar.measurement_covariance(ideal[0], dwell_time, power))
    print('Noisy measurement:', radar.measure(uav.state, dwell_time, power))
