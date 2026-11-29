# Experiment report: m8b_r2_demo_independent

**Label:** generic synthetic numerical demonstration; no radar claims

**Description:** M8B-R2 executable synthetic demonstration: independent random-search control in the default seeded-sampler mode (plain random_search ignores initial designs by identity)

## Scope and configuration

- Experiment id: `m8b_r2_demo_independent` (config fingerprint `f637862564e0f06a`)
- Benchmarks: `benchmark_a`, `constrained_mixed_8d`
- Algorithms: `random_search`
- Seeds: [0, 1]
- Total objective-evaluation budget per run: 20 (ATTEMPTED evaluations; never per block)
- Initial design: 5 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `35a3f9366d02`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|

## Algorithms

- `random_search` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)

## Run statuses (item 12: omissions are explicit)

| status | count |
|---|---|
| completed | 4 |


## Results (per benchmark x method)

### benchmark_a

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 2 | 4.234 | 4.234 | 4.123 | 2.916 | 5.766 | simple_regret | 0.8666 | closure 0.5: 2/2; closure 0.9: 1/2; closure 0.99: 0/2 | 0 | 0.0021 |

### constrained_mixed_8d

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 2 | 38.17 | 38.17 | 0.7038 | 0.4976 | 1.365 | reference_gap | 0.7827 | closure 0.5: 2/2; closure 0.9: 0/2; closure 0.99: 0/2 | 0 | 0.019 |

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| benchmark_a | random_search | n/a | n/a | n/a | n/a | n/a | 0.0021 | 0.0021 |
| constrained_mixed_8d | random_search | n/a | n/a | n/a | n/a | n/a | 0.019 | 0.019 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m8b_r2_synthetic_demo/independent` (config, manifest, per-run records, summary)
- This report: `research_results/m8b_r2_synthetic_demo/independent/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m8b_r2_synthetic_demo/independent/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
