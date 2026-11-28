"""Checkpoint store, manifest persistence and resume compatibility (M7 items 11-12).

Layout of one experiment directory::

    <output_dir>/
        experiment_config.json     # full configuration + fingerprint
        manifest.json              # requested runs + statuses + reasons + status history
        runs/<run_id>.json         # one atomic file per completed/failed run
        initial_designs/<id>.json  # authoritative shared designs + SHA-256 (explicit_shared)
        summary.json               # experiment summary (after execution)
        reports/report.md          # generated report (item 27)
        figures/*.png              # generated figures (item 28)

Writes are atomic (temporary file + ``os.replace`` in the same directory) so
an interrupted process never leaves a partially written run record behind.
Resume compatibility is verified against configuration fingerprint, benchmark
and algorithm versions, dependency versions, seeds and run identifiers;
incompatible or corrupted records are explicitly rejected (never silently
combined).
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from radar_bo.experiments.framework.experiment_config import ExperimentConfig, config_fingerprint
from radar_bo.experiments.framework.matrix import RunSpec, RunStatus


class CheckpointError(RuntimeError):
    pass


class RecordRejected(CheckpointError):
    """A stored record failed compatibility or integrity validation (item 11)."""


# ---- M8A-R1 final pass: canonical stopping-reason / terminal-result taxonomy ----
# The full budget being exhausted is the NORMAL completion path.
BUDGET_EXHAUSTED_REASON = "evaluation_budget_exhausted"
# Legitimate early stops: the run completed with FEWER evaluations than the
# budget because a configured stopping condition fired (or the discrete
# candidate/block structure was exhausted). These are COMPLETED runs, never
# failures.
LEGITIMATE_EARLY_STOP_REASONS = frozenset({
    "max_iterations_reached",
    "runtime_limit_reached",
    "patience_without_improvement",
    "cycle_patience_exhausted",
    "candidate_pool_exhausted",
    "all_blocks_exhausted_in_cycle",
    "generation_attempt_limit_reached",  # random-search generation cap
})
# Engine-level failure conditions: the engine returned a result but the run
# did not produce a usable optimization trajectory. The record is persisted
# (failure history preserved) and the run status is FAILED — never completed.
ENGINE_FAILURE_STOP_REASONS = frozenset({
    "no_feasible_initial_design",
    "gp_fitting_failure",
    "repeated_objective_failures",
})
# Every stopping reason the engines can emit (validation set; a regression test
# cross-checks this set against the engine sources so it cannot drift).
ALL_ENGINE_STOP_REASONS = (
    frozenset({BUDGET_EXHAUSTED_REASON}) | LEGITIMATE_EARLY_STOP_REASONS | ENGINE_FAILURE_STOP_REASONS
)
# Persisted terminal-result classes (record field ``early_completion``).
SUCCESSFUL_COMPLETION_STATES = frozenset({"full", "early"})
FAILED_COMPLETION_STATES = frozenset({"engine_failure", "violation"})


def record_terminal_class(record: dict) -> str:
    """Classify a persisted record's terminal result: 'success', 'failure' or
    'unknown'. Used by resume ADOPTION — only 'success' records may become
    COMPLETED runs (M8A-R1 final pass: failed checkpoint records must never
    become completed runs)."""
    terminal = record.get("early_completion")
    if terminal in SUCCESSFUL_COMPLETION_STATES:
        return "success"
    if terminal in FAILED_COMPLETION_STATES:
        return "failure"
    reason = record.get("stopping_reason")
    if reason in ENGINE_FAILURE_STOP_REASONS:
        return "failure"
    if reason == BUDGET_EXHAUSTED_REASON:
        # legacy full-budget record without explicit classification
        return "success"
    return "unknown"


def atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=1)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _read_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


class CheckpointStore:
    def __init__(self, output_dir: str | Path) -> None:
        self.dir = Path(output_dir)
        self.runs_dir = self.dir / "runs"
        self.config_path = self.dir / "experiment_config.json"
        self.manifest_path = self.dir / "manifest.json"
        # M8A-R1: fingerprint of the CURRENT configuration (set by initialize);
        # used to validate persisted records at adoption time.
        self._config_fingerprint_cache: str | None = None

    # ---- creation / resume entry points -------------------------------------
    def initialize(self, config: ExperimentConfig, specs: list[RunSpec],
                   compatibility: dict) -> None:
        """Create the experiment directory (or resume an existing compatible one)."""
        self.dir.mkdir(parents=True, exist_ok=True)
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self._config_fingerprint_cache = config.fingerprint()
        if self.config_path.exists():
            stored = _read_json(self.config_path)
            if stored["config"]["fingerprint"] != config.fingerprint():
                raise RecordRejected(
                    "Resume rejected: stored experiment configuration fingerprint "
                    f"{stored['config']['fingerprint'][:12]} != current {config.fingerprint()[:12]}"
                )
            if stored.get("compatibility") != compatibility:
                # M8A-R1: report WHICH compatibility components differ (stronger
                # diagnostics; the strict whole-dict check itself is retained).
                stored_c = stored.get("compatibility") or {}
                diffs = []
                for key in sorted(set(stored_c) | set(compatibility)):
                    if stored_c.get(key) != compatibility.get(key):
                        diffs.append(f"{key}: stored {str(stored_c.get(key))[:60]} != current {str(compatibility.get(key))[:60]}")
                raise RecordRejected(
                    "Resume rejected: stored compatibility metadata differs from current environment — "
                    + "; ".join(diffs)
                )
            stored_manifest = _read_json(self.manifest_path)
            self._merge_manifest(specs, stored_manifest)
        else:
            atomic_write_json(self.config_path, {
                "config": {"model_dump": config.model_dump(), "fingerprint": config.fingerprint()},
                "compatibility": compatibility,
            })
            self._write_manifest(specs, compatibility)

    def _manifest_specs(self) -> list[dict]:
        manifest = _read_json(self.manifest_path)
        return manifest["runs"]

    def _write_manifest(self, specs: list[RunSpec], compatibility: dict) -> None:
        atomic_write_json(self.manifest_path, {
            "runs": [s.model_dump() for s in specs],
            "compatibility": compatibility,
        })

    def _merge_manifest(self, specs: list[RunSpec], stored_manifest: dict) -> None:
        stored_by_id = {r["run_id"]: r for r in stored_manifest["runs"]}
        merged: list[dict] = []
        for spec in specs:
            s = spec.model_dump()
            prior = stored_by_id.get(spec.run_id)
            if prior is not None:
                s["status"] = prior.get("status", spec.status.value)
                s["reason"] = prior.get("reason")
                # M8A-R1 Phase C: preserve the full failure/retry history.
                if prior.get("history"):
                    s["history"] = prior["history"]
            merged.append(s)
        extra = [r for r in stored_manifest["runs"] if r["run_id"] not in {x["run_id"] for x in merged}]
        for r in extra:
            raise RecordRejected(
                f"Resume rejected: stored manifest contains run_id {r['run_id']} that is not "
                "in the regenerated manifest (configuration or registry drift)."
            )
        atomic_write_json(self.manifest_path, {"runs": merged, "compatibility": stored_manifest["compatibility"]})

    # ---- statuses ------------------------------------------------------------
    def specs(self) -> list[dict]:
        return self._manifest_specs()

    def set_status(self, run_id: str, status: RunStatus, reason: str | None = None) -> None:
        import time as _time

        runs = self._manifest_specs()
        for r in runs:
            if r["run_id"] == run_id:
                r["status"] = status.value
                r["reason"] = reason
                # M8A-R1 Phase C: append-only status history (failures, retries,
                # adoptions are all preserved — never overwritten).
                r.setdefault("history", []).append({
                    "status": status.value,
                    "reason": reason,
                    "at": _time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                })
                break
        else:
            raise CheckpointError(f"Unknown run_id in manifest: {run_id}")
        atomic_write_json(self.manifest_path, {
            "runs": runs,
            "compatibility": _read_json(self.manifest_path)["compatibility"],
        })

    # ---- run records ----------------------------------------------------------
    def run_path(self, run_id: str) -> Path:
        return self.runs_dir / f"{run_id}.json"

    def save_run_record(self, run_id: str, record: dict) -> None:
        atomic_write_json(self.run_path(run_id), record)

    def load_run_record(self, run_id: str, expected_fingerprint: str | None = None) -> dict:
        path = self.run_path(run_id)
        if not path.exists():
            raise CheckpointError(f"No stored record for run_id {run_id}.")
        try:
            record = _read_json(path)
        except json.JSONDecodeError as exc:
            raise RecordRejected(f"Corrupted JSON record for run_id {run_id}: {exc}") from exc
        if expected_fingerprint is not None:
            stored = record.get("experiment_config_fingerprint")
            if stored != expected_fingerprint:
                raise RecordRejected(
                    f"Record {run_id} belongs to a different experiment configuration "
                    f"(stored fingerprint {str(stored)[:12]}; expected {expected_fingerprint[:12]})."
                )
        return record

    def completed_run_ids(self) -> set[str]:
        return {
            r["run_id"] for r in self._manifest_specs()
            if r["status"] == RunStatus.COMPLETED.value and self.run_path(r["run_id"]).exists()
        }

    def _validate_record_identity(self, record: dict, spec_dict: dict, expected_fingerprint: str) -> None:
        """M8A-R1 Phase C: a persisted record may only be adopted for a run when
        its identity matches the requested spec and the current configuration.
        Raises RecordRejected on any mismatch (never silently accepted).

        M8A-R1 final pass: this is superseded by :func:`validate_complete_record`
        (one consolidated validation boundary); kept as a thin wrapper."""
        validate_complete_record(record, spec_dict, expected_fingerprint)

    def pending_specs(self, retry_failed_runs: bool = True, record_validator=None) -> list[dict]:
        """Runs still to execute: pending, interrupted 'running', or FAILED
        (a failed run without a stored record is retried on resume when
        ``retry_failed_runs`` is True — explicit, configurable policy; prior
        failure reasons are retained in the manifest history).

        M8A-R1 final pass (critical adoption fix): a persisted record whose
        terminal classification is a FAILURE (engine-failure stopping reason)
        is NEVER adopted as a completed run. Adoption applies ONLY to valid
        successfully-completed records (interrupted manifest update). Failure
        records keep the run FAILED and are preserved untouched (retry
        disabled) or archived and the run retried (retry enabled). COMPLETED
        specs are trusted only after their persisted record passes
        ``record_validator`` — rejected records are archived as evidence and
        their runs re-executed. ``record_validator`` (optional) is applied to
        every candidate record — the consolidated complete-record validation
        boundary.
        """
        completed = self.completed_run_ids()
        out = []
        for r in self._manifest_specs():
            if r["status"] in (RunStatus.PENDING.value, RunStatus.RUNNING.value, RunStatus.FAILED.value):
                if r["run_id"] in completed:
                    self.set_status(r["run_id"], RunStatus.COMPLETED)
                    continue
                record_path = self.run_path(r["run_id"])
                if record_path.exists():
                    # Interruption window: record persisted, manifest not updated.
                    if self._config_fingerprint_cache is None:
                        raise CheckpointError(
                            "pending_specs() requires initialize() to set the current configuration fingerprint."
                        )
                    try:
                        record = self.load_run_record(
                            r["run_id"], expected_fingerprint=self._config_fingerprint_cache
                        )
                        if record_validator is not None:
                            record_validator(record, r)
                        else:
                            self._validate_record_identity(record, r, self._config_fingerprint_cache)
                    except RecordRejected as exc:
                        # M8A-R1 final pass: a record that fails the consolidated
                        # validation boundary in the interruption window is NEVER
                        # adopted. It is archived as evidence and the run is
                        # handled exactly like a non-adoptable record below —
                        # resume stays operational instead of crashing on one
                        # untrustworthy file.
                        archived = self._archive_rejected_record(r["run_id"])
                        if retry_failed_runs:
                            self.set_status(
                                r["run_id"], RunStatus.FAILED,
                                reason=(
                                    f"record rejected ({exc}) and archived to {archived.name}; "
                                    "run retried (retry_failed_runs=True)"
                                ),
                            )
                            out.append(r)
                            continue
                        self.set_status(
                            r["run_id"], RunStatus.FAILED,
                            reason=(
                                f"record rejected ({exc}) and archived to {archived.name}; "
                                "not retried (retry_failed_runs=False)"
                            ),
                        )
                        continue
                    terminal = record_terminal_class(record)
                    if terminal == "success":
                        self.set_status(
                            r["run_id"], RunStatus.COMPLETED,
                            reason="adopted existing record (manifest update was interrupted)",
                        )
                        continue
                    # failure or unknown classification: NEVER adopt as completed
                    if retry_failed_runs:
                        archived = self._archive_failed_record(r["run_id"])
                        self.set_status(
                            r["run_id"], RunStatus.FAILED,
                            reason=(
                                f"{terminal}-classified record archived to {archived.name}; "
                                "run retried (retry_failed_runs=True)"
                            ),
                        )
                        out.append(r)
                        continue
                    self.set_status(
                        r["run_id"], RunStatus.FAILED,
                        reason=(
                            f"persisted {terminal}-classified record preserved as a FAILURE "
                            "(not adopted, not retried: retry_failed_runs=False)"
                        ),
                    )
                    continue
                if r["status"] == RunStatus.FAILED.value and not retry_failed_runs:
                    # explicit policy: failed runs without records stay FAILED
                    self.set_status(
                        r["run_id"], RunStatus.FAILED,
                        reason="failed run not retried (retry_failed_runs=False)",
                    )
                    continue
                out.append(r)
            elif r["status"] == RunStatus.COMPLETED.value and r["run_id"] not in completed:
                # completed status WITHOUT a stored record: the run is not
                # verifiably complete -> treat as pending (re-executed).
                out.append(r)
            elif r["status"] == RunStatus.COMPLETED.value and record_validator is not None:
                # M8A-R1 final pass (consolidated boundary, §5): a COMPLETED
                # spec is trusted only if its persisted record passes the
                # complete-record validation boundary. A rejected record means
                # the run is NOT verifiably complete: the record is archived as
                # evidence and the run is re-executed. Such a record can never
                # enter completed-result statistics. (Re-execution is
                # unconditional here: an unverifiable 'completed' record is not
                # a preserved failure — the retry_failed_runs policy governs
                # genuinely FAILED runs, not untrustworthy completion claims.)
                if r.get("seed") is None and r.get("architecture") == "reference":
                    continue  # seed-less reference records sit outside the search-record boundary
                if self._config_fingerprint_cache is None:
                    raise CheckpointError(
                        "pending_specs() requires initialize() to set the current configuration fingerprint."
                    )
                try:
                    record = self.load_run_record(
                        r["run_id"], expected_fingerprint=self._config_fingerprint_cache
                    )
                    record_validator(record, r)
                except RecordRejected as exc:
                    archived = self._archive_rejected_record(r["run_id"])
                    self.set_status(
                        r["run_id"], RunStatus.FAILED,
                        reason=(
                            f"completed record rejected ({exc}) and archived to {archived.name}; "
                            "run re-executed (record not verifiably complete)"
                        ),
                    )
                    out.append(r)
        return out

    def _archive_failed_record(self, run_id: str) -> Path:
        """Preserve a failed record before a retried execution overwrites it
        (M8A-R1 final pass: previous failure records are never lost)."""
        return self._archive_record(run_id, "failed_attempt")

    def _archive_rejected_record(self, run_id: str) -> Path:
        """Preserve a record rejected by the consolidated validation boundary
        before a re-execution overwrites it (M8A-R1 final pass: rejection
        evidence is never silently discarded)."""
        return self._archive_record(run_id, "rejected_attempt")

    def _archive_record(self, run_id: str, tag: str) -> Path:
        import re as _re

        existing = [p for p in self.runs_dir.glob(f"{run_id}.{tag}_*.json")]
        n = 1
        for p in existing:
            m = _re.search(rf"{tag}_(\d+)\.json$", p.name)
            if m:
                n = max(n, int(m.group(1)) + 1)
        target = self.runs_dir / f"{run_id}.{tag}_{n}.json"
        os.replace(self.run_path(run_id), target)
        return target

    def record_interruption(self, run_id: str, reason: str) -> None:
        self.set_status(run_id, RunStatus.RUNNING, reason=f"interrupted: {reason}")


def compatibility_metadata(config: ExperimentConfig, benchmark_registry, algorithm_registry) -> dict:
    """The resume-compatibility block (item 11 checks)."""
    import subprocess

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "unavailable"
    return {
        "config_fingerprint": config.fingerprint(),
        "benchmark_versions": {
            bid: benchmark_registry.get(bid).implementation_reference for bid in config.benchmark_ids
        },
        "algorithm_versions": {
            aid: algorithm_registry.get(aid).version for aid in config.algorithm_ids
        },
        "dependency_versions": {
            "numpy": __import__("numpy").__version__,
            "torch": __import__("torch").__version__,
            "gpytorch": __import__("gpytorch").__version__,
            "botorch": __import__("botorch").__version__,
            "scipy": __import__("scipy").__version__,
            "pydantic": __import__("pydantic").VERSION,
        },
        "source_commit": commit,
        "seeds": config.seeds,
        "python": __import__("sys").version.split()[0],
    }


# ---- M8A-R1 final pass: ONE consolidated complete-record validation boundary ----

_REQUIRED_SEARCH_FIELDS = (
    "run_id", "experiment_id", "experiment_config_fingerprint", "benchmark_id",
    "algorithm_id", "architecture", "algorithm_version", "seed", "dimension",
    "final_objective", "final_incumbent_config", "reference_objective",
    "reference_method", "evaluation_counts", "runtime_measurements",
    "stopping_reason", "source_commit", "dependency_versions",
)
_REQUIRED_BO_FIELDS = _REQUIRED_SEARCH_FIELDS + (
    "initial_design", "observations", "failures", "incumbent_history",
    "block_cycle_diagnostics", "iteration_diagnostics",
)
_REQUIRED_RS_FIELDS = _REQUIRED_SEARCH_FIELDS + (
    "observations", "failures", "evaluation_sequence", "incumbent_history",
)


def validate_complete_record(
    record: dict,
    spec_dict: dict,
    expected_fingerprint: str,
    *,
    budget: int | None = None,
    compatibility: dict | None = None,
    expected_design_fingerprint: str | None = None,
    design_required: bool | None = None,
) -> None:
    """Validate a persisted run record against its expected run specification,
    the current configuration fingerprint, and (when provided) the environment
    compatibility metadata. ONE boundary used by checkpoint adoption, loading
    completed records, resume, summary generation and statistical analysis.

    A record is NEVER trusted solely because its filename and experiment
    fingerprint match. Rejects corrupted, incomplete, contradictory or
    incompatible records explicitly via :class:`RecordRejected`.

    Checks: internal run identifier; experiment identifier + fingerprint;
    benchmark/algorithm identifiers; algorithm version; architecture; seed;
    dimension; source-commit compatibility; dependency versions; shared
    initial-design fingerprint (where applicable); terminal completion status
    (including consistency between attempted evaluations and the recorded
    stopping reason); required result fields; evaluation-budget accounting.
    """
    rid = spec_dict.get("run_id", "?")

    def _reject(reason: str) -> None:
        raise RecordRejected(f"Record {rid} rejected: {reason}")

    # 1-5. identity fields
    if record.get("run_id") != rid:
        _reject(f"internal run identifier mismatch (stored {record.get('run_id')!r}).")
    if record.get("experiment_id") != spec_dict.get("experiment_id"):
        _reject(f"experiment_id mismatch (stored {record.get('experiment_id')!r}).")
    if record.get("experiment_config_fingerprint") != expected_fingerprint:
        _reject(
            f"experiment fingerprint mismatch (stored {str(record.get('experiment_config_fingerprint'))[:12]}; "
            f"expected {expected_fingerprint[:12]})."
        )
    for field in ("benchmark_id", "algorithm_id", "architecture"):
        if record.get(field) != spec_dict.get(field):
            _reject(f"field '{field}' mismatch (stored {record.get(field)!r} != requested {spec_dict.get(field)!r}).")
    if record.get("seed") != spec_dict.get("seed"):
        _reject(f"seed mismatch (stored {record.get('seed')} != requested {spec_dict.get('seed')}).")
    if record.get("dimension") != spec_dict.get("dimension"):
        _reject(f"dimension mismatch (stored {record.get('dimension')} != requested {spec_dict.get('dimension')}).")

    is_reference = spec_dict.get("architecture") == "reference"

    # 6-7. source-implementation compatibility
    if compatibility is not None and not is_reference:
        if record.get("source_commit") != compatibility.get("source_commit"):
            _reject(
                f"source_commit mismatch (stored {str(record.get('source_commit'))[:12]} != "
                f"environment {str(compatibility.get('source_commit'))[:12]})."
            )
        if record.get("dependency_versions") != compatibility.get("dependency_versions"):
            _reject("dependency_versions mismatch vs environment compatibility metadata.")

    # 8. shared initial-design fingerprint (search records only)
    if not is_reference:
        if expected_design_fingerprint is not None:
            if record.get("initial_design_fingerprint") != expected_design_fingerprint:
                _reject(
                    f"initial-design fingerprint mismatch (stored "
                    f"{str(record.get('initial_design_fingerprint'))[:12]} != expected "
                    f"{expected_design_fingerprint[:12]})."
                )
        if design_required and not (record.get("initial_design") or []):
            _reject("an initial design is required for this run but the record has none.")

    # 9. terminal completion status + budget consistency
    if not is_reference:
        terminal = record.get("early_completion")
        if terminal not in (SUCCESSFUL_COMPLETION_STATES | FAILED_COMPLETION_STATES):
            _reject(f"missing or unknown terminal result classification ({terminal!r}).")
        reason = record.get("stopping_reason")
        if reason not in ALL_ENGINE_STOP_REASONS:
            _reject(f"stopping reason {reason!r} is not a supported engine stopping reason.")
        counts = record.get("evaluation_counts") or {}
        if spec_dict.get("architecture") == "random_search" or str(
            spec_dict.get("architecture", "")
        ).startswith("random_search"):
            attempted = counts.get("n_objective_evaluations")
        else:
            attempted = None
            if counts.get("n_initial_evaluations") is not None and counts.get("n_bo_evaluations") is not None:
                attempted = counts["n_initial_evaluations"] + counts["n_bo_evaluations"]
        if attempted is None:
            _reject("evaluation counts missing or incomplete (budget accounting impossible).")
        if budget is not None:
            if attempted > budget:
                _reject(f"budget accounting violation (attempted {attempted} > budget {budget}).")
            if terminal == "full" and attempted != budget:
                _reject(f"contradictory record: full completion but attempted {attempted} != budget {budget}.")
            if terminal == "early" and attempted >= budget:
                _reject(f"contradictory record: early completion but attempted {attempted} >= budget {budget}.")
            if terminal in FAILED_COMPLETION_STATES:
                pass  # engine failures may occur at any attempted count (incl. the final permitted evaluation)
            if reason == BUDGET_EXHAUSTED_REASON and terminal != "full":
                _reject(
                    f"contradictory record: stopping_reason '{BUDGET_EXHAUSTED_REASON}' requires full "
                    f"completion (terminal {terminal})."
                )
            if terminal == "full" and reason != BUDGET_EXHAUSTED_REASON:
                _reject(
                    f"contradictory record: full completion requires stopping_reason "
                    f"'{BUDGET_EXHAUSTED_REASON}' (stored {reason!r})."
                )
        # internal accounting consistency for BO records
        if not str(spec_dict.get("architecture", "")).startswith("random_search"):
            if counts.get("n_initial_evaluations") is None or counts.get("n_bo_evaluations") is None:
                _reject("BO record lacks n_initial_evaluations/n_bo_evaluations accounting.")

    # 10. required result fields
    if is_reference:
        for field in ("run_id", "experiment_id", "experiment_config_fingerprint", "benchmark_id",
                      "algorithm_id", "architecture", "algorithm_version", "reference_objective",
                      "reference_method", "reference_is_exact", "source_commit", "dependency_versions"):
            if record.get(field) is None:
                _reject(f"reference record missing required field '{field}'.")
    else:
        required = _REQUIRED_RS_FIELDS if str(spec_dict.get("architecture", "")).startswith(
            "random_search") else _REQUIRED_BO_FIELDS
        for field in required:
            if record.get(field) is None:
                _reject(f"record missing required result field '{field}'.")
        counts = record.get("evaluation_counts") or {}
        n_failed = counts.get("n_failed_attempts")
        if n_failed is None:
            _reject("evaluation_counts missing 'n_failed_attempts'.")
        failures = record.get("failures")
        if failures is None or not isinstance(failures, list):
            _reject("'failures' must be a list.")
        # Every failed OBJECTIVE attempt must have a failure record. GP-fitting
        # and acquisition-scoring failures are ALSO recorded (without consuming
        # budget), so len(failures) >= n_failed_attempts is legitimate; fewer
        # records than failed attempts is the contradiction.
        if len(failures) < n_failed:
            _reject(
                f"contradictory record: n_failed_attempts ({n_failed}) > len(failures) "
                f"({len(failures)}); every failed objective attempt must have a failure record."
            )
