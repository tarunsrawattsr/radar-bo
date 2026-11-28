"""M8A-R1 regression tests (Phases B and C).

Covers the defects identified by the independent review of commit 7e447be:

Phase B (shared initial designs):
* genuine SHA-256 fingerprints over persisted authoritative designs;
* reload-on-resume (a stored design is never silently regenerated);
* malformed / non-finite / infeasible / duplicate / incomplete designs
  are DETECTED and rejected;
* the insufficient-feasible-design error path works (no TypeError);
* the separately identified shared-start random search evaluates exactly
  the authoritative initial phase, while plain random search ignores it.

Phase C (experiment framework):
* legitimate early stopping is COMPLETED (early), not FAILED;
* over-budget is a hard violation (unit-level classification);
* resume ADOPTS a persisted record whose manifest update was interrupted
  (no repetition of completed compatible runs);
* failure and retry histories are preserved in the manifest;
* shared-initialization verification detects inconsistent records against
  the persisted authoritative design;
* checkpoint compatibility checks reject configuration/identity drift.

No historical behavior is changed: seeded_sampler mode and plain random
search keep their M5/M6 semantics (covered by the pre-existing suites).
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
import hashlib
import json

import numpy as np
import pytest

from radar_bo.config.optimization_config import OptimizationConfig
from radar_bo.optimization.bo.bo_loop import BayesianOptimizer
from radar_bo.experiments.framework.algorithm_registry import AlgorithmRegistry
from radar_bo.experiments.framework.benchmark_registry import BenchmarkRegistry
from radar_bo.experiments.framework.checkpointing import (
    CheckpointStore,
    RecordRejected,
    compatibility_metadata,
)
from radar_bo.experiments.framework.experiment_config import (
    ExperimentConfig,
    InitialDesignSettings,
    StoppingSettings,
)
from radar_bo.experiments.framework.initial_design_store import (
    DesignValidationError,
    InitialDesignStore,
    design_fingerprint,
    validate_design_rows,
)
from radar_bo.experiments.framework.matrix import RunStatus, generate_manifest
from radar_bo.experiments.framework.runner import ExperimentRunner, verify_shared_initialization


def make_config(output_dir: str, **overrides) -> ExperimentConfig:
    base = dict(
        experiment_id="m8a_r1_corrections_test",
        description="M8A-R1 correction regression test",
        result_label="generic synthetic correction test; no radar claims",
        benchmark_ids=["benchmark_a"],
        algorithm_ids=["random_search", "joint_bo", "reference"],
        seeds=[0],
        initial_design=InitialDesignSettings(size=3),
        stopping=StoppingSettings(evaluation_budget=7),
        output_dir=output_dir,
    )
    base.update(overrides)
    return ExperimentConfig(**base)


# ---------------------------------------------------------------------------
# Phase B — initial-design store and fingerprints
# ---------------------------------------------------------------------------

class TestDesignFingerprint:
    def test_fingerprint_is_genuine_sha256(self):
        """The recorded digest is a real SHA-256 over the canonical row JSON,
        recomputable with plain hashlib from the stored rows."""
        rows = [[0.5, 1.5], [1.25, 2.0]]
        fp = design_fingerprint(rows)
        canonical = json.dumps([[0.5, 1.5], [1.25, 2.0]], separators=(",", ":"))
        assert fp == hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        assert len(fp) == 64 and all(c in "0123456789abcdef" for c in fp)

    def test_fingerprint_changes_with_content(self):
        assert design_fingerprint([[0.5, 1.5]]) != design_fingerprint([[0.5, 1.500001]])

    def test_float_reordering_stability(self):
        # canonical form is order-preserving per row and stable for equal inputs
        assert design_fingerprint([[1.0, 2.0], [3.0, 4.0]]) == design_fingerprint([[1.0, 2.0], [3.0, 4.0]])


class TestDesignValidation:
    @pytest.fixture()
    def problem(self):
        return BenchmarkRegistry().get("benchmark_a").problem(2)

    def test_incomplete_design_detected(self, problem):
        issues = validate_design_rows([[0.5, 1.5]], problem, expected_size=3)
        assert any("incomplete" in i for i in issues)

    def test_non_finite_detected(self, problem):
        rows = [[0.5, float("nan")], [1.0, 2.0], [2.0, 1.0]]
        issues = validate_design_rows(rows, problem, expected_size=3)
        assert any("non-finite" in i for i in issues)

    def test_infeasible_detected(self, problem):
        rows = [[100.0, 100.0], [1.0, 2.0], [2.0, 1.0]]
        issues = validate_design_rows(rows, problem, expected_size=3)
        assert any("infeasible" in i for i in issues)

    def test_duplicate_rows_detected(self, problem):
        rows = [[0.5, 1.5], [0.5, 1.5], [2.0, 1.0]]
        issues = validate_design_rows(rows, problem, expected_size=3)
        assert any("duplicate" in i for i in issues)

    def test_wrong_dimension_detected(self, problem):
        rows = [[0.5, 1.5, 9.9], [1.0, 2.0], [2.0, 1.0]]
        issues = validate_design_rows(rows, problem, expected_size=3)
        assert any("dimension" in i for i in issues)

    def test_malformed_non_numeric_detected(self, problem):
        rows = [["bad", 1.5], [1.0, 2.0], [2.0, 1.0]]
        issues = validate_design_rows(rows, problem, expected_size=3)
        assert any("non-numeric" in i for i in issues)

    def test_valid_design_has_no_issues(self, problem):
        rows = [[0.5, 1.5], [1.0, 2.0], [2.0, 1.0]]
        assert validate_design_rows(rows, problem, expected_size=3) == []


class TestDesignStorePersistence:
    def test_create_persists_and_reload_matches(self, tmp_path):
        store = InitialDesignStore(str(tmp_path))
        problem = BenchmarkRegistry().get("benchmark_a").problem(2)
        rows, fp, created = store.load_or_create(("benchmark_a", 2, 0), problem, size=3, seed=0, metadata={})
        assert created is True
        rows2, fp2, created2 = store.load_or_create(("benchmark_a", 2, 0), problem, size=3, seed=0, metadata={})
        # reload path: identical rows, identical genuine fingerprint, no regeneration
        assert created2 is False
        assert rows2 == rows and fp2 == fp == design_fingerprint(rows)

    def test_tampered_rows_rejected_on_load(self, tmp_path):
        store = InitialDesignStore(str(tmp_path))
        problem = BenchmarkRegistry().get("benchmark_a").problem(2)
        rows, fp, _ = store.load_or_create(("benchmark_a", 2, 0), problem, size=3, seed=0, metadata={})
        # tamper: change one row without updating the digest
        path = store._path(("benchmark_a", 2, 0))
        payload = json.loads(path.read_text())
        payload["rows"][0][0] = payload["rows"][0][0] + 0.125
        path.write_text(json.dumps(payload))
        with pytest.raises(DesignValidationError, match="fingerprint mismatch"):
            store.load(("benchmark_a", 2, 0), problem, expected_size=3)

    def test_tampered_digest_rejected_on_load(self, tmp_path):
        store = InitialDesignStore(str(tmp_path))
        problem = BenchmarkRegistry().get("benchmark_a").problem(2)
        store.load_or_create(("benchmark_a", 2, 0), problem, size=3, seed=0, metadata={})
        path = store._path(("benchmark_a", 2, 0))
        payload = json.loads(path.read_text())
        payload["design_sha256"] = "0" * 64
        path.write_text(json.dumps(payload))
        with pytest.raises(DesignValidationError, match="fingerprint mismatch"):
            store.load(("benchmark_a", 2, 0), problem, expected_size=3)

    def test_stored_rows_edited_consistently_still_validated_for_feasibility(self, tmp_path):
        """If both rows AND digest are edited, validation still catches
        infeasible/duplicate content — the digest alone is not trusted."""
        store = InitialDesignStore(str(tmp_path))
        problem = BenchmarkRegistry().get("benchmark_a").problem(2)
        store.load_or_create(("benchmark_a", 2, 0), problem, size=3, seed=0, metadata={})
        path = store._path(("benchmark_a", 2, 0))
        payload = json.loads(path.read_text())
        payload["rows"][1] = list(payload["rows"][0])  # duplicate
        payload["design_sha256"] = design_fingerprint(payload["rows"])
        path.write_text(json.dumps(payload))
        with pytest.raises(DesignValidationError, match="duplicate"):
            store.load(("benchmark_a", 2, 0), problem, expected_size=3)

    def test_insufficient_feasible_design_raises_runtime_error(self, tmp_path, monkeypatch):
        """The insufficient-feasible-design error path: a RuntimeError with the
        group identity (no TypeError from wrong attribute access)."""
        store = InitialDesignStore(str(tmp_path))
        problem = BenchmarkRegistry().get("benchmark_a").problem(2)

        from radar_bo.optimization.bo import candidates as candidates_module

        class SmallPool(CandidateGeneratorStub):
            pass

        # monkeypatch generate_pool on the real class
        original = candidates_module.CandidateGenerator.generate_pool

        def small_pool(self):
            return np.zeros((1, problem.dimension)), None

        monkeypatch.setattr(candidates_module.CandidateGenerator, "generate_pool", small_pool)
        with pytest.raises(RuntimeError, match="benchmark 'benchmark_a' d=2 seed=0"):
            store.create(("benchmark_a", 2, 0), problem, size=3, seed=0, metadata={})
        monkeypatch.setattr(candidates_module.CandidateGenerator, "generate_pool", original)


class CandidateGeneratorStub:
    pass


# ---------------------------------------------------------------------------
# Phase B — shared-start random search vs plain random search
# ---------------------------------------------------------------------------

class TestSharedStartRandomSearch:
    def test_framework_run_shared_start_matches_bo_initial_phase(self, tmp_path):
        config = make_config(
            str(tmp_path / "exp"),
            algorithm_ids=["joint_bo", "random_search_shared_start", "reference"],
            initial_design=InitialDesignSettings(size=3, mode="explicit_shared"),
        )
        runner = ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry())
        summary = runner.execute()
        assert summary["shared_initialization_verification"]["verified"] is True, \
            summary["shared_initialization_verification"]["issues"]
        # the shared-start RS participates in the verification group (it HAS an
        # initial phase); plain random search would be excluded instead
        group = summary["shared_initialization_verification"]["groups"][0]
        assert "random_search_shared_start" in group["methods"]
        assert group["authoritative_match"] is True

    def test_plain_random_search_ignores_design_trajectorily(self):
        from radar_bo.optimization.bo.random_search import RandomSearchOptimizer

        problem = BenchmarkRegistry().get("benchmark_a").problem(2)
        design = [[0.5, 1.5], [1.0, 2.0], [2.0, 1.0]]
        from radar_bo.experiments.framework.algorithm_registry import _run_random_search

        benchmark = BenchmarkRegistry().get("benchmark_a")
        ref = benchmark.reference(2)
        cfg = OptimizationConfig(evaluation_budget=9)
        out_with = _run_random_search(
            benchmark=benchmark, dimension=2, seed=11, config=cfg,
            reference_value=ref.objective_value, reference_method=ref.verification_method,
            initial_design_configs=design,
        )
        out_without = _run_random_search(
            benchmark=benchmark, dimension=2, seed=11, config=cfg,
            reference_value=ref.objective_value, reference_method=ref.verification_method,
        )
        assert [e[1] for e in out_with.optimization_result.history] == \
               [e[1] for e in out_without.optimization_result.history]
        assert out_with.architecture == "random_search"

    def test_shared_start_evaluates_authoritative_phase_then_random(self, tmp_path):
        from radar_bo.optimization.bo.random_search import RandomSearchOptimizer

        problem = BenchmarkRegistry().get("benchmark_a").problem(2)
        store = InitialDesignStore(str(tmp_path))
        rows, fp, _ = store.load_or_create(("benchmark_a", 2, 3), problem, size=3, seed=3, metadata={})
        result = RandomSearchOptimizer(problem, 7, seed=5, initial_configs=rows).optimize()
        assert result.n_initial_evaluations == 3
        assert result.n_objective_evaluations == 7  # 3 shared + 4 random, budget respected
        initial_configs = [c for c, _v, _e in result.initial_phase]
        assert initial_configs == [[float(v) for v in row] for row in rows]
        # the random-phase samples must not repeat the initial rows (deterministic problem)
        random_phase = result.history[3:]
        for config_list, _v, _e in random_phase:
            for row in rows:
                assert max(abs(a - b) for a, b in zip(config_list, row)) > 1e-9

    def test_shared_start_rejects_bad_designs(self):
        from radar_bo.optimization.bo.random_search import RandomSearchOptimizer

        problem = BenchmarkRegistry().get("benchmark_a").problem(2)
        with pytest.raises(ValueError, match="infeasible"):
            RandomSearchOptimizer(problem, 9, seed=1, initial_configs=[[1000.0, 1000.0]])
        with pytest.raises(ValueError, match="non-finite"):
            RandomSearchOptimizer(problem, 9, seed=1, initial_configs=[[float("inf"), 1.0]])
        with pytest.raises(ValueError, match="dimension"):
            RandomSearchOptimizer(problem, 9, seed=1, initial_configs=[[1.0, 2.0, 3.0]])
        with pytest.raises(ValueError, match="exceeds"):
            RandomSearchOptimizer(problem, 2, seed=1, initial_configs=[[1.0, 2.0], [2.0, 1.0], [3.0, 1.0]])


# ---------------------------------------------------------------------------
# Phase C — budget classification, adoption, history, compatibility
# ---------------------------------------------------------------------------

class TestCompletionClassification:
    def _record(self, reason):
        return {"stopping_reason": reason}

    def _runner(self, tmp_path):
        return ExperimentRunner(make_config(str(tmp_path / "exp")), BenchmarkRegistry(), AlgorithmRegistry())

    def test_full_budget_is_full(self, tmp_path):
        assert self._runner(tmp_path)._classify_completion(self._record("evaluation_budget_exhausted"), 7, 7) == "full"

    def test_patience_is_early_not_failure(self, tmp_path):
        assert self._runner(tmp_path)._classify_completion(self._record("patience_without_improvement"), 5, 7) == "early"

    def test_runtime_limit_is_early(self, tmp_path):
        assert self._runner(tmp_path)._classify_completion(self._record("runtime_limit_reached"), 4, 7) == "early"

    def test_engine_failure_reasons_classified(self, tmp_path):
        r = self._runner(tmp_path)
        assert r._classify_completion(self._record("no_feasible_initial_design"), 0, 7) == "engine_failure"
        assert r._classify_completion(self._record("gp_fitting_failure"), 3, 7) == "engine_failure"
        assert r._classify_completion(self._record("repeated_objective_failures"), 2, 7) == "engine_failure"

    def test_over_budget_is_rejected(self, tmp_path):
        # final-pass contract: over-budget records are REJECTED (RecordRejected),
        # never classified as a successful completion variant.
        with pytest.raises(RecordRejected, match="budget violation"):
            self._runner(tmp_path)._classify_completion(self._record("evaluation_budget_exhausted"), 8, 7)

    def test_unknown_under_budget_reason_is_rejected(self, tmp_path):
        # final-pass contract: unknown reasons are NEVER successful — not even
        # under budget (they cannot be distinguished from a hidden failure).
        with pytest.raises(RecordRejected, match="unknown or contradictory"):
            self._runner(tmp_path)._classify_completion(self._record("mystery"), 6, 7)


class TestEarlyStoppingEndToEnd:
    def test_patience_run_completes_early_not_failed(self, tmp_path):
        config = make_config(
            str(tmp_path / "exp"),
            algorithm_ids=["joint_bo", "reference"],
            stopping=StoppingSettings(evaluation_budget=25, patience=2),
        )
        runner = ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry())
        summary = runner.execute()
        manifest = {r["run_id"]: r for r in CheckpointStore(str(tmp_path / "exp")).specs()}
        joint = [r for r in manifest.values() if r["algorithm_id"] == "joint_bo"][0]
        assert joint["status"] == "completed", joint.get("reason")
        record = runner.store.load_run_record(joint["run_id"], expected_fingerprint=config.fingerprint())
        attempted = (record["evaluation_counts"]["n_initial_evaluations"]
                     + record["evaluation_counts"]["n_bo_evaluations"])
        assert attempted < 25
        assert record["early_completion"] == "early"
        assert record["stopping_reason"] == "patience_without_improvement"
        # completed runs: no 'failed' status anywhere in the summary
        assert summary["status_counts"].get("failed", 0) == 0


class TestResumeAdoption:
    def test_persisted_record_adopted_not_reexecuted(self, tmp_path):
        """Interruption between result persistence and manifest update: the
        record file exists, the manifest still says RUNNING. Resume must ADOPT
        the record (zero re-execution), not repeat the run."""
        out_dir = str(tmp_path / "exp")
        config = make_config(out_dir, seeds=[0])
        counting = CountingBenchmarkRegistry()
        runner = ExperimentRunner(config, counting, AlgorithmRegistry())
        runner.execute()
        calls_full = counting.evaluate_calls

        # simulate the interruption window: status RUNNING, record present
        store = CheckpointStore(out_dir)
        joint_ids = [r["run_id"] for r in store.specs() if r["algorithm_id"] == "joint_bo"]
        store.set_status(joint_ids[0], RunStatus.RUNNING, reason="interrupted: simulated kill")

        counting2 = CountingBenchmarkRegistry()
        resume = ExperimentRunner(config, counting2, AlgorithmRegistry())
        resume.execute()
        assert counting2.evaluate_calls == 0, "adopted run must not re-execute"
        statuses = {r["run_id"]: r for r in store.specs()}
        assert statuses[joint_ids[0]]["status"] == "completed"
        assert any("adopted" in (h.get("reason") or "") for h in statuses[joint_ids[0]]["history"])

    def test_identity_mismatch_rejected(self, tmp_path):
        """A tampered identity in the interruption window is NEVER adopted
        (M8A-R1 final pass): the record is archived as evidence and the run is
        re-executed to a valid record — resume stays operational, adoption is
        impossible."""
        out_dir = str(tmp_path / "exp")
        config = make_config(out_dir, seeds=[0])
        runner = ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry())
        runner.execute()
        store = CheckpointStore(out_dir)
        joint_ids = [r["run_id"] for r in store.specs() if r["algorithm_id"] == "joint_bo"]
        store.set_status(joint_ids[0], RunStatus.RUNNING, reason="interrupted")
        # tamper the record's identity
        record = store.load_run_record(joint_ids[0])
        record["benchmark_id"] = "benchmark_b"
        store.save_run_record(joint_ids[0], record)
        ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry()).execute()
        store2 = CheckpointStore(out_dir)
        specs = {r["run_id"]: r for r in store2.specs()}
        assert specs[joint_ids[0]]["status"] == "completed"
        # tampered record archived; the adopted/final record matches the spec
        archived = list((Path(out_dir) / "runs").glob(f"{joint_ids[0]}.rejected_attempt_1.json"))
        assert archived, "tampered record must be preserved as rejection evidence"
        final = store2.load_run_record(joint_ids[0], expected_fingerprint=config.fingerprint())
        assert final["benchmark_id"] == specs[joint_ids[0]]["benchmark_id"]
        hist = [h.get("reason") or "" for h in specs[joint_ids[0]]["history"]]
        assert any("rejected" in h for h in hist), hist

    def test_failure_history_preserved_across_retry(self, tmp_path):
        out_dir = str(tmp_path / "exp")
        config = make_config(out_dir, seeds=[0])
        runner = ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry())
        runner.execute()
        store = CheckpointStore(out_dir)
        joint_ids = [r["run_id"] for r in store.specs() if r["algorithm_id"] == "joint_bo"]
        # simulate a historical failure without a record (retryable): FAILED, no record
        record = store.load_run_record(joint_ids[0])
        store.set_status(joint_ids[0], RunStatus.FAILED, reason="simulated historical failure")
        store.run_path(joint_ids[0]).unlink()
        ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry()).execute()
        specs = {r["run_id"]: r for r in store.specs()}
        hist = specs[joint_ids[0]]["history"]
        statuses_in_history = [h["status"] for h in hist]
        assert "failed" in statuses_in_history and statuses_in_history[-1] == "completed"
        assert hist[[i for i, h in enumerate(hist) if h["status"] == "failed"][0]]["reason"] == "simulated historical failure"


class TestCheckpointCompatibility:
    def test_config_drift_rejected(self, tmp_path):
        out_dir = str(tmp_path / "exp")
        config = make_config(out_dir, seeds=[0])
        ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry()).execute()
        drifted = make_config(out_dir, seeds=[0], stopping=StoppingSettings(evaluation_budget=9))
        with pytest.raises(RecordRejected, match="fingerprint"):
            ExperimentRunner(drifted, BenchmarkRegistry(), AlgorithmRegistry()).execute()

    def test_compatibility_component_reported(self, tmp_path):
        out_dir = str(tmp_path / "exp")
        config = make_config(out_dir, seeds=[0])
        ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry()).execute()
        store = CheckpointStore(out_dir)
        # corrupt the stored compatibility block
        stored = json.loads(store.config_path.read_text())
        stored["compatibility"]["dependency_versions"]["numpy"] = "0.0.0"
        store.config_path.write_text(json.dumps(stored))
        with pytest.raises(RecordRejected, match="dependency_versions"):
            ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry()).execute()


class TestVerificationAgainstPersistedDesign:
    def test_tampered_initial_phase_detected(self, tmp_path):
        out_dir = str(tmp_path / "exp")
        config = make_config(
            out_dir,
            algorithm_ids=["joint_bo", "reference"],
            initial_design=InitialDesignSettings(size=3, mode="explicit_shared"),
        )
        runner = ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry())
        summary = runner.execute()
        assert summary["shared_initialization_verification"]["verified"] is True

        store = CheckpointStore(out_dir)
        joint_id = [r["run_id"] for r in store.specs() if r["algorithm_id"] == "joint_bo"][0]
        record = store.load_run_record(joint_id, expected_fingerprint=config.fingerprint())
        record["initial_design"][1]["objective"] += 1e-6  # inconsistent observed value
        store.save_run_record(joint_id, record)
        records = runner._collect_records()
        designs = runner._designs
        fairness = verify_shared_initialization(
            records, authoritative_designs=designs,
            objective_prover=runner._recompute_authoritative_objectives,
        )
        assert fairness["verified"] is False
        assert any("objective" in i for i in fairness["issues"])

    def test_missing_fingerprint_detected(self, tmp_path):
        out_dir = str(tmp_path / "exp")
        config = make_config(
            out_dir,
            algorithm_ids=["joint_bo", "reference"],
            initial_design=InitialDesignSettings(size=3, mode="explicit_shared"),
        )
        runner = ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry())
        runner.execute()
        store = CheckpointStore(out_dir)
        joint_id = [r["run_id"] for r in store.specs() if r["algorithm_id"] == "joint_bo"][0]
        record = store.load_run_record(joint_id, expected_fingerprint=config.fingerprint())
        record["initial_design_fingerprint"] = None
        store.save_run_record(joint_id, record)
        # M8A-R1 final pass: the consolidated record-validation boundary rejects
        # a completed record whose stored design fingerprint no longer matches
        # the authoritative persisted design (statistics boundary refuses it).
        with pytest.raises(RecordRejected, match="initial-design fingerprint mismatch"):
            runner._collect_records()


class CountingBenchmarkRegistry(BenchmarkRegistry):
    """Benchmark registry counting objective evaluations (mirrors the M7 test)."""

    def __init__(self) -> None:
        super().__init__()
        self.evaluate_calls = 0
        entry = self._entries["benchmark_a"]
        real_factory = entry.factory
        registry_ref = self

        def counting_factory(d):
            problem = real_factory(d)
            original_evaluate = problem.evaluate

            def counting_evaluate(x):
                registry_ref.evaluate_calls += 1
                return original_evaluate(x)

            problem.evaluate = counting_evaluate
            return problem

        self._entries["benchmark_a"] = dataclasses.replace(entry, factory=counting_factory)


# ---------------------------------------------------------------------------
# M8A-R1 final pass — focused negative tests (§2, §3, §4, §6)
# ---------------------------------------------------------------------------

from radar_bo.experiments.framework.checkpointing import (
    ALL_ENGINE_STOP_REASONS,
    ENGINE_FAILURE_STOP_REASONS,
    LEGITIMATE_EARLY_STOP_REASONS,
    record_terminal_class,
)
from radar_bo.experiments.framework.experiment_config import CheckpointPolicy


class TestEngineFailureResumeIntegration:
    """§2 critical integration: a persisted engine-failure record must NEVER
    become a completed run on resume."""

    def _prepare_failed_run(self, tmp_path, label):
        out_dir = str(tmp_path / label)
        config = make_config(out_dir, seeds=[0])
        runner = ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry())
        runner.execute()
        store = CheckpointStore(out_dir)
        joint_id = [r["run_id"] for r in store.specs() if r["algorithm_id"] == "joint_bo"][0]
        record = store.load_run_record(joint_id, expected_fingerprint=config.fingerprint())
        # turn the completed record into an engine-failure record (as if the
        # engine had stopped with a failure reason at the same attempted count)
        record["stopping_reason"] = "repeated_objective_failures"
        record["early_completion"] = "engine_failure"
        store.save_run_record(joint_id, record)
        store.set_status(joint_id, RunStatus.RUNNING, reason="interrupted: simulated kill")
        return out_dir, config, joint_id

    def test_engine_failure_record_never_adopted_retry_reexecutes(self, tmp_path):
        out_dir, config, joint_id = self._prepare_failed_run(tmp_path, "exp_retry")
        counting = CountingBenchmarkRegistry()
        ExperimentRunner(config, counting, AlgorithmRegistry()).execute()
        store2 = CheckpointStore(out_dir)
        specs = {r["run_id"]: r for r in store2.specs()}
        # the failure record was NOT adopted: the run was re-executed
        assert counting.evaluate_calls > 0, "failure record must not be adopted; run must re-execute"
        assert specs[joint_id]["status"] == "completed"
        final = store2.load_run_record(joint_id, expected_fingerprint=config.fingerprint())
        assert record_terminal_class(final) == "success"
        assert final["stopping_reason"] != "repeated_objective_failures"
        # the failure record is preserved as evidence (never silently lost)
        archives = list((Path(out_dir) / "runs").glob(f"{joint_id}.failed_attempt_*.json"))
        assert len(archives) == 1
        archived = json.loads(archives[0].read_text())
        assert archived["early_completion"] == "engine_failure"
        assert archived["stopping_reason"] == "repeated_objective_failures"
        # manifest history records the non-adoption explicitly
        hist = [h.get("reason") or "" for h in specs[joint_id]["history"]]
        assert any("failure" in h.lower() and "archived" in h.lower() for h in hist), hist

    def test_engine_failure_record_preserved_when_retry_disabled(self, tmp_path):
        out_dir, config, joint_id = self._prepare_failed_run(tmp_path, "exp_noretry")
        counting = CountingBenchmarkRegistry()
        runner2 = ExperimentRunner(
            make_config(out_dir, seeds=[0],
                        checkpoint=CheckpointPolicy(retry_failed_runs=False)),
            counting, AlgorithmRegistry(),
        )
        summary = runner2.execute()
        # the failure record is preserved as a FAILURE: not adopted, not retried
        assert counting.evaluate_calls == 0, "retry_failed_runs=False must not re-execute the failed run"
        store2 = CheckpointStore(out_dir)
        specs = {r["run_id"]: r for r in store2.specs()}
        assert specs[joint_id]["status"] == "failed"
        hist = [h.get("reason") or "" for h in specs[joint_id]["history"]]
        assert any("FAILURE" in h.upper() and "not" in h.lower() for h in hist), hist
        record = json.loads((Path(out_dir) / "runs" / f"{joint_id}.json").read_text())
        assert record["early_completion"] == "engine_failure"  # untouched
        assert summary["status_counts"].get("failed", 0) == 1


class TestClassificationEdgeCases:
    def _runner(self, tmp_path):
        return ExperimentRunner(make_config(str(tmp_path / "exp")), BenchmarkRegistry(), AlgorithmRegistry())

    def test_engine_failure_on_final_permitted_evaluation_stays_failure(self, tmp_path):
        # §3: engine-failure reasons PRECEDE normal completion — an engine
        # failure recorded at the last permitted evaluation is a FAILURE, not
        # a successful full-budget completion.
        r = self._runner(tmp_path)
        assert r._classify_completion({"stopping_reason": "repeated_objective_failures"}, 7, 7) == "engine_failure"
        assert r._classify_completion({"stopping_reason": "no_feasible_initial_design"}, 7, 7) == "engine_failure"
        assert r._classify_completion({"stopping_reason": "gp_fitting_failure"}, 7, 7) == "engine_failure"

    def test_stop_reason_set_matches_engine_definitions(self):
        # §3: the validation set cannot drift from what the engines actually
        # emit — every literal `stopping_reason = "..."` assignment in the
        # engine sources must be a member of ALL_ENGINE_STOP_REASONS, and the
        # taxonomy sets must exactly cover the emitted set.
        import re
        engine_sources = [
            Path("radar_bo/optimization/bo/bo_loop.py"),
            Path("radar_bo/optimization/bo/random_search.py"),
        ]
        emitted = set()
        for src in engine_sources:
            text = src.read_text(encoding="utf-8")
            emitted |= set(re.findall(r'stopping_reason\s*=\s*"([a-z0-9_]+)"', text))
        taxonomy = set(ALL_ENGINE_STOP_REASONS)
        assert emitted <= taxonomy, f"engines emit reasons missing from the taxonomy: {emitted - taxonomy}"
        assert taxonomy == emitted, (
            f"taxonomy/engine drift: taxonomy-only={taxonomy - emitted}, engine-only={emitted - taxonomy}"
        )
        assert set(ENGINE_FAILURE_STOP_REASONS) | set(LEGITIMATE_EARLY_STOP_REASONS) | {
            "evaluation_budget_exhausted"} == taxonomy


class _VerifyFixture:
    """Synthetic records for per-issue verification negatives (§4)."""

    AUTH_ROWS = [[0.5, 1.5], [1.0, 2.0], [2.0, 1.0]]
    KEY = ("benchmark_a", None, 0)

    @classmethod
    def auth(cls):
        return {cls.KEY: {"rows": [list(r) for r in cls.AUTH_ROWS],
                          "fingerprint": design_fingerprint([list(r) for r in cls.AUTH_ROWS])}}

    @classmethod
    def rec(cls, algo="joint_bo", rows=None, fp=None, arch="joint_bo",
            objectives=None, seed=0):
        rows = [list(r) for r in (rows if rows is not None else cls.AUTH_ROWS)]
        fp = fp if fp is not None else design_fingerprint(rows)
        objectives = objectives if objectives is not None else [float(sum(r)) for r in rows]
        return {
            "run_id": f"rec-{algo}", "algorithm_id": algo, "architecture": arch,
            "benchmark_id": cls.KEY[0], "dimension": cls.KEY[1], "seed": seed,
            "initial_design_fingerprint": fp,
            "initial_design": [
                {"config": list(row), "objective": obj, "evaluation_id": i}
                for i, (row, obj) in enumerate(zip(rows, objectives))
            ],
        }

    @classmethod
    def prover(cls, benchmark_id, dimension, seed, rows):
        return [float(sum(r)) for r in rows]


class TestVerificationNegatives(_VerifyFixture):
    def _verify(self, records, **kw):
        return verify_shared_initialization(records, authoritative_designs=self.auth(), **kw)

    def test_agreeing_records_verify_true(self):
        out = self._verify([self.rec("joint_bo"), self.rec("alt_bo")])
        assert out["verified"] is True
        g = out["groups"][0]
        assert g["identical"] is True  # COMPUTED from outcomes, not asserted
        assert g["cross_method_comparison"] is True

    def test_diverging_initial_configs_flagged(self):
        rows = [list(r) for r in self.AUTH_ROWS]
        rows[1] = [9.9, 9.9]
        out = self._verify([self.rec("joint_bo"), self.rec("alt_bo", rows=rows)])
        assert out["verified"] is False
        assert out["groups"][0]["identical"] is False
        assert any("differs" in i for i in out["issues"])

    def test_genuine_sha256_in_group_result(self):
        out = self._verify([self.rec("joint_bo")])
        digest = out["groups"][0]["initial_config_sha256"]
        assert isinstance(digest, str) and len(digest) == 64
        assert all(c in "0123456789abcdef" for c in digest)
        assert digest == design_fingerprint([list(r) for r in self.AUTH_ROWS])

    def test_row_count_mismatch_detected(self):
        out = self._verify([self.rec("joint_bo", rows=self.AUTH_ROWS[:2])])
        assert out["verified"] is False
        assert any("stored 2 initial rows" in i for i in out["issues"])

    def test_row_dimension_mismatch_detected(self):
        rows = [list(r) for r in self.AUTH_ROWS]
        rows[0] = [0.5, 1.5, 7.7]  # 3-wide row vs 2-wide authoritative row
        out = self._verify([self.rec("joint_bo", rows=rows)])
        assert out["verified"] is False
        assert any("feature-dimension mismatch" in i for i in out["issues"])

    def test_ordering_mismatch_detected(self):
        rows = [list(r) for r in reversed(self.AUTH_ROWS)]
        out = self._verify([self.rec("joint_bo", rows=rows)])
        assert out["verified"] is False
        assert any("order-sensitive" in i for i in out["issues"])

    def test_non_finite_stored_config_detected(self):
        rows = [[float("nan"), 1.5]] + [list(r) for r in self.AUTH_ROWS[1:]]
        out = self._verify([self.rec("joint_bo", rows=rows)])
        assert out["verified"] is False
        assert any("non-finite" in i for i in out["issues"])

    def test_empty_initial_design_flagged_not_excluded(self):
        rec = self.rec("joint_bo")
        rec["initial_design"] = []
        out = self._verify([rec])
        assert out["verified"] is False
        assert any("UNEXPECTEDLY EMPTY" in i for i in out["issues"])

    def test_duplicate_method_records_detected(self):
        out = self._verify([self.rec("joint_bo"), self.rec("joint_bo")])
        assert out["verified"] is False
        assert any("duplicate records" in i for i in out["issues"])

    def test_single_method_validation_distinguished_from_cross_method(self):
        solo = self._verify([self.rec("joint_bo")])
        g = solo["groups"][0]
        assert g["cross_method_comparison"] is False
        assert g["single_method_authoritative_validation"] is True
        assert solo["verified"] is True

    def test_cross_method_agreement_does_not_replace_authoritative_check(self):
        # both methods agree with EACH OTHER but both differ from the
        # authoritative design: the authoritative check must still fail
        rows = [[1.1, 1.1], [2.2, 2.2], [3.3, 3.3]]
        fp = design_fingerprint([list(r) for r in rows])
        out = self._verify([
            self.rec("joint_bo", rows=rows, fp=fp, objectives=[3.0, 4.0, 5.0]),
            self.rec("alt_bo", rows=rows, fp=fp, objectives=[3.0, 4.0, 5.0]),
        ])
        assert out["verified"] is False
        assert out["groups"][0]["authoritative_match"] is False
        assert any("does not match the authoritative design row" in i for i in out["issues"])

    def test_missing_required_record_flagged_from_manifest(self):
        participants = {self.KEY: {"joint_bo", "alternating_bo"}}
        out = self._verify([self.rec("joint_bo")], expected_participants=participants)
        assert out["verified"] is False
        assert any("MISSING" in i and "alternating_bo" in i for i in out["issues"])

    def test_objective_prover_detects_tampered_objectives(self):
        objs = [float(sum(r)) for r in self.AUTH_ROWS]
        objs[2] += 1.0  # tamper one stored initial objective
        out = self._verify([self.rec("joint_bo", objectives=objs)], objective_prover=self.prover)
        assert out["verified"] is False
        assert out["groups"][0]["authoritative_objectives_match"] is False
        assert any("does not match the recomputed value" in i for i in out["issues"])

    def test_objective_prover_agrees_on_honest_records(self):
        out = self._verify([self.rec("joint_bo")], objective_prover=self.prover)
        assert out["verified"] is True
        assert out["groups"][0]["authoritative_objectives_match"] is True


class TestExplicitDesignZeroEvaluationContract:
    """§6: invalid explicit designs are rejected BEFORE any objective
    evaluation — they consume ZERO objective evaluations."""

    def _counting_problem(self):
        from radar_bo.optimization.bo.benchmarks import BenchmarkAQuadratic

        class Counting(BenchmarkAQuadratic):
            n_objective_calls = 0

            def objective(self, x):
                Counting.n_objective_calls += 1
                return super().objective(x)

        Counting.n_objective_calls = 0
        return Counting()

    def test_nested_row_rejected_before_flattening(self):
        # engine-level validator: nesting is detected on the ORIGINAL rows,
        # before any flattening (defense in depth for direct engine use)
        from radar_bo.optimization.bo.design_validation import validate_explicit_design_rows

        nested = [[[3.4, 6.9], [1.0, 2.0]], [[5.0, 5.0]]]
        with pytest.raises(ValueError, match="nested"):
            validate_explicit_design_rows(nested, self._counting_problem(), expected_size=2)
        # configuration path: nested rows are rejected by the config schema
        # before the engine is even constructed (pydantic ValidationError is a
        # ValueError subclass)
        with pytest.raises(ValueError, match="valid number"):
            BayesianOptimizer(
                self._counting_problem(),
                OptimizationConfig(evaluation_budget=10, num_initial_observations=2,
                                   initial_design_configs=nested),
                seed=0,
            ).optimize()

    def test_duplicate_rows_rejected_with_zero_evaluations(self):
        problem = self._counting_problem()
        dup = [[3.4, 6.9], [3.4, 6.9], [5.0, 5.0]]
        with pytest.raises(ValueError, match="duplicate"):
            BayesianOptimizer(
                problem,
                OptimizationConfig(evaluation_budget=10, num_initial_observations=3,
                                   initial_design_configs=dup),
                seed=0,
            ).optimize()
        assert problem.n_objective_calls == 0

    def test_infeasible_row_rejected_with_zero_evaluations(self):
        problem = self._counting_problem()
        bad = [[3.4, 6.9], [1.0, 2.0], [500.0, 500.0]]  # outside the domain
        with pytest.raises(ValueError, match="infeasible"):
            BayesianOptimizer(
                problem,
                OptimizationConfig(evaluation_budget=10, num_initial_observations=3,
                                   initial_design_configs=bad),
                seed=0,
            ).optimize()
        assert problem.n_objective_calls == 0
