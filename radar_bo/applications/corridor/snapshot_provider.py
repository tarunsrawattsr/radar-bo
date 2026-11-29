"""M8E: snapshot-linked synthetic performance provider (integration seam).

Demonstrates the end-to-end seam required by the M8E instruction section 3:
corridor environment -> observation/estimation -> RECORDED simulation snapshot
-> resource-allocation representation -> objective/constraint evaluators ->
existing BO framework -> simulation result recorder (checkpoint store).

The provider is EXPLICITLY ABSTRACT: the utility centers are a deterministic,
recorded FUNCTION of one persisted corridor snapshot (per-UAV kinematics
normalized into the utility-center range) — a labeled demonstration mapping,
NOT a physical performance model. Objective evaluations are snapshot-
CONSISTENT by construction: one problem instance is built per experiment from
one recorded snapshot, so every evaluation (and every method) uses the same
centers; the mapping and centers are recorded with the results, making every
objective value reproducible from the persisted scenario file.
"""

from __future__ import annotations

import numpy as np

from radar_bo.applications.corridor.allocation import (
    DEFAULT_WEIGHT_CYCLE,
    AbstractCorridorAllocation,
)
from radar_bo.experiments.framework.benchmark_registry import BenchmarkRegistry, _entry_from_problem

SNAPSHOT_IMPL_REFERENCE = (
    "radar_bo.applications.corridor.snapshot_provider.SnapshotLinkedAllocation "
    "(M8E snapshot-linked abstract demonstration; centers derived from a recorded "
    "corridor snapshot by a labeled deterministic mapping - no physical performance model)"
)


def snapshot_centers(scenario_result: dict, num_tasks: int, snapshot_step: int | None = None,
                     u_max: float = 4.0) -> tuple[list[float], list[float], dict]:
    """Deterministic utility centers from one recorded corridor snapshot.

    Mapping (labeled demonstration choice, recorded with the results):
    center_a_i = 0.5 + (u_max - 1) * f(|along-track speed_i|), normalized by the
    scenario's configured speed range; center_b_i likewise from the
    |cross-track speed_i| within its configured range. snapshot_step defaults
    to the mid-step of the recorded simulation. num_tasks tasks map to the
    first num_tasks recorded UAVs.
    """
    cfg = scenario_result["scenario_config"]
    num_uavs = int(scenario_result["num_uavs"])
    if num_tasks < 1 or num_tasks > num_uavs:
        raise ValueError(f"num_tasks must be in [1, num_uavs={num_uavs}]; got {num_tasks}.")
    n_steps = int(scenario_result["num_steps"])
    step = n_steps // 2 if snapshot_step is None else int(snapshot_step)
    if not (0 <= step <= n_steps):
        raise ValueError(f"snapshot_step must be in [0, {n_steps}]; got {step}.")
    s_lo, s_hi = cfg["speed_range_mps"]
    c_lo, c_hi = cfg["cross_track_speed_range_mps"]
    if s_hi <= s_lo or c_hi <= c_lo:
        raise ValueError("scenario speed ranges must satisfy min < max for normalization.")

    def _normalized(value: float, lo: float, hi: float) -> float:
        fraction = (float(value) - lo) / (hi - lo)
        return 0.5 + (u_max - 1.0) * float(np.clip(fraction, 0.0, 1.0))

    m1: list[float] = []
    m2: list[float] = []
    for i in range(num_tasks):
        state = scenario_result["uavs"][i]["true_state_history"][step]
        vx, vy = float(state[2]), float(state[3])
        m1.append(_normalized(abs(vx), s_lo, s_hi))
        m2.append(_normalized(abs(vy), c_lo, c_hi))
    record = {
        "snapshot_step": step,
        "snapshot_timestamp_s": scenario_result["timestamps_s"][step],
        "num_tasks": num_tasks,
        "mapping": (
            "center = 0.5 + (u_max - 1) * clip((|speed| - lo) / (hi - lo), 0, 1); "
            "center_a from |along-track vx| within the scenario speed range, "
            "center_b from |cross-track vy| within the cross-track range "
            "(labeled demonstration mapping, NOT a physical performance model)"
        ),
        "centers_a": m1,
        "centers_b": m2,
        "snapshot_states_xy_vx_vy": [
            scenario_result["uavs"][i]["true_state_history"][step] for i in range(num_tasks)
        ],
    }
    return m1, m2, record


def build_snapshot_linked_problem(scenario_result: dict, num_tasks: int,
                                  snapshot_step: int | None = None) -> tuple["SnapshotLinkedAllocation", dict]:
    """One snapshot-linked problem instance + its recorded provenance."""
    m1, m2, record = snapshot_centers(scenario_result, num_tasks, snapshot_step)
    problem = SnapshotLinkedAllocation(
        num_tasks=num_tasks,
        utility_centers=(m1, m2),
        weight_cycle=DEFAULT_WEIGHT_CYCLE,
    )
    record["problem_id"] = problem.problem_id
    record["reference_objective"] = problem.reference_solution().objective_value
    return problem, record


class SnapshotLinkedAllocation(AbstractCorridorAllocation):
    """Abstract allocation problem whose centers come from a recorded snapshot.

    Identical objective/constraint/reference machinery to
    AbstractCorridorAllocation (KKT water-filling reference, approved weight
    set, abstract budget); only the center PROVENANCE differs (recorded
    corridor snapshot instead of the default synthetic centers).
    """

    def snapshot_provenance(self) -> str:
        return (
            "utility centers derived from a recorded corridor simulation snapshot by the "
            "labeled deterministic mapping in snapshot_provider.snapshot_centers; abstract "
            "synthetic performance provider - no physical radar performance"
        )


def build_snapshot_linked_registry(scenario_result: dict, population_sizes: list[int],
                                   snapshot_step: int | None = None) -> tuple[BenchmarkRegistry, dict]:
    """Registry with the standard benchmarks + snapshot-linked allocation
    entries (runtime extension; framework registry module untouched)."""
    registry = BenchmarkRegistry()
    provenance: dict = {}
    for n in sorted(set(int(v) for v in population_sizes)):
        problem, record = build_snapshot_linked_problem(scenario_result, n, snapshot_step)
        provenance[corridor_snapshot_id(n)] = record
        registry.register(_entry_from_problem(
            benchmark_id=corridor_snapshot_id(n),
            problem=problem,
            factory=lambda d, n=n, m1=tuple(record["centers_a"]), m2=tuple(record["centers_b"]):
            SnapshotLinkedAllocation(num_tasks=n, utility_centers=(list(m1), list(m2))),
            reference_factory=lambda d, n=n, m1=tuple(record["centers_a"]), m2=tuple(record["centers_b"]):
            SnapshotLinkedAllocation(num_tasks=n, utility_centers=(list(m1), list(m2))).reference_solution(),
            implementation_reference=SNAPSHOT_IMPL_REFERENCE,
            mathematical_definition=(
                "ABSTRACT snapshot-linked allocation: same weighted concave quadratic utility "
                "and abstract shared budget as the M8D corridor_allocation problems, with "
                "utility centers derived from ONE recorded corridor snapshot by a labeled "
                "deterministic mapping (snapshot-consistent across all evaluations and methods). "
                "Synthetic performance provider - NOT physical radar performance."
            ),
            constraints=(
                "abstract shared budget sum(a_i + b_i) <= C plus box constraints [0, u_max] "
                "(abstract allocation levels)"
            ),
            supported_dimensions=(2 * n,),
        ))
    return registry, provenance


def corridor_snapshot_id(num_tasks: int) -> str:
    return f"corridor_snapshot_allocation_n{num_tasks}"
