# Experiment report: example_dwell_only_joint_bo

**Label:** Temporary example simulation; dwell-only Joint BO; conditional numerical demonstration; physical scanning chain INACTIVE; no radar claims

**Description:** TEMPORARY EXAMPLE SIMULATION (not a research milestone): dwell-time-only Joint BO on the corridor radar objective for N=10 and N=15; N=4 is reused from the M8F-M9 registered records; conditional numerical demonstration

## Scope and configuration

- Experiment id: `example_dwell_only_joint_bo` (config fingerprint `7478926fc99ba475`)
- Benchmarks: `radar_objective_n10`, `radar_objective_n15`
- Algorithms: `joint_bo`
- Seeds: [0, 1, 2]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `48acba077f39`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|

## Algorithms

- `joint_bo` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)

## Run statuses (item 12: omissions are explicit)

| status | count |
|---|---|
| completed | 6 |


## Results (per benchmark x method)

### radar_objective_n10

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| joint_bo | 3 | -1.953e+06 | -1.953e+06 | 3.488e+04 | 3.488e+04 | 2.355e+05 | simple_regret | 0.5714 | closure 0.5: 3/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 63 |

### radar_objective_n15

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| joint_bo | 3 | -2.965e+06 | -2.96e+06 | 1.473e+04 | 1.414e+04 | 2.532e+05 | simple_regret | 0.4865 | closure 0.5: 2/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 93 |

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| radar_objective_n10 | joint_bo | 35 | 0.22 | 7.653 | 18 | 1.5 | 63 | 0.052 |
| radar_objective_n15 | joint_bo | 50 | 0.22 | 11.32 | 27 | 3.6 | 93 | 0.046 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/example_dwell_only_joint_bo/optimization` (config, manifest, per-run records, summary)
- This report: `research_results/example_dwell_only_joint_bo/optimization/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/example_dwell_only_joint_bo/optimization/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
