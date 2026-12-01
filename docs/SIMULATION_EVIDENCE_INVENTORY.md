# Simulation Evidence Inventory & Reproducibility Audit — M8F–M9 Experiment Records

**Scope:** `research_results/m8f_radar_objective/` (101 files, 4.8 MB)
**Audit date:** 2026-11-26 (UTC) · **Branch:** `arena/7ed2bf69-radar-bo` (tip `7d1c984`)
**Method:** read-only inspection of every persisted file, structural parsing of all
JSON records, source-code tracing of every derived artifact, and a cross-check of
reconstruction fidelity against the persisted aggregates. **No experiment was
executed; no existing file, figure, configuration or algorithm was modified**
(working tree verified clean before and after the audit).

> **Evidence-classification rule used throughout:** data written to disk *by the
> original M8F–M9 execution* is **original evidence**; data recomputed later from
> persisted inputs by re-executing the simulator is a **reconstruction**
> (reproducible, but *not* original experimental evidence) — even when the
> reconstruction is bit-identical.

---

## 1. Experiment identity

| Field | Value |
| --- | --- |
| Experiment IDs | `m8f_radar_objective_shared`, `m8f_radar_objective_independent` |
| Recorded `source_commit` (both stores + every run record) | `7f802772404bc97444930ee5a4cdc021d31635a0` — *"M8F-M9: append full-suite regression evidence (tested commit `1d92e04`, preserved unamended)"*; **reachable from the current branch** (`git branch --contains` ✓), with the implementation commit `1d92e04` and the results commit `47e982f` also in history |
| Config fingerprints | shared `ef8da71e…79d2d`; independent `d631f945…7838e` (recorded in every record, manifest, config file) |
| Benchmarks | `radar_objective_n4`, `radar_objective_n6`, `radar_objective_n8` (dwell-only, dimension N) |
| Algorithms | shared: `joint_bo`, `alternating_bo`, `pairwise_bo`, `random_search_shared_start`, `reference`; independent: `random_search` |
| Seeds | 0, 1, 2 (per benchmark × algorithm) |
| Budget / initial design | 40 evaluations (8 initial + 32 BO) per search run; shared = `explicit_shared/8`, independent = `seeded_sampler/8` |
| Scenario (persisted in `demo_summary.json → scenario_settings`) | duration 100 s, time step 2.5 s (40 intervals, 41 timestamps), **scenario seed 2026** |
| Dependency snapshot (persisted per record and per manifest) | numpy 2.4.6, torch 2.15.0+cu132, gpytorch 1.15.2, botorch 0.18.1, scipy 1.17.1, pydantic 2.14.4, Python 3.11.2 |
| Result label | "M8F-M9 intended radar objective comparative study; conditional numerical demonstration; physical scanning chain INACTIVE (DR-06)" |

## 2. Completeness (verified during this audit)

| Check | Result |
| --- | --- |
| Shared store | **39/39 completed** (36 search runs = 4 methods × 3 populations × 3 seeds + 3 references); `status_counts = {completed: 39}` |
| Independent store | **9/9 completed** (plain random search) |
| Total search runs (demo cross-check) | `n_completed_search_runs = 45`, `all_stores_valid = true`, `all_verifications_passed = true` |
| Store validation | both stores `valid: true`; `verification_failures: []` in both experiment summaries |
| Shared-initialization audit | `verified: true`, 0 issues, 72 audit objective evaluations (separate from optimization budgets) |
| Objective re-verification | every summary run entry: `objective_verification_mode = deterministic_recomputation`, `max_abs_deviation = 0.0`, `final_objective_verified = true` |
| Feasibility | `observation_feasibility` + `constraint_satisfaction` blocks: all evaluated candidates feasible |
| Failures | `failures: []`, `n_failed_attempts: 0` in all 48 run records |
| Evaluation totals | 48 runs × 40 = **1,920 persisted config→objective observations** (1,560 shared + 360 independent) |
| Manifest status history | every run carries wall-clock status transitions (e.g. `running 2026-11-30T07:41:58+00:00 → completed 07:42:29+00:00`) |

