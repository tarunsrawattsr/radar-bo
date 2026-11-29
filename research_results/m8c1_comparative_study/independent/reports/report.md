# Experiment report: m8c1_comparative_independent

**Label:** generic synthetic numerical experiment; no radar claims

**Description:** M8C-1 comparative numerical study: independent random-search control in the default seeded-sampler mode (plain random_search has no initial phase by identity)

## Scope and configuration

- Experiment id: `m8c1_comparative_independent` (config fingerprint `e9f0b6cd6515c43b`)
- Benchmarks: `benchmark_a`, `benchmark_b`, `separable_4d`, `coupled_4d`, `constrained_mixed_8d`
- Algorithms: `random_search`
- Seeds: [0, 1, 2, 3, 4]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `c49e047361e7`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|

## Algorithms

- `random_search` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)

## Run statuses (item 12: omissions are explicit)

| status | count |
|---|---|
| completed | 25 |


## Results (per benchmark x method)

### benchmark_a

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 5 | 8.612 | 9.338 | 1.383 | 2.171 | 1.388 | simple_regret | 0.9809 | closure 0.5: 5/5; closure 0.9: 5/5; closure 0.99: 2/5 | 0 | 0.0041 |

### benchmark_b

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 5 | 9.78 | 9.224 | 1.005 | 1.832 | 1.22 | simple_regret | 0.7681 | closure 0.5: 4/5; closure 0.9: 2/5; closure 0.99: 0/5 | 0 | 0.007 |

### constrained_mixed_8d

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 5 | 38.37 | 38.54 | 0.5084 | 0.635 | 1.164 | reference_gap | 0.7605 | closure 0.5: 5/5; closure 0.9: 0/5; closure 0.99: 0/5 | 0 | 0.029 |

### coupled_4d

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 5 | 3.979 | 4.176 | 7.712 | 5.494 | 16.02 | simple_regret | 0.8336 | closure 0.5: 5/5; closure 0.9: 0/5; closure 0.99: 0/5 | 0 | 0.0043 |

### separable_4d

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 5 | 29.68 | 32.69 | 5.32 | 3.975 | 10.32 | simple_regret | 0.8401 | closure 0.5: 5/5; closure 0.9: 0/5; closure 0.99: 0/5 | 0 | 0.0045 |

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| benchmark_a | random_search | n/a | n/a | n/a | n/a | n/a | 0.0041 | 0.0041 |
| benchmark_b | random_search | n/a | n/a | n/a | n/a | n/a | 0.007 | 0.007 |
| constrained_mixed_8d | random_search | n/a | n/a | n/a | n/a | n/a | 0.029 | 0.029 |
| coupled_4d | random_search | n/a | n/a | n/a | n/a | n/a | 0.0043 | 0.0043 |
| separable_4d | random_search | n/a | n/a | n/a | n/a | n/a | 0.0045 | 0.0045 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m8c1_comparative_study/independent` (config, manifest, per-run records, summary)
- This report: `research_results/m8c1_comparative_study/independent/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m8c1_comparative_study/independent/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
