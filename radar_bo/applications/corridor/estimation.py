"""M8D: corridor scenario <-> existing state-estimation integration.

Connects the corridor scenario generator with the EXISTING measurement model,
SNR-based noise model (approved synthetic SNR0 normalization) and EKF —
no new filter, no power-dependent sensing optimization. The
``measurement_driven`` initialization policy (approved methodology) is used;
the implemented policy requires an explicitly configured velocity prior
(the approved finite-difference wiring is still pending), so the prior is a
LABELED PROPOSED SCENARIO SETTING, never a paper value.

Ground-truth isolation: this module READS the scenario truth to generate
controlled synthetic observations (radar measurement of the true position)
and to score estimation error; it never writes to the scenario result and
the estimator itself only ever sees :class:`Observation` objects.
"""

from __future__ import annotations

import numpy as np
from pydantic import Field

from radar_bo.config.base import StrictModel
from radar_bo.environment.motion_model import ConstantVelocityMotionModel
from radar_bo.environment.target_state import Observation
from radar_bo.experiments.framework.metrics import describe
from radar_bo.radar.extended_kalman_filter import ExtendedKalmanFilter
from radar_bo.radar.initialization import initialize_estimator
from radar_bo.radar.measurement_model import PlanarRangeAzimuthModel
from radar_bo.radar.measurement_noise import PlanarSNRMeasurementNoiseModel

STATE_SLICES = {"position": slice(0, 2), "velocity": slice(2, 4)}


class EstimationDemoConfig(StrictModel):
    """Estimation-demo settings with explicit provenance categories."""

    velocity_prior_mean: tuple[float, float] = Field(
        default=(0.0, 0.0),
        description="PROPOSED scenario setting: velocity prior mean (m/s, m/s) required by the implemented measurement-driven policy (approved finite-difference wiring still pending).",
    )
    velocity_prior_variance: float = Field(
        default=25.0, gt=0.0,
        description="PROPOSED scenario setting: velocity prior variance (m^2/s^2), sigma_v = 5 m/s.",
    )
    observation_dwell_s: float = Field(
        default=0.5, gt=0.0,
        description="Observation dwell time (s): experimental choice from the paper-reported/approved dwell set {0.1, ..., 1.0} s (mid-range choice).",
    )

    def provenance_labels(self) -> dict:
        return {
            "velocity_prior_mean": {"value": list(self.velocity_prior_mean), "category": "proposed_scenario_setting",
                                    "source": "implemented measurement-driven policy requires a configured prior; approved finite-difference wiring pending"},
            "velocity_prior_variance": {"value": self.velocity_prior_variance, "category": "proposed_scenario_setting",
                                        "source": "not recorded in any accepted source; requires approval"},
            "observation_dwell_s": {"value": self.observation_dwell_s, "category": "paper_reported_set_experimental_choice",
                                    "source": "dwell set {0.1,...,1.0} s paper-verified (DR-14); mid-range value chosen for the demonstration"},
            "measurement_noise": {"category": "paper_reported_with_approved_synthetic_normalization",
                                  "source": "sigma^2_r0 = 100 m^2, sigma^2_theta0 = 4e-4 rad^2 (paper); SNR0 = 1 synthetic-normalization-only (approved candidate, labeled)"},
            "estimator": {"category": "established_component",
                          "source": "existing EKF (Eqs. (9)-(13)) + existing measurement-driven initialization policy"},
        }


