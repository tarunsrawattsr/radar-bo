"""Strict explicit initial-design row validation (M8A-R1 final pass, §6).

ONE validation implementation used at BOTH boundaries:

* the framework's authoritative initial-design store
  (``radar_bo/experiments/framework/initial_design_store.py``) — persisted
  designs are validated on every load;
* the optimization engine's explicit-design entry
  (``radar_bo/optimization/bo/bo_loop.py``) — directly supplied
  ``initial_design_configs`` get the SAME checks.

Checks (all performed on the ORIGINAL rows, BEFORE any flattening):
* every row is a 1-D sequence of scalars (incorrectly nested rows rejected);
* row length equals the problem's decision-vector dimension (checked before
  element inspection);
* every element is a real, finite number (non-finite rejected);
* every row is feasible for the problem's constraints (never repaired);
* rows are pairwise distinct within the engine's duplicate tolerance
  (unintended deterministic duplicates rejected — the documented
  noisy-repeat policy applies to the SEEDED SAMPLER, not to explicit
  designs, which are distinct-by-contract).

Invalid designs raise BEFORE any objective evaluation, so they consume ZERO
objective evaluations. Historical seeded-sampler behavior is untouched.
"""

from __future__ import annotations

import math
import numbers

import numpy as np

from radar_bo.optimization.bo.dataset import DUPLICATE_TOLERANCE


def row_issues(
    row,
    dimension: int,
    index: int,
    *,
    label: str = "initial_design_configs",
    problem=None,
    check_feasible: bool = True,
) -> list[str]:
    """All validation issues for ONE row (pre-flatten). Empty list = valid."""
    issues: list[str] = []
    if not isinstance(row, (list, tuple, np.ndarray)):
        return [f"{label}[{index}]: malformed row (type {type(row).__name__}); expected a 1-D scalar sequence."]
    if isinstance(row, np.ndarray) and row.ndim != 1:
        return [f"{label}[{index}]: incorrectly nested row (ndim={row.ndim}); expected a 1-D scalar sequence."]
    if any(isinstance(v, (list, tuple, np.ndarray)) for v in row):
        return [f"{label}[{index}]: incorrectly nested row (contains a sequence element); "
                "expected a flat 1-D scalar sequence."]
    if len(row) != dimension:
        return [f"{label}[{index}]: row length {len(row)} does not match the decision-vector "
                f"dimension {dimension}."]
    values: list[float] = []
    for j, v in enumerate(row):
        if isinstance(v, bool) or not isinstance(v, numbers.Real):
            issues.append(f"{label}[{index}][{j}]: non-numeric value {v!r}.")
            continue
        fv = float(v)
        if not math.isfinite(fv):
            issues.append(f"{label}[{index}][{j}]: non-finite value {fv!r}.")
        values.append(fv)
    if issues:
        return issues
    if problem is not None and check_feasible and not problem.is_feasible(np.asarray(values, dtype=np.float64)):
        issues.append(f"{label}[{index}]: infeasible for the problem's constraints "
                      "(explicit shared designs are validated, never repaired or skipped).")
    return issues


def duplicate_row_issues(frozen_rows: list[tuple[float, ...]], *, label: str = "initial_design_configs") -> list[str]:
    """Pairwise duplicate detection (unintended deterministic duplicates)."""
    issues: list[str] = []
    for i in range(len(frozen_rows)):
        for j in range(i):
            if max(abs(a - b) for a, b in zip(frozen_rows[i], frozen_rows[j])) <= DUPLICATE_TOLERANCE:
                issues.append(
                    f"{label}: rows {j} and {i} are duplicate configurations (max-abs diff <= "
                    f"{DUPLICATE_TOLERANCE}); explicit shared designs must be distinct — the "
                    "documented noisy-repeat policy applies to the seeded sampler, not to "
                    "explicit designs."
                )
                break
    return issues


def validate_explicit_design_rows(
    rows,
    problem,
    expected_size: int | None = None,
    *,
    label: str = "initial_design_configs",
    check_duplicates: bool = True,
) -> tuple[tuple[float, ...], ...]:
    """Validate a complete explicit initial design; raise ValueError on ANY
    issue (fail-fast, BEFORE any objective evaluation — invalid designs consume
    zero objective evaluations). Returns the immutable frozen row tuples."""
    if not isinstance(rows, (list, tuple)) or isinstance(rows, np.ndarray):
        raise ValueError(f"{label} must be a sequence of rows; got {type(rows).__name__}.")
    if expected_size is not None and len(rows) != expected_size:
        raise ValueError(
            f"{label} must provide exactly {expected_size} rows; got {len(rows)}."
        )
    frozen: list[tuple[float, ...]] = []
    for i, row in enumerate(rows):
        issues = row_issues(row, problem.dimension, i, label=label, problem=problem)
        if issues:
            raise ValueError("; ".join(issues))
        frozen.append(tuple(float(v) for v in row))
    if check_duplicates:
        dup = duplicate_row_issues(frozen, label=label)
        if dup:
            raise ValueError("; ".join(dup))
    return tuple(frozen)
