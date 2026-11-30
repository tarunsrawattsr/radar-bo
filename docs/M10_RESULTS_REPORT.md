# M10 Results Report — Joint Dwell-Time and Transmission-Power Optimization Architecture

Status: **completed** (conditional numerical demonstration scope; the new decision-vector
architecture executes and is validated — this is NOT validated physical radar performance).
Baseline accepted: `d130682` (M8F–M9). Published commit chain (all on
`arena/7ed2bf69-radar-bo`): architecture `a509b4f` → evidence `9e91f13` → defect-scoped GP-fit
fallback + evidence `0e48b5d` → first-pass store clearance `4b01591` → this report + registered
study results.

## 1. Implemented decision-vector representation

For N UAVs the complete decision vector is **x = [τ₁…τ_N, P₁…P_N]**, dimension **2N**, with the ONE
canonical ordering (dwell times first, transmission powers second) used identically by the
configuration, the optimization framework, the dataset, the objective evaluator and the result
recorder. Variable names: `uav{i}_dwell_s` (indices 0…N−1), `uav{i}_power_pu` (indices N…2N−1).
Dimensionality and index correspondence are asserted by focused tests.

### Scientific interpretation of transmission power (labeled, §9 protocol followed)

Power enters as a **dimensionless per-target multiplier** P̃ᵢ = Ptᵢ/P_ref scaling the Eq. (5) SNR:

> SNRᵢ = SNR₀ · P̃ᵢ · (τᵢ/τ₀) · (rᵢ/r₀)⁻⁴

- **Form justification:** Lu et al. Eq. (17) — the received echo power is LINEAR in peak transmit
  power (Pr ∝ Pt). The paper's tracking measurement chain Eq. (5) itself has NO power term (the
  tracked PDF contains "power" only in the Eqs. (17)–(18) physical scanning chain), so transmit
  power can affect tracking ONLY through the per-target reference-SNR normalization. All remaining
  Eq. (17)–(18) constants (gains, wavelength, RCS, noise) stay absorbed into the labeled SYNTHETIC
  reference SNR (SNR₀ at P̃ = 1). **No unsupported physical power-dependent sensing model was
  activated; no missing physical parameter was populated; the physical scanning chain
  Eqs. (16)–(20) remains INACTIVE (DR-06 blockers unchanged).**
- **Supported bounds / resources:** power action set P̃ ∈ {0.1, …, 1.0} (mirrors the paper dwell
  grid granularity; labeled conditional — no physically calibrated power grid exists) and a hard
  per-slot budget Σᵢ P̃ᵢ ≤ Θ_P with default Θ_P = N/2·P_ref (labeled conditional; the paper
  reports no total-power value, and its Eq. (22) alternative budget semantics remain implemented
  and unused, as for dwell).
- **Why Θ_P = N/2 (recorded design finding):** with a slack power budget the Eq. (17) linearity
  lets power substitute dwell one-for-one in the SNR and the proven optimum collapses to the corner
  (all-min dwell, all-max power) — the power dimension would be trivially inactive and the
  architecture comparison meaningless. The binding budget makes the trade-off two-sided; the DP
  reference confirms: at N=4 the optimum is τ = [0.5, 0.2, 0.3, 0.3] (interior; dwell sum 1.3 of
  2.5) with P̃ = [0.8, 0.4, 0.4, 0.4] (budget-exact 2.0); the heaviest-weight UAV receives the most
  power and dwell. **Power is an active variable** (higher P̃ → lower Eq. (6) variance → lower
  Eq. (14) cost at fixed dwell; asserted by tests), never an inactive placeholder.
- **P̃ = 1 is bit-identical** to the M8F dwell-only problem (IEEE-754 exact): the separately
  identified baseline family optimizes the P̃ = 1 slice of the SAME objective.

## 2. Exact block definitions (`generate_blocks`, §7 semantics adapted to repo abstractions)

| architecture | blocks (zero-based, N=4 example) | count | sizes |
|---|---|---|---|
| joint | `[0, 1, 2, 3, 4, 5, 6, 7]` | 1 | 2N |
| alternating | `[[0, 1, 2, 3], [4, 5, 6, 7]]` (dwell times, then powers) | exactly 2 | N each |
| pairwise | `[[0, 4], [1, 5], [2, 6], [3, 7]]` (same-UAV pairs [i, N+i]) | exactly N | 2 each |

