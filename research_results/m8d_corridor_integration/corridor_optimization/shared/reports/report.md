# Experiment report: m8d_corridor_allocation_shared

**Label:** M8D population-dependent ABSTRACT resource-allocation demonstration; synthetic performance provider; generic synthetic numerical results (no radar claims, no physical sensing)

**Description:** M8D population-dependent abstract corridor resource allocation (2N dimensions; tasks = corridor UAVs; mode=explicit_shared)

## Scope and configuration

- Experiment id: `m8d_corridor_allocation_shared` (config fingerprint `986603d01b778774`)
- Benchmarks: `corridor_allocation_n2`, `corridor_allocation_n4`, `corridor_allocation_n8`
- Algorithms: `joint_bo`, `alternating_bo`, `pairwise_bo`, `random_search_shared_start`, `reference`
- Seeds: [0, 1, 2]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `df8088fb00de`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|
| corridor_allocation_n2 | 4 | (see benchmark registry — versioned implementation) | (see benchmark registry) | 156.2 | numerical_approximate |
| corridor_allocation_n4 | 8 | (see benchmark registry — versioned implementation) | (see benchmark registry) | 275.4 | numerical_approximate |
| corridor_allocation_n8 | 16 | (see benchmark registry — versioned implementation) | (see benchmark registry) | 511.1 | numerical_approximate |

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

### corridor_allocation_n2

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 3 | 154.9 | 155.2 | 1.003 | 0.9668 | 1.342 | reference_gap | 0.8449 | closure 0.5: 3/3; closure 0.9: 1/3; closure 0.99: 0/3 | 0 | 28 |
| joint_bo | 3 | 154.2 | 154.3 | 0.26 | 0.2522 | 2.061 | reference_gap | 0.7649 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 28 |
| pairwise_bo | 3 | 154.2 | 153.7 | 0.8488 | 0.7444 | 2.065 | reference_gap | 0.762 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 26 |
| random_search_shared_start | 3 | 151.9 | 151.9 | 2.254 | 2.254 | 4.332 | reference_gap | 0.7951 | closure 0.5: 3/3; closure 0.9: 1/3; closure 0.99: 0/3 | 0 | 0.011 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=3, mean diff 0.7187, median diff 0.9525, wins/losses/ties 2/1/0 (tie tol 1e-09), d_z 0.5816, bootstrap 95% CI [-0.6172, 1.821] (B=10000, seed 2026), Wilcoxon p=0.5 (Holm-adjusted 1, n used 3)
- `pairwise_bo_vs_joint_bo`: n=3, mean diff -0.004319, median diff -0.1865, wins/losses/ties 1/2/0 (tie tol 1e-09), d_z -0.006248, bootstrap 95% CI [-0.5863, 0.7598] (B=10000, seed 2026), Wilcoxon p=1 (Holm-adjusted 1, n used 3)
- `random_search_shared_start_vs_joint_bo`: n=3, mean diff -2.272, median diff -1.963, wins/losses/ties 0/3/0 (tie tol 1e-09), d_z -0.9706, bootstrap 95% CI [-4.751, -0.1008] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)

### corridor_allocation_n4

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 3 | 273 | 272.8 | 0.6427 | 0.6213 | 2.399 | reference_gap | 0.863 | closure 0.5: 3/3; closure 0.9: 1/3; closure 0.99: 0/3 | 0 | 49 |
| joint_bo | 3 | 268.4 | 267.7 | 1.803 | 1.705 | 6.998 | reference_gap | 0.5981 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 49 |
| pairwise_bo | 3 | 273.1 | 272.9 | 0.975 | 0.9448 | 2.25 | reference_gap | 0.8452 | closure 0.5: 3/3; closure 0.9: 1/3; closure 0.99: 0/3 | 0 | 45 |
| random_search_shared_start | 3 | 259.4 | 260.2 | 4.675 | 4.617 | 16.02 | reference_gap | 0.6513 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 0.017 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=3, mean diff 4.599, median diff 5.087, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 3.954, bootstrap 95% CI [3.271, 5.438] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `pairwise_bo_vs_joint_bo`: n=3, mean diff 4.747, median diff 5.147, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 1.777, bootstrap 95% CI [1.898, 7.197] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `random_search_shared_start_vs_joint_bo`: n=3, mean diff -9.018, median diff -7.492, wins/losses/ties 0/3/0 (tie tol 1e-09), d_z -2.819, bootstrap 95% CI [-12.69, -6.869] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)

