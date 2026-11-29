"""M8C-1 focused implementation-validation tests (targeted coverage only).

Tests are limited to the functionality INTRODUCED or CORRECTED in M8C-1:

- shared-start initial-objective summary extraction (correction 4.1);
- execution-status and exit-code behavior for invalid stores, incomplete
  experiments, verification failures and invalid configurations (4.2);
- comparison-group budget validation vs per-run compliance (4.3);
- numerical-result extraction and verification (§10);
- preservation of existing stored records during regeneration;
- regeneration of summaries and plots from stored results (§8);
- backward compatibility with the existing M8B-R2 demonstration configs;
- subset selection (--select-benchmarks/--select-algorithms).

No configuration-audit suite; no redundant tests. Tolerance policy note:
assertions that require strictly absolute tolerance pin BOTH abs and rel on
pytest.approx (rel is pinned to the same magnitude, effectively disabling the
pytest.approx default relative tolerance; values involved are O(1)-O(100), so
abs dominates).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from radar_bo.experiments.framework.experiment_config import (
    ExperimentConfig,
    InitialDesignSettings,
    StoppingSettings,
)
from radar_bo.experiments.run_synthetic_experiment import _comparison_group_budgets, main

REPO = Path(__file__).resolve().parents[2]


def _write_config(tmp_path: Path, name: str, **overrides) -> str:
    base = dict(
        experiment_id="m8c1_test",
        description="M8C-1 focused validation (tiny synthetic run)",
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


def _runs_by_alg(demo_dir: Path, experiment_index: int = 0) -> dict:
    summary = json.loads((demo_dir / "demo_summary.json").read_text(encoding="utf-8"))
    exp = summary["experiments"][experiment_index]
    return {r["algorithm_id"]: r for r in exp["runs"] if r["algorithm_id"] != "reference"}, exp


class TestSharedStartInitialObjectives:
    def test_initial_objectives_extracted_from_recorded_initial_design(self, tmp_path):
        config_path = _write_config(tmp_path, "config.json")
        demo_dir = tmp_path / "demo"
        assert main(["--config", config_path, "--demo-dir", str(demo_dir), "--skip-plots"]) == 0
        runs, exp = _runs_by_alg(demo_dir)
        store = Path(exp["output_dir"])
        # shared-start RS: initial objectives come from the record's
        # initial-design entries and correspond to the persisted design
        ss = runs["random_search_shared_start"]
        record = json.loads(Path(ss["run_record_file"]).read_text())
        assert ss["n_initial_evaluations"] == 3
        assert ss["initial_objective_values"] == [e["objective"] for e in record["initial_design"]]
        assert len(ss["initial_objective_values"]) == 3
        assert ss["initial_design_consistency"] == "verified_against_persisted_design"
        # joint BO: same extraction from its recorded initial-design entries
        jb = runs["joint_bo"]
        record_jb = json.loads(Path(jb["run_record_file"]).read_text())
        assert jb["initial_objective_values"] == [e["objective"] for e in record_jb["initial_design"]]
        assert jb["initial_design_consistency"] == "verified_against_persisted_design"
        # shared-start and BO initial observations correspond to the SAME rows
        # of the authoritative persisted design (distinct semantics preserved:
        # the shared-start prefix IS the design; BO's initial phase IS the design)
        assert ss["initial_configs"] == jb["initial_configs"]

    def test_independent_random_search_has_no_initial_phase(self, tmp_path):
        config_path = _write_config(tmp_path, "config.json",
                                    algorithm_ids=["random_search", "reference"],
                                    initial_design=InitialDesignSettings(size=3, mode="seeded_sampler"))
        demo_dir = tmp_path / "demo"
        assert main(["--config", config_path, "--demo-dir", str(demo_dir), "--skip-plots"]) == 0
        runs, _ = _runs_by_alg(demo_dir)
        rs = runs["random_search"]
        assert rs["initial_objective_values"] == []
        assert rs["initial_design_consistency"] == "no_initial_phase_recorded"


class TestExecutionStatusAndExitCodes:
    def test_invalid_store_exit_3(self, tmp_path):
        config_path = _write_config(tmp_path, "config.json")
        demo_dir = tmp_path / "demo"
        assert main(["--config", config_path, "--demo-dir", str(demo_dir), "--skip-plots"]) == 0
        _, exp = _runs_by_alg(demo_dir)
        # corrupt one persisted run record (diagnostic evidence stays on disk)
        record_file = next(Path(exp["output_dir"]).glob("runs/*.json"))
        record_file.write_text('{"broken": ', encoding="utf-8")
        rc = main(["--config", config_path, "--demo-dir", str(demo_dir),
                   "--skip-plots", "--regenerate-only"])
        assert rc == 3

    def test_incomplete_experiment_exit_4(self, tmp_path):
        config_path = _write_config(tmp_path, "config.json")
        demo_dir = tmp_path / "demo"
        assert main(["--config", config_path, "--demo-dir", str(demo_dir), "--skip-plots"]) == 0
        _, exp = _runs_by_alg(demo_dir)
        # mark one manifest entry failed (recorded reason preserved) to model a
        # failed run discovered at regeneration time
        manifest_path = Path(exp["output_dir"]) / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        target = next(s for s in manifest["runs"] if s["algorithm_id"] == "joint_bo")
        target["status"] = "failed"
        target["reason"] = "test-injected failure (recorded reason, never fabricated as completed)"
        manifest_path.write_text(json.dumps(manifest, indent=2))
        rc = main(["--config", config_path, "--demo-dir", str(demo_dir),
                   "--skip-plots", "--regenerate-only"])
        assert rc == 4
        summary = json.loads((demo_dir / "demo_summary.json").read_text(encoding="utf-8"))
        assert summary["overall_execution_status"] == "incomplete"
        assert summary["experiments"][0]["status_counts"].get("failed") == 1

    def test_verification_failure_exit_5(self, tmp_path):
        config_path = _write_config(tmp_path, "config.json")
        demo_dir = tmp_path / "demo"
        assert main(["--config", config_path, "--demo-dir", str(demo_dir), "--skip-plots"]) == 0
        _, exp = _runs_by_alg(demo_dir)
        # tamper ONLY an initial-design entry config in one record: the store
        # remains internally consistent (archive checks pass) but the run's
        # initial observations no longer match the authoritative design rows
        runs, _ = _runs_by_alg(demo_dir)
        record_file = Path(runs["joint_bo"]["run_record_file"])
        record = json.loads(record_file.read_text())
        record["initial_design"][0]["config"][0] += 1e-6
        record_file.write_text(json.dumps(record))
        rc = main(["--config", config_path, "--demo-dir", str(demo_dir),
                   "--skip-plots", "--regenerate-only"])
        assert rc == 5
        summary = json.loads((demo_dir / "demo_summary.json").read_text(encoding="utf-8"))
        assert summary["overall_execution_status"] == "verification_failed"
        assert summary["experiments"][0]["verification_failures"]

    def test_invalid_configuration_exit_2(self, tmp_path, capsys):
        bad = _write_config(tmp_path, "bad.json", benchmark_ids=["not_a_benchmark"])
        assert main(["--config", bad, "--demo-dir", str(tmp_path / "d")]) == 2
        assert "invalid experiment configuration" in capsys.readouterr().err

    def test_successful_exit_0_distinguishes_skips_as_non_failures(self, tmp_path):
        config_path = _write_config(tmp_path, "config.json")
        demo_dir = tmp_path / "demo"
        rc = main(["--config", config_path, "--demo-dir", str(demo_dir), "--skip-plots"])
        assert rc == 0
        summary = json.loads((demo_dir / "demo_summary.json").read_text(encoding="utf-8"))
        assert summary["overall_execution_status"] == "completed"
        assert summary["experiments"][0]["execution_status"] == "completed"


class TestComparisonGroupBudgetValidation:
    def test_group_equivalence_distinct_from_per_run_compliance(self, tmp_path):
        config_path = _write_config(tmp_path, "config.json")
        demo_dir = tmp_path / "demo"
        assert main(["--config", config_path, "--demo-dir", str(demo_dir), "--skip-plots"]) == 0
        _, exp = _runs_by_alg(demo_dir)
        acc = exp["budget_accounting"]
        # both properties hold here and are reported SEPARATELY
        assert acc["per_run_budget_compliance"] is True
        assert acc["comparison_group_budget_equivalence_ok"] is True
        group = acc["comparison_groups"]["benchmark_a|d2|seed0"]
        assert set(group["attempted_by_method"]) == {"joint_bo", "random_search_shared_start"}
        assert all(v == 6 for v in group["attempted_by_method"].values())
        assert group["group_budget_equivalent"] is True
        assert group["all_runs_within_declared_budget"] is True

    def test_equivalence_fails_when_methods_attempt_different_counts(self):
        # unit: per-run compliance alone would not catch a group mismatch
        runs = [
            {"algorithm_id": "a", "benchmark_id": "b", "dimension": 2, "seed": 0,
             "status": "completed", "n_attempted_evaluations": 10},
            {"algorithm_id": "b2", "benchmark_id": "b", "dimension": 2, "seed": 0,
             "status": "completed", "n_attempted_evaluations": 12},
        ]
        groups = _comparison_group_budgets(runs, declared_budget=10)
        group = groups["b|d2|seed0"]
        assert group["group_budget_equivalent"] is False
        assert group["per_run_compliant"] == {"a": True, "b2": False}


class TestNumericalResultExtraction:
    def test_verification_fields_for_deterministic_benchmark(self, tmp_path):
        config_path = _write_config(tmp_path, "config.json")
        demo_dir = tmp_path / "demo"
        assert main(["--config", config_path, "--demo-dir", str(demo_dir), "--skip-plots"]) == 0
        runs, _ = _runs_by_alg(demo_dir)
        for alg in ("joint_bo", "random_search_shared_start"):
            run = runs[alg]
            assert run["objective_verification_mode"] == "deterministic_recomputation"
            # strictly absolute tolerance; rel pinned to the same magnitude in
            # the comparison below (no pytest.approx default relative slack)
            assert run["objective_recomputation_max_abs_deviation"] == pytest.approx(
                0.0, abs=1e-12, rel=1e-12)
            verification = run["verification"]
            for key in ("decision_vector_dimensions_ok", "variable_bounds_ok",
                        "discrete_membership_ok", "feasibility_ok",
                        "final_incumbent_membership_ok", "evaluation_count_consistency_ok",
                        "reference_consistency_ok", "completion_status_ok",
                        "verification_passed"):
                assert verification[key] is True, (alg, key, verification)
            assert verification["n_attempted_evaluations"] == 6
            assert verification["declared_budget"] == 6
            assert run["reference_objective"] == pytest.approx(10.0, abs=1e-9, rel=1e-12)
            assert run["final_objective_verified"] is True


class TestRegenerationAndPreservation:
    def test_regenerate_only_preserves_records_and_rebuilds_outputs(self, tmp_path):
        config_path = _write_config(tmp_path, "config.json")
        demo_dir = tmp_path / "demo"
        assert main(["--config", config_path, "--demo-dir", str(demo_dir), "--skip-plots"]) == 0
        _, exp = _runs_by_alg(demo_dir)
        store = Path(exp["output_dir"])
        record_files = sorted((store / "runs").glob("*.json"))
        hashes_before = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in record_files}
        rc = main(["--config", config_path, "--demo-dir", str(demo_dir), "--regenerate-only"])
        assert rc == 0
        hashes_after = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in record_files}
        assert hashes_before == hashes_after  # stored records preserved byte-for-byte
        assert (demo_dir / "figures" / "final_objective_distributions.png").exists()
        assert (demo_dir / "figures" / "runtime_distributions.png").exists()
        assert (demo_dir / "figures" / "evaluation_counts.png").exists()
        # constraint satisfaction is generated only WHERE APPLICABLE: this
        # selection has box-constraints-only benchmarks, so no constraint figure
        assert not (demo_dir / "figures" / "constraint_satisfaction.png").exists()

    def test_sequential_invocations_accumulate_into_one_summary(self, tmp_path):
        first = _write_config(tmp_path, "first.json")
        second = _write_config(tmp_path, "second.json", experiment_id="m8c1_test_second",
                               output_dir=str(tmp_path / "store2"))
        demo_dir = tmp_path / "demo"
        assert main(["--config", first, "--demo-dir", str(demo_dir), "--skip-plots"]) == 0
        assert main(["--config", second, "--demo-dir", str(demo_dir), "--skip-plots"]) == 0
        summary = json.loads((demo_dir / "demo_summary.json").read_text(encoding="utf-8"))
        assert {e["experiment_id"] for e in summary["experiments"]} == {
            "m8c1_test", "m8c1_test_second"}


class TestBackwardCompatibilityAndSelection:
    def test_existing_m8b_r2_demo_config_still_executes(self, tmp_path):
        # backward compatibility: the committed M8B-R2 configuration executes
        # unchanged under the extended entry point (fresh output location; the
        # committed demonstration artifacts are NOT touched)
        assert (REPO / "research_results/m8b_r2_synthetic_demo/demo_summary.json").exists()
        config_path = REPO / "configs/synthetic_demo_shared.json"
        demo_dir = tmp_path / "demo_m8b_r2"
        rc = main(["--config", str(config_path), "--output-dir", str(tmp_path / "store"),
                   "--demo-dir", str(demo_dir), "--skip-plots"])
        assert rc == 0
        summary = json.loads((demo_dir / "demo_summary.json").read_text(encoding="utf-8"))
        assert summary["overall_execution_status"] == "completed"

    def test_subset_selection_filters_benchmarks_and_algorithms(self, tmp_path):
        config_path = _write_config(
            tmp_path, "wide.json", experiment_id="m8c1_test_subset",
            benchmark_ids=["benchmark_a", "benchmark_b"],
            algorithm_ids=["joint_bo", "random_search_shared_start", "reference"],
            output_dir=str(tmp_path / "store_wide"))
        demo_dir = tmp_path / "demo"
        rc = main(["--config", config_path, "--demo-dir", str(demo_dir), "--skip-plots",
                   "--select-benchmarks", "benchmark_a",
                   "--select-algorithms", "joint_bo,reference"])
        assert rc == 0
        runs, exp = _runs_by_alg(demo_dir)
        assert exp["benchmarks"] == ["benchmark_a"]
        assert set(runs) == {"joint_bo"}
        assert exp["algorithms"] == ["joint_bo", "reference"]  # reference retained for reporting
