# Experiment report: m8b_r2_demo_shared

**Label:** generic synthetic numerical demonstration; no radar claims

**Description:** M8B-R2 executable synthetic demonstration: explicit authoritative shared designs (joint/alternating/pair-wise BO + shared-start random search + registry reference)

## Scope and configuration

- Experiment id: `m8b_r2_demo_shared` (config fingerprint `437fbeaa710f7d2c`)
- Benchmarks: `benchmark_a`, `constrained_mixed_8d`
- Algorithms: `joint_bo`, `alternating_bo`, `pairwise_bo`, `random_search_shared_start`, `reference`
- Seeds: [0, 1]
- Total objective-evaluation budget per run: 20 (ATTEMPTED evaluations; never per block)
- Initial design: 5 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `35a3f9366d02`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|
| benchmark_a | 2 | (see benchmark registry — versioned implementation) | (see benchmark registry) | 10 | analytic_exact |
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
| completed | 14 |
| skipped | 2 |

| run | benchmark | algorithm | seed | status | reason |
|---|---|---|---|---|---|
| 6d3af684a28d | benchmark_a | alternating_bo | None | skipped | incompatible_combination: benchmark_a defines no recommended alternating grouping (block-restricted search undefined) |
| 3776704b86b9 | benchmark_a | pairwise_bo | None | skipped | incompatible_combination: benchmark_a defines no recommended pairwise grouping (block-restricted search undefined) |

## Results (per benchmark x method)

### benchmark_a

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| joint_bo | 2 | 9.925 | 9.925 | 0.02742 | 0.01939 | 0.07499 | simple_regret | 0.9926 | closure 0.5: 2/2; closure 0.9: 2/2; closure 0.99: 1/2 | 0 | 8 |
| random_search_shared_start | 2 | 4.234 | 4.234 | 4.123 | 2.916 | 5.766 | simple_regret | 0.8666 | closure 0.5: 2/2; closure 0.9: 1/2; closure 0.99: 0/2 | 0 | 0.0021 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `random_search_shared_start_vs_joint_bo`: n=2, mean diff -5.691, median diff -5.691, wins/losses/ties 0/2/0 (tie tol 1e-09), d_z -1.39, bootstrap 95% CI [-8.588, -2.795] (B=10000, seed 2026), Wilcoxon p=0.5 (Holm-adjusted 0.5, n used 2)

### constrained_mixed_8d

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 2 | 37.86 | 37.86 | 0.2744 | 0.194 | 1.674 | reference_gap | 0.3972 | closure 0.5: 1/2; closure 0.9: 0/2; closure 0.99: 0/2 | 0 | 32 |
| joint_bo | 2 | 38.14 | 38.14 | 0.5179 | 0.3662 | 1.387 | reference_gap | 0.4172 | closure 0.5: 1/2; closure 0.9: 0/2; closure 0.99: 0/2 | 0 | 18 |
| pairwise_bo | 2 | 38.41 | 38.41 | 0.1973 | 0.1395 | 1.12 | reference_gap | 0.5538 | closure 0.5: 1/2; closure 0.9: 0/2; closure 0.99: 0/2 | 0 | 17 |
| random_search_shared_start | 2 | 38.17 | 38.17 | 0.7038 | 0.4976 | 1.365 | reference_gap | 0.7827 | closure 0.5: 2/2; closure 0.9: 0/2; closure 0.99: 0/2 | 0 | 0.016 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=2, mean diff -0.2874, median diff -0.2874, wins/losses/ties 1/1/0 (tie tol 1e-09), d_z -0.3627, bootstrap 95% CI [-0.8476, 0.2728] (B=10000, seed 2026), Wilcoxon p=1 (Holm-adjusted 1, n used 2)
- `pairwise_bo_vs_joint_bo`: n=2, mean diff 0.2661, median diff 0.2661, wins/losses/ties 2/0/0 (tie tol 1e-09), d_z 0.8299, bootstrap 95% CI [0.03937, 0.4927] (B=10000, seed 2026), Wilcoxon p=0.5 (Holm-adjusted 1, n used 2)
- `random_search_shared_start_vs_joint_bo`: n=2, mean diff 0.02196, median diff 0.02196, wins/losses/ties 1/1/0 (tie tol 1e-09), d_z 0.1181, bootstrap 95% CI [-0.1095, 0.1534] (B=10000, seed 2026), Wilcoxon p=1 (Holm-adjusted 1, n used 2)

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| benchmark_a | joint_bo | 1.8 | 0.071 | 0.0007627 | 6 | 0.12 | 8 | 0.022 |
| benchmark_a | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 0.0021 | 0.0021 |
| constrained_mixed_8d | alternating_bo | 14 | 0.073 | 0.001319 | 11 | 7.4 | 32 | 0.013 |
| constrained_mixed_8d | joint_bo | 7.1 | 0.078 | 0.001352 | 8.7 | 2.5 | 18 | 0.013 |
| constrained_mixed_8d | pairwise_bo | 7.5 | 0.073 | 0.001372 | 6.6 | 2.7 | 17 | 0.012 |
| constrained_mixed_8d | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 0.016 | 0.016 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m8b_r2_synthetic_demo/shared` (config, manifest, per-run records, summary)
- This report: `research_results/m8b_r2_synthetic_demo/shared/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m8b_r2_synthetic_demo/shared/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