### corridor_allocation_n8

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alternating_bo | 3 | 496.4 | 496.5 | 4.669 | 4.667 | 14.76 | reference_gap | 0.7453 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 74 |
| joint_bo | 3 | 487.5 | 492.3 | 8.59 | 7.518 | 23.61 | reference_gap | 0.5912 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 77 |
| pairwise_bo | 3 | 492.3 | 494.4 | 5.178 | 4.851 | 18.77 | reference_gap | 0.6749 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 89 |
| random_search_shared_start | 3 | 471 | 473.1 | 4.269 | 3.854 | 40.16 | reference_gap | 0.4537 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 0.051 |

**Paired comparisons (seed-level pairing preserved; item 20-22):**

- `alternating_bo_vs_joint_bo`: n=3, mean diff 8.852, median diff 8.645, wins/losses/ties 2/1/0 (tie tol 1e-09), d_z 0.8882, bootstrap 95% CI [-1.01, 18.92] (B=10000, seed 2026), Wilcoxon p=0.5 (Holm-adjusted 0.75, n used 3)
- `pairwise_bo_vs_joint_bo`: n=3, mean diff 4.837, median diff 3.844, wins/losses/ties 3/0/0 (tie tol 1e-09), d_z 1.333, bootstrap 95% CI [1.81, 8.858] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)
- `random_search_shared_start_vs_joint_bo`: n=3, mean diff -16.55, median diff -18.56, wins/losses/ties 0/3/0 (tie tol 1e-09), d_z -3.795, bootstrap 95% CI [-19.55, -11.55] (B=10000, seed 2026), Wilcoxon p=0.25 (Holm-adjusted 0.75, n used 3)

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| corridor_allocation_n2 | alternating_bo | 7.7 | 0.19 | 0.002263 | 17 | 2.6 | 28 | 0.035 |
| corridor_allocation_n2 | joint_bo | 9 | 0.19 | 0.002167 | 17 | 1.4 | 28 | 0.038 |
| corridor_allocation_n2 | pairwise_bo | 7.8 | 0.19 | 0.002161 | 17 | 1.3 | 26 | 0.034 |
| corridor_allocation_n2 | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 0.011 | 0.011 |
| corridor_allocation_n4 | alternating_bo | 30 | 0.19 | 0.002238 | 17 | 1.5 | 49 | 0.032 |
| corridor_allocation_n4 | joint_bo | 27 | 0.2 | 0.002286 | 19 | 2.4 | 49 | 0.033 |
| corridor_allocation_n4 | pairwise_bo | 27 | 0.19 | 0.002226 | 16 | 1.2 | 45 | 0.032 |
| corridor_allocation_n4 | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 0.017 | 0.017 |
| corridor_allocation_n8 | alternating_bo | 51 | 0.22 | 0.002617 | 19 | 2.7 | 74 | 0.037 |
| corridor_allocation_n8 | joint_bo | 40 | 0.22 | 0.002749 | 31 | 6.8 | 77 | 0.037 |
| corridor_allocation_n8 | pairwise_bo | 71 | 0.23 | 0.002769 | 16 | 1.2 | 89 | 0.038 |
| corridor_allocation_n8 | random_search_shared_start | n/a | n/a | n/a | n/a | n/a | 0.051 | 0.051 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m8d_corridor_integration/corridor_optimization/shared` (config, manifest, per-run records, summary)
- This report: `research_results/m8d_corridor_integration/corridor_optimization/shared/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m8d_corridor_integration/corridor_optimization/shared/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
