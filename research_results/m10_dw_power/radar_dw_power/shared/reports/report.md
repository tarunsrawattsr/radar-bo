# Experiment report: m10_dw_power_shared

**Label:** M10 dwell+power 2N comparative study; power carries the Lu et al. Eq. (17) linearity under the labeled synthetic reference-SNR normalization; physical Eqs. (16)-(20) inactive (DR-06); no radar claims

**Description:** M10 complete dwell+power (2N) comparative study on the corridor simulation; conditional numerical demonstration

## Scope and configuration

- Experiment id: `m10_dw_power_shared` (config fingerprint `6c7b8dd2f6ed5b5d`)
- Benchmarks: `radar_dw_pw_n4`, `radar_dw_pw_n6`, `radar_dw_pw_n8`
- Algorithms: `joint_bo`, `alternating_bo`, `pairwise_bo`, `random_search_shared_start`, `reference`
- Seeds: [0, 1, 2]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: FAILED — see issues)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `9e91f13ef0d7`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|
| radar_dw_pw_n4 | 8 | (see benchmark registry — versioned implementation) | (see benchmark registry) | -5.278e+05 | enumeration_exact |
| radar_dw_pw_n6 | 12 | (see benchmark registry — versioned implementation) | (see benchmark registry) | -1.141e+06 | enumeration_exact |
| radar_dw_pw_n8 | 16 | (see benchmark registry — versioned implementation) | (see benchmark registry) | -1.648e+06 | enumeration_exact |

## Algorithms

