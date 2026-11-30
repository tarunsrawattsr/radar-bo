"""Unified experiment runner (M7 items 9, 10, 13; M8A-R1 Phase B/C corrections).

Capabilities: load configuration, resolve registered problems and algorithms,
construct INDEPENDENT problem instances, execute methods, collect structured
result records, record failures, persist completed runs atomically, verify
fairness (shared initialization) directly from stored records AND against the
persisted authoritative initial designs, and produce an experiment summary.

The runner contains NO GP-fitting and NO acquisition-function logic; it reuses
the M5/M6 engine through its public interfaces (item 9). Fairness policy
(item 10): under ``explicit_shared`` mode ONE authoritative design per
(benchmark, dimension, seed) group is PERSISTED with a genuine SHA-256
fingerprint (framework.initial_design_store) and passed UNCHANGED to every
applicable method; verification compares stored records against that artifact.
Under the historical ``seeded_sampler`` mode the M5/M6 behavior is preserved
(same seed per group + retrospective verification from stored records).

M8A-R1 Phase C: evaluation-budget handling distinguishes LEGITIMATE EARLY
STOPPING (patience/cycle patience/runtime/iteration caps → COMPLETED with
``early_completion`` metadata) from ENGINE FAILURES (no feasible initial
design, repeated GP/objective failures → FAILED with reason) and from genuine
budget violations (attempted > budget → AssertionError). Resume adopts an
already-persisted valid record whose manifest status update was interrupted,
preventing repetition of completed compatible runs; failure/retry histories
are preserved in the manifest.
"""

from __future__ import annotations

import json
import time

import numpy as np
from pathlib import Path

from radar_bo.config.optimization_config import OptimizationConfig
from radar_bo.experiments.framework.checkpointing import (
    BUDGET_EXHAUSTED_REASON,
    ENGINE_FAILURE_STOP_REASONS,
    LEGITIMATE_EARLY_STOP_REASONS,
    ALL_ENGINE_STOP_REASONS,
    CheckpointStore,
    RecordRejected,
    atomic_write_json,
    compatibility_metadata,
    validate_complete_record,
)
from radar_bo.experiments.framework.experiment_config import ExperimentConfig
from radar_bo.experiments.framework.initial_design_store import (
    DesignValidationError,
    InitialDesignStore,
)
from radar_bo.experiments.framework.matrix import RunSpec, RunStatus, generate_manifest

# M8A-R1 final pass: the canonical stopping-reason classification now lives in
# checkpointing.py (single validation boundary); the names are re-exported here
# for backwards compatibility with existing imports/tests.
__all__ = [
    "BUDGET_EXHAUSTED_REASON", "LEGITIMATE_EARLY_STOP_REASONS", "ENGINE_FAILURE_STOP_REASONS",
    "ALL_ENGINE_STOP_REASONS", "ExperimentRunner", "verify_shared_initialization",
]


def _engine_config(config: ExperimentConfig, seed: int) -> OptimizationConfig:
    return OptimizationConfig(
        surrogate=config.gp.surrogate,
        kernel=config.gp.kernel,
        acquisition=config.acquisition.acquisition,
        input_normalization=config.gp.input_normalization,
        outcome_standardization=config.gp.outcome_standardization,
        precision=config.gp.precision,
        device=config.gp.device,
        refit_per_observation=config.gp.refit_per_observation,
        maximize=True,
        num_initial_observations=config.initial_design.size,
        num_acquisition_candidates=config.candidate_pool.num_acquisition_candidates,
        evaluation_budget=config.stopping.evaluation_budget,
        max_iterations=config.stopping.max_bo_iterations,
        evaluations_per_block_visit=config.stopping.evaluations_per_block_visit,
        cycle_patience=config.stopping.cycle_patience,
        patience=config.stopping.patience,
        runtime_budget_s=config.stopping.runtime_budget_s,
        improvement_tolerance=config.stopping.improvement_tolerance,
        random_seed=seed,
    )