## 3. File inventory (path · structure · identity · completeness)

### 3.1 Store metadata — `radar_optimization/{shared,independent}/` (4 files each)

| Path | Structure | Completeness |
| --- | --- | --- |
| `shared/experiment_config.json` (4.7 KB) | `{config: {model_dump: <full ExperimentConfig: id, description, benchmark_ids, algorithm_ids, seeds, initial_design, stopping, candidate_pool, gp, acquisition, runtime_measurement, statistics, output_dir, checkpoint>, fingerprint}, compatibility: {config_fingerprint, benchmark_versions, algorithm_versions, dependency_versions, source_commit, seeds, python}}` | full config + environment snapshot |
| `independent/experiment_config.json` (4.0 KB) | same schema; `initial_design.mode = seeded_sampler` | full |
| `shared/manifest.json` | `{runs: [39 × {run_id, experiment_id, benchmark_id, algorithm_id, architecture, dimension, seed, status, reason, config_fingerprint, hyperparameters, history: [{status, reason, at(ISO-8601)}]}], compatibility: <as above>}` | 39/39 present, all `completed` |
| `independent/manifest.json` | same, 9 runs | 9/9 completed |
| `shared/summary.json` (per experiment) | `{experiment_id, description, result_label, configuration: <ExperimentConfig dump>, status_counts, shared_initialization_verification: {verified, groups: [9 × {initial_config_sha256, authoritative_fingerprint, authoritative_match, …}], audit_objective_evaluations}, analysis: {per_method: {final_objective/gap/normalized_gap_closure/threshold_analysis/runtime…}, paired_comparisons: {bootstrap_ci, wilcoxon, effect_size_dz, wins/losses/ties, …}}}` | complete; `incomplete_records_excluded: 0` |
| `*/reports/report.md` (10.3 KB / 4.6 KB) | human-readable experiment report (generated) | present for both stores |

### 3.2 Run records — `*/runs/*.json` (39 + 9 files; the core original evidence)

Uniform schema (verified across both stores; shared `joint_bo` record cited as
example `shared/runs/ead92d5b4776f3d7.json`):

| Key group | Keys | Content |
| --- | --- | --- |
| **Identity** | `run_id`, `experiment_id`, `benchmark_id`, `algorithm_id`, `algorithm_version`, `architecture`, `dimension`, `seed`, `source_commit`, `experiment_config_fingerprint`, `dependency_versions` | full provenance chain per record |
| **Inputs (original)** | `observations[40]`: `{evaluation_id, problem_id, config(≤N dwell values), objective, seed_info, observation_noise_std, metadata{stage, iteration, block_id, cycle_number…}}`; `initial_design[8]`: `{config, objective, evaluation_id}`; `final_incumbent_config` | **every evaluated configuration and its objective** — 1,920 observations overall |
| **Search histories** | `incumbent_history[33]`, `iteration_diagnostics[32]` (`selected_config`, `objective_value`, `incumbent_objective`, `gap_to_reference`, `improvement`, timings, `n_candidates_scored`), `block_cycle_diagnostics`, `evaluation_counts` (incl. pool request/delivery/rejection counters), `evaluation_sequence` (independent store, RS order) | full decision trajectory of each run |
| **Outcomes** | `final_objective`, `reference_objective`, `reference_method = enumeration_exact`, `reference_is_exact`, `stopping_reason`, `early_completion`, `failures` | complete |
| **Algorithm config** | `hyperparameters` (budget, initial design, acquisition, pool size, GP settings, stopping knobs), `initial_design_source`, `initial_design_fingerprint` | complete |
| **Runtime** | `runtime_measurements` (`gp_fit/acquisition/objective/candidate_generation/constraint_validation` durations, wall time) | durations only (no absolute timestamps) |
| **Absent by design** | — | no per-slot errors, states, measurements, timestamps, candidate pools or GP model state (see §4-D) |

