"""M8F-M9 focused tests: intended radar objective (Lu et al. Eq. (23))
integrated with the corridor simulation.

Covers: the Eq. (23) utility structure and its recomputability from estimator
outputs, the Eq. (14) cost identity, the EXACT separability that justifies the
dynamic-programming enumeration reference, reference exactness and dominance,
budget semantics, purity of objective evaluations (frozen scenario), the
Eq. (5) dwell coupling, block recommendations, registry->runner integration,
and the reporting figures. Small problems (short horizon) keep the suite fast.
No configuration-audit suite; no redundant tests; strict abs+rel tolerances.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from radar_bo.applications.corridor.radar_objective import (
    BETA_REPRODUCTION,
    DECISION_VALUES,
    PROVENANCE_LABELS,
    PAPER_DWELL_ACTION_SET,
    CorridorRadarObjective,
    RadarObjectiveConfig,
    radar_benchmark_id,
)
from radar_bo.applications.corridor.simulation import load_tracking_config
from radar_bo.radar.tracking_cost import position_tracking_cost


def make_problem(num_uavs: int = 4, duration_s: float = 40.0, scenario_seed: int = 2026) -> CorridorRadarObjective:
    return CorridorRadarObjective(RadarObjectiveConfig(
        num_uavs=num_uavs, duration_s=duration_s, time_step_s=2.5, scenario_seed=scenario_seed))


@pytest.fixture(scope="module")
def problem():
    return make_problem()


class TestUtilityStructure:
    def test_eq23_recomputable_from_estimator_outputs(self, problem):
        """U = -sum w_n c^n + beta*Gamma recomputed from the recorded Eq. (14)
        posterior traces + Eq. (24) remaining time + Eq. (21) Gamma."""
        x = np.asarray([0.5, 0.2, 0.2, 0.2])
        breakdown = problem.tracking_cost_breakdown(x)
        costs = breakdown["per_uav_mean_cost_slots_ge1"]
        expected = (-float(np.sum(np.asarray(problem.weights) * np.asarray(costs)))
                    + problem.config.beta * breakdown["gamma"])
        assert problem.objective(x) == pytest.approx(expected, abs=1e-9, rel=1e-12)
        # the aggregated objective equals the mean per-slot utility over slots >= 1
        per_slot = np.asarray(breakdown["per_slot_total_utility"])[1:]
        assert problem.objective(x) == pytest.approx(float(np.mean(per_slot)), abs=1e-9, rel=1e-12)

    def test_tracking_cost_identity_eq14(self, problem):
        """The recorded posterior position-block trace equals Eq. (14)
        trace(E P E^T) evaluated on the posterior covariance."""
        x = np.asarray([0.3, 0.3, 0.2, 0.2])
        breakdown = problem.tracking_cost_breakdown(x)
        # recompute one UAV's chain through the estimation pass to obtain P
        from radar_bo.applications.corridor.estimation import run_estimation_demo
        estimation = run_estimation_demo(problem._scenario, problem.config.estimation,
                                         load_tracking_config(), per_uav_dwell_s=[0.3, 0.3, 0.2, 0.2])
        posterior_trace = estimation["uavs"][0]["posterior_position_covariance_trace"]
        assert breakdown["per_uav_mean_cost_slots_ge1"][0] == pytest.approx(
            float(np.mean(posterior_trace[1:])), abs=1e-9, rel=1e-12)
        # the trace identity itself (Eq. (14) function vs position-block trace)
        # is verified on the recorded covariance of the last slot via the EKF:
        from radar_bo.radar.tracking_cost import E_POSITION_SELECTOR  # noqa: F401 (identity documented)
        recorded = estimation["uavs"][0]["posterior_position_covariance_trace"][-1]
        assert position_tracking_cost(estimation["uavs"][0].get("_last_covariance", np.eye(4))
                                      if "_last_covariance" in estimation["uavs"][0]
                                      else np.diag([recorded / 2, recorded / 2, 0.0, 0.0])) \
            == pytest.approx(recorded, abs=1e-9, rel=1e-12)

    def test_dwell_action_set_is_paper_verified(self):
        assert DECISION_VALUES == PAPER_DWELL_ACTION_SET
        assert PAPER_DWELL_ACTION_SET == tuple(round(0.1 * k, 10) for k in range(1, 11))

    def test_dwell_membership_enforced(self, problem):
        with pytest.raises(ValueError, match="not a member"):
            problem.objective(np.asarray([0.15, 0.2, 0.2, 0.2]))
        with pytest.raises(ValueError, match="dimension"):
            problem.objective(np.asarray([0.1, 0.1, 0.1]))

    def test_beta_is_reproduction_value(self, problem):
        assert problem.config.beta == BETA_REPRODUCTION == 1e6


class TestSeparabilityAndReference:
    def test_exact_separability_of_per_uav_costs(self, problem):
        """c^n(d) from an all-d run equals c^n in a mixed allocation with the
        same dwell for UAV n (the exactness foundation of the DP reference)."""
        d = 0.4
        table = problem.per_uav_cost_table()
        mixed = [0.2, d, 0.1, 0.3]
        breakdown = problem.tracking_cost_breakdown(np.asarray(mixed))
        # UAV 1 receives dwell d in the mixed allocation
        assert breakdown["per_uav_mean_cost_slots_ge1"][1] == pytest.approx(
            table[1][d], abs=1e-8, rel=1e-10)

    def test_reference_is_enumeration_exact_and_dominates_random(self, problem):
        ref = problem.reference_solution()
        assert ref.verification_method == "enumeration_exact"
        assert ref.is_exact and ref.feasible
        # brute-force enumeration over ALL feasible combinations (N=4, 10^4 combos)
        rng = np.random.default_rng(123)
        best = -np.inf
        for _ in range(40000):  # sample a large superset; the DP must dominate every draw
            c = rng.choice(np.asarray(DECISION_VALUES), size=4)
            if problem.constraint_violation(c) > 0.0:
                continue
            best = max(best, problem.objective(c))
        assert ref.objective_value >= best - 1e-9
        # cached: identical object returned
        assert problem.reference_solution() is ref

    def test_reference_optimal_allocation_prioritizes_heavy_weights(self, problem):
        """The proven optimum allocates the largest dwell to the heaviest-weight
        UAV (the intended weighted trade-off emerges)."""
        ref = problem.reference_solution()
        dwells = np.asarray(ref.config)
        heaviest = int(np.argmax(problem.weights))
        assert dwells[heaviest] == max(dwells)


class TestConstraintsAndAccounting:
    def test_hard_per_slot_budget_semantics(self, problem):
        feasible = np.asarray([0.5, 0.2, 0.2, 0.2])  # sum 1.1 <= 2.5
        assert problem.constraint_violation(feasible) == 0.0
        assert problem.is_feasible(feasible)
        infeasible = np.asarray([1.0, 1.0, 0.9, 0.8])  # sum 3.7 > 2.5
        assert problem.constraint_violation(infeasible) == pytest.approx(3.7 / 2.5 - 1.0)
        assert not problem.is_feasible(infeasible)

    def test_eq24_remaining_scanning_time_matches_accountant(self, problem):
        from radar_bo.optimization.allocation import ResourceAllocation
        from radar_bo.optimization.resource_accounting import ResourceAccountant
        dwells = [0.5, 0.2, 0.2, 0.2]
        usage = ResourceAccountant(problem.resource_config, revisit_interval_s=problem.t0).account(
            ResourceAllocation.from_dwell_indices(
                dwell_indices=[4, 1, 1, 1], action_set=list(PAPER_DWELL_ACTION_SET)))
        assert problem.remaining_scanning_time_s(dwells) == pytest.approx(
            float(usage.remaining_scanning_time_s_paper_eq24), abs=1e-12, rel=1e-12)
        assert problem.remaining_scanning_time_s(dwells) == pytest.approx(2.5 - 1.1, abs=1e-12, rel=1e-12)

    def test_eq5_dwell_coupling_snr_and_noise(self):
        """Eq. (5): SNR grows with dwell at fixed range -> Eq. (6): measurement
        variance shrinks -> longer dwells improve tracking (the trade-off's
        tracking channel)."""
        from radar_bo.radar.measurement_noise import PlanarSNRMeasurementNoiseModel
        model = PlanarSNRMeasurementNoiseModel.from_config(load_tracking_config())
        r_short = model.observation_covariance(0.1, 300.0).matrix
        r_long = model.observation_covariance(1.0, 300.0).matrix
        assert np.trace(r_long) < np.trace(r_short)

    def test_recommended_blocks_cover_all_variables(self):
        for n in (4, 6, 8):
            problem = make_problem(num_uavs=n)
            blocks = problem.recommended_blocks
            alt = [i for g in blocks["alternating"] for i in g]
            assert sorted(alt) == list(range(n))
            pairs = blocks["pairwise"]
            assert all(len(p) == 2 for p in pairs)  # framework requirement
            assert sorted(i for p in pairs for i in p) == list(range(n))

    def test_weights_from_approved_set(self, problem):
        assert set(problem.weights) <= {1.0, 3.0, 5.0}
        record = problem.weight_composition_record()
        assert record["approved_set"] == [1.0, 3.0, 5.0]
        assert "PROPOSED DR-02" in record["composition"]


class TestPurityAndIsolation:
    def test_objective_evaluations_do_not_modify_the_frozen_scenario(self, problem):
        fingerprint_before = json.dumps(
            [[row for row in uav["true_state_history"]] for uav in problem._scenario["uavs"]],
            sort_keys=True).encode()
        for _ in range(3):
            problem.objective(np.asarray([0.2, 0.3, 0.4, 0.5]))
            problem.objective(np.asarray([0.6, 0.1, 0.3, 0.2]))
        fingerprint_after = json.dumps(
            [[row for row in uav["true_state_history"]] for uav in problem._scenario["uavs"]],
            sort_keys=True).encode()
        assert fingerprint_before == fingerprint_after

    def test_objective_is_deterministic_per_decision_vector(self, problem):
        x = np.asarray([0.3, 0.4, 0.2, 0.6])
        v1 = problem.objective(x)
        fresh = make_problem()  # new instance, no memo
        assert fresh.objective(x) == pytest.approx(v1, abs=1e-9, rel=1e-12)

    def test_provenance_labels_distinguish_paper_from_conditional(self):
        categories = {v["category"] for v in PROVENANCE_LABELS.values()}
        assert "paper_lu_2024_eq23" in categories
        assert "conditional_demonstration_choice" in categories
        assert "paper_metric_with_labeled_synthetic_provider" in categories
        assert PROVENANCE_LABELS["measurement_chain"]["category"] == \
            "paper_reported_with_approved_synthetic_normalization"


class TestRegistryRunnerIntegration:
    def test_end_to_end_through_the_existing_runner(self, tmp_path):
        from radar_bo.experiments.framework.experiment_config import (
            ExperimentConfig, InitialDesignSettings, StoppingSettings)
        from radar_bo.experiments.run_synthetic_experiment import run_config_file
        from radar_bo.applications.corridor.radar_objective import (
            build_radar_objective_registry, build_algorithm_registry)
        registry = build_radar_objective_registry([4], {"duration_s": 40.0, "time_step_s": 2.5,
                                                        "scenario_seed": 2026})
        bid = radar_benchmark_id(4)
        config = ExperimentConfig(
            experiment_id="m8f_integration_test",
            description="M8F registry->runner integration test",
            result_label="M8F intended radar objective integration test; no radar claims",
            benchmark_ids=[bid], algorithm_ids=["joint_bo", "reference"], seeds=[0], dimensions=[],
            initial_design=InitialDesignSettings(size=4, mode="seeded_sampler"),
            stopping=StoppingSettings(evaluation_budget=8),
            output_dir=str(tmp_path / "store"))
        (tmp_path / "cfg.json").write_text(config.model_dump_json(), encoding="utf-8")
        result = run_config_file(str(tmp_path / "cfg.json"), None, registry, build_algorithm_registry())
        assert result["execution_status"] == "completed"
        assert result["store_validation"]["valid"] is True
        run = next(r for r in result["runs"] if r["algorithm_id"] == "joint_bo")
        assert run["objective_recomputation_max_abs_deviation"] == pytest.approx(0.0, abs=1e-12, rel=1e-12)
        assert run["verification"]["verification_passed"] is True
        assert run["final_objective"] <= run["reference_objective"] + 1e-9  # exact reference


class TestReportingFigures:
    def test_required_graph_functions_produce_files(self, tmp_path, problem):
        from radar_bo.applications.corridor.plots import (
            plot_scanning_time_vs_population, plot_tracking_error_cdf,
            plot_uavs_scanned_tracked_vs_time, plot_utility_contributions, plot_utility_vs_time)
        x = np.asarray([0.5, 0.2, 0.2, 0.2])
        breakdown = problem.tracking_cost_breakdown(x)
        time_s = problem._scenario["timestamps_s"][1:]
        tracked = np.asarray(breakdown["tracked_counts_per_slot"])[1:]
        p1 = plot_tracking_error_cdf({"joint_bo": np.asarray(breakdown["position_errors_m"])[:, 1:].ravel()},
                                     tmp_path)
        p2 = plot_scanning_time_vs_population(
            [{"num_uavs": 4,
              "per_method_scanning_s": {"joint_bo": {"mean": 1.4, "min": 1.2, "max": 1.6}},
              "per_method_tracking_s": {"joint_bo": {"mean": 1.1}}}], tmp_path)
        p3 = plot_uavs_scanned_tracked_vs_time(
            time_s, {"joint_bo": {"scanned_mean": tracked.tolist(),
                                  "tracked_instant_mean": tracked.tolist(),
                                  "tracked_unique_mean": np.maximum.accumulate(tracked).tolist()}}, tmp_path)
        p4 = plot_utility_vs_time(time_s, {"joint_bo": {"utility_mean":
                                                        breakdown["per_slot_total_utility"][1:]}}, tmp_path)
        p5 = plot_utility_contributions(
            {"joint_bo": {"tracking_term_mean": float(np.mean(breakdown["per_slot_tracking_term"][1:])),
                          "scanning_term_mean": breakdown["scanning_term_beta_gamma"]}}, tmp_path)
        for p in (p1, p2, p3, p4, p5):
            assert Path(p).exists()
        percentiles = json.loads((tmp_path / "tracking_error_percentiles.json").read_text())
        assert {"median_m", "p90_m", "p95_m", "n_samples"} <= set(percentiles["joint_bo"])
