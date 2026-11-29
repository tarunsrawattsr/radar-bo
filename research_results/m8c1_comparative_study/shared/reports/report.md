# Experiment report: m8c1_comparative_shared

**Label:** generic synthetic numerical experiment; no radar claims

**Description:** M8C-1 comparative numerical study: explicit authoritative shared designs (joint/alternating/pair-wise BO + shared-start random search + registry reference)

## Scope and configuration

- Experiment id: `m8c1_comparative_shared` (config fingerprint `6b4d31b211f58ed0`)
- Benchmarks: `benchmark_a`, `benchmark_b`, `separable_4d`, `coupled_4d`, `constrained_mixed_8d`
- Algorithms: `joint_bo`, `alternating_bo`, `pairwise_bo`, `random_search_shared_start`, `reference`
- Seeds: [0, 1, 2, 3, 4]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `c49e047361e7`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|
| benchmark_a | 2 | (see benchmark registry — versioned implementation) | (see benchmark registry) | 10 | analytic_exact |
| benchmark_b | 2 | (see benchmark registry — versioned implementation) | (see benchmark registry) | 11 | enumeration_exact |
| separable_4d | 4 | (see benchmark registry — versioned implementation) | (see benchmark registry) | 40 | analytic_exact |
| coupled_4d | 4 | (see benchmark registry — versioned implementation) | (see benchmark registry) | 20 | analytic_exact |
| constrained_mixed_8d | 8 | (see benchmark registry — versioned implementation) | (see benchmark registry) | 39.53 | numerical_approximate |

## Algorithms

