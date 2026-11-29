"""M8D: abstract resource-allocation problem for population-dependent BO.

EXPLICITLY ABSTRACT: the decision vector holds TWO ABSTRACT ALLOCATION
VARIABLES per task (dimension 2N, tasks indexed like the corridor UAVs), the
objective is a SYNTHETIC PERFORMANCE PROVIDER (separable weighted concave
quadratic utility, deterministic), and the constraint is an abstract shared
budget. Nothing here represents physical radar detection, tracking, dwell
scheduling or transmit power; results must never be read as physical
performance.

Task weights reuse the approved non-uniform set {1, 3, 5}; the per-task
composition is a DEMONSTRATION INSTANTIATION of the PROPOSED weight-composition
policy (DR-02 policy status: proposed_assumption, not approved).

The problem plugs into the EXISTING OptimizationProblem interface, the
EXISTING algorithm registry and the EXISTING experiment runner unchanged.
The registered reference solution is the KKT water-filling point of this
concave problem computed by bisection (numerical_approximate — the KKT point
of a strictly concave problem is its unique global maximum, but the multiplier
is obtained numerically, so the value is COMPUTED, never assumed).
"""

from __future__ import annotations

import numpy as np

from radar_bo.optimization.bo.problem import OptimizationProblem
from radar_bo.optimization.bo.reference_solvers import ReferenceSolution

WEIGHT_SET = (1.0, 3.0, 5.0)  # approved non-uniform task-weight set (DR-02)
DEFAULT_WEIGHT_CYCLE = (5.0, 3.0, 1.0)  # demonstration composition of the PROPOSED policy