Every variable appears exactly once across the blocks of each architecture (asserted for
N ∈ {1, 2, 3, 4, 5, 7, 8}); pairwise supports odd AND even populations (N=5 → [0,5]…[4,9]).
The existing block-cyclic engine is reused unchanged — block definitions bind from the problem
(`recommended_blocks`) per the M6 convention, so all three architectures run through the SAME
shared engine/GP (Matérn 5/2 ARD)/LogExpectedImprovement/initial-design/budget accounting.
Odd-indexed/even-indexed-UAV alternation and cross-UAV dwell pairing are gone.

## 3. Components reused vs modified

- **Reused unchanged:** corridor environment/scenario, EKF + Eq. (4) measurement model, Eq. (24)
  resource accounting, Eq. (21) synthetic scanning provider, block-cyclic BO engine, algorithm
  registry (all algorithm ids), runner/checkpoint/statistics/report framework, M8F dwell-only
  problem (`radar_objective_nN`, preserved for historical reproducibility), all prior archives.
- **Modified:** `estimation.py` (+`per_uav_snr_multipliers`; None/1.0 bit-identical; slot-0
  initialization always at P̃ = 1), `radar_objective.py` (+`generate_blocks`, +POWER_ACTION_SET,
  +`DwellPowerObjectiveConfig`/`CorridorDwellPowerObjective` with two-budget constraints and the
  exact two-budget separable-DP reference, +`build_dw_power_registry` registering `radar_dw_pw_nN`
  PLUS the separately identified dwell-only baseline family, +family-aware reporting),
  `plots.py` (+allocation-distribution figure, scanning-plot family suffix),
  `simulation.py` (+`--radar-architecture {dwell_only,dwell_power}`, dwell_power stage generating
  the three experiment configs, bid validation for both families).
- **Defect-scoped engine change (§8 sanction, documented):** the unconstrained ARD GP fit can
  collapse lengthscales toward 0 on clustered discrete grids at 12–16 dimensions (L-BFGS-B
  delta_grad == 0.0 → botorch ModelFittingError). `surrogate.fit` now retries ONCE with a
  lengthscale floor Interval(0.02, 20.0) in the normalized input space when — and only when — the
  primary fit fails; the primary path of every converging fit is bit-identical. Engagement is
  recorded (`diagnostics.fallback_engaged`) and counted (`result.gp_fit_fallback_count`,
  persisted in BO run records). The REAL failing dataset (17×16, extracted from the first-pass
  records) is preserved as a test fixture; the M5–M9 full suite passes unchanged (1015/1015).
- **New configs:** `configs/m10_dw_power_{shared,independent,baseline_dwell_only}.json`
  (populations 4/6/8, budget 40, seeds 0–2, design size 8).

## 4. Objective-integration status

Integrated: the SAME intended utility U = −Σ wₙcⁿ + βΓ (Lu et al. Eq. (23)) with the Eq. (14)
tracking cost under the extended SNR model, hard per-slot dwell AND power budgets, and the
unchanged Eq. (21)/(24) synthetic scanning term (power does not couple to scanning in this
demonstration — labeled `power_scanning_decoupling`; activating that chain requires DR-06
parameters). References are **proven exact discrete optima** (separable two-budget DP,
`enumeration_exact`): N=4 −527,781.0000650282; N=6 −1,140,732.6788472668; N=8 −1,647,679.4350982083;
the baseline P̃=1 slice references reproduce the M8F–M9 values bit-exactly (e.g. N=4
−159,682.17332436226).

## 5. Comparative methodology (fairness)