def run_estimation_demo(scenario_result: dict, est_config: EstimationDemoConfig, tracking_config) -> dict:
    """Estimation demonstration over the simulated corridor population.

    Uses the existing EKF, the existing planar range/azimuth model and the
    existing SNR-based measurement-noise model built from the supplied
    (M8B-profile) TrackingConfig. Returns true vs estimated trajectories,
    position/velocity error histories + statistics and covariance histories.
    """
    measurement_model = PlanarRangeAzimuthModel()
    noise_model = PlanarSNRMeasurementNoiseModel.from_config(tracking_config)
    # motion model rebuilt from the SAME validated tracking configuration
    motion = ConstantVelocityMotionModel.from_config(tracking_config)
    ekf = ExtendedKalmanFilter(motion, measurement_model, tracking_config.covariance_update_method)
    dwell = est_config.observation_dwell_s

    tracking_prior = tracking_config.model_copy(update={
        "measurement_driven_initial_velocity": est_config.velocity_prior_mean,
    })
    # velocity variance is applied inside initialize_estimator from the config
    # field measurement_driven_initial_velocity_variance; supply the labeled value
    tracking_prior = tracking_prior.model_copy(update={
        "measurement_driven_initial_velocity_variance": est_config.velocity_prior_variance,
    })

    timestamps = scenario_result["timestamps_s"]
    dt = float(scenario_result["scenario_config"]["time_step_s"])
    scenario_seed = int(scenario_result["scenario_config"]["seed"])
    uav_results = []
    for uav in scenario_result["uavs"]:
        uav_index = int(uav["uav_id"].split("_")[1])
        truth = np.asarray(uav["true_state_history"], dtype=np.float64)  # (T+1, 4)
        rng_measurement = np.random.default_rng([scenario_seed, uav_index, 1])

        def synthesize_observation(true_state_row: np.ndarray, step: int) -> Observation:
            position = true_state_row[:2]
            true_range = float(np.hypot(position[0], position[1]))
            r = noise_model.observation_covariance(dwell, true_range).matrix
            noise = np.array([
                rng_measurement.normal(0.0, float(np.sqrt(r[0, 0]))),
                rng_measurement.normal(0.0, float(np.sqrt(r[1, 1]))),
            ])
            return Observation(
                vector=measurement_model.measure(position) + noise,
                covariance=r,
                step_index=step,
            )

        # Step 0: measurement-driven initialization (never receives the truth).
        first_observation = synthesize_observation(truth[0], step=0)
        initial_estimate = initialize_estimator("measurement_driven", tracking_prior, first_observation)
        initialization_label = initial_estimate.label
        posterior = initial_estimate
        r_history = [np.diag(first_observation.covariance).tolist()]
        estimated = [posterior.mean.tolist()]
        covariance_traces = [float(np.trace(posterior.covariance))]
        position_block_traces = [float(np.trace(posterior.covariance[:2, :2]))]
        for step in range(1, len(timestamps)):
            prior = ekf.predict(posterior, dt, motion.process_noise_covariance(dt))
            observation = synthesize_observation(truth[step], step=step)
            posterior = ekf.update(prior, observation)
            estimated.append(posterior.mean.tolist())
            covariance_traces.append(float(np.trace(posterior.covariance)))
            position_block_traces.append(float(np.trace(posterior.covariance[:2, :2])))
            r_history.append(np.diag(observation.covariance).tolist())

        estimated = np.asarray(estimated, dtype=np.float64)
        position_error = np.linalg.norm(estimated[:, :2] - truth[:, :2], axis=1)
        velocity_error = np.linalg.norm(estimated[:, 2:] - truth[:, 2:], axis=1)
        uav_results.append({
            "uav_id": uav["uav_id"],
            "true_state_history": truth.tolist(),
            "estimated_state_history": estimated.tolist(),
            "position_error_m": position_error.tolist(),
            "velocity_error_mps": velocity_error.tolist(),
            "position_error_stats": describe([float(v) for v in position_error]),
            "velocity_error_stats": describe([float(v) for v in velocity_error]),
            "posterior_covariance_trace": covariance_traces,
            "posterior_position_covariance_trace": position_block_traces,
            "measurement_covariance_diag_history": r_history,
            "initialization": {"policy": "measurement_driven", "label": initialization_label,
                               "velocity_prior": {"mean_mps": list(est_config.velocity_prior_mean),
                                                  "variance_m2_s2": est_config.velocity_prior_variance,
                                                  "category": "proposed_scenario_setting"}},
        })

    position_errors_all = [v for u in uav_results for v in u["position_error_m"]]
    velocity_errors_all = [v for u in uav_results for v in u["velocity_error_mps"]]
    return {
        "scope": ("M8D corridor state-estimation demonstration: existing EKF + measurement-driven "
                  "initialization over controlled synthetic range/azimuth observations; independent of "
                  "power-dependent sensing optimization; no radar claims"),
        "estimation_config": est_config.model_dump(),
        "parameter_provenance": est_config.provenance_labels(),
        "measurement_model": "radar_bo.radar.measurement_model.PlanarRangeAzimuthModel (Eq. (4))",
        "noise_model": "radar_bo.radar.measurement_noise.PlanarSNRMeasurementNoiseModel (Eqs. (5)-(6))",
        "ekf_covariance_update_method": tracking_config.covariance_update_method,
        "num_uavs": len(uav_results),
        "num_steps": len(timestamps) - 1,
        "timestamps_s": timestamps,
        "uavs": uav_results,
        "population_position_error_stats": describe(position_errors_all),
        "population_velocity_error_stats": describe(velocity_errors_all),
        "ground_truth_isolation": (
            "the estimator received Observation objects only; true states were read solely to "
            "generate measurements and score errors; the scenario result was not modified"
        ),
    }
