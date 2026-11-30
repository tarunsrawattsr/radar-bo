# Experiment report: m8f_radar_objective_shared

**Label:** M8F-M9 intended radar objective comparative study; conditional numerical demonstration; physical scanning chain INACTIVE; SNR0 synthetic-normalization-only; beta reproduction value; no radar performance claims

**Description:** M8F-M9 intended radar objective (Lu et al. Eq. (23)) on the corridor simulation; shared-start comparative study (BO architectures + shared-start random search + reference); conditional numerical demonstration

## Scope and configuration

- Experiment id: `m8f_radar_objective_shared` (config fingerprint `ef8da71e656bd930`)
- Benchmarks: `radar_objective_n4`, `radar_objective_n6`, `radar_objective_n8`
- Algorithms: `joint_bo`, `alternating_bo`, `pairwise_bo`, `random_search_shared_start`, `reference`
- Seeds: [0, 1, 2]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `7f802772404b`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|
| radar_objective_n4 | 4 | (see benchmark registry — versioned implementation) | (see benchmark registry) | -1.597e+05 | enumeration_exact |
| radar_objective_n6 | 6 | (see benchmark registry — versioned implementation) | (see benchmark registry) | -6.674e+05 | enumeration_exact |
| radar_objective_n8 | 8 | (see benchmark registry — versioned implementation) | (see benchmark registry) | -1.158e+06 | enumeration_exact |

## Algorithms