- `joint_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `alternating_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `pairwise_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `random_search_shared_start` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `reference` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)

## Run statuses (item 12: omissions are explicit)

| status | count |
|---|---|
| completed | 85 |
| skipped | 4 |

| run | benchmark | algorithm | seed | status | reason |
|---|---|---|---|---|---|
| f6475e0e6ce3 | benchmark_a | alternating_bo | None | skipped | incompatible_combination: benchmark_a defines no recommended alternating grouping (block-restricted search undefined) |
| ac853f86eaab | benchmark_a | pairwise_bo | None | skipped | incompatible_combination: benchmark_a defines no recommended pairwise grouping (block-restricted search undefined) |
| d2fca5457681 | benchmark_b | alternating_bo | None | skipped | incompatible_combination: benchmark_b defines no recommended alternating grouping (block-restricted search undefined) |
| 068d3b42dc07 | benchmark_b | pairwise_bo | None | skipped | incompatible_combination: benchmark_b defines no recommended pairwise grouping (block-restricted search undefined) |

## Results (per benchmark x method)

### benchmark_a

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| joint_bo | 5 | 9.853 | 9.906 | 0.1126 | 0.2075 | 0.1471 | simple_regret | 0.9805 | closure 0.5: 5/5; closure 0.9: 5/5; closure 0.99: 2/5 | 0 | 18 |
| random_search_shared_start | 5 | 8.612 | 9.338 | 1.383 | 2.171 | 1.388 | simple_regret | 0.9809 | closure 0.5: 5/5; closure 0.9: 5/5; closure 0.99: 2/5 | 0 | 0.0043 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `random_search_shared_start_vs_joint_bo`: n=5, mean diff -1.241, median diff -0.4196, wins/losses/ties 1/4/0 (tie tol 1e-09), d_z -0.8511, bootstrap 95% CI [-2.419, -0.1559] (B=10000, seed 2026), Wilcoxon p=0.125 (Holm-adjusted 0.125, n used 5)

### benchmark_b

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| joint_bo | 5 | 10.98 | 10.99 | 0.01827 | 0.01692 | 0.01776 | simple_regret | 0.9895 | closure 0.5: 5/5; closure 0.9: 5/5; closure 0.99: 3/5 | 0 | 19 |
| random_search_shared_start | 5 | 9.78 | 9.224 | 1.005 | 1.832 | 1.22 | simple_regret | 0.7681 | closure 0.5: 4/5; closure 0.9: 2/5; closure 0.99: 0/5 | 0 | 0.0075 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `random_search_shared_start_vs_joint_bo`: n=5, mean diff -1.202, median diff -1.775, wins/losses/ties 0/5/0 (tie tol 1e-09), d_z -1.2, bootstrap 95% CI [-1.962, -0.4429] (B=10000, seed 2026), Wilcoxon p=0.0625 (Holm-adjusted 0.0625, n used 5)

### constrained_mixed_8d

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 5 | 38.51 | 38.5 | 0.2079 | 0.2804 | 1.022 | reference_gap | 0.5626 | closure 0.5: 4/5; closure 0.9: 0/5; closure 0.99: 0/5 | 0 | 73 |
| joint_bo | 5 | 38.85 | 38.74 | 0.2815 | 0.2617 | 0.6814 | reference_gap | 0.6957 | closure 0.5: 5/5; closure 0.9: 1/5; closure 0.99: 0/5 | 0 | 42 |
| pairwise_bo | 5 | 38.71 | 38.79 | 0.3724 | 0.3224 | 0.817 | reference_gap | 0.6819 | closure 0.5: 4/5; closure 0.9: 0/5; closure 0.99: 0/5 | 0 | 41 |
| random_search_shared_start | 5 | 38.37 | 38.54 | 0.5084 | 0.635 | 1.164 | reference_gap | 0.7605 | closure 0.5: 5/5; closure 0.9: 0/5; closure 0.99: 0/5 | 0 | 0.03 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=5, mean diff -0.3406, median diff -0.3751, wins/losses/ties 0/5/0 (tie tol 1e-09), d_z -1.549, bootstrap 95% CI [-0.506, -0.1772] (B=10000, seed 2026), Wilcoxon p=0.0625 (Holm-adjusted 0.1875, n used 5)
- `pairwise_bo_vs_joint_bo`: n=5, mean diff -0.1356, median diff 0.08925, wins/losses/ties 3/2/0 (tie tol 1e-09), d_z -0.2441, bootstrap 95% CI [-0.6246, 0.206] (B=10000, seed 2026), Wilcoxon p=1 (Holm-adjusted 1, n used 5)
- `random_search_shared_start_vs_joint_bo`: n=5, mean diff -0.483, median diff -0.6409, wins/losses/ties 1/4/0 (tie tol 1e-09), d_z -0.9315, bootstrap 95% CI [-0.885, -0.081] (B=10000, seed 2026), Wilcoxon p=0.1875 (Holm-adjusted 0.375, n used 5)

### coupled_4d

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 5 | 19.79 | 19.87 | 0.1541 | 0.1439 | 0.2137 | simple_regret | 0.985 | closure 0.5: 5/5; closure 0.9: 5/5; closure 0.99: 4/5 | 0 | 20 |
| joint_bo | 5 | 17.7 | 18.06 | 1.797 | 1.407 | 2.299 | simple_regret | 0.8976 | closure 0.5: 5/5; closure 0.9: 3/5; closure 0.99: 0/5 | 0 | 20 |
| pairwise_bo | 5 | 19.79 | 19.87 | 0.1541 | 0.1439 | 0.2137 | simple_regret | 0.985 | closure 0.5: 5/5; closure 0.9: 5/5; closure 0.99: 4/5 | 0 | 20 |
| random_search_shared_start | 5 | 3.979 | 4.176 | 7.712 | 5.494 | 16.02 | simple_regret | 0.8336 | closure 0.5: 5/5; closure 0.9: 0/5; closure 0.99: 0/5 | 0 | 0.0046 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=5, mean diff 2.085, median diff 1.489, wins/losses/ties 5/0/0 (tie tol 1e-09), d_z 1.16, bootstrap 95% CI [0.8964, 3.595] (B=10000, seed 2026), Wilcoxon p=0.0625 (Holm-adjusted 0.1875, n used 5)
- `pairwise_bo_vs_joint_bo`: n=5, mean diff 2.085, median diff 1.489, wins/losses/ties 5/0/0 (tie tol 1e-09), d_z 1.16, bootstrap 95% CI [0.8964, 3.595] (B=10000, seed 2026), Wilcoxon p=0.0625 (Holm-adjusted 0.1875, n used 5)
- `random_search_shared_start_vs_joint_bo`: n=5, mean diff -13.72, median diff -14.52, wins/losses/ties 0/5/0 (tie tol 1e-09), d_z -1.687, bootstrap 95% CI [-19.86, -7.788] (B=10000, seed 2026), Wilcoxon p=0.0625 (Holm-adjusted 0.1875, n used 5)

### separable_4d

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 5 | 39.85 | 39.93 | 0.1412 | 0.1042 | 0.1502 | simple_regret | 0.9848 | closure 0.5: 5/5; closure 0.9: 5/5; closure 0.99: 4/5 | 0 | 21 |
| joint_bo | 5 | 38.72 | 38.87 | 0.9004 | 0.7617 | 1.279 | simple_regret | 0.9128 | closure 0.5: 5/5; closure 0.9: 3/5; closure 0.99: 0/5 | 0 | 20 |
| pairwise_bo | 5 | 39.85 | 39.93 | 0.1412 | 0.1042 | 0.1502 | simple_regret | 0.9848 | closure 0.5: 5/5; closure 0.9: 5/5; closure 0.99: 4/5 | 0 | 20 |
| random_search_shared_start | 5 | 29.68 | 32.69 | 5.32 | 3.975 | 10.32 | simple_regret | 0.8401 | closure 0.5: 5/5; closure 0.9: 0/5; closure 0.99: 0/5 | 0 | 0.0046 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=5, mean diff 1.129, median diff 0.7601, wins/losses/ties 5/0/0 (tie tol 1e-09), d_z 1.246, bootstrap 95% CI [0.52, 1.869] (B=10000, seed 2026), Wilcoxon p=0.0625 (Holm-adjusted 0.1875, n used 5)
- `pairwise_bo_vs_joint_bo`: n=5, mean diff 1.129, median diff 0.7601, wins/losses/ties 5/0/0 (tie tol 1e-09), d_z 1.246, bootstrap 95% CI [0.52, 1.869] (B=10000, seed 2026), Wilcoxon p=0.0625 (Holm-adjusted 0.1875, n used 5)
- `random_search_shared_start_vs_joint_bo`: n=5, mean diff -9.043, median diff -6.479, wins/losses/ties 0/5/0 (tie tol 1e-09), d_z -1.67, bootstrap 95% CI [-13.7, -5.353] (B=10000, seed 2026), Wilcoxon p=0.0625 (Holm-adjusted 0.1875, n used 5)

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| benchmark_a | joint_bo | 4 | 0.17 | 0.001441 | 14 | 0.25 | 18 | 0.032 |
| benchmark_a | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 0.0043 | 0.0043 |
| benchmark_b | joint_bo | 4 | 0.16 | 0.001851 | 14 | 0.72 | 19 | 0.028 |
| benchmark_b | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 0.0075 | 0.0075 |
| constrained_mixed_8d | alternating_bo | 33 | 0.17 | 0.002687 | 25 | 15 | 73 | 0.029 |
| constrained_mixed_8d | joint_bo | 17 | 0.18 | 0.002725 | 19 | 5.5 | 42 | 0.029 |
| constrained_mixed_8d | pairwise_bo | 19 | 0.17 | 0.00272 | 15 | 6.2 | 41 | 0.027 |
| constrained_mixed_8d | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 0.03 | 0.03 |
| coupled_4d | alternating_bo | 6.1 | 0.17 | 0.001905 | 13 | 0.23 | 20 | 0.029 |
| coupled_4d | joint_bo | 5.8 | 0.17 | 0.001914 | 14 | 0.25 | 20 | 0.028 |
| coupled_4d | pairwise_bo | 6.1 | 0.17 | 0.00195 | 13 | 0.23 | 20 | 0.029 |
| coupled_4d | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 0.0046 | 0.0046 |
| separable_4d | alternating_bo | 6.6 | 0.17 | 0.001832 | 14 | 0.24 | 21 | 0.029 |
| separable_4d | joint_bo | 6.2 | 0.17 | 0.001874 | 14 | 0.25 | 20 | 0.028 |
| separable_4d | pairwise_bo | 6.5 | 0.17 | 0.00179 | 13 | 0.24 | 20 | 0.029 |
| separable_4d | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 0.0046 | 0.0046 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m8c1_comparative_study/shared` (config, manifest, per-run records, summary)
- This report: `research_results/m8c1_comparative_study/shared/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m8c1_comparative_study/shared/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