- `joint_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `alternating_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `pairwise_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `random_search_shared_start` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `reference` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)

## Run statuses (item 12: omissions are explicit)

| status | count |
|---|---|
| completed | 35 |
| failed | 4 |

| run | benchmark | algorithm | seed | status | reason |
|---|---|---|---|---|---|
| 77eb98587dc5 | radar_dw_pw_n6 | pairwise_bo | 0 | failed | engine stopped: gp_fitting_failure |
| 7919ff833a61 | radar_dw_pw_n8 | joint_bo | 0 | failed | engine stopped: gp_fitting_failure |
| 3245db2e9d92 | radar_dw_pw_n8 | alternating_bo | 0 | failed | engine stopped: gp_fitting_failure |
| 54b4390aa874 | radar_dw_pw_n8 | alternating_bo | 1 | failed | engine stopped: gp_fitting_failure |

## Results (per benchmark x method)

### radar_dw_pw_n4

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 3 | -5.972e+05 | -5.903e+05 | 2.023e+04 | 1.934e+04 | 6.939e+04 | simple_regret | 0.8031 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 49 |
| joint_bo | 3 | -6.762e+05 | -6.819e+05 | 1.039e+04 | 9149 | 1.484e+05 | simple_regret | 0.5651 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 53 |
| pairwise_bo | 3 | -6.043e+05 | -6.142e+05 | 4.966e+04 | 4.89e+04 | 7.647e+04 | simple_regret | 0.7639 | closure 0.5: 3/3; closure 0.9: 1/3; closure 0.99: 0/3 | 0 | 1.7e+02 |
| random_search_shared_start | 3 | -7.991e+05 | -8.216e+05 | 4.337e+04 | 3.874e+04 | 2.713e+05 | simple_regret | 0.5555 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 3.1 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=3, mean diff 7.901e+04, median diff 9.22e+04, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 2.599, bootstrap 95% CI [4.424e+04, 1.006e+05] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `pairwise_bo_vs_joint_bo`: n=3, mean diff 7.192e+04, median diff 6.827e+04, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 1.789, bootstrap 95% CI [3.368e+04, 1.138e+05] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `random_search_shared_start_vs_joint_bo`: n=3, mean diff -1.229e+05, median diff -1.447e+05, wins/losses/ties 0/3/0 (tie tol 1e-09), d_z -2.5, bootstrap 95% CI [-1.574e+05, -6.66e+04] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)

### radar_dw_pw_n6

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 3 | -1.308e+06 | -1.319e+06 | 5.896e+04 | 5.811e+04 | 1.673e+05 | simple_regret | 0.6741 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 79 |
| joint_bo | 3 | -1.333e+06 | -1.331e+06 | 2.446e+04 | 2.441e+04 | 1.923e+05 | simple_regret | 0.6266 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 1.2e+02 |
| pairwise_bo | 2 | -1.327e+06 | -1.327e+06 | 3.915e+04 | 2.768e+04 | 1.861e+05 | simple_regret | 0.6593 | closure 0.5: 2/2; closure 0.9: 0/2; closure 0.99: 0/2 | 0 | 2.2e+02 |
| random_search_shared_start | 3 | -1.346e+06 | -1.306e+06 | 1.06e+05 | 1.002e+05 | 2.056e+05 | simple_regret | 0.8576 | closure 0.5: 3/3; closure 0.9: 2/3; closure 0.99: 0/3 | 0 | 5 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=3, mean diff 2.5e+04, median diff -2032, wins/losses/ties 1/2/0 (tie tol 1e-09), d_z 0.4639, bootstrap 95% CI [-1.002e+04, 8.706e+04] (B=10000, seed 2026), Wilcoxon p=1 (Holm-adjusted 1, n used 3)
- `pairwise_bo_vs_joint_bo`: n=2, mean diff 1.787e+04, median diff 1.787e+04, wins/losses/ties 2/0/0 (tie tol 1e-09), d_z 0.8946, bootstrap 95% CI [3746, 3.2e+04] (B=10000, seed 2026), Wilcoxon p=0.5 (Holm-adjusted 1, n used 2)
- `random_search_shared_start_vs_joint_bo`: n=3, mean diff -1.335e+04, median diff 3002, wins/losses/ties 2/1/0 (tie tol 1e-09), d_z -0.1165, bootstrap 95% CI [-1.353e+05, 9.222e+04] (B=10000, seed 2026), Wilcoxon p=1 (Holm-adjusted 1, n used 3)

### radar_dw_pw_n8

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 1 | -1.753e+06 | -1.753e+06 | 0 | 0 | 1.055e+05 | simple_regret | 0.7406 | closure 0.5: 1/1; closure 0.9: 0/1; closure 0.99: 0/1 | 0 | 1.7e+02 |
| joint_bo | 2 | -2.007e+06 | -2.007e+06 | 2.072e+05 | 1.465e+05 | 3.593e+05 | simple_regret | 0.4368 | closure 0.5: 0/2; closure 0.9: 0/2; closure 0.99: 0/2 | 0 | 1.5e+03 |
| pairwise_bo | 3 | -1.975e+06 | -1.913e+06 | 1.61e+05 | 1.517e+05 | 3.278e+05 | simple_regret | 0.4971 | closure 0.5: 1/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 2.5e+02 |
| random_search_shared_start | 3 | -2.257e+06 | -2.328e+06 | 1.786e+05 | 1.679e+05 | 6.098e+05 | simple_regret | 0.4228 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 9.3 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=1, mean diff 1.073e+05, median diff 1.073e+05, wins/losses/ties 1/0/0 (tie tol 1e-09), d_z n/a, bootstrap 95% CI [1.073e+05, 1.073e+05] (B=10000, seed 2026), Wilcoxon p=1 (Holm-adjusted 1, n used 1)
- `pairwise_bo_vs_joint_bo`: n=2, mean diff 309.8, median diff 309.8, wins/losses/ties 1/1/0 (tie tol 1e-09), d_z 0.04233, bootstrap 95% CI [-4866, 5485] (B=10000, seed 2026), Wilcoxon p=1 (Holm-adjusted 1, n used 2)
- `random_search_shared_start_vs_joint_bo`: n=2, mean diff -2.152e+05, median diff -2.152e+05, wins/losses/ties 0/2/0 (tie tol 1e-09), d_z -7.126, bootstrap 95% CI [-2.365e+05, -1.938e+05] (B=10000, seed 2026), Wilcoxon p=0.5 (Holm-adjusted 1, n used 2)

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| radar_dw_pw_n4 | alternating_bo | 24 | 0.21 | 3.132 | 18 | 3.4 | 49 | 0.04 |
| radar_dw_pw_n4 | joint_bo | 23 | 0.21 | 3.14 | 20 | 6 | 53 | 0.043 |
| radar_dw_pw_n4 | pairwise_bo | 17 | 0.17 | 3.117 | 64 | 82 | 1.7e+02 | 0.027 |
| radar_dw_pw_n4 | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 3.1 | 3.1 |
| radar_dw_pw_n6 | alternating_bo | 43 | 0.22 | 4.648 | 21 | 11 | 79 | 0.045 |
| radar_dw_pw_n6 | joint_bo | 29 | 0.22 | 4.556 | 45 | 41 | 1.2e+02 | 0.041 |
| radar_dw_pw_n6 | pairwise_bo | 51 | 0.16 | 4.685 | 54 | 1.1e+02 | 2.2e+02 | 0.031 |
| radar_dw_pw_n6 | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 5 | 5 |
| radar_dw_pw_n8 | alternating_bo | 54 | 0.22 | 5.988 | 39 | 72 | 1.7e+02 | 0.042 |
| radar_dw_pw_n8 | joint_bo | 37 | 0.24 | 6.255 | 6.3e+02 | 8.6e+02 | 1.5e+03 | 0.049 |
| radar_dw_pw_n8 | pairwise_bo | 61 | 0.17 | 6.24 | 37 | 1.4e+02 | 2.5e+02 | 0.031 |
| radar_dw_pw_n8 | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 9.3 | 9.3 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m10_dw_power/radar_dw_power/shared` (config, manifest, per-run records, summary)
- This report: `research_results/m10_dw_power/radar_dw_power/shared/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m10_dw_power/radar_dw_power/shared/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