- `joint_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `alternating_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `pairwise_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `random_search_shared_start` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `reference` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)

## Run statuses (item 12: omissions are explicit)

| status | count |
|---|---|
| completed | 39 |


## Results (per benchmark x method)

### radar_objective_n4

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 3 | -1.597e+05 | -1.597e+05 | 0 | 0 | 0 | simple_regret | 1 | closure 0.5: 3/3; closure 0.9: 3/3; closure 0.99: 3/3 | 0 | 2.1e+02 |
| joint_bo | 3 | -1.848e+05 | -1.723e+05 | 2.161e+04 | 1.874e+04 | 2.51e+04 | simple_regret | 0.7921 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 29 |
| pairwise_bo | 3 | -1.597e+05 | -1.597e+05 | 0 | 0 | 0 | simple_regret | 1 | closure 0.5: 3/3; closure 0.9: 3/3; closure 0.99: 3/3 | 0 | 2.1e+02 |
| random_search_shared_start | 3 | -2.427e+05 | -2.433e+05 | 3.265e+04 | 3.264e+04 | 8.3e+04 | simple_regret | 0.6858 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 3.2 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=3, mean diff 2.51e+04, median diff 1.266e+04, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 1.161, bootstrap 95% CI [1.258e+04, 5.006e+04] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `pairwise_bo_vs_joint_bo`: n=3, mean diff 2.51e+04, median diff 1.266e+04, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 1.161, bootstrap 95% CI [1.258e+04, 5.006e+04] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `random_search_shared_start_vs_joint_bo`: n=3, mean diff -5.79e+04, median diff -6.528e+04, wins/losses/ties 0/3/0 (tie tol 1e-09), d_z -3.233, bootstrap 95% CI [-7.093e+04, -3.747e+04] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)

### radar_objective_n6

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 3 | -6.718e+05 | -6.679e+05 | 6623 | 5736 | 4379 | simple_regret | 0.9821 | closure 0.5: 3/3; closure 0.9: 3/3; closure 0.99: 2/3 | 0 | 1.6e+02 |
| joint_bo | 3 | -7.318e+05 | -7.397e+05 | 3.435e+04 | 3.366e+04 | 6.442e+04 | simple_regret | 0.7085 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 40 |
| pairwise_bo | 3 | -6.674e+05 | -6.674e+05 | 0 | 0 | 0 | simple_regret | 1 | closure 0.5: 3/3; closure 0.9: 3/3; closure 0.99: 3/3 | 0 | 1.8e+02 |
| random_search_shared_start | 3 | -7.689e+05 | -7.684e+05 | 4.756e+04 | 4.756e+04 | 1.016e+05 | simple_regret | 0.7798 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 4.7 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=3, mean diff 6.005e+04, median diff 7.18e+04, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 2.02, bootstrap 95% CI [2.625e+04, 8.209e+04] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `pairwise_bo_vs_joint_bo`: n=3, mean diff 6.442e+04, median diff 7.235e+04, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 1.875, bootstrap 95% CI [2.68e+04, 9.412e+04] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `random_search_shared_start_vs_joint_bo`: n=3, mean diff -3.713e+04, median diff -2.862e+04, wins/losses/ties 1/2/0 (tie tol 1e-09), d_z -0.4553, bootstrap 95% CI [-1.226e+05, 3.983e+04] (B=10000, seed 2026), Wilcoxon p=0.75 (Holm-adjusted 0.75, n used 3)

### radar_objective_n8

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 3 | -1.174e+06 | -1.172e+06 | 1.64e+04 | 1.626e+04 | 1.618e+04 | simple_regret | 0.9183 | closure 0.5: 3/3; closure 0.9: 1/3; closure 0.99: 1/3 | 0 | 76 |
| joint_bo | 3 | -1.217e+06 | -1.215e+06 | 1.688e+04 | 1.677e+04 | 5.916e+04 | simple_regret | 0.6995 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 2.3e+02 |
| pairwise_bo | 3 | -1.168e+06 | -1.17e+06 | 9496 | 9372 | 1.026e+04 | simple_regret | 0.9358 | closure 0.5: 3/3; closure 0.9: 2/3; closure 0.99: 1/3 | 0 | 1.3e+02 |
| random_search_shared_start | 3 | -1.282e+06 | -1.287e+06 | 2.491e+04 | 2.443e+04 | 1.238e+05 | simple_regret | 0.674 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 6.3 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=3, mean diff 4.298e+04, median diff 2.973e+04, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 1.5, bootstrap 95% CI [2.335e+04, 7.586e+04] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `pairwise_bo_vs_joint_bo`: n=3, mean diff 4.89e+04, median diff 4.499e+04, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 1.855, bootstrap 95% CI [2.472e+04, 7.701e+04] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `random_search_shared_start_vs_joint_bo`: n=3, mean diff -6.462e+04, median diff -6.837e+04, wins/losses/ties 0/3/0 (tie tol 1e-09), d_z -2.754, bootstrap 95% CI [-8.597e+04, -3.951e+04] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| radar_objective_n4 | alternating_bo | 7.7 | 0.17 | 3.083 | 1.7e+02 | 32 | 2.1e+02 | 0.026 |
| radar_objective_n4 | joint_bo | 7 | 0.19 | 3.134 | 17 | 1 | 29 | 0.041 |
| radar_objective_n4 | pairwise_bo | 6.9 | 0.16 | 3.018 | 1.6e+02 | 32 | 2.1e+02 | 0.024 |
| radar_objective_n4 | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 3.2 | 3.2 |
| radar_objective_n6 | alternating_bo | 11 | 0.19 | 4.51 | 1.2e+02 | 17 | 1.6e+02 | 0.038 |
| radar_objective_n6 | joint_bo | 9.1 | 0.18 | 4.356 | 21 | 5.2 | 40 | 0.033 |
| radar_objective_n6 | pairwise_bo | 11 | 0.17 | 4.512 | 1.2e+02 | 39 | 1.8e+02 | 0.028 |
| radar_objective_n6 | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 4.7 | 4.7 |
| radar_objective_n8 | alternating_bo | 23 | 0.19 | 6.075 | 30 | 17 | 76 | 0.038 |
| radar_objective_n8 | joint_bo | 23 | 0.19 | 5.916 | 1.1e+02 | 90 | 2.3e+02 | 0.037 |
| radar_objective_n8 | pairwise_bo | 26 | 0.16 | 5.92 | 56 | 46 | 1.3e+02 | 0.028 |
| radar_objective_n8 | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 6.3 | 6.3 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m8f_radar_objective/radar_optimization/shared` (config, manifest, per-run records, summary)
- This report: `research_results/m8f_radar_objective/radar_optimization/shared/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m8f_radar_objective/radar_optimization/shared/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
