# Experiment report: m8d_corridor_allocation_independent

**Label:** M8D population-dependent ABSTRACT resource-allocation demonstration; synthetic performance provider; generic synthetic numerical results (no radar claims, no physical sensing)

**Description:** M8D population-dependent abstract corridor resource allocation (independent random-search control; mode=seeded_sampler)

## Scope and configuration

- Experiment id: `m8d_corridor_allocation_independent` (config fingerprint `a84691643b550c15`)
- Benchmarks: `corridor_allocation_n2`, `corridor_allocation_n4`, `corridor_allocation_n8`
- Algorithms: `random_search`
- Seeds: [0, 1, 2]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `df8088fb00de`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|

## Algorithms

- `random_search` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)

## Run statuses (item 12: omissions are explicit)

| status | count |
|---|---|
| completed | 9 |


## Results (per benchmark x method)

### corridor_allocation_n2

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 3 | 151.9 | 151.9 | 2.254 | 2.254 | 4.332 | reference_gap | 0.7951 | closure 0.5: 3/3; closure 0.9: 1/3; closure 0.99: 0/3 | 0 | 0.011 |

### corridor_allocation_n4

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 3 | 259.4 | 260.2 | 4.675 | 4.617 | 16.02 | reference_gap | 0.6513 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 0.017 |

### corridor_allocation_n8

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 3 | 471 | 473.1 | 4.269 | 3.854 | 40.16 | reference_gap | 0.4537 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 0.05 |

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| corridor_allocation_n2 | random_search | n/a | n/a | n/a | n/a | n/a | 0.011 | 0.011 |
| corridor_allocation_n4 | random_search | n/a | n/a | n/a | n/a | n/a | 0.017 | 0.017 |
| corridor_allocation_n8 | random_search | n/a | n/a | n/a | n/a | n/a | 0.05 | 0.05 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m8d_corridor_integration/corridor_optimization/independent` (config, manifest, per-run records, summary)
- This report: `research_results/m8d_corridor_integration/corridor_optimization/independent/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m8d_corridor_integration/corridor_optimization/independent/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
