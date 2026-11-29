# Experiment report: m8e_scalability_n16_shared

**Label:** M8E population-dependent ABSTRACT resource-allocation demonstration; synthetic performance provider; generic synthetic numerical results (no radar claims, no physical sensing)

**Description:** M8E scalability extension: abstract corridor allocation at population N=16 (dimension 32; explicit_shared)

## Scope and configuration

- Experiment id: `m8e_scalability_n16_shared` (config fingerprint `4961512dd8817097`)
- Benchmarks: `corridor_allocation_n16`
- Algorithms: `joint_bo`, `alternating_bo`, `pairwise_bo`, `random_search_shared_start`, `reference`
- Seeds: [0, 1, 2]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `e69738aa6a20`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|
| corridor_allocation_n16 | 32 | (see benchmark registry — versioned implementation) | (see benchmark registry) | 983.7 | numerical_approximate |

## Algorithms

- `joint_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `alternating_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `pairwise_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `random_search_shared_start` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `reference` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)

## Run statuses (item 12: omissions are explicit)

| status | count |
|---|---|
| completed | 13 |


## Results (per benchmark x method)

### corridor_allocation_n16

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 3 | 918.8 | 911.6 | 20.15 | 19.18 | 64.95 | reference_gap | 0.4068 | closure 0.5: 1/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 79 |
| joint_bo | 3 | 889.3 | 889.4 | 1.912 | 1.91 | 94.47 | reference_gap | 0.1402 | closure 0.5: 0/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 1.7e+02 |
| pairwise_bo | 3 | 897.8 | 899.6 | 15.64 | 15.56 | 85.89 | reference_gap | 0.2163 | closure 0.5: 0/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 70 |
| random_search_shared_start | 3 | 885.1 | 887 | 4.06 | 3.705 | 98.62 | reference_gap | 0.1592 | closure 0.5: 0/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 0.29 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=3, mean diff 29.52, median diff 20.51, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 1.362, bootstrap 95% CI [13.81, 54.23] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `pairwise_bo_vs_joint_bo`: n=3, mean diff 8.578, median diff 10.28, wins/losses/ties 2/1/0 (tie tol 1e-09), d_z 0.4894, bootstrap 95% CI [-9.739, 25.19] (B=10000, seed 2026), Wilcoxon p=0.5 (Holm-adjusted 0.75, n used 3)
- `random_search_shared_start_vs_joint_bo`: n=3, mean diff -4.15, median diff -3.258, wins/losses/ties 0/3/0 (tie tol 1e-09), d_z -0.944, bootstrap 95% CI [-8.924, -0.2677] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| corridor_allocation_n16 | alternating_bo | 56 | 0.27 | 0.002355 | 18 | 4.5 | 79 | 0.03 |
| corridor_allocation_n16 | joint_bo | 37 | 0.31 | 0.002407 | 1.1e+02 | 28 | 1.7e+02 | 0.038 |
| corridor_allocation_n16 | pairwise_bo | 58 | 0.31 | 0.002389 | 11 | 0.77 | 70 | 0.032 |
| corridor_allocation_n16 | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 0.29 | 0.29 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m8e_scalability/corridor_optimization/shared` (config, manifest, per-run records, summary)
- This report: `research_results/m8e_scalability/corridor_optimization/shared/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m8e_scalability/corridor_optimization/shared/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
