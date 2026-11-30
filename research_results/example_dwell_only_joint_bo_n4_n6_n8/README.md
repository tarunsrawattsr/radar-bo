# Temporary Example Simulation (revised) — Dwell-Time-Only Joint BO, N = 4 / 6 / 8

> Isolated numerical example, **not a research milestone** and **not a formulation
> change**. Baseline: commit `5730b2d` (`arena/7ed2bf69-radar-bo`). All three
> populations are **reused read-only** from the M8F–M9 registered records — this
> example executes **zero optimization runs**. The previous N = 4/10/15 example
> (`research_results/example_dwell_only_joint_bo/`) is preserved untouched.

## 1. What was run

Decision vector for this example only: **a = [τ₁ … τₙ] (dimension N)** — dwell
times alone on the discrete action set {0.1, …, 1.0} s with the hard per-slot
budget Στ ≤ 2.5 s; transmission power fixed at the existing reference condition.
**Joint BO only** (all N dwell variables in one block; BoTorch + SingleTaskGP +
Matérn-5/2 + LogEI + feasibility + 8-point initial design + budget-40
accounting, 8 design + 32 BO). Objective unchanged: Eq. (23) Lu et al. 2024,
Uₜ = −Σₙ wₙ cₜⁿ + βΓₜ.

| Parameter | Value |
| --- | --- |
| Populations N | **4, 6, 8** |
| Duration / slot | 100 s / 2.5 s (40 intervals; 41 recorded timestamps incl. initialization) |
| Dwell action set | {0.1, 0.2, …, 1.0} s |
| Dwell budget | 2.5 s per slot (Στ ≤ Θ_max·T0) |
| Optimization seeds | 0, 1, 2 |
| Scenario seed | 2026 (identical to M8F–M9) |
| Budget / initial design | 40 (8 + 32) / 8 (`explicit_shared`) |
| Transmission power | fixed reference condition (power not optimized) |
| **Record source** | **all 9 runs = M8F–M9 registered Joint BO records, read-only reuse** |

### Record compatibility verification (executed before plotting)

For every one of the 9 records the driver asserted: `algorithm_id == joint_bo`
and `architecture == joint` with a **single joint block** over exactly the N
dwell variables; `dimension == N`; budget 40 = 8 initial + 32 BO evaluations
with `stopping_reason = evaluation_budget_exhausted`; initial design of 8;
seeds exactly {0, 1, 2} per population; every dwell in the action set and
Στ ≤ 2.5 s; **reference objective identical** to the current registered
scenario's enumeration-exact reference (−159,682.1733 / −667,384.4967 /
−1,158,025.4511 for N = 4/6/8 — bit-for-bit); and the **final incumbent
re-evaluates to the stored final objective** (≤ 1e-9 relative). All checks
passed ⇒ the records are configuration-compatible; no regeneration was needed.

## 2. Artifacts

```
research_results/example_dwell_only_joint_bo_n4_n6_n8/
├── tracking_error_cdf.png / .pdf              # Graph 1 (300 DPI)
├── scanning_time_vs_population.png / .pdf     # Graph 2 (300 DPI)
├── uavs_scanned_vs_time.png / .pdf            # Graph 3 (300 DPI)
├── numerical_data.json    # percentiles, scanning times, allocations, curve data,
│                          # reuse verification (all numbers behind the graphs)
├── simulation_summary.json  # parameters, per-population results, validation flags
├── config.json            # resolved experiment configuration (validated schema)
├── execution_log.txt      # full driver transcript
└── README.md              # this file
```

## 3. The three graphs

### Graph 1 — Tracking-error CDF (`tracking_error_cdf`)
Exactly three empirical CDF curves — N = 4 (solid), N = 6 (dashed), N = 8
(dotted) — of per-slot, per-UAV position tracking errors of the final
incumbents, **slot-0 initialization transient excluded** (as in all previous
experiments). No percentile/threshold reference lines or annotations on the
graph; the legend contains only the three populations. Percentile statistics
are retained in `numerical_data.json`:

