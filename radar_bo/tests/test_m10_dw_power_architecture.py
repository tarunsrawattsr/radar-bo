"""M10 focused tests: complete dwell+power (2N) decision vector and the
resource-type block architectures (joint / alternating / pairwise) on the
corridor radar objective.

Covers the milestone-12 validation list: 2N dimensionality, exact block
definitions per architecture, block partitions (no omitted/duplicated
variables; odd AND even populations), fixed-variable invariance during block
candidate generation, constraint satisfaction of every evaluated
configuration, objective-complete-config correspondence, full-dimensional
dataset consistency, equal evaluation-budget accounting, reproducibility,
result persistence + checkpoint recovery, and the power-channel semantics
(Eq. (17) linearity under the labeled synthetic reference-SNR normalization;
bit-identical to the M8F dwell-only problem at P~ = 1).

Small horizons (duration 40 s) keep the suite fast. These are ARCHITECTURE
and DEMONSTRATION tests - no physical radar-performance claims.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from radar_bo.applications.corridor.radar_objective import (
    M10_POWER_PROVENANCE,
    PAPER_DWELL_ACTION_SET,
    POWER_ACTION_SET,
    CorridorDwellPowerObjective,
    CorridorRadarObjective,
    DwellPowerObjectiveConfig,
    dw_power_benchmark_id,
    generate_blocks,
)


def make_problem(num_uavs: int = 4, duration_s: float = 40.0,
                 total_power_budget_pu: float | None = None) -> CorridorDwellPowerObjective:
    return CorridorDwellPowerObjective(DwellPowerObjectiveConfig(
        num_uavs=num_uavs, duration_s=duration_s, time_step_s=2.5, scenario_seed=2026,
        total_power_budget_pu=total_power_budget_pu))


@pytest.fixture(scope="module")
def problem():
    return make_problem()


class TestCanonicalDecisionVector:
    def test_dimension_is_2n(self, problem):
        assert problem.dimension == 2 * problem.num_uavs == 8
        assert problem.variable_names == (
            "uav0_dwell_s", "uav1_dwell_s", "uav2_dwell_s", "uav3_dwell_s",
            "uav0_power_pu", "uav1_power_pu", "uav2_power_pu", "uav3_power_pu")

    def test_canonical_ordering_dwells_first_powers_second(self, problem):
        dwells, powers = problem.split(np.asarray([0.3, 0.4, 0.2, 0.5, 0.6, 0.1, 1.0, 0.4]))
        assert dwells == [0.3, 0.4, 0.2, 0.5]
        assert powers == [0.6, 0.1, 1.0, 0.4]

    def test_dimension_enforced(self, problem):
        with pytest.raises(ValueError, match="complete dimension"):
            problem.objective(np.asarray([0.3] * 4))
        with pytest.raises(ValueError, match="complete dimension"):
            problem.objective(np.asarray([0.3] * 9))

    def test_action_set_membership_enforced(self, problem):
        with pytest.raises(ValueError, match="dwell value"):
            problem.split(np.asarray([0.15, 0.2, 0.2, 0.2, 0.5, 0.5, 0.5, 0.5]))
        with pytest.raises(ValueError, match="power value"):
            problem.split(np.asarray([0.2, 0.2, 0.2, 0.2, 0.55, 0.5, 0.5, 0.5]))

    def test_power_action_set_grid(self):
        assert POWER_ACTION_SET == tuple(round(k / 10.0, 10) for k in range(1, 11))


class TestBlockArchitectures:
    @pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 7, 8])
    @pytest.mark.parametrize("architecture", ["joint", "alternating", "pairwise"])
    def test_exact_block_definitions_and_partition(self, n, architecture):
        blocks = generate_blocks(n, architecture)
        if architecture == "joint":
            assert blocks == [list(range(2 * n))]
        elif architecture == "alternating":
            assert blocks == [list(range(n)), list(range(n, 2 * n))]
        else:  # pairwise
            assert blocks == [[i, n + i] for i in range(n)]
            assert all(len(b) == 2 for b in blocks)  # framework pairwise requirement
            assert len(blocks) == n  # exactly N blocks
        # every variable appears exactly once (no omission, no duplication)
        flat = [i for b in blocks for i in b]
        assert sorted(flat) == list(range(2 * n))
        assert len(flat) == len(set(flat))

    def test_unknown_architecture_rejected(self):
        with pytest.raises(ValueError, match="Unknown architecture"):
            generate_blocks(4, "coordinate")
        with pytest.raises(ValueError, match="positive"):
            generate_blocks(0, "joint")

    def test_problem_recommended_blocks_match_m10_architectures(self, problem):
        blocks = problem.recommended_blocks
        assert blocks["alternating"] == [[0, 1, 2, 3], [4, 5, 6, 7]]
        assert blocks["pairwise"] == [[0, 4], [1, 5], [2, 6], [3, 7]]

    def test_odd_population_end_to_end_blocks(self):
        problem5 = make_problem(num_uavs=5)
        assert problem5.dimension == 10
        blocks = problem5.recommended_blocks
        assert blocks["pairwise"] == [[0, 5], [1, 6], [2, 7], [3, 8], [4, 9]]
        flat = [i for b in blocks["alternating"] for i in b]
        assert sorted(flat) == list(range(10))


class TestPowerChannelSemantics:
    def test_p_tilde_1_bit_identical_to_dwell_only_problem(self):
        """At P~ = 1 the M10 objective equals the M8F dwell-only objective
        exactly (the baseline family is the P~ = 1 slice of the SAME objective)."""
        dwells = [0.4, 0.2, 0.3, 0.2]
        m10 = make_problem()
        m8f = CorridorRadarObjective(DwellPowerObjectiveConfig.__mro__ and None or None) if False else None
        from radar_bo.applications.corridor.radar_objective import RadarObjectiveConfig
        m8f = CorridorRadarObjective(RadarObjectiveConfig(
            num_uavs=4, duration_s=40.0, time_step_s=2.5, scenario_seed=2026))
        v_m10 = m10.objective(np.asarray(dwells + [1.0] * 4))
        v_m8f = m8f.objective(np.asarray(dwells))
        assert v_m10 == pytest.approx(v_m8f, abs=0.0, rel=0.0)

    def test_higher_power_reduces_measurement_variance_and_cost(self, problem):
        """Eq. (17) linearity: P~ = 0.5 doubles the measurement variance vs
        P~ = 1.0 (inverse-SNR, Eq. (6)); higher power lowers the tracking cost
        at fixed dwell (the power channel is ACTIVE, never an inactive
        variable)."""
        breakdown_low = problem.tracking_cost_breakdown(
            np.asarray([0.3, 0.3, 0.2, 0.2, 0.5, 0.5, 0.5, 0.5]))
        breakdown_high = problem.tracking_cost_breakdown(
            np.asarray([0.3, 0.3, 0.2, 0.2, 1.0, 1.0, 1.0, 1.0]))
        assert (np.asarray(breakdown_high["per_uav_mean_cost_slots_ge1"])
                <= np.asarray(breakdown_low["per_uav_mean_cost_slots_ge1"])).all()
        # and the objective is strictly better with more power (fixed dwells)
        assert problem.objective(np.asarray([0.3, 0.3, 0.2, 0.2, 1.0, 1.0, 1.0, 1.0])) > \
            problem.objective(np.asarray([0.3, 0.3, 0.2, 0.2, 0.5, 0.5, 0.5, 0.5]))

    def test_power_provenance_labels(self):
        interpretation = M10_POWER_PROVENANCE["power_decision_interpretation"]
        assert interpretation["category"] == "paper_form_with_labeled_synthetic_normalization"
        assert "Eq. (17)" in interpretation["form_source"]
        assert "NEVER physically calibrated" in interpretation["normalization"]
        assert "NOT a physically calibrated power-dependent sensing model" in interpretation["non_claim"]
        assert M10_POWER_PROVENANCE["total_power_budget"]["category"] == "conditional_demonstration_choice"
        assert M10_POWER_PROVENANCE["power_action_set"]["category"] == "conditional_demonstration_choice"
        assert M10_POWER_PROVENANCE["power_scanning_decoupling"]["category"] == \
            "conditional_demonstration_choice"


class TestConstraints:
    def test_both_budgets_enforced_and_normalized(self, problem):
        # default Theta_P = N/2 = 2.0 for N=4
        assert problem.theta_power == 2.0
        feasible = np.asarray([0.5, 0.2, 0.2, 0.2, 0.8, 0.4, 0.4, 0.4])  # sums 1.1 / 2.0
        assert problem.constraint_violation(feasible) == 0.0
        assert problem.is_feasible(feasible)
        bad_dwell = np.asarray([1.0, 1.0, 0.9, 0.8, 0.4, 0.4, 0.4, 0.4])  # dwell sum 3.7 > 2.5
        assert problem.constraint_violation(bad_dwell) == pytest.approx(3.7 / 2.5 - 1.0)
        bad_power = np.asarray([0.5, 0.2, 0.2, 0.2, 1.0, 1.0, 1.0, 1.0])  # power sum 4.0 > 2.0
        assert problem.constraint_violation(bad_power) == pytest.approx(4.0 / 2.0 - 1.0)
        assert not problem.is_feasible(bad_power)

    def test_default_budget_binds(self, problem):
        # the all-max-power configuration must be INFEASIBLE under Theta_P = N/2
        all_max = np.asarray([0.2] * 4 + [1.0] * 4)
        assert problem.constraint_violation(all_max) > 0.0


class TestExactReference:
    def test_reference_is_enumeration_exact_and_dominates_random(self):
        problem = make_problem(num_uavs=4)
        ref = problem.reference_solution()
        assert ref.verification_method == "enumeration_exact"
        assert ref.is_exact and ref.feasible
        rng = np.random.default_rng(321)
        best = -np.inf
        for _ in range(1200):
            c = np.concatenate([rng.choice(np.asarray(PAPER_DWELL_ACTION_SET), size=4),
                                rng.choice(np.asarray(POWER_ACTION_SET), size=4)])
            if problem.constraint_violation(c) > 0.0:
                continue
            best = max(best, problem.objective(c))
        assert ref.objective_value >= best - 1e-9
        assert problem.reference_solution() is ref  # cached

    def test_reference_optimum_exercises_both_resources(self):
        """The proven optimum has a BINDING power budget and interior dwells
        (the two-sided resource trade-off; recorded M10 design property)."""
        problem = make_problem(num_uavs=4, duration_s=100.0)  # registered study horizon
        ref = problem.reference_solution()
        x = np.asarray(ref.config)
        assert x[4:].sum() == pytest.approx(problem.theta_power)  # power budget binds
        assert x[:4].sum() > 4 * PAPER_DWELL_ACTION_SET[0]  # dwells above the floor
        # weighted prioritization: the heaviest-weight UAV gets the most power
        heaviest = int(np.argmax(problem.weights))
        assert x[4 + heaviest] == max(x[4:])

    def test_exact_separability_of_per_uav_costs(self, problem):
        """c^n from an all-(d, p) run equals c^n in a mixed allocation with the
        same (d, p) for UAV n (the exactness foundation of the DP reference)."""
        table = problem.per_uav_cost_table()
        mixed = np.asarray([0.2, 0.4, 0.1, 0.3, 0.6, 0.2, 1.0, 0.3])
        breakdown = problem.tracking_cost_breakdown(mixed)
        assert breakdown["per_uav_mean_cost_slots_ge1"][1] == pytest.approx(
            table[(0.4, 0.2)][1], abs=1e-8, rel=1e-10)


class TestEngineBlockBehavior:
    @pytest.fixture(scope="class")
    def engine_run(self, tmp_path_factory):
        """One short pairwise-BO run on the 2N problem (shared engine)."""
        from radar_bo.experiments.framework.experiment_config import (
            ExperimentConfig, InitialDesignSettings, StoppingSettings)
        from radar_bo.experiments.run_synthetic_experiment import run_config_file
        from radar_bo.applications.corridor.radar_objective import (
            build_dw_power_registry, build_algorithm_registry)
        tmp_path = tmp_path_factory.mktemp("m10_engine")
        registry = build_dw_power_registry([4], {"duration_s": 40.0, "time_step_s": 2.5,
                                                 "scenario_seed": 2026})
        bid = dw_power_benchmark_id(4)
        config = ExperimentConfig(
            experiment_id="m10_engine_test",
            description="M10 block-architecture engine test",
            result_label="M10 architecture test; no radar claims",
            benchmark_ids=[bid],
            algorithm_ids=["joint_bo", "alternating_bo", "pairwise_bo", "reference"],
            seeds=[0], dimensions=[],
            initial_design=InitialDesignSettings(size=4, mode="seeded_sampler"),
            stopping=StoppingSettings(evaluation_budget=8),
            output_dir=str(tmp_path / "store"))
        (tmp_path / "cfg.json").write_text(config.model_dump_json(), encoding="utf-8")
        return tmp_path, str(tmp_path / "cfg.json"), registry, run_config_file

    def test_block_runs_complete_and_dimension_is_2n(self, engine_run):
        tmp_path, cfg_path, registry, run_fn = engine_run
        from radar_bo.applications.corridor.radar_objective import build_algorithm_registry
        result = run_fn(cfg_path, None, registry, build_algorithm_registry())
        assert result["execution_status"] == "completed"
        assert result["store_validation"]["valid"] is True
        for algorithm_id in ("joint_bo", "alternating_bo", "pairwise_bo"):
            run = next(r for r in result["runs"] if r["algorithm_id"] == algorithm_id)
            assert run["dimension"] == 8
            assert run["verification"]["verification_passed"] is True
            assert run["objective_recomputation_max_abs_deviation"] == pytest.approx(0.0, abs=1e-12)
            assert run["final_objective"] <= run["reference_objective"] + 1e-9  # exact reference
        # equal evaluation-budget accounting: every arm attempted exactly the budget
        for run in result["runs"]:
            if run["algorithm_id"] == "reference":
                continue
            assert run["n_attempted_evaluations"] == 8
            assert run["n_failed_evaluations"] == 0

    def test_full_dimensional_dataset_and_feasibility(self, engine_run):
        tmp_path, cfg_path, registry, run_fn = engine_run
        from radar_bo.applications.corridor.radar_objective import build_algorithm_registry
        result = run_fn(cfg_path, None, registry, build_algorithm_registry())
        record_file = next(r["run_record_file"] for r in result["runs"]
                           if r["algorithm_id"] == "pairwise_bo")
        record = json.loads(open(record_file).read())
        observations = record["observations"]
        # every recorded evaluation is a COMPLETE 2N-dimensional configuration
        assert all(len(o["config"]) == 8 for o in observations)
        problem = registry.get(dw_power_benchmark_id(4)).problem(8)
        # every evaluated configuration satisfies the selected constraints
        assert all(problem.is_feasible(np.asarray(o["config"], dtype=np.float64)) for o in observations)
        # objective values correspond to the complete recorded configurations
        for o in observations:
            recomputed = problem.objective(np.asarray(o["config"], dtype=np.float64))
            assert recomputed == pytest.approx(o["objective"], abs=1e-9, rel=1e-12)
        # full-dimensional dataset consistency: the GP saw the full 2N vector
        assert record["dimension"] == 8
        assert all(len(row) == 8 for row in record.get("initial_configs", []))

    def test_fixed_variables_unchanged_during_block_candidate_generation(self, engine_run):
        tmp_path, cfg_path, registry, run_fn = engine_run
        from radar_bo.applications.corridor.radar_objective import build_algorithm_registry
        result = run_fn(cfg_path, None, registry, build_algorithm_registry())
        record_file = next(r["run_record_file"] for r in result["runs"]
                           if r["algorithm_id"] == "pairwise_bo")
        record = json.loads(open(record_file).read())
        observations = [np.asarray(o["config"], dtype=np.float64)
                        for o in record["observations"]]
        # per iteration exactly ONE same-UAV pair changes (the visited block);
        # all other variables stay at their current values. The iteration
        # diagnostics record the visited block id per iteration.
        blocks_by_id = {f"pair_{i}": set(p) for i, p in enumerate(generate_blocks(4, "pairwise"))}
        # engine contract (M6, documented): block candidates fix the non-block
        # coordinates to the CURRENT CONFIGURATION, which advances only on
        # improvement-accepted candidates (accepted_current_config flag)
        current = np.asarray(max(record["initial_design"], key=lambda o: o["objective"])["config"],
                             dtype=np.float64)
        for diag in record["iteration_diagnostics"]:
            selected = np.asarray(diag["selected_config"], dtype=np.float64)
            changed = {i for i in range(8) if selected[i] != current[i]}
            assert changed <= blocks_by_id[diag["block_id"]], (diag["block_id"], changed, current, selected)
            if diag["accepted_current_config"]:
                current = selected

    def test_alternating_blocks_resource_type_partition(self, engine_run):
        tmp_path, cfg_path, registry, run_fn = engine_run
        from radar_bo.applications.corridor.radar_objective import build_algorithm_registry
        result = run_fn(cfg_path, None, registry, build_algorithm_registry())
        record_file = next(r["run_record_file"] for r in result["runs"]
                           if r["algorithm_id"] == "alternating_bo")
        record = json.loads(open(record_file).read())
        # alternating: block_0 = the dwell times [0..N-1], block_1 = the
        # transmission powers [N..2N-1]; each iteration's changes are confined
        # to the visited resource-type block (exact per-iteration check).
        blocks_by_id = {f"block_{i}": set(b) for i, b in enumerate(generate_blocks(4, "alternating"))}
        current = np.asarray(max(record["initial_design"], key=lambda o: o["objective"])["config"],
                             dtype=np.float64)
        for diag in record["iteration_diagnostics"]:
            selected = np.asarray(diag["selected_config"], dtype=np.float64)
            changed = {i for i in range(8) if selected[i] != current[i]}
            assert changed <= blocks_by_id[diag["block_id"]], (diag["block_id"], changed, current, selected)
            if diag["accepted_current_config"]:
                current = selected


class TestReproducibilityAndPersistence:
    def test_same_seed_same_objective_across_instances(self):
        x = np.asarray([0.5, 0.2, 0.3, 0.2, 0.8, 0.4, 0.4, 0.4])
        v1 = make_problem().objective(x)
        v2 = make_problem().objective(x)  # fresh instance, no memo
        assert v1 == pytest.approx(v2, abs=1e-12, rel=1e-12)

    def test_checkpoint_recovery_and_persistence(self, tmp_path):
        from radar_bo.experiments.framework.experiment_config import (
            ExperimentConfig, InitialDesignSettings, StoppingSettings)
        from radar_bo.experiments.run_synthetic_experiment import run_config_file
        from radar_bo.applications.corridor.radar_objective import (
            build_dw_power_registry, build_algorithm_registry)
        registry = build_dw_power_registry([4], {"duration_s": 40.0, "time_step_s": 2.5,
                                                 "scenario_seed": 2026})
        config = ExperimentConfig(
            experiment_id="m10_recovery_test",
            description="M10 checkpoint-recovery test",
            result_label="M10 recovery test; no radar claims",
            benchmark_ids=[dw_power_benchmark_id(4)],
            algorithm_ids=["joint_bo", "reference"], seeds=[0], dimensions=[],
            initial_design=InitialDesignSettings(size=4, mode="seeded_sampler"),
            stopping=StoppingSettings(evaluation_budget=6),
            output_dir=str(tmp_path / "store"))
        (tmp_path / "cfg.json").write_text(config.model_dump_json(), encoding="utf-8")
        first = run_config_file(str(tmp_path / "cfg.json"), None, registry, build_algorithm_registry())
        assert first["execution_status"] == "completed"
        run_first = next(r for r in first["runs"] if r["algorithm_id"] == "joint_bo")
        # persistence: the run record exists with the complete configuration
        record = json.loads(open(run_first["run_record_file"]).read())
        assert len(record["final_incumbent_config"]) == 8
        # recovery: a second execution on the same store resumes/reuses records
        second = run_config_file(str(tmp_path / "cfg.json"), None, registry, build_algorithm_registry())
        assert second["execution_status"] == "completed"
        run_second = next(r for r in second["runs"] if r["algorithm_id"] == "joint_bo")
        assert run_second["final_objective"] == run_first["final_objective"]


class TestGpFitDegeneracyFallback:
    """M10 defect-scoped remediation: the unconstrained ARD fit collapses on
    clustered discrete grids at higher dimensions (L-BFGS-B delta_grad == 0.0
    -> ModelFittingError). The fallback (lengthscale floor Interval(0.02, 20)
    in the normalized input space) engages ONLY when the primary fit fails;
    the primary path of every converging fit is bit-identical to the
    historical surrogate. The fixture is the REAL failing dataset extracted
    from the persisted M10 study records (radar_dw_pw_n8 joint_bo seed 0)."""

    def test_fallback_recovers_the_real_degenerate_dataset(self):
        from radar_bo.optimization.bo.surrogate import GPSurrogate
        data = np.load(Path(__file__).parent / "data" / "m10_gp_ard_degenerate_dataset.npz")
        X, Y = data["X"], data["Y"]
        assert X.shape == (17, 16)
        gp = GPSurrogate(dimension=16, seed=0)
        gp.fit(X, Y)  # raises GPSurrogateError without the fallback
        assert gp.diagnostics.fallback_engaged is True
        assert gp.diagnostics.fitting_status == "converged_lengthscale_floor_fallback"
        mean, var = gp.posterior_mean_variance(X[:3])
        assert np.all(np.isfinite(mean)) and np.all(np.asarray(var) >= 0.0)

    def test_primary_path_not_engaged_for_ordinary_fits(self):
        from radar_bo.optimization.bo.surrogate import GPSurrogate
        rng = np.random.default_rng(2026)
        X = rng.uniform(0.1, 1.0, size=(12, 8))
        Y = (X.sum(axis=1, keepdims=True) ** 2)
        gp = GPSurrogate(dimension=8, seed=0)
        gp.fit(X, Y)
        assert gp.diagnostics.fallback_engaged is False
        assert gp.diagnostics.fitting_status == "converged"

    def test_engine_surfaces_fallback_count_field(self):
        from radar_bo.optimization.bo.results import OptimizationResult
        assert "gp_fit_fallback_count" in OptimizationResult.model_fields