def build_run_record(
    spec_dict: dict,
    algorithm_version: str,
    compatibility: dict,
    optimization_result,
    reference,
    wall_runtime_s: float,
) -> dict:
    """Structured run record (item 13) from an engine OptimizationResult."""
    result = optimization_result
    initial_design = [
        {"config": [float(v) for v in r.config], "objective": float(r.objective), "evaluation_id": r.evaluation_id}
        for r in result.observations
        if (r.metadata or {}).get("stage") == "initial_design"
    ]
    components = {
        "gp_fit_runtime_s": result.gp_fit_runtime_s,
        "acquisition_runtime_s": result.acquisition_runtime_s,
        "objective_runtime_s": result.objective_runtime_s,
        "candidate_generation_runtime_s": result.candidate_generation_runtime_s,
        "constraint_validation_runtime_s": result.constraint_validation_runtime_s,
    }
    component_sum = sum(components.values())
    return {
        "run_id": spec_dict["run_id"],
        "experiment_id": spec_dict["experiment_id"],
        "experiment_config_fingerprint": spec_dict["config_fingerprint"],
        "benchmark_id": spec_dict["benchmark_id"],
        "dimension": spec_dict["dimension"],
        "algorithm_id": spec_dict["algorithm_id"],
        "architecture": spec_dict["architecture"],
        "seed": spec_dict["seed"],
        "algorithm_version": algorithm_version,
        "source_commit": compatibility["source_commit"],
        "dependency_versions": compatibility["dependency_versions"],
        "hyperparameters": spec_dict["hyperparameters"],
        # ---- observations / failures (full precision) -------------------------
        "initial_design": initial_design,
        "observations": [r.model_dump() for r in result.observations],
        "failures": [f.model_dump() for f in result.failures],
        "gp_fit_fallback_count": result.gp_fit_fallback_count,
        "incumbent_history": list(result.incumbent_history),
        "final_incumbent_config": result.best_config,
        "final_objective": result.best_objective,
        "reference_objective": reference.objective_value,
        "reference_method": reference.verification_method,
        "reference_is_exact": reference.is_exact,
        # ---- counts (item 13) --------------------------------------------------
        "evaluation_counts": {
            "n_initial_evaluations": result.n_initial_evaluations,
            "n_bo_evaluations": result.n_bo_evaluations,
            "n_failed_attempts": result.n_failed_attempts,
            "n_acquisition_scores": result.n_acquisition_scores,
            "pool_requests": result.pool_requests,
            "pool_requested_total": result.pool_requested_total,
            "pool_delivered_total": result.pool_delivered_total,
            "pool_rejected_infeasible_total": result.pool_rejected_infeasible_total,
            "pool_rejected_duplicate_within_pool_total": result.pool_rejected_duplicate_within_pool_total,
            "pool_rejected_duplicate_evaluated_total": result.pool_rejected_duplicate_evaluated_total,
        },
        # ---- block/cycle diagnostics (item 13) ----------------------------------
        "block_cycle_diagnostics": {
            "search_strategy": result.search_strategy,
            "variable_blocks": result.variable_blocks,
            "uncovered_variable_indices": result.uncovered_variable_indices,
            "n_block_visits": result.n_block_visits,
            "n_cycles_completed": result.n_cycles_completed,
            "n_skipped_blocks": result.n_skipped_blocks,
            "skipped_block_records": list(result.skipped_block_records),
            "n_accepted_updates": result.n_accepted_updates,
            "n_cycles_without_improvement": result.n_cycles_without_improvement,
            "current_config_final": result.current_config_final,
        },
        "iteration_diagnostics": [d.model_dump() for d in result.iteration_diagnostics],
        # ---- runtimes (item 13/23; unattributed computed, never assumed zero) ---
        "runtime_measurements": {
            **components,
            "component_sum_s": component_sum,
            "wall_runtime_s": wall_runtime_s,
            "unattributed_overhead_s": wall_runtime_s - component_sum,
        },
        "stopping_reason": result.stopping_reason,
    }