Completeness: all 48 records parse, all `status=completed` in manifests, all
objective counts = 40, all reference fields present (search runs) or
reference-record shape (3 shared `reference` records: enumeration results).

### 3.3 Initial-design artifacts — `shared/initial_designs/*.json` (9 files)

`{group_key: [benchmark_id, dimension], rows: [8 × dwell vectors],
design_sha256, metadata: {mode, problem_id, sampler: seeded_uniform_feasible,
seed, sharing_policy, size}}` — the shared initial designs with content hashes;
corresponds 1:1 to the 9 benchmark×seed groups and matches the
`initial_design_fingerprint` recorded in each run record. (Independent store has
no design files; its designs are embedded in each record's `initial_design`.)

### 3.4 Reporting / aggregate layer — `radar_objective/` + top level

| Path | Structure · content | Class |
| --- | --- | --- |
| `corridor_run_report.json (0.5 KB)` | run-status wrapper: `execution_status: completed`, per-config statuses, output paths | aggregate |
| `radar_objective/demo_summary.json` (258 KB) | framework master summary: 2 experiment blocks (each with per-run summary entries: `final_incumbent_config`, `initial_configs[8]`, `initial_objective_values[8]`, `best_observed_objective_history[33]`, verification blocks, `wall_runtime_s`), `cross_experiment_checks`, `constraint_satisfaction`, `comparative_statistics` (per-method stats vs enumeration references), `scenario_settings`, `figure_files[32]` | aggregate over original records |
| `radar_objective/radar_reporting.json` (8.3 KB) | `documentation` (persisted criteria: slot-0 CDF exclusion, 25 m tracked criterion, scanned = dwell>0, unique-vs-events, missing-observation policy) + `per_size` (mean/min/max scanning & tracking time per method × population) + `contributions` (tracking/scanning term means) | aggregate + persisted criteria documentation |
| `radar_objective/figures/tracking_error_percentiles.json` (2.2 KB) | 15 entries `"{method} (N={n})": {median_m, p90_m, p95_m, n_samples}` — pooled per-slot error percentiles | **aggregate of reconstructed samples** (see §5) |
| `radar_objective/figures/*.png` (32 files) | original issued renderings: combined `tracking_error_cdf.png` (150 DPI), per-population `uavs_scanned_tracked_vs_time_n{4,6,8}.png`, `utility_vs_time_*`, `utility_contributions_*`, convergence/runtime/gap/paired/threshold/scanning-time/performance figures | derived artifacts, preserved as issued (PNG only, no PDF) |

### 3.5 File count reconciliation

`1 (corridor_run_report) + 35 (radar_objective: 2 JSON + 33 figures) + 52 (shared: 4 meta + 39 runs + 9 designs) + 13 (independent: 4 meta + 9 runs) = 101 files` — all present, all parse, none modified by this audit.

## 4. Evidence taxonomy

### A. Original persisted simulation data (written by the M8F–M9 execution)

1. **All 1,920 evaluations**: configuration vectors + objective values (`observations`, `initial_design`, summary `initial_configs/initial_objective_values`).
2. **Search trajectories**: `incumbent_history`, `iteration_diagnostics.selected_config/objective_value`, `evaluation_sequence` (RS), block/cycle diagnostics, pool counters.
3. **Seeds & identity**: optimization seeds 0–2, `scenario_seed 2026` (demo summary + config default), `seed_info` per observation, run/manifest wall-clock status timestamps.
4. **Scenario settings**: duration 100 s, time step 2.5 s (`demo_summary.scenario_settings`).
5. **Configuration snapshots**: full ExperimentConfig dumps + fingerprints, initial-design modes/sizes, GP/acquisition/stopping settings, statistics settings (bootstrap 10,000 reps, seed 2026).
6. **Environment provenance**: `source_commit` (reachable), dependency versions, benchmark/algorithm version strings, initial-design SHA-256 hashes.
7. **References**: `reference_objective` (enumeration-exact) + method per benchmark — N=4 −159,682.17332436226, N=6 −667,384.4967265653, N=8 −1,158,025.4511041779.
8. **Original issued figures**: 32 PNGs as rendered at execution time.

### B. Aggregated statistical results (persisted; derived from A at report time)

`summary.json → analysis` (per-method descriptive stats, gaps, closure values,
threshold analysis, runtime decomposition; paired comparisons with bootstrap
CIs, Wilcoxon, effect sizes), `demo_summary.json` comparative statistics &
constraint satisfaction, `radar_reporting.json` (criteria documentation +
scanning/tracking/contribution aggregates), `tracking_error_percentiles.json`,
both `report.md` files, `corridor_run_report.json`. Raw bootstrap replicate
values are **not** archived — only the resulting CIs/statistics.

### C. Information available only in source code (recoverable via git, not via data files)

* Scenario synthesis: UAV initial state vectors, corridor geometry, motion and
  measurement models, noise-draw sequence — parameterized by the persisted
  `scenario_seed = 2026` + duration/T0; the arrays themselves are never written.
* Objective internals: Eq. (23) weighting cycle {1,3,5}/(5,3,1), β = 10⁶,
  σ_r0 = 10 m, dwell action set {0.1…1.0} s, budget rule Στ ≤ Θ_max·T0,
  SNR/scan providers (labels and limitations in `docs/MATHEMATICAL_MODEL_SPECIFICATION.md`
  and `docs/ASSUMPTIONS_AND_LIMITATIONS.md`).
* All algorithm machinery (GP fitting, LogEI, candidate generation, EKF update
  equations). Code version is pinned: **`git checkout 7f802772…` reproduces the
  exact recorded source state.**
* (The 25 m tracked criterion and scanned/unique/events definitions are *also*
  persisted in `radar_reporting.json → documentation`, not code-only.)

### D. Generated during execution but NOT persisted

* Per-slot **position-error matrices** (N × 41 per rollout), EKF state
  estimates, synthesized measurement sequences and noise draws.
* Per-slot scanned/tracked/unique counts, per-slot utility/tracking/scanning
  terms, scenario timestamp array (held in memory as `problem._scenario`).
* Candidate pools and per-candidate acquisition scores (only *counts* persisted:
  `n_acquisition_scores`, pool request/delivery/rejection totals).
* GP surrogate state per iteration (lengthscales, means, scales), optimizer/RNG
  stream states, absolute start/end timestamps of each evaluation (only
  durations and manifest status times exist).

**Grep verification:** across all 101 files there are **zero** occurrences of
`position_errors`, `state_hist`, `trajectory`, `ekf_state`, `measurement_history`,
`error_observations` or `timestamps_s` keys — none of series class D was ever
written for M8F–M9.

### E. Missing or unrecoverable

| Item | Status |
| --- | --- |
| Original per-slot error/state/measurement series *as computed during the M8F run* | **never persisted**; only deterministically re-derivable (§5). Re-derived values are reconstructions, not original evidence |
| RNG stream states of the original search | unrecoverable — the live BO/RS search cannot be replayed bit-identically (the *outcome* trajectory is fully persisted, so replay is unnecessary for evidence) |
| GP model state, candidate pools, raw acquisition scores | unrecoverable (counts only) |
| Absolute per-evaluation wall-clock timestamps | unrecoverable (durations + status transitions only) |
| Physical detection counts | never existed — detection chain inactive (DR-06) |
| `gp_fit_fallback_count` | field not instrumented before the M10 fix; absent in all M8F records (absence ≠ failure; `n_failed_attempts = 0`) |
| PDF renditions of M8F figures | never generated (PNG 150 DPI only) |
| Integrity checksums for this tree | `research_results/ARCHIVE_CHECKSUMS.json` covers M5–M8a only (8 entries; **no M8F, no M10 entries**) |
| Raw bootstrap replicates | not archived (CIs/statistics only) |

## 5. CDF traceability — can the existing CDF be traced to original recorded observations?

**Chain (source-traced):**

```
persisted final_incumbent_config of the 45 completed search runs   [ORIGINAL INPUT, §3.2]
        │  radar_bo/applications/corridor/radar_objective.py:941  radar_populations_reporting()
        │  (docstring: "reproducible from the persisted run records; nothing re-optimized")
        │  → problem.tracking_cost_breakdown(config)   ← deterministic re-execution of the
        │     simulator with scenario_seed 2026 (registered code at source_commit)
        ▼
pooled position_errors_m[:, 1:]  (slot-0 excluded)     [RECONSTRUCTION — never persisted]
        │  radar_bo/applications/corridor/plots.py:174  plot_tracking_error_cdf()
        ├─► figures/tracking_error_cdf.png             [original issued rendering, 150 DPI]
        └─► figures/tracking_error_percentiles.json    [AGGREGATE over reconstructed samples]
```

**Findings:**

1. The CDF's **inputs are original persisted evidence** (incumbent configs,
   seeds, scenario seed, pinned code). The **pooled per-slot error samples are
   not original data** — they are regenerated by re-executing the simulator at
   report time (invoked from `radar_bo/applications/corridor/simulation.py:359`).
