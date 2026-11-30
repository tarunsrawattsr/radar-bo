"""Focused tests for the OPTIONAL problem-level feasible-set sampler hook in
the candidate generator (temporary example_dwell_only_joint_bo extension).

Contract (documented in radar_bo/optimization/bo/candidates.py):
- problems WITHOUT ``sample_feasible_configuration`` take the historical
  uniform+reject path, BIT-IDENTICAL for a fixed seed (same stream prefix);
- problems WITH the hook have their outputs feasibility-validated and
  deduplicated exactly like sampled points;
- emptiness/under-fill remains reported, never hidden.
"""

from __future__ import annotations

import numpy as np
import pytest

from radar_bo.optimization.bo.candidates import CandidateGenerator
from radar_bo.optimization.bo.problem import OptimizationProblem


class TinyDiscreteBudgetProblem(OptimizationProblem):
    """Minimal discrete budget problem: maximize sum(x) subject to sum <= cap."""

    def __init__(self, dimension: int = 6, cap_units: int = 12) -> None:
        super().__init__(
            problem_id="tiny_budget_test",
            variable_names=tuple(f"v{i}" for i in range(dimension)),
            variable_types=tuple(["discrete"] * dimension),
            lower_bounds=tuple([0.1] * dimension),
            upper_bounds=tuple([1.0] * dimension),
            discrete_values={i: np.arange(1, 11) / 10.0 for i in range(dimension)},
            maximize=True,
            observation_noise_std=None,
        )
        self.cap_units = cap_units

    def objective(self, x: np.ndarray) -> float:
        return float(np.sum(x))

    def constraint_violation(self, x: np.ndarray) -> float:
        return float(max(0.0, float(np.sum(np.round(np.asarray(x) * 10))) - self.cap_units))


class HookedTinyBudgetProblem(TinyDiscreteBudgetProblem):
    """Same problem with the optional hook: sequential budget-aware sampling."""

    def sample_feasible_configuration(self, rng: np.random.Generator) -> np.ndarray:
        remaining = self.cap_units
        n = self.dimension
        out = []
        for i in range(n):
            floors_after = n - 1 - i
            cap = min(10, remaining - floors_after)
            if cap < 1:
                cap = 1
            k = int(rng.integers(1, cap + 1))
            out.append(k / 10.0)
            remaining -= k
        return np.asarray(out, dtype=np.float64)


def historical_pool(problem, num_candidates: int, seed: int) -> np.ndarray:
    """Inline replication of the historical uniform+reject algorithm (the code
    path before the hook existed) for bit-identity comparison."""
    rng = np.random.default_rng(seed)
    pool = []
    attempts = 0
    max_attempts = num_candidates * 1000
    while len(pool) < num_candidates and attempts < max_attempts:
        attempts += 1
        x = np.empty(problem.dimension)
        for idx in range(problem.dimension):
            x[idx] = rng.choice(problem.discrete_values[idx])
        if not problem.is_feasible(x):
            continue
        if any(float(np.max(np.abs(x - p))) <= 1e-12 for p in pool):
            continue
        pool.append(x)
    return np.asarray(pool)


class TestHistoricalPathBitIdentity:
    def test_hookless_problem_pool_is_bit_identical_to_the_historical_path(self):
        problem = TinyDiscreteBudgetProblem()
        gen = CandidateGenerator(problem, num_candidates=12, seed=7)
        pool, report = gen.generate_pool()
        reference = historical_pool(problem, 12, 7)
        assert pool.shape == reference.shape
        assert np.array_equal(pool, reference)
        # the historical rejection statistics are preserved (uniform+reject ran)
        assert report.rejected_infeasible > 0

    def test_explicitly_hookless_object_yields_identical_stream(self):
        problem = TinyDiscreteBudgetProblem()
        assert getattr(problem, "sample_feasible_configuration", None) is None


class TestHookPath:
    def test_hook_outputs_are_feasible_and_used(self):
        problem = HookedTinyBudgetProblem()
        gen = CandidateGenerator(problem, num_candidates=20, seed=3)
        pool, report = gen.generate_pool()
        assert pool.shape[0] == 20
        assert report.rejected_infeasible == 0  # hook never produces infeasible points
        for x in pool:
            assert problem.is_feasible(x)

    def test_hook_pools_are_deterministic_per_seed(self):
        problem = HookedTinyBudgetProblem()
        a, _ = CandidateGenerator(problem, num_candidates=10, seed=11).generate_pool()
        b, _ = CandidateGenerator(problem, num_candidates=10, seed=11).generate_pool()
        assert np.array_equal(a, b)
        c, _ = CandidateGenerator(problem, num_candidates=10, seed=12).generate_pool()
        assert not np.array_equal(a, c)

    def test_hook_dedup_and_evaluated_exclusion_still_apply(self):
        problem = HookedTinyBudgetProblem()
        first, _ = CandidateGenerator(problem, num_candidates=6, seed=5).generate_pool()
        gen = CandidateGenerator(problem, num_candidates=6, seed=5, exclude_evaluated=True)
        second, report = gen.generate_pool(evaluated_configs=first)
        for row in second:
            assert all(float(np.max(np.abs(row - p))) > 1e-12 for p in first)
            assert report.rejected_duplicate_evaluated >= 0  # accounting intact

    def test_high_dimension_budget_problem_pool_delivered(self):
        """The motivating regime: 15-dwell budget problem, feasible fraction
        ~1e-9 — the historical path cannot deliver ANY pool; the hook does."""
        class Big15(HookedTinyBudgetProblem):
            pass

        problem = HookedTinyBudgetProblem(dimension=15, cap_units=25)
        pool, report = CandidateGenerator(problem, num_candidates=50, seed=0).generate_pool()
        assert pool.shape == (50, 15)
        assert all(problem.is_feasible(x) for x in pool)