class AbstractCorridorAllocation(OptimizationProblem):
    """Abstract 2N-dimensional allocation problem (two variables per task).

    Variables: ``[p_0, q_0, p_1, q_1, ..., p_{N-1}, q_{N-1}]`` in [0, U].
    Objective (maximize): sum_i w_i (A - (p_i - m1_i)^2) + sum_i w_i (A - (q_i - m2_i)^2)
    with task weights w_i cycling through {5, 3, 1} (approved set, proposed
    composition) and deterministic synthetic utility centers.
    Constraint: sum_i (p_i + q_i) <= C (abstract shared budget; binding by
    construction so the constrained optimum differs from the unconstrained one).
    """

    def __init__(
        self,
        num_tasks: int,
        utility_scale: float = 10.0,
        u_max: float = 4.0,
        budget_per_task_total: float = 3.0,
        weight_cycle: tuple[float, ...] = DEFAULT_WEIGHT_CYCLE,
        utility_centers: tuple[list[float], list[float]] | None = None,
    ) -> None:
        if num_tasks < 1:
            raise ValueError(f"num_tasks must be >= 1; got {num_tasks}.")
        if any(w not in WEIGHT_SET for w in weight_cycle) or len(weight_cycle) == 0:
            raise ValueError(
                f"weight_cycle values must come from the approved set {WEIGHT_SET} (non-uniform "
                f"methodology); got {weight_cycle!r}."
            )
        if not (np.isfinite(u_max) and u_max > 0.0):
            raise ValueError(f"u_max must be finite and > 0; got {u_max!r}.")
        if not (np.isfinite(budget_per_task_total) and budget_per_task_total > 0.0):
            raise ValueError(f"budget_per_task_total must be finite and > 0; got {budget_per_task_total!r}.")
        self.num_tasks = int(num_tasks)
        self.weights = tuple(float(weight_cycle[i % len(weight_cycle)]) for i in range(self.num_tasks))
        self.utility_scale = float(utility_scale)
        self.u_max = float(u_max)
        self.budget_total = float(budget_per_task_total) * self.num_tasks
        if utility_centers is None:
            # deterministic synthetic utility centers in (0, u_max), distinct per task/variable
            frac = np.arange(self.num_tasks, dtype=np.float64) / max(1, self.num_tasks)
            self.m1 = (1.0 + 2.0 * frac).tolist()          # in [1, 3)
            self.m2 = (3.0 - 2.0 * frac).tolist()          # in (1, 3]
        else:
            m1_in, m2_in = utility_centers
            if len(m1_in) != self.num_tasks or len(m2_in) != self.num_tasks:
                raise ValueError(
                    f"utility_centers must provide exactly {self.num_tasks} centers per variable group; "
                    f"got {len(m1_in)} / {len(m2_in)}."
                )
            for value in list(m1_in) + list(m2_in):
                if not (np.isfinite(value) and 0.0 < float(value) < self.u_max):
                    raise ValueError(
                        f"utility centers must be finite and strictly inside (0, u_max={self.u_max}); got {value!r}."
                    )
            self.m1 = [float(v) for v in m1_in]
            self.m2 = [float(v) for v in m2_in]
        names: list[str] = []
        for i in range(self.num_tasks):
            names += [f"task{i}_alloc_a", f"task{i}_alloc_b"]
        super().__init__(
            problem_id=f"abstract_corridor_allocation_{self.num_tasks}tasks",
            variable_names=tuple(names),
            variable_types=tuple(["continuous"] * (2 * self.num_tasks)),
            lower_bounds=tuple([0.0] * (2 * self.num_tasks)),
            upper_bounds=tuple([self.u_max] * (2 * self.num_tasks)),
            maximize=True,
            observation_noise_std=None,
        )

    # ---- synthetic performance provider (labeled abstract) -------------------
    def objective(self, x: np.ndarray) -> float:
        arr = np.asarray(x, dtype=np.float64)
        total = 0.0
        for i in range(self.num_tasks):
            p, q = arr[2 * i], arr[2 * i + 1]
            w = self.weights[i]
            total += w * (self.utility_scale - (p - self.m1[i]) ** 2)
            total += w * (self.utility_scale - (q - self.m2[i]) ** 2)
        return float(total)

    def constraint_violation(self, x: np.ndarray) -> float:
        """Abstract shared-budget violation (>= 0; 0 = feasible)."""
        arr = np.asarray(x, dtype=np.float64)
        return float(max(0.0, float(np.sum(arr)) - self.budget_total))

    @property
    def recommended_blocks(self) -> dict[str, list[list[int]]]:
        """Alternating: all a-allocations vs all b-allocations.
        Pairwise: the two allocation variables of each task form one pair."""
        n = self.num_tasks
        return {
            "alternating": [list(range(0, 2 * n, 2)), list(range(1, 2 * n, 2))],
            "pairwise": [[2 * i, 2 * i + 1] for i in range(n)],
        }

    def weight_composition_record(self) -> dict:
        """Recorded methodology labels for the task weights (section 5/7)."""
        return {
            "weight_set": list(WEIGHT_SET),
            "weight_set_category": "user_approved_set (DR-02: paper {1,3,5}, user-approved baseline)",
            "composition_rule": "cyclic repetition of the demonstration cycle (task i receives weight_cycle[i % len])",
            "composition_category": "DEMONSTRATION INSTANTIATION of the PROPOSED weight-composition policy "
                                     "(DR-02 policy: proposed_assumption, NOT approved)",
            "weights_per_task": list(self.weights),
        }

    # ---- reference solution (KKT water-filling, bisection) -------------------
    def reference_solution(self) -> ReferenceSolution:
        n = self.num_tasks
        w = np.asarray(np.repeat(self.weights, 2), dtype=np.float64)  # per-VARIABLE task weights
        # per-variable centers in VARIABLE ORDER [p_0, q_0, p_1, q_1, ...]:
        # variable 2i is task i's a-allocation (center m1[i]), variable 2i+1 its
        # b-allocation (center m2[i]) — interleaved, NOT m1-then-m2 concatenation.
        m = np.asarray([c for i in range(n) for c in (self.m1[i], self.m2[i])], dtype=np.float64)
        # p_i(lambda) = clip(m_i - lambda / (2 w_i), 0, u_max); decreasing in lambda.
        def total_alloc(lam: float) -> float:
            return float(np.sum(np.clip(m - lam / (2.0 * w), 0.0, self.u_max)))

        lam_low, lam_high = 0.0, 2.0 * float(np.max(w * m))  # total_alloc(lam_high) == 0
        if total_alloc(lam_low) <= self.budget_total:
            lam_star = 0.0  # budget not binding (not the designed regime)
        else:
            for _ in range(200):  # bisection to machine precision
                mid = 0.5 * (lam_low + lam_high)
                if total_alloc(mid) > self.budget_total:
                    lam_low = mid
                else:
                    lam_high = mid
            lam_star = 0.5 * (lam_low + lam_high)
        x_star = np.clip(m - lam_star / (2.0 * w), 0.0, self.u_max)
        # exact redistribution of the residual so the KKT point satisfies the budget
        # to numerical precision (documented; the residual is ~1e-12 scale)
        residual = self.budget_total - float(np.sum(x_star))
        interior = x_star > 0.0
        if abs(residual) > 0 and interior.any():
            share = w[interior] / float(np.sum(w[interior]))
            x_star[interior] = np.clip(x_star[interior] + residual * share, 0.0, self.u_max)
        value = self.objective(x_star)
        return ReferenceSolution(
            problem_id=self.problem_id,
            config=[float(v) for v in x_star],
            objective_value=float(value),
            feasible=bool(self.is_feasible(x_star)),
            verification_method="numerical_approximate",
            solver="kkt_water_filling_bisection_200_iterations",
            notes=(
                "KKT point of the strictly concave budgeted problem (unique global maximum); "
                "the multiplier is COMPUTED by bisection, so the reference is numerical_approximate, "
                "never claimed as a proven analytic optimum value. Abstract synthetic utility - "
                "no physical interpretation."
            ),
        )
