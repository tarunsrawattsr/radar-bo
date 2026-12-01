"""Final simulation environment configuration tests (generic migration layer).

Covers: schema validation, unresolved-parameter handling, serialization,
fingerprint sensitivity, the activation gate, verbatim retention of the user
corridor definitions (no silent correction), checkpoint incompatibility,
provenance integration, and backward compatibility of the HISTORICAL
configuration/reader paths (historical results stay reproducible).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from radar_bo.config import (
    EnvironmentActivationBlocked,
    FinalSimulationEnvironmentConfig,
    InitializationConfig,
    ProvenanceSource,
    RectangularRegion,
    SimulationConfig,
    UnresolvedParameterError,
    assert_environment_activation_allowed,
    blocking_issues,
    build_default_provenance,
)
from radar_bo.config.final_environment_config import (
    CORRIDOR_COUNT,
    CORRIDOR_LENGTH_M,
    CORRIDOR_WIDTH_M,
    PERMITTED_CORRIDOR_HEIGHTS_M,
    PERMITTED_UAV_COUNTS_PER_CORRIDOR,
    PERMITTED_VELOCITY_COMPONENTS_MPS,
    RAW_CORRIDOR_DEFINITIONS,
    SPEC_ISSUES,
    SPEC_SOURCE,
)
from radar_bo.experiments.framework.algorithm_registry import AlgorithmRegistry
from radar_bo.experiments.framework.benchmark_registry import BenchmarkRegistry
from radar_bo.experiments.framework.checkpointing import (
    CheckpointStore,
    RecordRejected,
    compatibility_metadata,
)
from radar_bo.experiments.framework.experiment_config import ExperimentConfig, StoppingSettings
from radar_bo.experiments.framework.matrix import generate_manifest

REPO = Path(__file__).resolve().parents[2]


class TestSchemaMatchesSpecification:
    def test_default_configuration_is_the_user_specification(self):
        cfg = FinalSimulationEnvironmentConfig()
        assert cfg.spec_source == SPEC_SOURCE
        assert cfg.activation_state == "inactive"
        assert cfg.corridor_count == CORRIDOR_COUNT == 4
        assert cfg.corridor_width_m == CORRIDOR_WIDTH_M == 40.0
        assert cfg.corridor_length_m == CORRIDOR_LENGTH_M == 800.0
        assert cfg.permitted_corridor_heights_m == PERMITTED_CORRIDOR_HEIGHTS_M == (120.0, 150.0)
        assert cfg.spatial.radar_horizontal_position_m == (0.0, 0.0)
        assert cfg.population.permitted_counts == PERMITTED_UAV_COUNTS_PER_CORRIDOR == (4, 6, 10)
        assert cfg.initialization.permitted_velocity_components_mps == PERMITTED_VELOCITY_COMPONENTS_MPS

    def test_orientation_rules_are_the_user_rules(self):
        rules = {r.orientation: (r.fixed_component, r.fixed_value_mps)
                 for r in FinalSimulationEnvironmentConfig().initialization.orientation_rules}
        assert rules == {"horizontal": ("vy", 0.0), "vertical": ("vx", 0.0)}

    def test_raw_corridor_definitions_are_verbatim(self):
        cfg = FinalSimulationEnvironmentConfig()
        got = [(r.region_id, r.x_interval, r.y_interval) for r in cfg.spatial.raw_regions]
        assert got == list(RAW_CORRIDOR_DEFINITIONS)
        # reversed pairs retained exactly as written (ISS-001), never reordered
        c2 = cfg.spatial.raw_regions[1]
        assert c2.x_interval == (-400.0, -440.0) and c2.y_interval == (400.0, -400.0)

    def test_count_mismatch_rejected(self):
        with pytest.raises(ValidationError, match="corridor_count"):
            FinalSimulationEnvironmentConfig(corridor_count=3)

    def test_unapproved_height_value_rejected(self):
        with pytest.raises(ValidationError, match="permitted height"):
            FinalSimulationEnvironmentConfig(corridor_height_assignments_m=(130.0, 130.0, 130.0, 130.0))

    def test_partial_height_assignment_rejected(self):
        with pytest.raises(ValidationError, match="partial assignment"):
            FinalSimulationEnvironmentConfig(
                corridor_height_assignments_m=(120.0, None, 150.0, 120.0)
            )


class TestUnresolvedParameters:
    def test_unresolved_fields_are_explicitly_none(self):
        cfg = FinalSimulationEnvironmentConfig()
        assert cfg.simulation_duration_s is None
        assert cfg.scenario_seed is None
        assert cfg.corridor_height_assignments_m is None
        assert cfg.population.uniform_count_within_experiment is None
        unresolved = cfg.initialization.unresolved_fields()
        assert set(unresolved) == {
            "position_distribution", "velocity_distribution", "travel_direction",
            "boundary_behaviour", "stationary_semantics",
        }

    def test_no_historical_defaults_leak_into_the_new_environment(self):
        """The new environment must not inherit obsolete defaults from either
        historical environment (no 60 s synthetic duration, no 100 s corridor
        duration, no 2026 scenario seed, no literature corridor sizes)."""
        cfg = FinalSimulationEnvironmentConfig()
        assert cfg.simulation_duration_s != 60.0 and cfg.simulation_duration_s is None
        assert cfg.scenario_seed != 2026 and cfg.scenario_seed is None
        assert cfg.corridor_width_m != 500.0
        assert cfg.corridor_length_m != 750.0

    def test_require_resolved_fails_clearly(self):
        init = FinalSimulationEnvironmentConfig().initialization
        with pytest.raises(UnresolvedParameterError) as exc:
            init.require_resolved()
        assert "position_distribution" in str(exc.value)

    def test_provenance_require_resolved_cites_unresolved_env_parameters(self):
        reg = build_default_provenance()
        with pytest.raises(UnresolvedParameterError) as exc:
            reg.require_resolved("environment.final.simulation_duration_s")
        assert "environment.final.simulation_duration_s" in str(exc.value)


class TestSerializationAndFingerprint:
    def test_roundtrip_preserves_state_and_fingerprint(self):
        cfg = FinalSimulationEnvironmentConfig()
        restored = FinalSimulationEnvironmentConfig.model_validate_json(cfg.model_dump_json())
        assert restored == cfg
        assert restored.environment_fingerprint() == cfg.environment_fingerprint()

    def test_fingerprint_changes_with_any_environment_change(self):
        base = FinalSimulationEnvironmentConfig()
        baseline = base.environment_fingerprint()
        changed_width = FinalSimulationEnvironmentConfig(corridor_width_m=41.0)
        changed_seed = FinalSimulationEnvironmentConfig(scenario_seed=7)
        assert changed_width.environment_fingerprint() != baseline
        assert changed_seed.environment_fingerprint() != baseline
        assert base.model_copy(update={"corridor_length_m": 801.0}).environment_fingerprint() != baseline

    def test_fingerprint_is_stable_across_processes_for_same_spec(self):
        cfg = FinalSimulationEnvironmentConfig()
        import hashlib
        payload = json.dumps(cfg.model_dump(), sort_keys=True, separators=(",", ":"), default=str)
        assert cfg.environment_fingerprint() == hashlib.sha256(payload.encode("utf-8")).hexdigest()


class TestActivationGate:
    def test_default_state_is_inactive(self):
        assert FinalSimulationEnvironmentConfig().activation_state == "inactive"

    def test_activating_is_blocked_while_issues_pending(self):
        with pytest.raises(EnvironmentActivationBlocked) as exc:
            FinalSimulationEnvironmentConfig(activation_state="active")
        msg = str(exc.value)
        for issue in blocking_issues():
            assert issue.issue_id in msg

    def test_issue_register_matches_document_expectations(self):
        ids = [i.issue_id for i in SPEC_ISSUES]
        assert ids == [f"ISS-{n:03d}" for n in range(1, 12)]
        blocking = blocking_issues()
        assert len(blocking) == 10  # ISS-005 is non-blocking by design
        assert all(i.approval_status == "PENDING" for i in SPEC_ISSUES)
        assert all(i.blocks_activation for i in blocking)

    def test_gate_helper_reports_every_unresolved_field(self):
        cfg = FinalSimulationEnvironmentConfig()
        with pytest.raises(EnvironmentActivationBlocked) as exc:
            assert_environment_activation_allowed(cfg)
        reasons = "\n".join(exc.value.reasons)
        assert "simulation_duration_s" in reasons
        assert "scenario_seed" in reasons
        assert "Validated regions" in reasons or "validated" in reasons.lower()

    def test_assignment_of_active_state_is_gated_too(self):
        cfg = FinalSimulationEnvironmentConfig()
        with pytest.raises(EnvironmentActivationBlocked):
            cfg.activation_state = "active"  # validate_assignment re-runs the gate


class TestGenericRegionValidationFromRawDefinitions:
    def test_reversed_user_corridors_are_rejected_not_corrected(self):
        cfg = FinalSimulationEnvironmentConfig()
        with pytest.raises(ValueError) as exc:
            cfg.spatial.validated_regions_from_raw()
        msg = str(exc.value)
        # corridors 2, 3, 4 contain reversed endpoints as written; corridor 1 is well-formed
        for cid in ("corridor_2", "corridor_3", "corridor_4"):
            assert cid in msg
        assert "corridor_1" not in msg
        assert "NOT modified" in msg
        # geometry retained verbatim afterwards
        assert cfg.spatial.raw_regions[1].x_interval == (-400.0, -440.0)

    def test_well_formed_corridor_converts_to_validated_region(self):
        region = RectangularRegion(
            region_id="corridor_1", x_interval=(-400.0, 400.0), y_interval=(400.0, 440.0)
        )
        assert region.width == 800.0 and region.height == 40.0


class TestCheckpointIncompatibility:
    def _config(self, tmp_path, budget: int) -> ExperimentConfig:
        return ExperimentConfig(
            experiment_id="env_migration_ckpt",
            description="environment migration checkpoint test",
            result_label="generic unit test; no radar claims",
            benchmark_ids=["benchmark_a"],
            algorithm_ids=["random_search"],
            seeds=[0],
            stopping=StoppingSettings(evaluation_budget=budget),
            output_dir=str(tmp_path / "experiment"),
        )

    def test_configuration_change_rejects_checkpoint_reuse(self, tmp_path):
        config = self._config(tmp_path, budget=8)
        specs = generate_manifest(config, BenchmarkRegistry(), AlgorithmRegistry())
        compatibility = compatibility_metadata(config, BenchmarkRegistry(), AlgorithmRegistry())
        CheckpointStore(config.output_dir).initialize(config, specs, compatibility)
        changed = self._config(tmp_path, budget=9)  # any scientific-config change
        with pytest.raises(RecordRejected, match="Resume rejected"):
            CheckpointStore(changed.output_dir).initialize(
                changed, generate_manifest(changed, BenchmarkRegistry(), AlgorithmRegistry()),
                compatibility,
            )

    def test_environment_change_would_change_its_fingerprint(self, tmp_path):
        """Environment changes are fingerprint-visible (the mechanism that keeps
        old and new environment results distinguishable once integration lands)."""
        a = FinalSimulationEnvironmentConfig()
        b = FinalSimulationEnvironmentConfig(corridor_width_m=41.0)
        assert a.environment_fingerprint() != b.environment_fingerprint()


class TestHistoricalBackwardCompatibility:
    def test_historical_simulation_config_still_loads_with_defaults(self):
        cfg = SimulationConfig()  # M1-M5 synthetic environment defaults unchanged
        assert cfg.environment.scenario_id == "synthetic_planar_fixed_population"
        assert cfg.environment.simulation_duration == 60.0

    def test_historical_provenance_entries_unchanged(self):
        reg = build_default_provenance()
        entry = reg.get("tracking.reference_range_variance")
        assert entry.value == 100.0 and entry.source == "paper_lu_2024"
        # the five pre-existing unresolved parameters remain unresolved
        reg_json = json.loads((REPO / "provenance_register.json").read_text())
        names = {e["name"]: e for e in reg_json["entries"]}
        for legacy in ("scanning.beam_angular_spacing", "optimization.evaluation_budget"):
            assert names[legacy]["value"] is None

    def test_provenance_snapshot_contains_new_source_and_env_entries(self):
        reg_json = json.loads((REPO / "provenance_register.json").read_text())
        env_entries = [e for e in reg_json["entries"] if e["name"].startswith("environment.final.")]
        assert len(env_entries) == 22
        from typing import get_args
        assert {e["source"] for e in env_entries} <= set(get_args(ProvenanceSource))
        verbatim = next(e for e in env_entries if e["name"] == "environment.final.corridor_definitions_verbatim")
        assert "corridor_2" in verbatim["value"]

    def test_historical_result_files_still_readable(self):
        historical = [
            REPO / "research_results" / "m8f_radar_objective" / "radar_objective" / "demo_summary.json",
            REPO / "research_results" / "example_dwell_only_joint_bo_n4_n6_n8" / "numerical_data.json",
        ]
        for path in historical:
            data = json.loads(path.read_text())
            assert data, f"{path} parsed but empty"
