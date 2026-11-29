"""M8B-R1 generic synthetic integration tests (preflight milestone).

Composes the EXISTING validated components into the complete generic workflow
(instruction §8) — no new algorithms, no physical models:

 1. load a validated experiment configuration;
 2. initialize a reproducible registered synthetic problem;
 3. ensure an authoritative shared initial design (explicit_shared);
 4. execute an existing optimization architecture (joint BO / random search);
 5. record complete evaluated configurations (atomic per-run records);
 6. maintain valid objective/evaluation accounting (budgets, observation/failed
    correspondence);
 7. persist results (checkpoint store + archive validation);
 8. resume a COMPLETED experiment: reopen the completed results, preserve the
    existing result records, and perform no repeated optimization evaluations
    (interrupted-run recovery and checkpoint repair are covered by the EXISTING
    checkpoint suites — test_m7_integration.py, test_checkpointing.py — and are
    not re-claimed here);
 9. generate summary statistics from stored records only;
10. verify FINAL-OBJECTIVE reproducibility: two independent executions of the
    same configuration produce identical per-(method, seed) final incumbent
    objective values (complete trajectory or configuration-sequence
    reproducibility is NOT claimed by this comparison).

These are generic synthetic numerical experiments; nothing here associates any
result with operational detection or tracking performance.
"""

from __future__ import annotations

import json
import pytest

import numpy as np

from pathlib import Path

from radar_bo.config.base import UnresolvedParameterError
from radar_bo.experiments.framework.experiment_config import ExperimentConfig
from radar_bo.config.m8b_parameter_profile import M8BParameterProfile
from radar_bo.config.optimization_config import OptimizationConfig
from radar_bo.experiments.framework.algorithm_registry import AlgorithmRegistry
from radar_bo.experiments.framework.archive_integrity import validate_experiment_store
from radar_bo.experiments.framework.benchmark_registry import BenchmarkRegistry
from radar_bo.experiments.framework.checkpointing import CheckpointStore
from radar_bo.experiments.framework.experiment_config import InitialDesignSettings, StoppingSettings
from radar_bo.experiments.framework.reporting import generate_report
from radar_bo.experiments.framework.runner import ExperimentRunner


def make_config(output_dir: str, experiment_id: str = "m8b_r1_integration", **overrides) -> ExperimentConfig:
    base = dict(
        experiment_id=experiment_id,
        description="M8B-R1 generic synthetic integration preflight",
        result_label="generic synthetic integration test; no radar claims",
        benchmark_ids=["benchmark_a"],
        algorithm_ids=["random_search_shared_start", "joint_bo", "reference"],
        seeds=[0, 1],
        initial_design=InitialDesignSettings(size=3, mode="explicit_shared"),
        stopping=StoppingSettings(evaluation_budget=8),
        output_dir=output_dir,
    )
    base.update(overrides)
    return ExperimentConfig(**base)