| Population | median | p90 | p95 | samples |
| --- | --- | --- | --- | --- |
| N=4 | 42.4 m | 399.1 m | 648.1 m | 480 |
| N=6 | 34.8 m | 387.4 m | 553.6 m | 720 |
| N=8 | 26.1 m | 338.0 m | 553.6 m | 960 |

Reading: the three curves nearly coincide; tracking-error distributions are
driven by the corridor geometry/coasting regime rather than by population
size, with a slight left-shift (better medians) as N grows.

### Graph 2 — Scanning time vs population (`scanning_time_vs_population`)
A single Joint BO curve with markers at N = 4, 6, 8: mean per-slot **Eq. (24)
remaining scanning time** of the final incumbents (radar scanning metric —
*not* BO compute time). No shading, error bands or extra legend entries.

| N | mean scanning time/slot | per-seed [s0, s1, s2] |
| --- | --- | --- |
| 4 | 1.433 s | [1.4, 1.6, 1.3] |
| 6 | 0.833 s | [0.9, 1.0, 0.6] |
| 8 | 0.367 s | [0.4, 0.3, 0.4] |

Reading: the fixed 2.5 s dwell budget is spread over more UAVs as N grows, so
the per-slot residual scanning time falls monotonically (1.43 → 0.83 → 0.37 s).

### Graph 3 — Scanned UAVs vs simulation time (`uavs_scanned_vs_time`)
Exactly three curves over the complete 0–100 s duration at the 2.5 s sampling
grid (all 41 recorded timestamps), single y-axis: the number of UAVs
**allocated a nonzero observation dwell** in each slot for N = 4, 6, 8.

**Figure caption / model disclosure:** *scanned = UAVs allocated nonzero dwell
time by the optimizer — **not** successful physical detections. The physical
radar detection chain is INACTIVE in this repository (DR-06), so no physical
detection counts exist; all values are synthetic-model outputs (Eq. 24
provider) and are not physical radar-performance results.*

The curves are **constant at 4, 6 and 8**: every dwell value lies in
{0.1, …, 1.0} s (strictly positive), so the allocation policy gives every UAV
an observation in every slot. This is plotted faithfully — no artificial
variation was introduced (the underlying series in `numerical_data.json`
contain exactly `[4.0]`, `[6.0]`, `[8.0]` as distinct values).

## 4. Optimized dwell-time allocations

From `numerical_data.json` (`optimized_allocations`; per-slot dwell times [s],
Στ ≤ 2.5 s verified for every record):

| N | seed | τ allocations [s] | Στ | final U (Eq. 23) | closure final/reference |
| --- | --- | --- | --- | --- | --- |
| 4 | 0 | [0.4, 0.2, 0.3, 0.2] | 1.1 | −172,264.5 | 1.0788 |
| 4 | 1 | [0.5, 0.1, 0.1, 0.2] | 0.9 | −209,737.8 | 1.3135 |
| 4 | 2 | [0.6, 0.2, 0.2, 0.2] | 1.2 | −172,344.5 | 1.0793 |
| 6 | 0 | [0.4, 0.2, 0.2, 0.3, 0.4, 0.1] | 1.6 | −694,186.3 | 1.0402 |
| 6 | 1 | [0.7, 0.1, 0.2, 0.1, 0.3, 0.1] | 1.5 | −761,503.8 | 1.1410 |
| 6 | 2 | [0.8, 0.2, 0.3, 0.2, 0.3, 0.1] | 1.9 | −739,736.6 | 1.1084 |
| 8 | 0 | [0.3, 0.2, 0.4, 0.3, 0.3, 0.1, 0.1, 0.4] | 2.1 | −1,235,032.3 | 1.0665 |
| 8 | 1 | [0.6, 0.2, 0.2, 0.2, 0.3, 0.2, 0.1, 0.4] | 2.2 | −1,201,485.8 | 1.0375 |
| 8 | 2 | [0.5, 0.1, 0.3, 0.3, 0.4, 0.1, 0.1, 0.3] | 2.1 | −1,215,042.8 | 1.0492 |