Identical per-population frozen scenario (seed 2026), identical shared 8-point feasible initial
designs (explicit_shared; the independent RS control runs seeded_sampler), identical weights
{5,3,1} cycling, identical budget 40 (8 initial + 32 optimization) for every arm, identical
constraints (both budgets), identical objective evaluator; every objective evaluation corresponds
to its recorded complete configuration (recomputation deviation 0.0; store-validated). The
dwell-only baseline is reported SEPARATELY (its dimension differs BY DESIGN — it is the P̃ = 1
slice; never part of the equal-dimension group). n = 3 seeds → descriptive statistics; paired
per-seed differences, bootstrap CIs and Holm-adjusted Wilcoxon are reported without significance
claims (n=3 Wilcoxon floor).

## 6. Numerical results (registered study on `0e48b5d`, duration 100 s, T₀ = 2.5 s)

**60/60 runs completed; all checkpoint stores valid; zero failed evaluations; every evaluated
candidate feasible** (e.g. N=4 joint: 120/120 observations feasible, 120,732 infeasible candidates
rejected pre-evaluation — both budgets actively shape the search). **Fallback engagements: exactly
the 4 first-pass defect cells (6 fits), confirming the diagnosis; no other run engaged it.**

Closure = reference/final (1.0 = proven optimum; mean over seeds 0–2):

| population | alternating_bo | pairwise_bo | joint_bo | RS (shared start) |
|---|---|---|---|---|
| N=4 (2N=8) | **1.1315** | 1.1449 | 1.2812 | 1.5140 |
| N=6 (2N=12) | **1.1466** | 1.1723 | 1.1685 | 1.1802 |
| N=8 (2N=16) | **1.1867** | 1.1989 | 1.2514 | 1.3701 |

- Block-decomposed architectures lead at every population: alternating is the best mean-closure
  method at all three populations; pairwise wins the best single seed at N=4 (1.0428).
- The 2N problem is genuinely harder at budget 40 than the dwell-only slice at the same budget
  (no arm reaches the exact optimum; closures 1.13–1.37 vs 1.05–1.16 dwell-only) — the comparison
  isolates ARCHITECTURE on the SAME problem, and block decomposition wins it.
- **Baseline (separately identified; dwell-only joint_bo, closure vs its own slice optimum):
  N=4 1.1572, N=6 1.0965, N=8 1.0511 — bit-exact reproduction of the M8F–M9 registered values.**
  In absolute utility the complete vector reaches far higher values under its own tighter budget
  (N=4 best-method mean −597,168 vs baseline −184,782) — more allocated resources, optimally split
  across dwell and power; the two arms are different optimization problems by design.
- RS control: reproduced the shared-start RS trajectories bit-exactly (budget-accounting
  equivalence confirmed again); RS trails BO everywhere except the tight N=6 field where all
  methods cluster within ~3%.
- Runtime (wall, mean): alternating 51→187 s, pairwise 174→243 s, joint 58→1531 s, RS 3→9 s
  (N=4→8); decomposition per run in the persisted reports.
- Tracking-error CDF medians (slot-0 excluded, population-labeled): dwell+power methods
  36.7–47.0 m across populations (magnitudes SNR₀-normalization-dependent; see §1).

## 7. Generated plots (all required + supplementary; `research_results/m10_dw_power/radar_dw_power/figures/`, 55 files)

1. Tracking-error CDF — `tracking_error_cdf.png` + `tracking_error_percentiles.json`
   (median/p90/p95 per method × population × family).
2. Scanning time vs N — `scanning_time_vs_population.png` (dwell-only family) and
   `scanning_time_vs_population_dwpw.png` (2N family); Eq. (24) scanning vs tracking-dwell
   distinction; seed min–max bands; optimization compute only in runtime figures.
3. UAVs scanned/tracked vs time — `uavs_scanned_tracked_vs_time_n{4,6,8}[_dwpw].png`
   (scanned = dwell-allocated; tracked = error ≤ 25 m; unique-UAV counts vs cumulative events).
Supplementary: objective convergence vs evaluation count/wall, final objective vs population,
runtime vs population (+decomposition), Eq. (23) term contributions, **allocation-variable
distributions** (`allocation_distributions_n{4,6,8}_dwpw.png` — dwell and power panels per
method), constraint satisfaction, threshold success rates, paired-difference and gap
distributions. Statistics documentation persisted in `radar_reporting.json`.

## 8. Focused test results

