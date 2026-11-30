# Temporary Example Simulation — Dwell-Time-Only Joint BO (N = 4, 10, 15)

> Isolated numerical example, **not a research milestone** and **not a formulation change**.
> Baseline: commit `48acba0` (`arena/7ed2bf69-radar-bo`). The main M10 2N decision
> vector, all three BO architectures, the EKF, the motion/measurement models and the
> objective are unchanged. The only production-code change is an *optional, additive,
> getattr-gated* problem-level sampler hook in `candidates.py` (documented in-file);
> the default path is bit-identical (verified by 6 new tests).

## 1. What was run

Decision vector for this example only: **a = [τ₁ … τₙ] (dimension N)** — dwell times
alone; transmission power fixed at the existing reference condition (the registered
`dwell_only` mode from M8F–M9, reused as-is). **Joint BO only**: all N dwell variables
in one block, BoTorch + SingleTaskGP + Matérn-5/2 + LogEI + feasibility + explicit
8-point initial design + budget-40 accounting (8 design + 32 BO iterations).
Objective unchanged: Eq. (23) Lu et al. 2024, Uₜ = −Σₙ wₙ cₜⁿ + βΓₜ.

| Parameter | Value |
| --- | --- |
| Populations N | 4, 10, 15 |
| Duration / slot | 100 s / 2.5 s (41 slots) |
| Optimization seeds | 0, 1, 2 |
| Scenario seed | 2026 (identical to M8F–M9/M10) |
| Budget / initial design | 40 (8 + 32) / 8 (`explicit_shared`) |
| Tracking criterion | error ≤ 25 m (existing) |
| Transmission power | fixed reference condition (power not optimized) |
| N=4 source | **read-only reuse** of the M8F–M9 registered joint records (no re-run) |
| N=10/15 source | fresh Joint BO runs in `optimization/` (this directory) |

## 2. Artifacts

```
research_results/example_dwell_only_joint_bo/
├── tracking_error_cdf.png / .pdf                       # Graph 1 (300 DPI)
├── scanning_time_vs_population.png / .pdf              # Graph 2 (300 DPI)
├── uavs_scanned_tracked_vs_time_combined.png / .pdf    # Graph 3 (300 DPI)
├── numerical_data.json        # all plotted series, percentiles, allocations, objectives
├── simulation_summary.json    # parameters + §10 validation flags
├── execution_log.txt          # full driver transcript
├── config.json                # resolved ExperimentConfig actually executed
└── optimization/              # framework CheckpointStore (N=10/15, 6 runs, valid)
```

Regression evidence: `research_results/example_dwell_only_joint_bo_test_report.json`
— **1021/1021 passed** (1015 baseline + 6 new sampler-hook tests), 1840.1 s.

## 3. The three graphs

### Graph 1 — Tracking-error CDF
Empirical CDF of per-slot, per-UAV position tracking errors of the **final incumbents**
(one full simulation rollout per seed), **slot-0 initialization transient excluded**
exactly as in M8F–M9. N=4 reproduces the registered M8F percentiles exactly
(42.4 / 399.1 / 648.1 m), confirming read-only reuse fidelity.

| Population | median | p90 | p95 | samples |
| --- | --- | --- | --- | --- |
| N=4 | 42.4 m | 399.1 m | 648.1 m | 480 |
| N=10 | 28.9 m | 362.0 m | 553.6 m | 1200 |
| N=15 | 27.3 m | 411.5 m | 691.6 m | 1800 |

Dotted vertical lines mark the 25 m criterion. The three populations behave
similarly: the tail is dominated by the corridor-geometry/coasting regime, not by
population size; medians shift slightly lower with N (more observations per slot).

### Graph 2 — Scanning time vs population
Mean per-slot **Eq. (24) remaining scanning time** of the final incumbents (radar
scanning metric — *not* BO compute time; BO wall times are recorded separately in
`numerical_data.json["bo_wall_time_s"]`). Shaded band = min–max across the three
optimization seeds.

| N | mean scanning time/slot | per-seed [s0, s1, s2] |
| --- | --- | --- |
| 4 | 1.43 s | [1.4, 1.6, 1.3] |
| 10 | 0.10 s | [0.2, 0.0, 0.1] |
| 15 | 0.00 s | [0.0, 0.0, 0.0] |

The budget Στ ≤ 2.5 s/slot is per-UAV-shared: as N grows the optimal allocation
spreads the fixed dwell budget over more UAVs, so the per-slot residual scanning
time collapses toward zero — the saturation regime the M8F–M9 budget rule
(Θ_P = N/2 binding) predicts.

### Graph 3 — Scanned/tracked vs simulation time (full 100 s)
Combined twin-axis figure over **all 41 slots of the complete 100 s duration**
(2.5 s grid, no gaps), seed-averaged:

* **Left axis (UAVs):** per-slot **allocated observations** (dwell > 0 — dotted),
  **instantaneously tracked** (error ≤ 25 m that slot — dashed), and
  **uniquely tracked** (first time a UAV ever meets the criterion; saturating
  staircase — solid). The horizontal reference lines are the populations
  N = 4/10/15. Unique counts never exceed N and never double-count a UAV.
* **Right axis:** **cumulative observation events** (dotted markers) — repeated
  events, shown separately precisely *so* they are not confused with unique UAVs
  (endpoints: 164 / 410 / 615 = N × 41, i.e. every slot allocated every UAV).

