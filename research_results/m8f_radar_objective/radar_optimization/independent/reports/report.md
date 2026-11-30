# Experiment report: m8f_radar_objective_independent

**Label:** M8F-M9 intended radar objective comparative study; conditional numerical demonstration; physical scanning chain INACTIVE; SNR0 synthetic-normalization-only; beta reproduction value; no radar performance claims

**Description:** M8F-M9 intended radar objective (Lu et al. Eq. (23)) on the corridor simulation; independent random-search control (default seeded-sampler mode); conditional numerical demonstration

## Scope and configuration

- Experiment id: `m8f_radar_objective_independent` (config fingerprint `d631f9457c0591a7`)
- Benchmarks: `radar_objective_n4`, `radar_objective_n6`, `radar_objective_n8`
- Algorithms: `random_search`
- Seeds: [0, 1, 2]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `7f802772404b`; torch 2.15.0+cu132, botorch 0.18.1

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

### radar_objective_n4

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 3 | -2.427e+05 | -2.433e+05 | 3.265e+04 | 3.264e+04 | 8.3e+04 | simple_regret | 0.6858 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 3.1 |

### radar_objective_n6

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 3 | -7.689e+05 | -7.684e+05 | 4.756e+04 | 4.756e+04 | 1.016e+05 | simple_regret | 0.7798 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 4.6 |

### radar_objective_n8

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 3 | -1.282e+06 | -1.287e+06 | 2.491e+04 | 2.443e+04 | 1.238e+05 | simple_regret | 0.674 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 6.5 |

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| radar_objective_n4 | random_search | n/a | n/a | n/a | n/a | n/a | 3.1 | 3.1 |
| radar_objective_n6 | random_search | n/a | n/a | n/a | n/a | n/a | 4.6 | 4.6 |
| radar_objective_n8 | random_search | n/a | n/a | n/a | n/a | n/a | 6.5 | 6.5 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m8f_radar_objective/radar_optimization/independent` (config, manifest, per-run records, summary)
- This report: `research_results/m8f_radar_objective/radar_optimization/independent/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m8f_radar_objective/radar_optimization/independent/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