class TestComposedGenericWorkflow:
    """The single composed verification of the 10-step generic workflow."""

    def _execute(self, output_dir: str, experiment_id: str):
        config = make_config(output_dir, experiment_id)
        runner = ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry())
        summary = runner.execute()
        return config, summary

    def test_complete_workflow_config_to_reproducible_results(self, tmp_path):
        # 1-7: one full execution
        config_a, summary_a = self._execute(str(tmp_path / "run_a"), "m8b_r1_workflow")
        store_a = CheckpointStore(config_a.output_dir)

        # 5: complete evaluated configurations persisted, one record per run
        assert summary_a["status_counts"].get("completed") == 5  # 2 algorithms x 2 seeds + 1 reference
        run_files = list((Path(config_a.output_dir) / "runs").glob("*.json"))
        assert len(run_files) == 5

        # 6: evaluation accounting — every search run attempted exactly the
        # budget; every observation/failed evaluation is accounted for
        for spec in store_a.specs():
            if spec["status"] != "completed" or spec["algorithm_id"] == "reference":
                continue
            record = store_a.load_run_record(spec["run_id"])
            counts = record["evaluation_counts"]
            if spec["algorithm_id"] == "random_search_shared_start":
                assert counts["n_objective_evaluations"] == 8
            else:
                assert counts["n_initial_evaluations"] + counts["n_bo_evaluations"] == 8
                assert len(record["observations"]) + len(record["failures"]) == 8
            # 5/6: STRUCTURAL linkage — every recorded observation carries a
            # complete, correctly-shaped configuration and a benchmark-scoped
            # evaluation id (size + id prefix alone do NOT prove value
            # correspondence; the value-level check follows)
            for obs in record["observations"]:
                assert len(obs["config"]) == 2  # benchmark_a dimension
                assert obs["evaluation_id"].startswith("synthetic_quadratic")
            # 6: VALUE-level correspondence — benchmark_a is deterministic and
            # noise-free (observation_noise_std=None), so every stored objective
            # must equal a fresh, independent recomputation from the STORED
            # configuration (same evidence class as the runner's audit
            # recomputation of the authoritative design rows)
            problem = BenchmarkRegistry().get("benchmark_a").problem()
            for obs in record["observations"]:
                assert obs["objective"] == pytest.approx(
                    float(problem.evaluate(np.asarray(obs["config"], dtype=np.float64))),
                    abs=1e-12,
                )

        # 3: the authoritative shared design was persisted with a fingerprint
        design_dir = Path(config_a.output_dir) / "initial_designs"
        assert design_dir.exists() and any(design_dir.glob("*.json"))

        # 7: archive validation of the whole store
        result = validate_experiment_store(
            Path(config_a.output_dir),
            feasibility_checker=BenchmarkRegistry().get("benchmark_a").problem().is_feasible,
            expected_reference_by_benchmark={"benchmark_a": 10.0},
        )
        assert result["valid"] is True, result["issues"]

        # 8: resume — a fresh runner on the SAME directory REOPENS the completed
        # results. Four distinct properties are asserted:
        #   (a) reopening completed results — every run still reports completed;
        #   (b) preservation of existing result records — FULL record content
        #       unchanged across the resumed execution (so every per-run budget
        #       identity asserted above persists: no re-consumed budgets);
        #   (c) no repeated OPTIMIZATION evaluations — no new records/statuses,
        #       and the whole store re-validates after resume (evaluation-id
        #       uniqueness + accounting identities). The unchanged file count is
        #       retained only as necessary-but-NOT-sufficient corroboration.
        #   (d) AUDIT evaluations are a separate counter — the resumed
        #       execution's only objective evaluations are fresh audit
        #       recomputations of the authoritative design rows
        #       (2 seeds x 3 rows = 6), which never enter any run's budget or
        #       the GP dataset. Interrupted-run recovery is NOT claimed here.
        records_before = {
            spec["run_id"]: store_a.load_run_record(spec["run_id"])
            for spec in store_a.specs() if spec["status"] == "completed"
        }
        runner_again = ExperimentRunner(config_a, BenchmarkRegistry(), AlgorithmRegistry())
        summary_again = runner_again.execute()
        assert summary_again["status_counts"].get("completed") == 5  # (a)
        for run_id, before in records_before.items():
            assert store_a.load_run_record(run_id) == before  # (b) full content
        assert len(list((Path(config_a.output_dir) / "runs").glob("*.json"))) == 5  # necessary, not sufficient
        store_again = validate_experiment_store(  # (c) re-validated post-resume
            Path(config_a.output_dir),
            feasibility_checker=BenchmarkRegistry().get("benchmark_a").problem().is_feasible,
            expected_reference_by_benchmark={"benchmark_a": 10.0},
        )
        assert store_again["valid"] is True, store_again["issues"]
        verif = summary_again["shared_initialization_verification"]  # (d) audit != optimization
        assert verif["audit_objective_evaluations"] == 6  # 2 seeds x 3 authoritative rows
        assert "separate from optimization objective calls" in verif["optimization_objective_evaluations_note"]

        # 9: summary statistics generated from stored records only
        analysis = summary_a["analysis"]["benchmark_a"]
        assert "joint_bo" in analysis["per_method"] and "random_search_shared_start" in analysis["per_method"]
        assert analysis["per_method"]["joint_bo"]["final_objective"]["n"] == 2
        assert analysis["per_method"]["random_search_shared_start"]["final_objective"]["n"] == 2

        # 10: FINAL-OBJECTIVE reproducibility — an INDEPENDENT execution with the
        # same recorded configuration+seeds produces identical per-(method, seed)
        # final incumbent objective values. (Only final incumbent objectives are
        # compared; complete trajectory/configuration-sequence reproducibility
        # is NOT claimed by this comparison.)
        config_b, summary_b = self._execute(str(tmp_path / "run_b"), "m8b_r1_workflow")
        # The scientific fingerprint is over the configuration CONTENT: the two
        # executions are scientifically identical (only the storage location
        # differs, which is part of the raw dump but not of the science).
        from radar_bo.experiments.framework.experiment_config import config_fingerprint
        payload_b = config_b.model_dump()
        payload_b.pop("checkpoint")  # operational resume policy: excluded by fingerprint()
        payload_b["output_dir"] = config_a.output_dir  # storage location, not science
        assert config_fingerprint(payload_b) == config_a.fingerprint()

        def final_incumbents(store: CheckpointStore) -> dict:
            out = {}
            for spec in store.specs():
                if spec["status"] != "completed" or spec["algorithm_id"] == "reference":
                    continue
                record = store.load_run_record(spec["run_id"])
                out[(spec["algorithm_id"], spec["seed"])] = record["final_objective"]
            return out

        inc_a = final_incumbents(store_a)
        store_b = CheckpointStore(config_b.output_dir)
        inc_b = final_incumbents(store_b)
        assert set(inc_a) == set(inc_b) and len(inc_a) == 4
        for key in inc_a:
            assert inc_a[key] == inc_b[key], f"non-reproducible incumbent for {key}"

    def test_report_generated_from_persisted_records(self, tmp_path):
        config, _ = self._execute(str(tmp_path / "report_run"), "m8b_r1_report")
        report = generate_report(Path(config.output_dir))
        text = report.read_text(encoding="utf-8")
        assert "m8b_r1_report" in text


