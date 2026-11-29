"""M8D focused implementation-validation tests (new functionality only).

Covers exactly what M8D introduced:

- configurable population size + scenario-state consistency;
- reproducibility of the corridor scenario under identical seeds;
- ground-truth isolation (estimation reads truth, never writes it);
- state-estimation integration with the EXISTING EKF/measurement/noise stack;
- decision-vector dimensionality (2N) of the abstract allocation problem;
- objective-value correspondence (recomputation from stored vectors);
- resource feasibility (abstract budget constraint enforced);
- evaluation accounting through the existing runner;
- result persistence and checkpoint recovery;
- informative errors for invalid configurations and unresolved parameters;
- provenance labeling (approved / paper-reported / proposed distinction);
- backward compatibility: existing M8B profile values reused unchanged.

No configuration-audit suite; no redundant tests. Strict-tolerance assertions
pin BOTH abs and rel on pytest.approx (rel pinned to disable the pytest.approx
default relative slack; abs dominates at the involved magnitudes).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from radar_bo.applications.corridor.allocation import AbstractCorridorAllocation
from radar_bo.applications.corridor.estimation import EstimationDemoConfig, run_estimation_demo
from radar_bo.applications.corridor.registry import build_algorithm_registry, build_corridor_benchmark_registry
from radar_bo.applications.corridor.scenario import CorridorScenario, CorridorScenarioConfig
from radar_bo.applications.corridor.simulation import load_tracking_config, main, run_scenario_stage

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def small_scenario():
    config = CorridorScenarioConfig(num_uavs=3, duration_s=10.0, time_step_s=1.0, seed=11)
    return CorridorScenario(config, load_tracking_config()).simulate()


class TestCorridorScenario:
    def test_configurable_population_and_state_consistency(self):
        for n in (1, 5, 12):
            config = CorridorScenarioConfig(num_uavs=n, duration_s=5.0, time_step_s=0.5, seed=3)
            result = CorridorScenario(config, load_tracking_config()).simulate()
            assert result["num_uavs"] == n
            assert len(result["uavs"]) == n
            steps = int(round(5.0 / 0.5))
            assert result["num_steps"] == steps
            assert len(result["timestamps_s"]) == steps + 1
            for uav in result["uavs"]:
                history = np.asarray(uav["true_state_history"], dtype=np.float64)
                assert history.shape == (steps + 1, 4)  # 4-D planar state preserved
                # initial positions inside the corridor rectangle
                x0, y0 = history[0, 0], history[0, 1]
                assert -config.corridor_length_m / 2.0 <= x0 <= config.corridor_length_m / 2.0
                assert config.corridor_y_offset_m <= y0 <= config.corridor_y_offset_m + config.corridor_width_m
                assert np.all(np.isfinite(history))
            assert {u["uav_id"] for u in result["uavs"]} == {f"uav_{i}" for i in range(n)}

    def test_reproducibility_under_identical_seed(self):
        config = CorridorScenarioConfig(num_uavs=4, duration_s=8.0, time_step_s=1.0, seed=42)
        a = CorridorScenario(config, load_tracking_config()).simulate()
        b = CorridorScenario(config, load_tracking_config()).simulate()
        assert a["uavs"] == b["uavs"]  # identical trajectories, seed-derived
        different = CorridorScenario(config.model_copy(update={"seed": 43}),
                                     load_tracking_config()).simulate()
        assert different["uavs"][0]["true_state_history"] != a["uavs"][0]["true_state_history"]

    def test_independent_recorded_seeds(self, small_scenario):
        seeds = {tuple(u["seed_entropy"]) for u in small_scenario["uavs"]}
        assert len(seeds) == small_scenario["num_uavs"]  # per-UAV streams recorded distinctly
        assert all(s[0] == 11 for s in seeds)
        assert len({s[1] for s in seeds}) == small_scenario["num_uavs"]

    def test_invalid_scenario_configurations_informative(self):
        with pytest.raises(ValueError, match="num_uavs"):
            CorridorScenarioConfig(num_uavs=0)
        with pytest.raises(ValueError, match="speed_range_mps"):
            CorridorScenarioConfig(speed_range_mps=(0.0, 0.0))
        with pytest.raises(ValueError, match="time_step_s"):
            CorridorScenarioConfig(duration_s=10.0, time_step_s=20.0)
        # unknown extra field rejected by the strict config model
        with pytest.raises(Exception):
            CorridorScenarioConfig(num_uavs=2, corridor_width_km=1.0)

    def test_ground_truth_isolation_structural(self, small_scenario):
        # the scenario result contains truth only, and estimation must not mutate it
        before = json.dumps(small_scenario, sort_keys=True)
        est = run_estimation_demo(small_scenario, EstimationDemoConfig(), load_tracking_config())
        assert json.dumps(small_scenario, sort_keys=True) == before
        assert "true_state_history" in est["uavs"][0]
        assert est["ground_truth_isolation"].startswith("the estimator received Observation")


class TestEstimationIntegration:
    def test_estimation_history_dims_errors_and_covariances(self, small_scenario):
        est = run_estimation_demo(small_scenario, EstimationDemoConfig(), load_tracking_config())
        assert est["num_uavs"] == 3
        for uav_s, uav_e in zip(small_scenario["uavs"], est["uavs"]):
            true = np.asarray(uav_s["true_state_history"])
            estimated = np.asarray(uav_e["estimated_state_history"])
            assert estimated.shape == true.shape  # same (T+1, 4) grid
            assert uav_e["initialization"]["policy"] == "measurement_driven"
            assert uav_e["initialization"]["label"] == "measurement_driven"
            pos_err = np.asarray(uav_e["position_error_m"])
            assert np.all(np.isfinite(pos_err)) and np.all(pos_err >= 0.0)
            assert len(uav_e["posterior_covariance_trace"]) == true.shape[0]
            assert len(uav_e["measurement_covariance_diag_history"]) == true.shape[0]
            # measurement uncertainty explicitly recorded (2-D diag per step)
            assert all(len(r) == 2 for r in uav_e["measurement_covariance_diag_history"])
        # measurement-driven initialization must NOT place the estimate at the
        # paper-zero default: the first estimated position follows the first observation
        uav0_est = np.asarray(est["uavs"][0]["estimated_state_history"])
        assert not np.allclose(uav0_est[0, :2], np.zeros(2))

    def test_unresolved_snr0_produces_informative_error(self, small_scenario):
        stripped = load_tracking_config().model_copy(update={"reference_snr": None})
        with pytest.raises(Exception, match="reference_snr|SNR0"):
            run_estimation_demo(small_scenario, EstimationDemoConfig(), stripped)

    def test_provenance_labels_distinguish_categories(self):
        labels = EstimationDemoConfig().provenance_labels()
        assert labels["velocity_prior_mean"]["category"] == "proposed_scenario_setting"
        assert labels["observation_dwell_s"]["category"] == "paper_reported_set_experimental_choice"
        assert labels["measurement_noise"]["category"] == "paper_reported_with_approved_synthetic_normalization"
        scenario_labels = CorridorScenarioConfig().provenance_labels()
        assert scenario_labels["corridor_length_m"]["category"] == "paper_reported"
        assert scenario_labels["speed_range_mps"]["category"] == "proposed_scenario_setting"
        # M8B profile values reused unchanged (SNR0 synthetic normalization candidate)
        assert load_tracking_config().reference_snr == 1.0
        assert load_tracking_config().maneuverability_noise == 25.0


class TestAbstractAllocationProblem:
    @pytest.mark.parametrize("n", [1, 2, 4, 8])
    def test_decision_vector_dimensionality_2N(self, n):
        problem = AbstractCorridorAllocation(num_tasks=n)
        assert problem.dimension == 2 * n
        assert len(problem.variable_names) == 2 * n
        assert len(problem.lower_bounds) == 2 * n and len(problem.upper_bounds) == 2 * n

    def test_objective_value_correspondence_and_weights(self):
        problem = AbstractCorridorAllocation(num_tasks=3)
        x = np.array([1.0, 2.0, 1.5, 2.5, 0.5, 3.0])
        manual = 0.0
        for i in range(3):
            w = problem.weights[i]
            manual += w * (problem.utility_scale - (x[2 * i] - problem.m1[i]) ** 2)
            manual += w * (problem.utility_scale - (x[2 * i + 1] - problem.m2[i]) ** 2)
        assert problem.objective(x) == pytest.approx(manual, abs=1e-12, rel=1e-12)
        # non-uniform approved weight set preserved; composition labeled proposed
        rec = problem.weight_composition_record()
        assert set(problem.weights) <= {1.0, 3.0, 5.0}
        assert len(set(problem.weights)) > 1
        assert rec["composition_category"].startswith("DEMONSTRATION INSTANTIATION of the PROPOSED")

    def test_resource_feasibility_enforced(self):
        problem = AbstractCorridorAllocation(num_tasks=2)
        feasible = np.array([1.0, 1.0, 1.0, 1.0])  # sum 4 <= budget_total 6
        assert problem.is_feasible(feasible) is True
        assert problem.constraint_violation(feasible) == pytest.approx(0.0, abs=1e-12, rel=1e-12)
        over = np.array([2.0, 2.0, 2.0, 2.0])  # sum 8 > 6
        assert problem.is_feasible(over) is False
        assert problem.constraint_violation(over) == pytest.approx(2.0, abs=1e-12, rel=1e-12)
        # evaluate() rejects infeasible vectors instead of repairing them
        with pytest.raises(Exception):
            problem.evaluate(over)

    def test_reference_solution_computed_and_feasible(self):
        for n in (2, 4):
            problem = AbstractCorridorAllocation(num_tasks=n)
            ref = problem.reference_solution()
            assert ref.feasible is True
            assert ref.verification_method == "numerical_approximate"
            assert ref.is_exact is False  # never claimed as a proven analytic optimum
            assert abs(sum(ref.config) - problem.budget_total) <= 1e-9  # budget binding
            # reference objective >= best of a feasible sample (sanity, not optimality proof)
            sample = np.full(2 * n, problem.budget_total / (2 * n))
            assert ref.objective_value >= problem.objective(sample)

    def test_reference_solution_variable_order_and_optimality(self):
        """Regression (M8D execution finding): the KKT water-filling reference
        must use per-task INTERLEAVED centers matching the variable order
        [p_0, q_0, p_1, q_1, ...] - a m1-then-m2 concatenation assigned centers
        to the wrong variables and produced a sub-optimal 'reference' that the
        BO methods exceeded during the first M8D execution."""
        problem = AbstractCorridorAllocation(num_tasks=2)
        ref = problem.reference_solution()
        # variable order: config center of variable 2i must be m1[i], of 2i+1 m2[i]
        for i in range(problem.num_tasks):
            assert problem.variable_names[2 * i] == f"task{i}_alloc_a"
            assert problem.variable_names[2 * i + 1] == f"task{i}_alloc_b"
        # independent KKT computation (task-major bisection written out here)
        w = np.asarray(np.repeat(problem.weights, 2), dtype=np.float64)
        m = np.asarray([c for i in range(problem.num_tasks)
                        for c in (problem.m1[i], problem.m2[i])])
        def total(lam):
            return float(np.sum(np.clip(m - lam / (2.0 * w), 0.0, problem.u_max)))
        lo, hi = 0.0, 2.0 * float(np.max(w * m))
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if total(mid) > problem.budget_total:
                lo = mid
            else:
                hi = mid
        lam = 0.5 * (lo + hi)
        x_star = np.clip(m - lam / (2.0 * w), 0.0, problem.u_max)
        assert ref.objective_value == pytest.approx(problem.objective(x_star), abs=1e-9, rel=1e-12)
        # budget exactly binding and the reference dominates random feasible sampling
        assert abs(sum(ref.config) - problem.budget_total) <= 1e-9
        rng = np.random.default_rng(0)
        best_random = -np.inf
        for _ in range(20000):
            x = rng.uniform(0.0, problem.u_max, 2 * problem.num_tasks)
            ssum = x.sum()
            if ssum > problem.budget_total:
                x = x * (problem.budget_total / ssum)
            if problem.is_feasible(x):
                best_random = max(best_random, problem.objective(x))
        assert ref.objective_value >= best_random

    def test_recommended_blocks_enable_block_architectures(self):
        problem = AbstractCorridorAllocation(num_tasks=4)
        blocks = problem.recommended_blocks
        assert blocks["alternating"] == [[0, 2, 4, 6], [1, 3, 5, 7]]
        assert blocks["pairwise"] == [[0, 1], [2, 3], [4, 5], [6, 7]]


class TestRunnerIntegration:
    def test_optimization_execution_accounting_and_persistence(self, tmp_path):
        registry = build_corridor_benchmark_registry([2])
        assert "corridor_allocation_n2" in {e for e in [registry.get("corridor_allocation_n2").benchmark_id]}
        algorithm_registry = build_algorithm_registry()
        config_path = tmp_path / "config.json"
        from radar_bo.experiments.framework.experiment_config import (
            ExperimentConfig, InitialDesignSettings, StoppingSettings)
        config = ExperimentConfig(
            experiment_id="m8d_corridor_test",
            description="M8D focused integration test",
            result_label="M8D abstract corridor resource-allocation test; no radar claims",
            benchmark_ids=["corridor_allocation_n2"],
            algorithm_ids=["joint_bo", "random_search_shared_start", "reference"],
            seeds=[0],
            dimensions=[],
            initial_design=InitialDesignSettings(size=4, mode="explicit_shared"),
            stopping=StoppingSettings(evaluation_budget=8),
            output_dir=str(tmp_path / "store"),
        )
        config_path.write_text(config.model_dump_json(), encoding="utf-8")
        from radar_bo.experiments.run_synthetic_experiment import run_config_file
        result = run_config_file(str(config_path), None, registry, algorithm_registry)
        assert result["execution_status"] == "completed"
        assert result["store_validation"]["valid"] is True
        runs = {r["algorithm_id"]: r for r in result["runs"] if r["algorithm_id"] != "reference"}
        # evaluation accounting: exact attempted budgets for both methods
        assert runs["joint_bo"]["n_attempted_evaluations"] == 8
        assert runs["random_search_shared_start"]["n_attempted_evaluations"] == 8
        # objective-value correspondence: stored objectives recomputed exactly
        assert runs["joint_bo"]["objective_recomputation_max_abs_deviation"] == pytest.approx(
            0.0, abs=1e-12, rel=1e-12)
        # resource feasibility: every stored observation satisfies the budget
        problem = registry.get("corridor_allocation_n2").problem()
        for run in runs.values():
            for o in run["verification"].get("decision_vector_dimensions_ok", []) and []:
                pass
            for obs_file in [run["run_record_file"]]:
                record = json.loads(Path(obs_file).read_text())
                for obs in record["observations"]:
                    assert problem.is_feasible(np.asarray(obs["config"], dtype=np.float64))
        # result persistence: run records + summary on disk
        assert (tmp_path / "store" / "summary.json").exists()
        assert len(list((tmp_path / "store" / "runs").glob("*.json"))) == 3

    def test_checkpoint_recovery_without_repetition(self, tmp_path):
        registry = build_corridor_benchmark_registry([2])
        from radar_bo.experiments.framework.experiment_config import (
            ExperimentConfig, InitialDesignSettings, StoppingSettings)
        from radar_bo.experiments.framework.runner import ExperimentRunner
        config = ExperimentConfig(
            experiment_id="m8d_corridor_resume",
            description="M8D checkpoint recovery test",
            result_label="M8D abstract corridor resource-allocation test; no radar claims",
            benchmark_ids=["corridor_allocation_n2"],
            algorithm_ids=["joint_bo", "reference"],
            seeds=[0],
            dimensions=[],
            initial_design=InitialDesignSettings(size=4, mode="explicit_shared"),
            stopping=StoppingSettings(evaluation_budget=8),
            output_dir=str(tmp_path / "store"),
        )
        runner = ExperimentRunner(config, registry, build_algorithm_registry())
        runner.execute()
        runs_dir = tmp_path / "store" / "runs"
        hashes = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(runs_dir.glob("*.json"))}
        runner_again = ExperimentRunner(config, registry, build_algorithm_registry())
        summary = runner_again.execute()
        hashes_after = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(runs_dir.glob("*.json"))}
        assert hashes == hashes_after  # completed records preserved byte-for-byte
        assert summary["status_counts"].get("completed") == 2


class TestEntryPoint:
    def test_full_entry_point_scenario_estimation_optimization(self, tmp_path):
        rc = main([
            "--num-uavs", "2", "--duration-s", "6.0", "--time-step-s", "1.0", "--seed", "5",
            "--output-dir", str(tmp_path / "out"),
            "--population-sizes", "2", "--evaluation-budget", "8", "--seeds", "0",
            "--skip-plots",
        ])
        assert rc == 0
        out = tmp_path / "out"
        assert (out / "corridor_scenario" / "scenario_result.json").exists()
        assert (out / "corridor_estimation" / "estimation_result.json").exists()
        assert (out / "corridor_optimization" / "demo_summary.json").exists()
        assert (out / "corridor_run_report.json").exists()
        summary = json.loads((out / "corridor_optimization" / "demo_summary.json").read_text())
        assert summary["scope"].startswith("M8D population-dependent ABSTRACT")

    def test_invalid_entry_point_configuration_exit_2(self, tmp_path, capsys):
        rc = main(["--num-uavs", "0", "--output-dir", str(tmp_path / "bad"), "--skip-plots"])
        assert rc == 2
        assert "invalid experiment configuration" in capsys.readouterr().err

    def test_backward_compatible_m8b_r2_demo_configs_untouched(self):
        # committed earlier-milestone configs and results remain in place
        for name in ("configs/synthetic_demo_shared.json",
                     "configs/m8c1_comparative_shared.json",
                     "research_results/m8b_r2_synthetic_demo/demo_summary.json",
                     "research_results/m8c1_comparative_study/demo_summary.json"):
            assert (REPO / name).exists(), name