2. The reconstruction is **proven deterministic**: an independent re-execution
   on 2026-11-30 (the N=4/6/8 example task) reproduced **all 12 joint_bo
   percentile values bit-identically** against the original
   `tracking_error_percentiles.json` (e.g. N=4 median 42.3800878034608 =
   42.3800878034608, p90 399.06240459934656, p95 648.1479938853255;
   N=6 and N=8 likewise exact). The framework's own report-time verification
   also recomputed every objective with `max_abs_deviation = 0.0`.
3. Therefore: **the CDF is fully traceable to original recorded observations
   (configs) via a deterministic, proven-identical transformation — but the
   curve itself and the percentile JSON are derived/aggregate artifacts.** The
   later example figures (`research_results/example_dwell_only_joint_bo*/`)
   reuse the identical reconstruction path; their `numerical_data.json`
   `error_samples` are likewise **reconstructions and must not be cited as
   original experimental evidence**.

## 6. Reproducibility summary

| Goal | Supported by persisted evidence? |
| --- | --- |
| Re-verify every objective and final incumbent | ✅ deterministic recomputation already recorded (`max_abs_deviation = 0.0`), reproducible from configs |
| Rebuild the exact scenario/initial conditions | ✅ from `scenario_seed 2026` + duration/T0 + code at `7f802772` (arrays themselves not stored) |
| Regenerate any figure (CDF, scanned/tracked, utility, convergence) | ✅ same reporting code path from persisted records; **output = reconstruction**, proven bit-identical for CDF percentiles |
| Audit search behaviour (trajectories, budgets, feasibility, timing) | ✅ fully from records — no re-execution needed |
| Replay the original BO/RS search bit-identically | ❌ RNG states/candidate pools not persisted (unnecessary: outcomes are persisted) |
| Cite original per-slot error observations | ❌ they do not exist as persisted data; only re-derivable aggregates may be cited, labelled as reconstructions |
| Claim physical detection performance | ❌ never existed (DR-06); all scanned counts = allocated observations |

## 7. Gaps identified (documented only — no changes made)

1. No per-slot state/error series are archived at execution time (single largest
   evidence gap; mitigated by the proven-deterministic reconstruction).
2. `ARCHIVE_CHECKSUMS.json` does not cover the M8F–M9 (or M10) trees.
3. M8F figures exist only as 150 DPI PNG (no PDF).
4. `gp_fit_fallback_count` instrumentation postdates these records.
5. RNG/candidate-pool/GP-state capture absent (inherent to the original design).

## 8. Preservation statement

This audit was read-only. `git status` was clean before and after: **0 files
modified, 0 files deleted** in `research_results/m8f_radar_objective/`, the
example directories, figures, configurations and algorithms. No simulation or
optimization algorithm was altered, no application-specific experiment was
executed, and no historical result was overwritten. The only artifact added by
this audit is this document.