**DR-06 disclosure (on the figure and here):** the physical radar detection chain is
**INACTIVE** in this repository, so **no physical detection counts exist** —
"scanned" means *allocated an observation slot by the optimizer*, not a simulated
physical detection. All counts are synthetic-model outputs (Eq. 23/24 providers)
and are not physical radar-performance results.

Story the graph tells: early slots track nearly everyone (initialization + dense
allocation); as dwell allocations tighten toward the optimum, instantaneous tracking
decays; the unique (saturating) curve freezes at N for all populations by ~70–100 s,
i.e. every UAV is at least once inside the 25 m criterion, while per-slot instantaneous
tracking hovers near 0–3 UAVs in the tail.

## 4. Optimized dwell-time allocations & final objectives

From `numerical_data.json` (`optimized_allocations`; dwell times per slot [s], sum
must be ≤ 2.5 s):

| N | seed | τ allocations [s] | Στ | final U (Eq. 23) | closure final/reference |
| --- | --- | --- | --- | --- | --- |
| 4 | 0 | [0.4, 0.2, 0.3, 0.2] | 1.1 | −172,264 | 0.927 |
| 4 | 1 | [0.5, 0.1, 0.1, 0.2] | 0.9 | −209,738 | 0.761 |
| 4 | 2 | [0.6, 0.2, 0.2, 0.2] | 1.2 | −172,344 | 0.927 |
| 10 | 0 | [0.7, 0.2, 0.2, 0.3, 0.3, 0.1, 0.1, 0.2, 0.1, 0.1] | 2.3 | −1,952,676 | 0.879 |
| 10 | 1 | [0.7, 0.1, 0.4, 0.3, 0.2, 0.1, 0.1, 0.4, 0.1, 0.1] | 2.5 | −1,987,758 | 0.864 |
| 10 | 2 | [0.7, 0.2, 0.2, 0.3, 0.1, 0.1, 0.1, 0.2, 0.2, 0.3] | 2.4 | −1,917,993 | 0.895 |
| 15 | 0 | [0.6, 0.2, 0.2, 0.2, 0.2, 0.1, 0.1, 0.2, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1] | 2.5 | −2,952,799 | 0.918 |
| 15 | 1 | [0.5, 0.3, 0.2, 0.2, 0.2, 0.1, 0.1, 0.2, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1] | 2.5 | −2,959,752 | 0.916 |
| 15 | 2 | [0.5, 0.3, 0.1, 0.2, 0.3, 0.1, 0.1, 0.2, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1] | 2.5 | −2,981,076 | 0.910 |

Reading: the optimizer concentrates dwell on the first few UAVs (largest tracking
costs) and lets the tail sit at the 0.1 s lower bound; N=10/15 incumbents saturate
the 2.5 s budget (Θ_P = N/2 binding), N=4 stays interior — consistent with the
registered M8F–M9 budget rule. All 9 configs satisfy Στ ≤ 2.5 s (validated,
tolerance 1e-12). N=4 finals match the registered M8F store bit-for-bit (read-only).

## 5. Exact execution commands

```bash
git clone https://github.com/tarunsrawattsr/radar-bo && cd radar-bo
git checkout 48acba0                       # reviewed baseline
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
# example driver (config + fresh N=10/15 Joint BO + N=4 reuse + 3 figures + validation):
.venv/bin/python tools/example_dwell_only_joint_bo.py
# regression evidence (1021 tests):
.venv/bin/python tools/generate_test_report.py --output research_results/example_dwell_only_joint_bo_test_report.json
```

The driver is idempotent: `execute_fresh_runs` re-uses its own `optimization/`
CheckpointStore on re-runs (6/6 completed, `store_valid=True`), and the N=4 path
only ever *reads* `research_results/m8f_radar_objective/radar_optimization/shared/`.

## 6. Files modified / created

**Modified (1, production — sanctioned, additive, gated):**
* `radar_bo/optimization/bo/candidates.py` — optional problem-level
  `sample_feasible_configuration(rng)` hook inside `generate_pool`, behind
  `getattr(problem, ...)`; problems without the hook (every existing benchmark)
  take the unchanged legacy path. Rationale: uniform+reject cannot fill a 15-D
  dwell pool (feasible fraction ≈ 3e-9 ≤ 500k attempts), so without the hook the
  N=15 example would have no valid initial design.

**Created:**
* `configs/example_dwell_only_joint_bo.json` — example ExperimentConfig
* `tools/example_dwell_only_joint_bo.py` — example driver (registry, reuse, curves, figures, §10 validation)
* `radar_bo/tests/test_candidate_pool_sampler_hook.py` — 6 tests incl. bit-identity of the historical path
* `research_results/example_dwell_only_joint_bo/` — all artifacts above
* `research_results/example_dwell_only_joint_bo_test_report.json` — 1021/1021 evidence

**Untouched:** M8F–M9 stores, M10 registered study (`research_results/m10_dw_power/`),
the three M10 architectures, EKF/motion/measurement models, objective (Eq. 23),
`dwell_only` mode semantics, all existing tests.

## 7. §10 validation flags (all true)

`only_dwell_times_optimized`, `dimension_equals_n`, `joint_bo_only`,
`time_budget_respected_by_all_incumbents`, `graphs_from_stored_results`,
`framework_store_valid`, `combined_graph_full_duration`,
`m10_dw_power_implementation_intact` — recorded in `simulation_summary.json`.
