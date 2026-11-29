"""M8B-R2 executable-workflow validation tests (focused; instruction §9).

Verify the NEW entry point (`radar_bo.experiments.run_synthetic_experiment`)
against the EXISTING framework components with tiny bounded budgets:

- successful execution from the documented entry point;
- correct objective/constraint evaluation (recomputed from stored vectors);
- complete configuration persistence;
- evaluation-budget consistency (equal attempted budgets across methods);
- valid final incumbents (in bounds, feasible, observed-value incumbent);
- reproducible outputs under identical configurations and seeds;
- graceful handling of invalid configurations;
- execution of all five existing architectures (block architectures through
  the framework's recommended-blocks interface; plain random search through
  the documented default seeded-sampler mode).

Generic synthetic numerical experiments only; no radar claims. These are NOT
a configuration-audit suite: they validate the new entry-point functionality.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from radar_bo.experiments.framework.experiment_config import (
    ExperimentConfig,
    InitialDesignSettings,
    StoppingSettings,
)
from radar_bo.experiments.run_synthetic_experiment import main


def _write_config(tmp_path: Path, name: str, **overrides) -> str:
    base = dict(
        experiment_id="m8b_r2_entry_test",
        description="M8B-R2 entry-point validation (tiny synthetic run)",
        result_label="generic synthetic numerical test; no radar claims",
        benchmark_ids=["benchmark_a"],
        algorithm_ids=["joint_bo", "random_search_shared_start", "reference"],
        seeds=[0],
        dimensions=[],
        initial_design=InitialDesignSettings(size=3, mode="explicit_shared"),
        stopping=StoppingSettings(evaluation_budget=6),
        output_dir=str(Path(tmp_path) / "store"),
    )
    base.update(overrides)
    config = ExperimentConfig(**base)
    path = Path(tmp_path) / name
    path.write_text(config.model_dump_json(), encoding="utf-8")
    return str(path)


class TestEntryPointWorkflow:
    def test_end_to_end_execution_persistence_accounting_and_plots(self, tmp_path):
        config_path = _write_config(tmp_path, "config.json")
        demo_dir = tmp_path / "demo"
        rc = main(["--config", config_path, "--demo-dir", str(demo_dir)])
        assert rc == 0

        summary = json.loads((demo_dir / "demo_summary.json").read_text(encoding="utf-8"))
        exp = summary["experiments"][0]
        # store persisted and validated
        assert exp["store_validation"]["valid"] is True, exp["store_validation"]["issues"]
        assert exp["status_counts"]["completed"] == 3  # joint + shared-start RS + reference
        assert (tmp_path / "store" / "summary.json").exists()

        runs = {r["algorithm_id"]: r for r in exp["runs"]}
        # budget consistency: equal ATTEMPTED budgets across the compared methods
        # (M8C-1 4.3: per-run compliance and group equivalence reported separately)
        assert exp["budget_accounting"]["per_run_budget_compliance"] is True
        assert exp["budget_accounting"]["comparison_group_budget_equivalence_ok"] is True
        assert runs["joint_bo"]["n_attempted_evaluations"] == 6
        assert runs["random_search_shared_start"]["n_attempted_evaluations"] == 6
        # complete evaluated configurations persisted (complete decision vectors)
        for alg in ("joint_bo", "random_search_shared_start"):
            assert runs[alg]["n_successful_evaluations"] > 0
            assert runs[alg]["observation_feasibility"]["n_checked"] == runs[alg]["n_successful_evaluations"]
            assert runs[alg]["observation_feasibility"]["n_feasible"] == runs[alg]["n_successful_evaluations"]
        # correct objective evaluation: recomputation from stored vectors matches
        for alg in ("joint_bo", "random_search_shared_start"):
            assert runs[alg]["objective_recomputation_max_abs_deviation"] is not None
            assert runs[alg]["objective_recomputation_max_abs_deviation"] <= 1e-12
        # valid final incumbents: in bounds, feasible, equal to a stored observation
        for alg in ("joint_bo", "random_search_shared_start"):
            assert runs[alg]["final_incumbent_valid"] is True
            assert runs[alg]["final_objective_verified"] is True
        # §7 fields present
        for field in ("initial_objective_values", "best_observed_objective_history",
                      "wall_runtime_s", "final_incumbent_config", "n_failed_evaluations",
                      "n_rejected_infeasible_candidates"):
            assert runs["joint_bo"][field] is not None
        assert runs["joint_bo"]["wall_runtime_s"] >= 0.0

        # figures generated from persisted records (labeled synthetic by the framework)
        figures = demo_dir / "figures"
        names = {p.name for p in figures.glob("*.png")}
        assert "evaluation_counts.png" in names
        assert "runtime_decomposition.png" in names
        assert "gap_distributions.png" in names
        assert any(n.startswith("convergence_vs_successful") for n in names)

    def test_all_five_architectures_execute_through_the_workflow(self, tmp_path):
        shared = _write_config(
            tmp_path, "shared.json",
            experiment_id="m8b_r2_entry_five",
            benchmark_ids=["benchmark_a", "separable_4d"],
            algorithm_ids=["joint_bo", "alternating_bo", "pairwise_bo",
                           "random_search_shared_start", "reference"],
            initial_design=InitialDesignSettings(size=3, mode="explicit_shared"),
            output_dir=str(tmp_path / "store_shared"),
        )
        independent = _write_config(
            tmp_path, "independent.json",
            experiment_id="m8b_r2_entry_rs",
            benchmark_ids=["benchmark_a"],
            algorithm_ids=["random_search"],
            initial_design=InitialDesignSettings(size=3, mode="seeded_sampler"),
            output_dir=str(tmp_path / "store_rs"),
        )
        demo_dir = tmp_path / "demo"
        rc = main(["--config", shared, independent, "--demo-dir", str(demo_dir)])
        assert rc == 0

        summary = json.loads((demo_dir / "demo_summary.json").read_text(encoding="utf-8"))
        executed = set()
        for exp in summary["experiments"]:
            for run in exp["runs"]:
                if run["status"] == "completed" and run["algorithm_id"] != "reference":
                    executed.add(run["algorithm_id"])
        # all five existing architectures executed through the workflow
        assert executed == {"joint_bo", "alternating_bo", "pairwise_bo",
                            "random_search_shared_start", "random_search"}
        # the documented compatibility restriction: benchmark_a provides no
        # recommended block groupings, so its block-architecture entries are
        # SKIPPED explicitly with recorded reasons (never failed or faked)
        skips = {(s["benchmark_id"], s["algorithm_id"]) for exp in summary["experiments"]
                 for s in exp["skipped_runs"]}
        assert ("benchmark_a", "alternating_bo") in skips
        assert ("benchmark_a", "pairwise_bo") in skips
        for exp in summary["experiments"]:
            for s in exp["skipped_runs"]:
                assert s["reason"] and s["reason"].startswith("incompatible_combination")
        # constraint-satisfaction block: benchmark_a is box-constraints-only (not applicable)
        assert "benchmark_a" not in (summary["constraint_satisfaction"] or {})

    def test_reproducible_outputs_under_identical_configuration_and_seed(self, tmp_path):
        config_a = _write_config(tmp_path, "a.json", output_dir=str(tmp_path / "store_a"))
        config_b = _write_config(tmp_path, "b.json", output_dir=str(tmp_path / "store_b"))
        demo_a, demo_b = tmp_path / "demo_a", tmp_path / "demo_b"
        assert main(["--config", config_a, "--demo-dir", str(demo_a), "--skip-plots"]) == 0
        assert main(["--config", config_b, "--demo-dir", str(demo_b), "--skip-plots"]) == 0
        runs_a = {r["algorithm_id"]: r for r in
                  json.loads((demo_a / "demo_summary.json").read_text())["experiments"][0]["runs"]}
        runs_b = {r["algorithm_id"]: r for r in
                  json.loads((demo_b / "demo_summary.json").read_text())["experiments"][0]["runs"]}
        for alg in ("joint_bo", "random_search_shared_start"):
            assert runs_a[alg]["final_objective"] == runs_b[alg]["final_objective"]
            assert runs_a[alg]["final_incumbent_config"] == runs_b[alg]["final_incumbent_config"]
            assert runs_a[alg]["best_observed_objective_history"] == runs_b[alg]["best_observed_objective_history"]
            assert runs_a[alg]["n_successful_evaluations"] == runs_b[alg]["n_successful_evaluations"]

    def test_constraint_satisfaction_recorded_for_constrained_benchmark(self, tmp_path):
        config_path = _write_config(
            tmp_path, "constrained.json",
            experiment_id="m8b_r2_entry_constr",
            benchmark_ids=["benchmark_b"],  # constrained mixed 2d (registered)
            output_dir=str(tmp_path / "store_constr"),
        )
        demo_dir = tmp_path / "demo"
        rc = main(["--config", config_path, "--demo-dir", str(demo_dir)])
        assert rc == 0
        summary = json.loads((demo_dir / "demo_summary.json").read_text(encoding="utf-8"))
        exp = summary["experiments"][0]
        assert exp["store_validation"]["valid"] is True
        block = summary["constraint_satisfaction"]["benchmark_b"]
        for alg in ("joint_bo", "random_search_shared_start"):
            entry = block[alg]
            assert entry["n_runs"] == 1
            assert entry["n_observations"] == entry["n_feasible_observations"]
            assert entry["n_observations"] > 0
        assert "constraint_satisfaction.png" in {p.name for p in (demo_dir / "figures").glob("*.png")}

    def test_invalid_configurations_handled_gracefully(self, tmp_path, capsys):
        # unknown benchmark id
        bad_benchmark = _write_config(tmp_path, "bad_bench.json", benchmark_ids=["not_a_benchmark"])
        assert main(["--config", bad_benchmark, "--demo-dir", str(tmp_path / "d1")]) == 2
        # unknown algorithm id
        bad_algorithm = _write_config(tmp_path, "bad_alg.json",
                                      algorithm_ids=["not_an_algorithm"],
                                      output_dir=str(tmp_path / "s2"))
        assert main(["--config", bad_algorithm, "--demo-dir", str(tmp_path / "d2")]) == 2
        # malformed JSON
        malformed = tmp_path / "malformed.json"
        malformed.write_text('{"experiment_id": "broken"', encoding="utf-8")
        assert main(["--config", str(malformed), "--demo-dir", str(tmp_path / "d3")]) == 2
        err = capsys.readouterr().err
        assert "invalid experiment configuration" in err
        # no demo artifacts written for the failed invocation
        assert not (tmp_path / "d1" / "demo_summary.json").exists()