`radar_bo/tests/test_m10_dw_power_architecture.py`: **46 passed** — 2N dimensionality; canonical
ordering/split; exact block definitions and partitions (odd+even N); fixed-variable invariance
during block candidate generation (exact per-iteration check via block_id diagnostics +
improvement-only acceptance contract); constraint satisfaction of every evaluated configuration;
objective-complete-config correspondence (exact recomputation); full-dimensional dataset
consistency; equal budget accounting; reproducibility; persistence + checkpoint recovery; power
channel activity (monotone cost reduction) + P̃=1 bit-identity; provenance labels; exact reference
dominance + binding-budget property; GP-fit fallback (real fixture + primary-path preservation).

## 9. Full regression-test results

- Tested commit `a509b4f` (architecture): 1012 passed / 0 failed / 0 errors / 0 skipped
  (`research_results/m10_dw_power_test_report.json`).
- Tested commit `0e48b5d`′ (fallback): 1015 passed / 0 failed / 0 errors / 0 skipped
  (`research_results/m10_dw_power_fix_test_report.json`).
- M8F–M9 regeneration check after the reporting refactor: figures/percentiles byte-identical
  keys/values (15 entries, same keys) — archived results untouched.

## 10. Execution / plot-regeneration commands

```bash
# full registered study (~4.5 h on the reference sandbox; populations/seeds/budget
# are config-external; duration/time-step/seed are CLI-external):
.venv/bin/python -m radar_bo.applications.corridor --population-sizes 4,6,8 \
    --skip-scenario --skip-estimation --skip-optimization \
    --radar-objective-config configs/m10_dw_power_shared.json \
        configs/m10_dw_power_independent.json \
        configs/m10_dw_power_baseline_dwell_only.json \
    --radar-architecture dwell_power \
    --radar-duration-s 100 --radar-time-step-s 2.5 \
    --output-dir research_results/m10_dw_power

# plots/reporting regeneration from the persisted stores (no re-optimization):
#   append --regenerate-only to the same command

# dwell-only historical stage (M8F-M9 semantics, default):
.venv/bin/python -m radar_bo.applications.corridor --population-sizes 4,6,8 \
    --skip-scenario --skip-estimation --skip-optimization --radar-objective-config \
    --radar-architecture dwell_only --output-dir <dir>
```

## 11. Remaining scientific dependencies / limitations (unchanged blockers, new labeled items)

1. DR-06 (blocker): physical scanning chain Eqs. (16)–(20) inactive — beam spacing, τ_beam, Pt,
   gains, wavelength, RCS and noise parameters unsupplied by any accepted source.
2. SNR₀ = 1 synthetic reference-SNR normalization: the power channel operates entirely inside this
   labeled normalization; it demonstrates the Eq. (17) linearity, NOT a physically calibrated
   power model. Absolute magnitudes remain normalization-dependent.
3. Power action grid {0.1..1.0}·P_ref and Θ_P = N/2·P_ref are labeled conditional demonstration
   choices (the binding-budget rationale is recorded; any real deployment needs a physically
   justified grid and total-power envelope).
4. Power–scanning decoupling: Γ responds to dwell only in this demonstration.
5. Static per-UAV policies only; n = 3 seeds → descriptive statistics; discrete optima only
   (grid-exact); `gp_fit_fallback_count` is recorded per BO run (0 for every arm except the four
   documented defect cells — no hidden model changes).
6. The block-architecture superiority claim holds for THIS problem family, budget (40) and
   reference sandbox; it is not a universal claim.

## 12. Artifact map

Implementation: `radar_bo/applications/corridor/{radar_objective,estimation,plots,simulation}.py`,
`radar_bo/optimization/bo/{surrogate,results}.py`, `radar_bo/experiments/framework/runner.py`.
Configs: `configs/m10_dw_power_*.json`. Tests:
`radar_bo/tests/test_m10_dw_power_architecture.py` +
`radar_bo/tests/data/m10_gp_ard_degenerate_dataset.npz`. Results:
`research_results/m10_dw_power/` (demo_summary.json, radar_reporting.json, figures/,
{shared,independent,baseline_dwell_only}/ manifests + run records + reports).
Regression evidence: `research_results/m10_dw_power*_test_report.json`.
