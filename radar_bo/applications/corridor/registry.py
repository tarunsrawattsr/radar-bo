"""M8D: corridor application registry (runtime extension, additive only).

Builds a BenchmarkRegistry containing the standard registered synthetic
benchmarks PLUS the abstract corridor allocation benchmarks for the requested
population sizes. The framework registry module itself is NOT modified; the
corridor entries are registered at runtime and clearly labeled as an abstract
application-level demonstration problem.
"""

from __future__ import annotations

from radar_bo.experiments.framework.algorithm_registry import AlgorithmRegistry
from radar_bo.experiments.framework.benchmark_registry import BenchmarkRegistry, _entry_from_problem

from radar_bo.applications.corridor.allocation import AbstractCorridorAllocation

CORRIDOR_IMPL_REFERENCE = (
    "radar_bo.applications.corridor.allocation.AbstractCorridorAllocation "
    "(M8D abstract resource-allocation demonstration; synthetic performance provider)"
)


def corridor_benchmark_id(num_tasks: int) -> str:
    return f"corridor_allocation_n{num_tasks}"


def build_corridor_benchmark_registry(population_sizes: list[int]) -> BenchmarkRegistry:
    """Standard registry + runtime-registered abstract allocation problems.

    The registry validation stack (dimension checks, reference consistency,
    serialization) applies to the corridor entries exactly as to the
    synthetic benchmarks.
    """
    registry = BenchmarkRegistry()
    for n in sorted(set(int(v) for v in population_sizes)):
        if n < 1:
            raise ValueError(f"population sizes must be >= 1; got {n}.")
        problem = AbstractCorridorAllocation(num_tasks=n)
        registry.register(_entry_from_problem(
            benchmark_id=corridor_benchmark_id(n),
            problem=problem,
            factory=lambda d, n=n: AbstractCorridorAllocation(num_tasks=n),
            reference_factory=lambda d, n=n: AbstractCorridorAllocation(num_tasks=n).reference_solution(),
            implementation_reference=CORRIDOR_IMPL_REFERENCE,
            mathematical_definition=(
                "ABSTRACT: maximize sum_i w_i (A - (a_i - m1_i)^2) + sum_i w_i (b_i - m2_i)^2 "
                "with non-uniform approved weight set {1,3,5} (composition = demonstration "
                "instantiation of the PROPOSED policy) subject to an abstract shared budget "
                "sum_i (a_i + b_i) <= C; 2N variables (two abstract allocation variables per task). "
                "Synthetic performance provider - NOT physical radar performance."
            ),
            constraints=(
                "abstract shared budget sum(a_i + b_i) <= C plus box constraints [0, u_max] "
                "(abstract allocation levels)"
            ),
            supported_dimensions=(2 * n,),
        ))
    return registry


def build_algorithm_registry() -> AlgorithmRegistry:
    """The EXISTING algorithm registry (all five architectures), unchanged."""
    return AlgorithmRegistry()
