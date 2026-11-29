"""M8E focused integration-verification tests (new functionality only).

Sections:
- corridor simulation-state progression correctness (M8E section 2 gap:
  the exact kinematic identity x_{k+1} - x_k must satisfy
  delta_x = dt * (v_x + delta_v_x / 2) per axis for the CV model with
  per-axis acceleration noise; timestamps monotone; duration configurable);
- persisted scenario/estimation history completeness;
- snapshot-linked synthetic performance provider (M8E section 3):
  snapshot consistency across problem instances, objective correspondence,
  reproducibility from the persisted scenario, registry->runner integration,
  informative invalid-input errors;
- runtime-vs-population figure (assembled from persisted statistics only);
- M8E configuration and dependency-register presence.

No configuration-audit suite; no redundant tests. Strict-tolerance assertions
pin BOTH abs and rel on pytest.approx.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from radar_bo.applications.corridor.allocation import AbstractCorridorAllocation
from radar_bo.applications.corridor.plots import plot_runtime_vs_population
from radar_bo.applications.corridor.scenario import CorridorScenario, CorridorScenarioConfig
from radar_bo.applications.corridor.simulation import load_tracking_config, main
from radar_bo.applications.corridor.snapshot_provider import (
    build_snapshot_linked_problem,
    build_snapshot_linked_registry,
    corridor_snapshot_id,
    snapshot_centers,
)

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def scenario_result():
    config = CorridorScenarioConfig(num_uavs=6, duration_s=20.0, time_step_s=1.0, seed=29)
    return CorridorScenario(config, load_tracking_config()).simulate()


class TestSimulationStateProgression:
    def test_exact_cv_kinematic_identity_on_simulated_histories(self, scenario_result):
        """x_{k+1} = F x_k + G a with per-axis acceleration noise implies the
        EXACT identity delta_x = dt * (v_x + delta_v_x / 2) per axis (the
        acceleration cancels). Verified on every recorded step of every UAV."""
        dt = float(scenario_result["scenario_config"]["time_step_s"])
        for uav in scenario_result["uavs"]:
            history = np.asarray(uav["true_state_history"], dtype=np.float64)
            x, vx = history[:-1, 0], history[:-1, 2]
            x_next, vx_next = history[1:, 0], history[1:, 2]
            expected = dt * (vx + (vx_next - vx) / 2.0)
            assert np.allclose(x_next - x, expected, rtol=1e-12, atol=1e-12)
            y, vy = history[:-1, 1], history[:-1, 3]
            y_next, vy_next = history[1:, 1], history[1:, 3]
            expected_y = dt * (vy + (vy_next - vy) / 2.0)
            assert np.allclose(y_next - y, expected_y, rtol=1e-12, atol=1e-12)

    def test_deterministic_propagation_matches_transition_matrix(self):
        from radar_bo.environment.motion_model import ConstantVelocityMotionModel
        model = ConstantVelocityMotionModel.from_config(load_tracking_config())
        state = CorridorScenario(CorridorScenarioConfig(num_uavs=1), load_tracking_config()).simulate()
        initial = np.asarray(state["uavs"][0]["true_state_history"][0])
        from radar_bo.environment.target_state import TargetState
        propagated = model.propagate_deterministic(
            TargetState(vector=initial, target_id="check"), dt=1.0)
        f = model.state_transition_matrix(1.0)
        assert np.allclose(propagated.vector, f @ initial, rtol=0.0, atol=0.0)

    def test_timestamps_monotone_and_duration_configurable(self, scenario_result):
        ts = scenario_result["timestamps_s"]
        dt = float(scenario_result["scenario_config"]["time_step_s"])
        assert ts == sorted(ts)
        assert all(abs(ts[k + 1] - ts[k] - dt) <= 1e-9 for k in range(len(ts) - 1))
        # configurable duration -> exact step count
        for duration, step, expected in ((5.0, 0.5, 10), (7.0, 1.0, 7), (2.5, 0.1, 25)):
            config = CorridorScenarioConfig(num_uavs=1, duration_s=duration, time_step_s=step)
            assert CorridorScenario(config, load_tracking_config()).simulate()["num_steps"] == expected

    def test_persisted_histories_complete_and_aligned(self, tmp_path):
        rc = main(["--num-uavs", "2", "--duration-s", "4.0", "--time-step-s", "1.0",
                   "--seed", "3", "--output-dir", str(tmp_path / "out"),
                   "--population-sizes", "1", "--evaluation-budget", "8", "--seeds", "0",
                   "--skip-plots"])
        assert rc == 0
        out = tmp_path / "out"
        scenario = json.loads((out / "corridor_scenario" / "scenario_result.json").read_text())
        estimation = json.loads((out / "corridor_estimation" / "estimation_result.json").read_text())
        t_rows = scenario["num_steps"] + 1
        for uav in scenario["uavs"]:
            assert len(uav["true_state_history"]) == t_rows
            assert all(len(row) == 4 for row in uav["true_state_history"])
        for uav_s, uav_e in zip(scenario["uavs"], estimation["uavs"]):
            assert len(uav_e["estimated_state_history"]) == t_rows
            assert len(uav_e["position_error_m"]) == t_rows
            assert len(uav_e["posterior_covariance_trace"]) == t_rows
            assert len(uav_e["measurement_covariance_diag_history"]) == t_rows


class TestSnapshotLinkedProvider:
    def test_snapshot_consistency_across_instances(self, scenario_result):
        p1, rec1 = build_snapshot_linked_problem(scenario_result, 4)
        p2, rec2 = build_snapshot_linked_problem(scenario_result, 4)
        assert p1.m1 == p2.m1 and p1.m2 == p2.m2
        assert rec1["reference_objective"] == rec2["reference_objective"]
        x = np.full(8, 0.3)
        assert p1.objective(x) == p2.objective(x)
        # centers recorded and inside the valid range
        assert all(0.0 < c < p1.u_max for c in p1.m1 + p1.m2)
        assert rec1["snapshot_step"] == scenario_result["num_steps"] // 2

    def test_reproducible_from_persisted_scenario_file(self, tmp_path, scenario_result):
        # persist -> reload -> rebuild: identical problems (reproducibility
        # from the persisted scenario, as the entry point does)
        from radar_bo.experiments.framework.checkpointing import atomic_write_json
        path = tmp_path / "scenario_result.json"
        atomic_write_json(path, scenario_result)
        reloaded = json.loads(path.read_text())
        p_disk, rec_disk = build_snapshot_linked_problem(reloaded, 3)
        p_mem, rec_mem = build_snapshot_linked_problem(scenario_result, 3)
        assert p_disk.m1 == p_mem.m1 and p_disk.m2 == p_mem.m2
        assert rec_disk["reference_objective"] == rec_mem["reference_objective"]

    def test_objective_correspondence_and_reference_sanity(self, scenario_result):
        problem, record = build_snapshot_linked_problem(scenario_result, 2)
        x = np.array([0.5, 1.0, 2.0, 3.0])
        manual = sum(
            problem.weights[i] * (problem.utility_scale - (x[2 * i] - problem.m1[i]) ** 2)
            + problem.weights[i] * (problem.utility_scale - (x[2 * i + 1] - problem.m2[i]) ** 2)
            for i in range(2)
        )
        assert problem.objective(x) == pytest.approx(manual, abs=1e-12, rel=1e-12)
        ref = problem.reference_solution()
        assert ref.feasible is True and ref.verification_method == "numerical_approximate"
        assert record["reference_objective"] == pytest.approx(
            ref.objective_value, abs=1e-12, rel=1e-12)

    def test_registry_runner_integration(self, tmp_path, scenario_result):
        registry, provenance = build_snapshot_linked_registry(scenario_result, [2])
        bid = corridor_snapshot_id(2)
        assert bid in provenance and registry.get(bid).dimension == 4
        # end-to-end through the existing runner (joint BO + reference)
        from radar_bo.experiments.framework.algorithm_registry import AlgorithmRegistry
        from radar_bo.experiments.framework.experiment_config import (
            ExperimentConfig, InitialDesignSettings, StoppingSettings)
        from radar_bo.experiments.run_synthetic_experiment import run_config_file
        config = ExperimentConfig(
            experiment_id="m8e_snapshot_test",
            description="M8E snapshot-linked integration test",
            result_label="M8E snapshot-linked abstract allocation test; no radar claims",
            benchmark_ids=[bid],
            algorithm_ids=["joint_bo", "reference"],
            seeds=[0],
            dimensions=[],
            initial_design=InitialDesignSettings(size=4, mode="explicit_shared"),
            stopping=StoppingSettings(evaluation_budget=8),
            output_dir=str(tmp_path / "store"),
        )
        (tmp_path / "config.json").write_text(config.model_dump_json(), encoding="utf-8")
        result = run_config_file(str(tmp_path / "config.json"), None, registry,
                                 AlgorithmRegistry())
        assert result["execution_status"] == "completed"
        assert result["store_validation"]["valid"] is True
        run = next(r for r in result["runs"] if r["algorithm_id"] == "joint_bo")
        # snapshot consistency through the runner: stored objectives recompute
        # exactly against the SAME snapshot-derived problem definition
        assert run["objective_recomputation_max_abs_deviation"] == pytest.approx(
            0.0, abs=1e-12, rel=1e-12)
        assert run["verification"]["verification_passed"] is True
        # the BO result must not exceed the reference by an unexplained margin:
        # the reference is the computed KKT optimum of a concave problem
        reference = provenance[bid]["reference_objective"]
        assert run["final_objective"] <= reference + 1e-6

    def test_invalid_inputs_informative(self, scenario_result):
        with pytest.raises(ValueError, match="num_tasks"):
            build_snapshot_linked_problem(scenario_result, 0)
        with pytest.raises(ValueError, match="num_tasks"):
            build_snapshot_linked_problem(scenario_result, scenario_result["num_uavs"] + 1)
        with pytest.raises(ValueError, match="snapshot_step"):
            build_snapshot_linked_problem(scenario_result, 2, snapshot_step=999)


class TestRuntimeVsPopulationFigure:
    def test_figure_from_persisted_statistics(self, tmp_path):
        per_size = [
            {"num_tasks": 2, "per_method_mean_runtime_s": {"joint_bo": 10.0, "random_search": 0.01},
             "n_runs_per_method": {"joint_bo": 3, "random_search": 3}},
            {"num_tasks": 4, "per_method_mean_runtime_s": {"joint_bo": 20.0, "random_search": 0.02},
             "n_runs_per_method": {"joint_bo": 3, "random_search": 3}},
        ]
        path = plot_runtime_vs_population(per_size, tmp_path)
        assert path.exists() and path.name == "runtime_vs_population.png"


class TestM8EArtifacts:
    def test_scalability_configs_valid_and_distinct_from_m8d(self):
        from radar_bo.experiments.framework.experiment_config import ExperimentConfig
        for name in ("m8e_scalability_n16_shared.json", "m8e_scalability_n16_independent.json"):
            config = ExperimentConfig.model_validate_json(
                (REPO / "configs" / name).read_text(encoding="utf-8"))
            assert config.benchmark_ids == ["corridor_allocation_n16"]
            assert config.stopping.evaluation_budget == 40
        # M8D configs untouched
        m8d = ExperimentConfig.model_validate_json(
            (REPO / "configs/m8d_corridor_allocation_shared.json").read_text(encoding="utf-8"))
        assert m8d.benchmark_ids == ["corridor_allocation_n2", "corridor_allocation_n4",
                                     "corridor_allocation_n8"]

    def test_dependency_register_present_with_required_distinctions(self):
        text = (REPO / "docs/M8E_DEPENDENCY_REGISTER.md").read_text(encoding="utf-8").lower()
        assert "electrical phase delay" in text and "angular beam spacing" in text
        assert "synthetic" in text and "calibrated" in text
        assert "approved detector inputs" in text and "independently validated" in text
