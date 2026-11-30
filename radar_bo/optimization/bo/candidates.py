"""Feasible candidate-pool generation (M5 instruction 19).

Generates a finite pool (provisional experimental setting: 500) of candidate
configurations for acquisition scoring. Every candidate is validated against
the problem's bounds, discrete membership and instantaneous constraints
BEFORE scoring; invalid candidates are REJECTED and counted, never repaired.

Sampling: seeded uniform (continuous within bounds; discrete uniform choice
from allowed values). Sobol sampling was considered and deliberately NOT
included in M5: its treatment of discrete variables under constraints needs
its own documented design and is not required for the deterministic baseline.

Clearly distinguished quantities: the pool size (500 configurations SCORED
per iteration) is not the objective-evaluation count (scoring consumes ZERO
objective evaluations).
"""

from __future__ import annotations

import time

import numpy as np
from pydantic import Field

from radar_bo.config.base import StrictModel
from radar_bo.optimization.bo.dataset import DUPLICATE_TOLERANCE
from radar_bo.optimization.bo.problem import OptimizationProblem


class CandidatePoolReport(StrictModel):
    """Statistics of one candidate-pool generation (rejection accounting)."""

    requested_size: int
    final_size: int
    n_generated: int
    rejected_infeasible: int
    rejected_duplicate_within_pool: int
    rejected_duplicate_evaluated: int
    seed: int
    excluded_evaluated: bool
    generation_duration_s: float = Field(
        default=0.0, description="Wall-clock time of this pool generation (sampling + dedup + feasibility)."
    )
    feasibility_validation_s: float = Field(
        default=0.0,
        description="Time spent in problem.is_feasible constraint/bounds validation inside this generation.",
    )
    notes: list[str] = Field(default_factory=list)


class CandidateGenerationError(RuntimeError):
    """Raised when no feasible candidate can be generated (empty pool)."""


class CandidateGenerator:
    """Seeded feasible sampler for acquisition candidate pools."""

    def __init__(
        self,
        problem: OptimizationProblem,
        num_candidates: int = 500,
        seed: int = 0,
        exclude_evaluated: bool = True,
        max_attempts_multiplier: int = 1000,
    ) -> None:
        if num_candidates < 1:
            raise ValueError(f"num_candidates must be >= 1; got {num_candidates}.")
        self.problem = problem
        self.num_candidates = int(num_candidates)
        self.seed = int(seed)
        # For deterministic problems, exclude already-evaluated configurations
        # (do not spend objective evaluations on known points). For noisy
        # problems, re-evaluating sampled configurations may be legitimate.
        self.exclude_evaluated = bool(exclude_evaluated)
        self.max_attempts_multiplier = int(max_attempts_multiplier)
        # M8E: attempt headroom raised (50 -> 1000) for high-dimensional
        # budget-constrained problems where the uniform-box feasible fraction
        # shrinks with dimension (e.g. the M8D/M8E abstract allocation family:
        # ~4% feasible at 16 variables, ~0.7% at 32 variables). The attempt cap
        # only TRUNCATES the deterministic per-seed sample stream when reached:
        # every generation that previously succeeded produces the bit-identical
        # pool (same seed -> same stream prefix), so no historical result,
        # stored design or completed experiment is altered by this change.
        # Emptiness/under-fill remains REPORTED, never hidden (see below).

    def _sample(self, rng: np.random.Generator) -> np.ndarray:
        x = np.empty(self.problem.dimension, dtype=np.float64)
        for idx in range(self.problem.dimension):
            if self.problem.variable_types[idx] == "discrete":
                x[idx] = rng.choice(self.problem.discrete_values[idx])
            else:
                x[idx] = rng.uniform(self.problem.lower_bounds[idx], self.problem.upper_bounds[idx])
        return x

    def generate_pool(self, evaluated_configs: np.ndarray | None = None) -> tuple[np.ndarray, CandidatePoolReport]:
        """Generate the feasible candidate pool.

        Returns ``(pool (k, d) float64, report)``. The pool may be EMPTY when
        the feasible region is tiny; the caller decides how to proceed (the
        BO loop treats an empty pool as a stopping condition). Raises nothing
        for emptiness here — emptiness is REPORTED, not hidden.
        """
        problem = self.problem
        rng = np.random.default_rng(self.seed)
        allow_duplicates_of_evaluated = not self.exclude_evaluated
        pool: list[np.ndarray] = []
        n_generated = 0
        n_infeasible = 0
        n_dup_pool = 0
        n_dup_evaluated = 0
        max_attempts = self.num_candidates * self.max_attempts_multiplier
        generation_started = time.perf_counter()
        feasibility_seconds = 0.0

        evaluated_list = (
            [] if evaluated_configs is None else [np.asarray(c, dtype=np.float64).flatten() for c in evaluated_configs]
        )

        while len(pool) < self.num_candidates and n_generated < max_attempts:
            n_generated += 1
            # OPTIONAL problem-level feasible-set sampler (example_dwell_only
            # temporary extension, documented): a problem MAY provide
            # ``sample_feasible_configuration(rng)`` returning one FEASIBLE
            # configuration drawn directly from the feasible set. This exists
            # for high-dimensional discrete budget problems where the uniform
            # feasible fraction is far below what any rejection budget can
            # reach (e.g. the N=15 dwell-only family: ~3e-9 feasible fraction).
            # Problems WITHOUT the attribute take the historical uniform+reject
            # path below, bit-identical (same seed -> same stream prefix).
            # Hook outputs are still feasibility-validated and deduplicated
            # exactly like sampled points; emptiness/under-fill remains
            # REPORTED, never hidden.
            hook = getattr(self.problem, "sample_feasible_configuration", None)
            if hook is not None:
                x = np.asarray(hook(rng), dtype=np.float64).flatten()
            else:
                x = self._sample(rng)
            t_feas = time.perf_counter()
            feasible = problem.is_feasible(x)
            feasibility_seconds += time.perf_counter() - t_feas
            if not feasible:
                n_infeasible += 1
                continue
            if any(float(np.max(np.abs(x - p))) <= DUPLICATE_TOLERANCE for p in pool):
                n_dup_pool += 1
                continue
            if not allow_duplicates_of_evaluated and any(
                float(np.max(np.abs(x - p))) <= DUPLICATE_TOLERANCE for p in evaluated_list
            ):
                n_dup_evaluated += 1
                continue
            pool.append(x)

        report = CandidatePoolReport(
            requested_size=self.num_candidates,
            final_size=len(pool),
            n_generated=n_generated,
            rejected_infeasible=n_infeasible,
            rejected_duplicate_within_pool=n_dup_pool,
            rejected_duplicate_evaluated=n_dup_evaluated,
            seed=self.seed,
            excluded_evaluated=self.exclude_evaluated,
            generation_duration_s=time.perf_counter() - generation_started,
            feasibility_validation_s=feasibility_seconds,
            notes=[
                "Pool size is the number of acquisition-SCORED candidates; it consumes zero "
                "objective evaluations.",
                "Invalid candidates are rejected and counted, never repaired.",
            ],
        )
        if pool:
            return np.stack(pool).astype(np.float64), report
        return np.zeros((0, problem.dimension), dtype=np.float64), report
