# Experiment report: m10_dw_power_baseline_dwell_only

**Label:** M10 dwell-only architectural baseline (existing M8F optimization as a separately identified arm); no radar claims

**Description:** M10 SEPARATELY IDENTIFIED dwell-only baseline (P~ = 1 slice of the same objective; N-dimensional subspace; not part of the equal-dimension comparison group); conditional numerical demonstration

## Scope and configuration

- Experiment id: `m10_dw_power_baseline_dwell_only` (config fingerprint `42507db95f638473`)
- Benchmarks: `radar_objective_n4`, `radar_objective_n6`, `radar_objective_n8`
- Algorithms: `joint_bo`, `reference`
- Seeds: [0, 1, 2]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `9e91f13ef0d7`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|
| radar_objective_n4 | 4 | (see benchmark registry — versioned implementation) | (see benchmark registry) | -1.597e+05 | enumeration_exact |
| radar_objective_n6 | 6 | (see benchmark registry — versioned implementation) | (see benchmark registry) | -6.674e+05 | enumeration_exact |
| radar_objective_n8 | 8 | (see benchmark registry — versioned implementation) | (see benchmark registry) | -1.158e+06 | enumeration_exact |

## Algorithms

- `joint_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)
- `reference` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)

## Run statuses (item 12: omissions are explicit)

| status | count |
|---|---|
| completed | 12 |


## Results (per benchmark x method)

### radar_objective_n4

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| joint_bo | 3 | -1.848e+05 | -1.723e+05 | 2.161e+04 | 1.874e+04 | 2.51e+04 | simple_regret | 0.7921 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 30 |

### radar_objective_n6

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| joint_bo | 3 | -7.318e+05 | -7.397e+05 | 3.435e+04 | 3.366e+04 | 6.442e+04 | simple_regret | 0.7085 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 42 |

### radar_objective_n8

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| joint_bo | 3 | -1.217e+06 | -1.215e+06 | 1.688e+04 | 1.677e+04 | 5.916e+04 | simple_regret | 0.6995 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 2.4e+02 |

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| radar_objective_n4 | joint_bo | 7.1 | 0.19 | 3.264 | 18 | 1.1 | 30 | 0.037 |
| radar_objective_n6 | joint_bo | 9.6 | 0.2 | 4.708 | 22 | 5.5 | 42 | 0.037 |
| radar_objective_n8 | joint_bo | 23 | 0.2 | 6.254 | 1.2e+02 | 93 | 2.4e+02 | 0.039 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m10_dw_power/radar_dw_power/baseline_dwell_only` (config, manifest, per-run records, summary)
- This report: `research_results/m10_dw_power/radar_dw_power/baseline_dwell_only/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m10_dw_power/radar_dw_power/baseline_dwell_only/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