def verify_shared_initialization(
    records: list[dict],
    tie_tolerance: float = 1e-9,
    authoritative_designs: dict | None = None,
    objective_prover=None,
    expected_participants: dict | None = None,
) -> dict:
    """Item-10 fairness verification directly from stored records.

    M8A-R1 final pass. For every (benchmark_id, dimension, seed) comparison
    group:

    * every participating method's stored initial CONFIGURATIONS are compared
      directly against the persisted authoritative design (row count, feature
      dimension, ORDER, finiteness) — not just the base method's;
    * every participating method's recorded initial-design fingerprint must
      match the persisted design's genuine SHA-256;
    * when an objective prover is supplied (deterministic problems), every
      method's stored initial OBJECTIVES are checked against freshly recomputed
      values of the authoritative rows (audit; independent of the optimizer);
    * when two or more methods are present, their initial configurations and
      observed values must additionally agree pairwise (cross-method
      comparison); a single-method group is validated against the authoritative
      design only, and that distinction is reported explicitly;
    * group-level ``identical`` is COMPUTED from the verification outcomes (it
      can be False), and the overall ``verified`` cannot contradict any group;
    * ``initial_config_sha256`` is a genuine canonical SHA-256 (64 hex);
    * duplicate records for the same (group, method) are DETECTED (never
      silently overwritten);
    * an empty initial design in a method that requires one is an ISSUE
      (unexpected absence), distinct from the documented random-search
      exclusion;
    * missing REQUIRED comparison records are identified from the requested run
      manifest (``expected_participants``).
    """
    from radar_bo.experiments.framework.initial_design_store import design_fingerprint

    import numpy as _np

    groups: dict[tuple, dict[str, list]] = {}
    record_lookup: dict[tuple, dict] = {}
    excluded_no_initial_phase: set[str] = set()
    for rec in records:
        if rec.get("seed") is None:
            continue  # reference "runs" have no seed and no initial design
        initial = rec.get("initial_design") or []
        if rec.get("architecture") == "random_search":
            if initial:
                pass  # unexpected initial phase on plain RS: reported in global_issues below
            excluded_no_initial_phase.add(rec["algorithm_id"])
            continue
        key = (rec["benchmark_id"], rec["dimension"], rec["seed"])
        method = rec["algorithm_id"]
        by_method = groups.setdefault(key, {})
        if method in by_method:
            # duplicate method records: detected explicitly, never overwritten
            by_method[method + "__DUPLICATE__"] = initial
        else:
            by_method[method] = initial
        record_lookup[(key, method)] = rec

    # plain-RS-with-initial-design global issues (kept out of group structure)
    global_issues: list[str] = []
    for rec in records:
        if rec.get("seed") is None:
            continue
        if rec.get("architecture") == "random_search" and (rec.get("initial_design") or []):
            global_issues.append(
                f"{rec.get('benchmark_id')}/d{rec.get('dimension')}/seed{rec.get('seed')}: "
                f"plain random_search record '{rec['algorithm_id']}' unexpectedly contains an "
                "initial design (its identity is uniform random sampling)"
            )

    issues: list[str] = list(global_issues)
    verified: list[dict] = []
    for (benchmark_id, dimension, seed), by_method in sorted(groups.items(), key=lambda kv: str(kv[0])):
        group_issue_start = len(issues)
        methods = sorted(m for m in by_method if not m.endswith("__DUPLICATE__"))
        # duplicate-record detection
        for m in by_method:
            if m.endswith("__DUPLICATE__"):
                issues.append(
                    f"{benchmark_id}/d{dimension}/seed{seed}: duplicate records for method "
                    f"'{m[: -len('__DUPLICATE__')]}' (records must be unique per (group, method))"
                )
        # missing required comparison records (from the requested run manifest)
        expected = (expected_participants or {}).get((benchmark_id, dimension, seed), set())
        missing = sorted(expected - set(methods))
        for m in missing:
            issues.append(
                f"{benchmark_id}/d{dimension}/seed{seed}: required comparison record for "
                f"'{m}' is MISSING (requested in the run manifest)"
            )
        # unexpected absence: an empty initial design was already filtered out
        # above only for records PRESENT in `records`; methods expected by the
        # manifest but lacking any initial design are covered by `missing` and
        # by the record-level absence issue emitted below.
        for rec in records:
            if (rec.get("benchmark_id"), rec.get("dimension"), rec.get("seed")) != (benchmark_id, dimension, seed):
                continue
            if rec.get("architecture") == "random_search":
                continue
            if not (rec.get("initial_design") or []):
                issues.append(
                    f"{benchmark_id}/d{dimension}/seed{seed}: record '{rec['algorithm_id']}' has an "
                    f"UNEXPECTEDLY EMPTY initial design (architecture "
                    f"'{rec.get('architecture')}' requires one)"
                )
        auth = (authoritative_designs or {}).get((benchmark_id, dimension, seed))
        # ---- authoritative-design validation for EVERY method ----
        config_match_all = auth is not None
        fingerprint_issues: list[str] = []
        objective_match = None
        if auth is None:
            if authoritative_designs is not None:
                issues.append(
                    f"{benchmark_id}/d{dimension}/seed{seed}: no authoritative design persisted "
                    "for a verified group"
                )
                config_match_all = False
        else:
            auth_rows = auth["rows"]
            for m in methods:
                phase = by_method[m]
                rec = record_lookup.get(((benchmark_id, dimension, seed), m))
                fp = (rec or {}).get("initial_design_fingerprint")
                if fp != auth["fingerprint"]:
                    fingerprint_issues.append(f"{m} recorded {str(fp)[:12]}")
                if len(phase) != len(auth_rows):
                    issues.append(
                        f"{benchmark_id}/d{dimension}/seed{seed}: method '{m}' stored "
                        f"{len(phase)} initial rows; authoritative design has {len(auth_rows)}"
                    )
                    config_match_all = False
                    continue
                for i, (entry, row) in enumerate(zip(phase, auth_rows)):
                    cfg = entry["config"]
                    if len(cfg) != len(row):
                        issues.append(
                            f"{benchmark_id}/d{dimension}/seed{seed}: method '{m}' initial row {i} "
                            f"has length {len(cfg)}; authoritative row has {len(row)} (feature-"
                            "dimension mismatch; ordering preserved by index)"
                        )
                        config_match_all = False
                        continue
                    if not all(_np.isfinite(x) for x in cfg):
                        issues.append(
                            f"{benchmark_id}/d{dimension}/seed{seed}: method '{m}' initial row {i} "
                            "contains non-finite values"
                        )
                        config_match_all = False
                        continue
                    if any(abs(x - y) > 1e-12 for x, y in zip(cfg, row)):
                        issues.append(
                            f"{benchmark_id}/d{dimension}/seed{seed}: method '{m}' initial config "
                            f"{i} does not match the authoritative design row (order-sensitive)"
                        )
                        config_match_all = False
            if fingerprint_issues:
                issues.append(
                    f"{benchmark_id}/d{dimension}/seed{seed}: initial-design fingerprint mismatch "
                    f"vs persisted design {auth['fingerprint'][:12]}: " + ", ".join(fingerprint_issues)
                )
            # audit recomputation of the authoritative rows' objectives
            if objective_prover is not None:
                recomputed = objective_prover(benchmark_id, dimension, seed, auth_rows)
                if recomputed is not None:  # None = noisy problem, skipped
                    objective_match = True
                    for m in methods:
                        stored_obj = [entry["objective"] for entry in by_method[m]]
                        if len(stored_obj) != len(recomputed):
                            objective_match = False
                            issues.append(
                                f"{benchmark_id}/d{dimension}/seed{seed}: method '{m}' stored "
                                f"{len(stored_obj)} initial objectives; authoritative design has "
                                f"{len(recomputed)} rows"
                            )
                            continue
                        for i, (stored, fresh) in enumerate(zip(stored_obj, recomputed)):
                            if abs(stored - fresh) > tie_tolerance:
                                objective_match = False
                                issues.append(
                                    f"{benchmark_id}/d{dimension}/seed{seed}: initial objective {i} "
                                    f"of '{m}' ({stored:.12g}) does not match the recomputed value "
                                    f"of the authoritative design row ({fresh:.12g})"
                                )
        # ---- cross-method comparison (only when >= 2 methods) ----
        cross_method_comparison = len(methods) >= 2
        if cross_method_comparison:
            base = by_method[methods[0]]
            for method in methods[1:]:
                other = by_method[method]
                if len(other) != len(base):
                    issues.append(
                        f"{benchmark_id}/d{dimension}/seed{seed}: initial-design size differs between "
                        f"{methods[0]} ({len(base)}) and {method} ({len(other)})"
                    )
                    continue
                for i, (a, b) in enumerate(zip(base, other)):
                    if len(a["config"]) != len(b["config"]):
                        issues.append(
                            f"{benchmark_id}/d{dimension}/seed{seed}: initial config {i} feature "
                            f"dimensions differ between {methods[0]} ({len(a['config'])}) and "
                            f"{method} ({len(b['config'])})"
                        )
                        continue
                    if any(abs(x - y) > 1e-12 for x, y in zip(a["config"], b["config"])):
                        issues.append(
                            f"{benchmark_id}/d{dimension}/seed{seed}: initial config {i} differs "
                            f"({method} vs {methods[0]})"
                        )
                    if abs(a["objective"] - b["objective"]) > tie_tolerance:
                        issues.append(
                            f"{benchmark_id}/d{dimension}/seed{seed}: initial objective {i} differs "
                            f"({method} vs {methods[0]})"
                        )
        group_issues = len(issues) - group_issue_start
        base_method = methods[0] if methods else None
        base_configs = [entry["config"] for entry in by_method[base_method]] if base_method else []
        group_result = {
            "benchmark_id": benchmark_id, "dimension": dimension, "seed": seed,
            "methods": methods, "n_initial": len(base_configs),
            # genuine canonical SHA-256 (full 64-hex digest), not a truncated JSON string
            "initial_config_sha256": design_fingerprint(base_configs) if base_configs else None,
            # group-level identity COMPUTED from the verification outcomes
            "identical": group_issues == 0,
            "cross_method_comparison": cross_method_comparison,
            "single_method_authoritative_validation": (not cross_method_comparison) and auth is not None and len(methods) == 1,
            "issue_count": group_issues,
        }
        if auth is not None:
            group_result["authoritative_match"] = config_match_all and not fingerprint_issues and objective_match is not False
            group_result["authoritative_fingerprint"] = auth["fingerprint"]
            if objective_match is not None:
                group_result["authoritative_objectives_match"] = objective_match
        verified.append(group_result)
    overall_verified = len(issues) == 0
    for g in verified:
        # consistency guard: a group cannot claim identity while the overall
        # verification fails on that group (and vice versa)
        if g["identical"] and not overall_verified and g["issue_count"] > 0:
            raise AssertionError("internal verification inconsistency: group identity contradicts issues")
    return {
        "verified": overall_verified,
        "issues": issues,
        "groups": verified,
        "excluded_no_initial_design_phase": sorted(excluded_no_initial_phase),
        "policy_note": (
            "plain random search has no initial-design phase by construction; shared-initial-design "
            "fairness applies to the BO methods and the shared-start random search; every method is "
            "validated directly against the persisted authoritative design (rows, fingerprint, and "
            "on deterministic problems recomputed objectives), cross-method comparison is reported "
            "separately from single-method authoritative validation, and missing required records "
            "are identified from the requested run manifest"
        ),
    }


