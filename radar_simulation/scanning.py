"""Corridor scanning for the 2-D civilian UAV simulation.

Power in W, dwell in s, range in m, SNR linear. Full angular sector,
uniform beam illumination, common observation time per revisit. Coverage
is deterministic; discovery is an environment-only operation.
"""
from dataclasses import dataclass
from math import isfinite, pi

import numpy as np
from scipy.constants import Boltzmann
from scipy.optimize import brentq
from scipy.stats import chi2, ncx2

from radar import Radar


def _number(value, name, positive=False):
    value = float(value)
    if not isfinite(value) or value < 0 or (positive and value == 0):
        raise ValueError(f'{name} must be finite and {"positive" if positive else "nonnegative"}.')
    return value


@dataclass(frozen=True)
class PhysicalScanConfig:
    """Explicit radar-equation parameters, all linear SI units.

    Gains and loss are linear ratios, not dB; power is dwell-averaged.
    Constant RCS and ideal coherent integration are assumed.
    """
    Gt: float
    Gr: float
    wavelength: float
    rcs: float
    loss: float
    noise_temperature: float

    def __post_init__(self):
        for name in ('Gt', 'Gr', 'wavelength', 'rcs', 'loss', 'noise_temperature'):
            object.__setattr__(self, name, _number(getattr(self, name), name, True))
        if self.loss < 1:
            raise ValueError('loss must be a linear loss factor >= 1.')

    @property
    def coefficient(self):
        return (self.Gt * self.Gr * self.wavelength**2 * self.rcs /
                ((4*pi)**3 * self.loss * Boltzmann * self.noise_temperature))


@dataclass(frozen=True)
class ScanningConfig:
    """Set beam spacing and desired detection/false-alarm probabilities.

    No hardware or probability defaults are presumed. The default threshold
    is computed for one coherently integrated complex sample, unknown phase,
    nonfluctuating amplitude, square-law detector. An external linear SNR
    threshold (e.g. from Shnidman) can instead be supplied in threshold mode.
    """
    beam_spacing_deg: float
    pd: float
    pfa: float
    detection_mode: str = 'threshold'
    required_snr: float | None = None
    physical: PhysicalScanConfig | None = None

    def __post_init__(self):
        phi = _number(self.beam_spacing_deg, 'beam_spacing_deg', True)
        if phi > 360:
            raise ValueError('beam_spacing_deg must not exceed 360.')
        object.__setattr__(self, 'beam_spacing_deg', phi)
        pd, pfa = float(self.pd), float(self.pfa)
        if not 0 < pfa < pd < 1:
            raise ValueError('Require 0 < pfa < pd < 1.')
        object.__setattr__(self, 'pd', pd)
        object.__setattr__(self, 'pfa', pfa)
        if self.detection_mode not in ('threshold', 'probabilistic'):
            raise ValueError("detection_mode must be 'threshold' or 'probabilistic'.")
        if self.required_snr is not None:
            object.__setattr__(self, 'required_snr', _number(self.required_snr, 'required_snr', True))
            if self.detection_mode != 'threshold':
                raise ValueError('External SNR threshold requires threshold detection mode.')
        if self.physical is not None and not isinstance(self.physical, PhysicalScanConfig):
            raise TypeError('physical must be a PhysicalScanConfig or None.')


@dataclass(frozen=True)
class ScanMetrics:
    scan_time: float
    power: float
    beam_count: int
    beam_dwell: float
    required_snr: float
    max_range: float
    detectable_area: float
    coverage: float
    energy: float


@dataclass(frozen=True)
class Detection:
    """No true state or true range exposed; ID is idealized association."""
    uav_id: int | str
    measurement: np.ndarray
    beam_dwell: float
    power: float