class TestConfigurationCompatibilityBoundary:
    """§5: the composed workflow respects the approval/unresolved boundary."""

    def test_config_fingerprint_identity_and_sensitivity(self):
        """Serialization round-trip preserves identity; equal configs share one
        fingerprint; changing ONE numerical field with the execution directory
        HELD FIXED changes the fingerprint (sensitivity isolated to a single
        scientific setting).

        Documented identity distinction (implementation NOT redesigned here):
        ``fingerprint()`` hashes the full declared dump minus the checkpoint
        policy, so the declared ``output_dir`` — execution-DIRECTORY identity,
        not a scientific parameter — is part of the hash. Scientific-content
        equality is asserted by normalizing the storage location on both sides
        (composed test); a storage-location-only change also changes the hash,
        asserted below to pin the distinction."""
        c1 = make_config("/tmp/unused_a")
        # pydantic model: rebuild from dumped fields
        c2 = type(c1).model_validate(c1.model_dump())
        assert c1.fingerprint() == c2.fingerprint()
        # sensitivity to a single NUMERICAL field, execution directory fixed
        changed = make_config("/tmp/unused_a", stopping=StoppingSettings(evaluation_budget=9))
        assert changed.fingerprint() != c1.fingerprint()
        # execution-directory identity: changing ONLY the output directory also
        # changes the declared-configuration hash — output_dir is not science,
        # which is why scientific-equality comparisons normalize it explicitly
        moved = make_config("/tmp/unused_elsewhere")
        assert moved.fingerprint() != c1.fingerprint()
        # JSON round-trip preserves the fingerprint
        c4 = type(c1).model_validate_json(c1.model_dump_json())
        assert c4.fingerprint() == c1.fingerprint()

    def test_plain_rs_with_explicit_shared_mode_is_rejected_explicitly(self, tmp_path):
        """Documented integration boundary (M8B-R1 preflight finding): plain
        random_search carries NO initial phase, so its record stores a None
        design fingerprint; in explicit_shared mode that combination is
        REJECTED explicitly at the RUNTIME record-validation boundary (record
        check 8 — shared initial-design fingerprint — at record adoption
        during execute()); it is never silently accepted. The constructor's
        PRE-EXECUTION validation does NOT screen this combination: the
        framework does not support unrestricted method/mode combinations.
        Supported shared-mode composition: random_search_shared_start + BO."""
        config = make_config(str(tmp_path / "plain_rs_shared"), "m8b_r1_boundary",
                             algorithm_ids=["random_search", "joint_bo", "reference"])
        runner = ExperimentRunner(config, BenchmarkRegistry(), AlgorithmRegistry())
        from radar_bo.experiments.framework.checkpointing import RecordRejected
        with pytest.raises(RecordRejected, match="initial-design fingerprint mismatch"):
            runner.execute()

    def test_m8b_configuration_does_not_unlock_physical_chain(self):
        """Configuration availability is NOT executability: applying the M8B
        profile resolves the approved parameters but the physical scanning chain
        stays explicitly blocked on the unsupplied quantities."""
        sc = M8BParameterProfile().to_scanning_config()
        sc.ensure_resolved([
            "peak_transmit_power", "transmit_antenna_gain", "receive_antenna_gain",
            "wavelength", "radar_cross_section", "loss_factor", "system_temperature",
            "reference_area", "detection_probability", "false_alarm_probability",
            "required_detection_snr", "electrical_phase_delay_rad",
        ])  # approved set resolves
        with pytest.raises(UnresolvedParameterError) as excinfo:
            sc.ensure_resolved(["beam_angular_spacing", "beam_duration_s"])
        assert "beam_angular_spacing" in str(excinfo.value)
        assert "beam_duration_s" in str(excinfo.value)

    def test_optimization_defaults_preserved(self):
        """§9: the optimization settings used by the workflow are the existing
        validated ones — no benchmark-outcome-driven changes."""
        oc = OptimizationConfig(evaluation_budget=8)
        assert oc.num_acquisition_candidates == 500
        assert oc.kernel == "matern_5_2"
        from radar_bo.experiments.framework.algorithm_registry import AlgorithmRegistry as AR
        reg = AR()
        for method in ("joint_bo", "alternating_bo", "pairwise_bo", "random_search", "random_search_shared_start"):
            reg.get(method)  # all five registered architectures remain available