Reading: dwell concentrates on the leading (highest-weight) UAVs and decays
toward the 0.1 s floor; Στ grows with N (interior at N = 4/6, near-binding at
N = 8). The N = 4 finals are bit-identical to the previous example's reused
records. References (enumeration-exact): N=4 −159,682.1733, N=6 −667,384.4967,
N=8 −1,158,025.4511. `gp_fit_fallback_count` is absent (`null`) in these
records — the field was introduced after the M8F–M9 runs (no GP-fit issue is
implied either way; the records completed with `n_failed_attempts = 0`).

## 5. Exact execution and graph-regeneration commands

```bash
git clone https://github.com/tarunsrawattsr/radar-bo && cd radar-bo
git checkout 5730b2d                          # reviewed baseline
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
# regenerate all three figures + numerical data + summary (read-only reuse,
# zero optimization runs; idempotent):
.venv/bin/python tools/example_dwell_only_joint_bo_n4_n6_n8.py
```

The driver only reads `research_results/m8f_radar_objective/radar_optimization/shared/`
and writes exclusively into `research_results/example_dwell_only_joint_bo_n4_n6_n8/`.

## 6. Newly created / modified files

**Newly created (this task):**
* `configs/example_dwell_only_joint_bo_n4_n6_n8.json` — example configuration
* `tools/example_dwell_only_joint_bo_n4_n6_n8.py` — example driver (reuse +
  compatibility verification + simplified figures + §9 validation); imports the
  previous example's `ExampleDwellOnlyProblem`, `OVERRIDES` and
  `collect_curve_data` from `tools/example_dwell_only_joint_bo.py` (unchanged)
* `research_results/example_dwell_only_joint_bo_n4_n6_n8/` — all artifacts above

**Modified: none.** No production file, no existing test, no previous example
output and no research archive was modified (§9 `previous_results_intact` and
`m10_architecture_unchanged` flags verify this at every run).

## 7. Framework-unchanged confirmation

The main M10 implementation is intact: the driver re-probes
`CorridorDwellPowerObjective` (dimension 2N = 8 for N = 4) on every run
(`m10_architecture_unchanged: true`). The Joint/Alternating/Pairwise BO
architectures, EKF, motion model, measurement model, SNR formulation and the
Eq. (23) objective were not touched; transmission power remains fixed at the
reference condition for this example, and the main M10 2N decision vector is
untouched. This task changed no production code at all — only example-specific
config, script and results were added.

## 8. Reused records vs newly executed runs

| Population | Records | Source | Newly executed |
| --- | --- | --- | --- |
| N = 4 | 3 Joint BO runs (seeds 0–2) | M8F–M9 store, **read-only** | none |
| N = 6 | 3 Joint BO runs (seeds 0–2) | M8F–M9 store, **read-only** | none |
| N = 8 | 3 Joint BO runs (seeds 0–2) | M8F–M9 store, **read-only** | none |

**Freshly executed optimization runs: 0.** (Only cheap read-only work runs:
record verification, 9 objective re-evaluations for identity checks, 9
rollouts for the curve data, and figure rendering.)

## 9. Validation (spec section 9) — all true

`populations_exactly_4_6_8`, `only_dwell_times_optimized`, `joint_bo_only`,
`time_budget_respected_by_all_incumbents`, `graphs_from_stored_results`,
`graph1_three_cdf_curves_without_percentile_lines`,
`graph2_single_curve_without_shading`, `graph3_three_scanned_curves`,
`graph3_covers_complete_simulation_duration`,
`no_unsupported_physical_detection_claims`, `m10_architecture_unchanged`,
`previous_results_intact` — recorded in `simulation_summary.json`.

## 10. Labels and limitations (unchanged)

Conditional numerical demonstration only — SNR0 synthetic-normalization-only,
beta reproduction value, labeled synthetic scanning provider; the physical
scanning/detection chain remains INACTIVE (DR-06). No physical radar
performance claims are made anywhere in this example.