class ExperimentRunner:
    """Executes one ExperimentConfig end to end with checkpoint/resume."""

    def __init__(self, config: ExperimentConfig, benchmark_registry, algorithm_registry) -> None:
        self.config = config
        self.benchmarks = benchmark_registry
        self.algorithms = algorithm_registry
        self.store = CheckpointStore(config.output_dir)
        # M8A-R1 final pass: independent AUDIT objective-evaluation counter
        # (verification recomputations; separate from optimization calls).
        self._audit_objective_evaluations = 0
        # environment compatibility metadata (set during execute(); used by the
        # consolidated record-validation boundary in summaries/statistics)
        self._compatibility: dict | None = None
        # Validate registry ids before anything executes (item 8).
        for bid in config.benchmark_ids:
            self.benchmarks.get(bid)
        for aid in config.algorithm_ids:
            self.algorithms.get(aid)

    # ---- public API ----------------------------------------------------------
    def execute(self) -> dict:
        """Run (or resume) the experiment; returns the manifest status counts."""
        specs = generate_manifest(self.config, self.benchmarks, self.algorithms)
        compatibility = compatibility_metadata(self.config, self.benchmarks, self.algorithms)
        self.store.initialize(self.config, specs, compatibility)

        # M8A-R1 Phase B: in explicit_shared mode, ONE authoritative design per
        # compatible comparison group (benchmark, dimension, seed) is ensured
        # BEFORE any run executes — persisted with a genuine SHA-256 fingerprint
        # and RELOADED unchanged on resume. Groups are derived from the specs of
        # search-method runs (reference "runs" have no group).
        self._designs: dict[tuple, dict] = {}
        if self.config.initial_design.mode == "explicit_shared":
            store = InitialDesignStore(self.config.output_dir)
            design_groups = sorted({
                (spec["benchmark_id"], spec["dimension"], spec["seed"])
                for spec in self.store.specs()
                if spec["architecture"] != "reference" and spec.get("seed") is not None
            })
            # seed=None specs are explicitly-recorded SKIPPED combinations (e.g.
            # block-restricted searches on benchmarks without recommended
            # groupings) and the reference "runs"; they have no comparison group
            # and no authoritative design.
            for (bid, dim, seed) in design_groups:
                benchmark = self.benchmarks.get(bid)
                problem = benchmark.problem(dim)
                current_metadata = {
                    "mode": "explicit_shared",
                    "sampler": self.config.initial_design.sampler,
                    "sharing_policy": self.config.initial_design.sharing_policy,
                    "size": self.config.initial_design.size,
                    "seed": seed,
                    "problem_id": problem.problem_id,
                }
                rows, fp, _created = store.load_or_create(
                    (bid, dim, seed), problem,
                    size=self.config.initial_design.size,
                    seed=seed,
                    metadata=current_metadata,
                    # M8A-R1 final pass: persisted metadata is verified against the
                    # CURRENT comparison group and configuration on every load.
                    expected_metadata=current_metadata,
                )
                self._designs[(bid, dim, seed)] = {"rows": rows, "fingerprint": fp}

        # M8A-R1 final pass: one consolidated record-validation boundary used by
        # adoption, loading, resume, summary and statistics. The closure validates
        # a record against its expected run spec, the configuration fingerprint,
        # the environment compatibility metadata, the evaluation budget and the
        # authoritative design fingerprint.
        self._compatibility = compatibility

        def _validator(record: dict, spec_dict: dict) -> None:
            validate_complete_record(
                record, spec_dict, self.config.fingerprint(),
                budget=self.config.stopping.evaluation_budget,
                compatibility=compatibility,
                expected_design_fingerprint=self._design_fingerprint_for(spec_dict),
            )

        pending = self.store.pending_specs(
            retry_failed_runs=self.config.checkpoint.retry_failed_runs,
            record_validator=_validator,
        )
        for spec_dict in pending:
            if spec_dict["status"] == RunStatus.SKIPPED.value:
                continue  # recorded omission with reason; never executed, never 'completed'
            self._execute_one(spec_dict, compatibility)

        records = self._load_all_search_records(compatibility)
        fairness = verify_shared_initialization(
            records,
            tie_tolerance=self.config.statistics.paired_tie_tolerance,
            authoritative_designs=self._designs if self.config.initial_design.mode == "explicit_shared" else None,
            objective_prover=(
                self._recompute_authoritative_objectives
                if self.config.initial_design.mode == "explicit_shared"
                and self.config.statistics.audit_recompute_initial_objectives
                else None
            ),
            expected_participants=self._expected_verification_participants(),
        )
        # M8A-R1 final pass (objective-audit accounting): audit recomputations are
        # INDEPENDENT verification evaluations — they are NOT optimization
        # observations, never enter the GP dataset and never consume the
        # optimization budget of any run. Both counts are reported.
        fairness["audit_objective_evaluations"] = self._audit_objective_evaluations
        fairness["optimization_objective_evaluations_note"] = (
            "audit evaluations above are separate from optimization objective calls; "
            "audit values never enter the GP dataset or any run's budget"
        )
        if not self.config.statistics.audit_recompute_initial_objectives:
            fairness["audit_note"] = (
                "audit recomputation disabled by configuration "
                "(statistics.audit_recompute_initial_objectives=False); verification relied on "
                "stored values + persisted design fingerprints"
            )
        summary = self.summarize(fairness)
        return summary

    def _design_fingerprint_for(self, spec_dict: dict) -> str | None:
        """Authoritative design fingerprint for a spec (explicit_shared mode)."""
        if self.config.initial_design.mode != "explicit_shared":
            return None
        if spec_dict.get("architecture") == "reference":
            return None
        key = (spec_dict.get("benchmark_id"), spec_dict.get("dimension"), spec_dict.get("seed"))
        auth = self._designs.get(key)
        return auth["fingerprint"] if auth else None

    def _expected_verification_participants(self) -> dict[tuple, set[str]]:
        """Methods that MUST have an initial-design record per comparison group,
        from the requested run manifest (M8A-R1 final pass: missing required
        comparison records are identified from the manifest)."""
        expected: dict[tuple, set[str]] = {}
        for spec in self.store.specs():
            arch = spec.get("architecture")
            if arch == "reference" or spec.get("seed") is None:
                continue
            if arch == "random_search":
                continue  # plain RS has no initial phase by design
            key = (spec["benchmark_id"], spec["dimension"], spec["seed"])
            expected.setdefault(key, set()).add(spec["algorithm_id"])
        return expected

    def _recompute_authoritative_objectives(self, benchmark_id: str, dimension: int | None,
                                            seed: int | None, rows: list[list[float]]) -> list[float] | None:
        """M8A-R1: recompute the objectives of the authoritative design rows on
        an INDEPENDENT fresh problem instance as an AUDIT operation. Audit
        evaluations are counted separately (``_audit_objective_evaluations``)
        and never enter the GP dataset or any run's optimization budget.
        Returns None for noisy problems (the comparison would be meaningless
        there; no audit evaluations are performed)."""
        benchmark = self.benchmarks.get(benchmark_id)
        problem = benchmark.problem(dimension)
        if problem.observation_noise_std is not None:
            return None  # noisy problem: stored objectives are stochastic samples
        self._audit_objective_evaluations += len(rows)
        return [float(problem.evaluate(np.asarray(row, dtype=np.float64))) for row in rows]

    def _execute_one(self, spec_dict: dict, compatibility: dict) -> None:
        run_id = spec_dict["run_id"]
        self.store.set_status(run_id, RunStatus.RUNNING)
        record: dict | None = None  # evidence persistence for classification rejections
        try:
            # M8A-R1: manifest entries carry runner-only bookkeeping (e.g. the
            # status history) that is not part of RunSpec — validate against
            # the model's declared fields only.
            spec = RunSpec.model_validate({
                k: v for k, v in spec_dict.items() if k in RunSpec.model_fields
            })
            benchmark = self.benchmarks.get(spec.benchmark_id)
            algorithm = self.algorithms.get(spec.algorithm_id)
            if algorithm.kind == "reference":
                reference = benchmark.reference(spec.dimension if spec.dimension in benchmark.supported_dimensions else None)
                record = {
                    "run_id": run_id,
                    "experiment_id": spec.experiment_id,
                    "experiment_config_fingerprint": spec.config_fingerprint,
                    "benchmark_id": spec.benchmark_id,
                    "dimension": spec.dimension,
                    "algorithm_id": spec.algorithm_id,
                    "architecture": spec.architecture,
                    "seed": None,
                    "algorithm_version": algorithm.version,
                    "source_commit": compatibility["source_commit"],
                    "dependency_versions": compatibility["dependency_versions"],
                    "reference_objective": reference.objective_value,
                    "reference_method": reference.verification_method,
                    "reference_is_exact": reference.is_exact,
                    "reference_config": reference.config,
                    "stopping_reason": "not_applicable",
                    "runtime_measurements": {"wall_runtime_s": 0.0},
                }
            else:
                problem = benchmark.problem(spec.dimension)  # INDEPENDENT instance per run
                engine_config = _engine_config(self.config, spec.seed)
                reference = benchmark.reference(spec.dimension)
                initial_design_configs = None
                design_fingerprint_value = None
                if self.config.initial_design.mode == "explicit_shared":
                    # M8A-R1 Phase B: use the AUTHORITATIVE persisted design for this
                    # comparison group (generated/validated once per experiment in
                    # execute(), reloaded unchanged on resume). The design rows are
                    # passed unchanged to every applicable method.
                    auth = self._designs[(spec.benchmark_id, spec.dimension, spec.seed)]
                    initial_design_configs = auth["rows"]
                    design_fingerprint_value = auth["fingerprint"]
                started = time.perf_counter()
                out = algorithm.run(
                    benchmark=benchmark, dimension=spec.dimension, seed=spec.seed,
                    config=engine_config,
                    reference_value=reference.objective_value,
                    reference_method=reference.verification_method,
                    initial_design_configs=initial_design_configs,
                )
                wall = time.perf_counter() - started
                if out.architecture in ("random_search", "random_search_shared_start"):
                    record = self._random_search_record(
                        spec_dict, algorithm, compatibility, out, reference, wall,
                        design_fingerprint=design_fingerprint_value,
                    )
                    budget = self.config.stopping.evaluation_budget
                    attempted = record["evaluation_counts"]["n_objective_evaluations"]
                    # M8A-R1 final pass: classification REJECTS violations,
                    # unknown and contradictory records (RecordRejected → run
                    # FAILED with the reason); engine-failure reasons take
                    # precedence over normal completion.
                    record["early_completion"] = self._classify_completion(record, attempted, budget)
                    if record["early_completion"] == "engine_failure":
                        self.store.save_run_record(run_id, record)
                        self.store.set_status(
                            run_id, RunStatus.FAILED,
                            reason=f"engine stopped: {record['stopping_reason']}",
                        )
                        return
                else:
                    record = build_run_record(
                        spec_dict, algorithm.version, compatibility, out.optimization_result, reference, wall
                    )
                    record["initial_design_fingerprint"] = design_fingerprint_value
                    record["initial_design_source"] = (
                        "persisted_shared_design" if design_fingerprint_value else "seeded_sampler"
                    )
                    # Per-run validity checks (M8A-R1 Phase C/final pass):
                    # legitimate early stopping is NOT a budget violation;
                    # violations/unknown/contradictory records are REJECTED.
                    budget = self.config.stopping.evaluation_budget
                    attempted = (record["evaluation_counts"]["n_initial_evaluations"]
                                 + record["evaluation_counts"]["n_bo_evaluations"])
                    record["early_completion"] = self._classify_completion(record, attempted, budget)
                    if record["early_completion"] == "engine_failure":
                        self.store.save_run_record(run_id, record)
                        self.store.set_status(
                            run_id, RunStatus.FAILED,
                            reason=f"engine stopped: {record['stopping_reason']}",
                        )
                        return
            self.store.save_run_record(run_id, record)
            self.store.set_status(run_id, RunStatus.COMPLETED)
        except RecordRejected as exc:
            # M8A-R1 final pass: a record that fails completion classification
            # (budget violation / unknown / contradictory reason) is persisted
            # as evidence and the run FAILS with the rejection reason — it can
            # never be adopted as a completed run (pending_specs re-validates
            # every record through the consolidated boundary on resume). The
            # experiment continues; the failure is reported in the summary.
            if record is not None:
                self.store.save_run_record(run_id, record)
            self.store.set_status(run_id, RunStatus.FAILED, reason=f"record rejected: {exc}")
        except Exception as exc:  # recorded failure with reason (item 12)
            self.store.set_status(run_id, RunStatus.FAILED, reason=f"{type(exc).__name__}: {exc}")

    def _classify_completion(self, record: dict, attempted: int, budget: int) -> str:
        """M8A-R1 final pass: classify one finished run against the budget and
        the ENGINE-SUPPORTED stopping reasons (checkpointing.ALL_ENGINE_STOP_REASONS).

        Returns one of:
        * ``"full"``            — budget fully exhausted AND the reason is the
          budget-exhaustion reason (the explicitly declared full-budget outcome);
        * ``"early"``           — legitimate early stop (a configured stopping
          condition fired with evaluations left); the record keeps
          ``stopping_reason`` and stays COMPLETED;
        * ``"engine_failure"``  — the engine reported a failure-class stop
          (no feasible initial design / repeated GP or objective failures).

        Raises :class:`RecordRejected` (the run then FAILS with the reason) for:
        * MORE evaluations than the budget (hard violation);
        * engine-failure precedence: a failure reason is classified as an
          engine failure even when it occurred on the final permitted evaluation;
        * unknown stopping reasons (never accepted as successful completion);
        * contradictory records (e.g. budget fully consumed but the reason is
          an early-stop condition, or ``full`` with a non-budget reason).
        """
        reason = record.get("stopping_reason")
        if attempted > budget:
            raise RecordRejected(
                f"budget violation: attempted {attempted} evaluations exceed the budget {budget}."
            )
        # engine-failure reasons take PRECEDENCE over normal completion (an
        # engine failure on the final permitted evaluation is still a failure)
        if reason in ENGINE_FAILURE_STOP_REASONS:
            return "engine_failure"
        if attempted == budget:
            if reason == BUDGET_EXHAUSTED_REASON:
                return "full"
            raise RecordRejected(
                f"contradictory record: budget fully consumed ({attempted}/{budget}) but the "
                f"stopping reason is {reason!r} (expected '{BUDGET_EXHAUSTED_REASON}')."
            )
        # attempted < budget
        if reason in LEGITIMATE_EARLY_STOP_REASONS:
            return "early"
        raise RecordRejected(
            f"unknown or contradictory stopping reason {reason!r} with attempted {attempted} < "
            f"budget {budget}; not classifiable as successful completion."
        )

    def _random_search_record(self, spec_dict, algorithm, compatibility, out, reference, wall,
                              design_fingerprint: str | None = None) -> dict:
        result = out.optimization_result
        # RS 'history' is the full per-evaluation sequence, NOT a best-so-far
        # curve (the M6 archive mislabeled it 'incumbent_history' — see the M7
        # review artifact). M7 records keep the raw sequence under
        # 'evaluation_sequence' AND store a TRUE running-best incumbent history.
        sequence = [entry[1] for entry in result.history]
        incumbent_history: list[float] = []
        current = float("-inf")
        for value in sequence:
            current = max(current, float(value))
            incumbent_history.append(current)
        # M8A-R1: the shared-start variant records the authoritative initial
        # phase (same fields as BO records) so fairness verification can include
        # it; plain random search has an empty initial phase by construction.
        initial_design = [
            {"config": config_list, "objective": objective, "evaluation_id": evaluation_id}
            for config_list, objective, evaluation_id in getattr(result, "initial_phase", [])
        ]
        return {
            "run_id": spec_dict["run_id"],
            "experiment_id": spec_dict["experiment_id"],
            "experiment_config_fingerprint": spec_dict["config_fingerprint"],
            "benchmark_id": spec_dict["benchmark_id"],
            "dimension": spec_dict["dimension"],
            "algorithm_id": spec_dict["algorithm_id"],
            "architecture": spec_dict["architecture"],
            "seed": spec_dict["seed"],
            "algorithm_version": algorithm.version,
            "source_commit": compatibility["source_commit"],
            "dependency_versions": compatibility["dependency_versions"],
            "hyperparameters": spec_dict["hyperparameters"],
            "initial_design": initial_design,
            "initial_design_fingerprint": design_fingerprint if initial_design else None,
            "initial_design_source": (
                "persisted_shared_design" if initial_design and design_fingerprint
                else "seeded_sampler" if initial_design else None
            ),
            "observations": [
                {"config": config_list, "objective": objective, "evaluation_id": evaluation_id}
                for config_list, objective, evaluation_id in result.history
            ],
            "failures": [{"evaluation_id": eval_id, "error": error} for eval_id, error in result.failures],
            "evaluation_sequence": sequence,
            "incumbent_history": incumbent_history,
            "final_incumbent_config": result.best_config,
            "final_objective": result.best_objective,
            "reference_objective": reference.objective_value,
            "reference_method": reference.verification_method,
            "reference_is_exact": reference.is_exact,
            "evaluation_counts": {
                "n_objective_evaluations": result.n_objective_evaluations,
                "n_failed_attempts": result.n_failed_attempts,
                "n_rejected_infeasible": result.n_rejected_infeasible,
                "n_skipped_duplicates": result.n_skipped_duplicates,
            },
            "block_cycle_diagnostics": {"search_strategy": "random_search"},
            "iteration_diagnostics": [],
            "runtime_measurements": {"wall_runtime_s": wall},
            "stopping_reason": result.stopping_reason,
        }

    # ---- records / summary -----------------------------------------------------
    def _load_all_search_records(self, compatibility: dict) -> list[dict]:
        """Load COMPLETED search records through the consolidated validation
        boundary (M8A-R1 final pass): identity, compatibility, terminal-status
        consistency, required fields and budget accounting are ALL checked — a
        record is never trusted merely because its filename and fingerprint
        match. Failure-classified or contradictory records are REJECTED
        explicitly (they can never enter completed-result statistics)."""
        records = []
        for spec_dict in self.store.specs():
            if spec_dict["status"] != RunStatus.COMPLETED.value:
                continue
            if spec_dict.get("seed") is None and spec_dict["architecture"] == "reference":
                continue
            try:
                record = self.store.load_run_record(
                    spec_dict["run_id"], expected_fingerprint=self.config.fingerprint()
                )
                validate_complete_record(
                    record, spec_dict, self.config.fingerprint(),
                    budget=self.config.stopping.evaluation_budget,
                    compatibility=compatibility,
                    expected_design_fingerprint=self._design_fingerprint_for(spec_dict),
                )
            except RecordRejected:
                raise  # explicit rejection, never silent (item 11)
            records.append(record)
        return records

    def summarize(self, fairness: dict) -> dict:
        from radar_bo.experiments.framework.metrics import describe_run_records

        records = self._collect_records()
        analyses = describe_run_records(records, self.config)
        status_counts: dict[str, int] = {}
        for spec in self.store.specs():
            status_counts[spec["status"]] = status_counts.get(spec["status"], 0) + 1
        summary = {
            "experiment_id": self.config.experiment_id,
            "description": self.config.description,
            "result_label": self.config.result_label,
            "configuration": self.config.model_dump(),
            "status_counts": status_counts,
            "shared_initialization_verification": fairness,
            "analysis": analyses,
        }
        atomic_write_json(Path(self.config.output_dir) / "summary.json", summary)
        return summary

    def _collect_records(self) -> list[dict]:
        """Same consolidated validation boundary for summary/statistics records
        (M8A-R1 final pass)."""
        records = []
        fingerprint = self.config.fingerprint()
        for spec_dict in self.store.specs():
            if spec_dict["status"] != RunStatus.COMPLETED.value:
                continue
            if spec_dict.get("seed") is None and spec_dict["architecture"] == "reference":
                continue
            record = self.store.load_run_record(spec_dict["run_id"], expected_fingerprint=fingerprint)
            validate_complete_record(
                record, spec_dict, fingerprint,
                budget=self.config.stopping.evaluation_budget,
                compatibility=self._compatibility,
                expected_design_fingerprint=self._design_fingerprint_for(spec_dict),
            )
            records.append(record)
        return records
