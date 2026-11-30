# Experiment report: m10_dw_power_independent

**Label:** M10 dwell+power 2N independent-start random search control; no radar claims

**Description:** M10 complete dwell+power (2N) comparative study - independent-start random search control; conditional numerical demonstration

## Scope and configuration

- Experiment id: `m10_dw_power_independent` (config fingerprint `b471c12a3597b129`)
- Benchmarks: `radar_dw_pw_n4`, `radar_dw_pw_n6`, `radar_dw_pw_n8`
- Algorithms: `random_search`
- Seeds: [0, 1, 2]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `4b015919a961`; torch 2.15.0+cu132, botorch 0.18.1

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

### radar_dw_pw_n4

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 3 | -7.991e+05 | -8.216e+05 | 4.337e+04 | 3.874e+04 | 2.713e+05 | simple_regret | 0.5555 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 3.1 |

### radar_dw_pw_n6

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 3 | -1.346e+06 | -1.306e+06 | 1.06e+05 | 1.002e+05 | 2.056e+05 | simple_regret | 0.8576 | closure 0.5: 3/3; closure 0.9: 2/3; closure 0.99: 0/3 | 0 | 5.2 |

### radar_dw_pw_n8

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 3 | -2.257e+06 | -2.328e+06 | 1.786e+05 | 1.679e+05 | 6.098e+05 | simple_regret | 0.4228 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 9.4 |

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| radar_dw_pw_n4 | random_search | n/a | n/a | n/a | n/a | n/a | 3.1 | 3.1 |
| radar_dw_pw_n6 | random_search | n/a | n/a | n/a | n/a | n/a | 5.2 | 5.2 |
| radar_dw_pw_n8 | random_search | n/a | n/a | n/a | n/a | n/a | 9.4 | 9.4 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m10_dw_power/radar_dw_power/independent` (config, manifest, per-run records, summary)
- This report: `research_results/m10_dw_power/radar_dw_power/independent/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m10_dw_power/radar_dw_power/independent/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