class Scanner:
    def __init__(self, radar: Radar, config: ScanningConfig, seed=None):
        self.radar = radar
        self.corridor = radar.corridor
        self.config = config
        detect_seed, measurement_seed = np.random.SeedSequence(seed).spawn(2)
        self.rng = np.random.default_rng(detect_seed)
        self.measurement_rng = np.random.default_rng(measurement_seed)
        self._threshold = float(chi2.isf(config.pfa, 2))
        self._required_snr = (config.required_snr if config.required_snr is not None
                              else self._solve_required_snr())

    @property
    def beam_count(self):
        return self.corridor.beam_count(self.config.beam_spacing_deg)

    @property
    def required_snr(self):
        return self._required_snr

    @property
    def reference_coefficient(self):
        c = self.radar.config
        return c.snr0 * c.r0**4 / (c.p0 * c.tau0)

    @property
    def coefficient(self):
        return (self.reference_coefficient if self.config.physical is None
                else self.config.physical.coefficient)

    def _detector_pd(self, snr):
        return float(ncx2.sf(self._threshold, 2, 2*snr))

    def _solve_required_snr(self):
        hi = 1.0
        while self._detector_pd(hi) < self.config.pd:
            hi *= 2
            if hi > 1e12:
                raise ValueError('Detection threshold could not be bracketed.')
        return float(brentq(lambda s: self._detector_pd(s) - self.config.pd,
                            0., hi, xtol=1e-12))

    def remaining_scan_time(self, tracking_dwells):
        """Remaining revisit time, rejecting infeasible tracking time."""
        values = np.asarray(tracking_dwells, dtype=float)
        if values.ndim != 1 or not np.isfinite(values).all() or (values < 0).any():
            raise ValueError('tracking_dwells must be a nonnegative finite vector.')
        remaining = self.radar.config.T0 - float(values.sum())
        if remaining < -1e-12:
            raise ValueError('Tracking time exceeds revisit interval.')
        return max(0., remaining)

    def beam_dwell(self, scan_time):
        tau = _number(scan_time, 'scan_time')
        if tau > self.radar.config.T0:
            raise ValueError('scan_time exceeds revisit interval.')
        return tau / self.beam_count

    def snr(self, range_m, scan_time, power):
        r = _number(range_m, 'range_m', True)
        p = _number(power, 'power')
        tau = self.beam_dwell(scan_time)
        if tau == 0 or p == 0:
            return 0.
        return _number(self.coefficient * p * tau / r**4, 'scanning SNR', True)

    def max_detectable_range(self, scan_time, power):
        p = _number(power, 'power')
        tau = self.beam_dwell(scan_time)
        return _number((self.coefficient * p * tau / self.required_snr)**0.25,
                       'detectable range')

    def evaluate(self, scan_time, power):
        """Pure deterministic calculation for candidate resource allocations.

        Power bounds and global energy feasibility are scheduler duties.
        """
        tau, p = float(scan_time), _number(power, 'power')
        beam = self.beam_dwell(tau)
        radius = self.max_detectable_range(tau, p)
        area = self.corridor.detectable_area(radius)
        return ScanMetrics(tau, p, self.beam_count, beam, self.required_snr,
                           radius, area, area / self.corridor.area, tau*p)

    def coverage_fraction(self, scan_time, power):
        return self.evaluate(scan_time, power).coverage

    def detection_probability(self, range_m, scan_time, power):
        """Probability for the chosen discovery model, not a false plot rate.

        Threshold mode idealizes discovery as deterministic within Rmax.
        Probabilistic mode uses the square-law model, including outside Rmax.
        No observations are produced at zero allocated resources.
        """
        snr = self.snr(range_m, scan_time, power)
        if snr == 0:
            return 0.
        if self.config.detection_mode == 'threshold':
            return float(snr >= self.required_snr)
        return self._detector_pd(snr)

    def scan(self, active_uavs, tracked_ids, scan_time, power):
        """Environment-only discovery using UAVTraffic.active mapping.

        Returns ideal-associated noisy measurements of untracked UAVs only.
        Does not create tracks, mutate UAVs, or simulate clutter/false plots.
        Detection and measurement noise are independent in this abstraction.
        """
        metrics = self.evaluate(scan_time, power)
        if metrics.beam_dwell == 0 or metrics.power == 0:
            return []
        tracked = set(tracked_ids)
        detections = []
        for uid, uav in active_uavs.items():
            if uid in tracked or not self.corridor.contains(*uav.position):
                continue
            if np.hypot(*(uav.position - self.radar.position)) == 0:
                # Range/azimuth undefined at exact radar coincidence.
                continue
            z = self.radar.h(uav.state)
            probability = self.detection_probability(z[0], scan_time, power)
            found = (probability == 1. or (probability > 0. and self.rng.random() < probability))
            if not found:
                continue
            # Scan-specific SNR drives measurement noise, with the existing
            # tracking range/angle noise coefficients as a provisional model.
            c = self.radar.config
            snr = self.snr(z[0], scan_time, power)
            z += self.measurement_rng.normal(0., np.sqrt([c.sigma_r0_sq/snr,
                                                        c.sigma_theta0_sq/snr]))
            z[1] = (z[1]+pi) % (2*pi)-pi
            # Invalid negative measured ranges cannot initialize the EKF.
            if z[0] <= 0 or not np.isfinite(z).all():
                continue
            detections.append(Detection(uid, z, metrics.beam_dwell, metrics.power))
        return detections

    def initialize_track(self, detection: Detection, **ekf_kwargs):
        """Initialize EKF using scan measurement and measured-range covariance.

        For physical mode, equivalent reference-model power reproduces the
        scan SNR in EKF.from_measurement; it is not actual allocated power.
        """
        from ekf import EKF
        equivalent_power = detection.power * self.coefficient / self.reference_coefficient
        return EKF.from_measurement(self.radar, detection.measurement,
                                    detection.beam_dwell, equivalent_power,
                                    **ekf_kwargs)


if __name__ == '__main__':
    from corridor import Corridor
    from radar import RadarConfig
    from uav import UAV, UAVTraffic

    # Illustrative inputs only, not standardized or finalized parameters.
    corridor = Corridor([(100, 900), (200, 240)])
    radar = Radar(corridor, RadarConfig(), seed=42)
    scanner = Scanner(radar, ScanningConfig(beam_spacing_deg=5., pd=.9, pfa=1e-6), seed=42)
    traffic = UAVTraffic(corridor, uavs=[UAV(1, [100, 220, 10, 0]),
                                         UAV(2, [800, 220, 10, 0])], seed=42)
    tau_s = scanner.remaining_scan_time([.5, .5])
    metrics = scanner.evaluate(tau_s, radar.config.p0)
    print(f'Beams: {metrics.beam_count}')
    print(f'Scan time: {metrics.scan_time:.3f} s; beam dwell: {metrics.beam_dwell:.6f} s')
    print(f'Required SNR: {metrics.required_snr:.6f} linear')
    print(f'Maximum range: {metrics.max_range:.3f} m')
    print(f'Detectable area: {metrics.detectable_area:.3f} m^2')
    print(f'Coverage: {metrics.coverage:.6f}; energy: {metrics.energy:.6f} J')
    detections = scanner.scan(traffic.active, set(), tau_s, radar.config.p0)
    print('Discovered UAVs:', [d.uav_id for d in detections])
    tracks = {d.uav_id: scanner.initialize_track(d) for d in detections}
    print('Initialized tracks:', list(tracks))
