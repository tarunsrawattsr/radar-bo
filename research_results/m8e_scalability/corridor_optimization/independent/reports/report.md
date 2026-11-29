# Experiment report: m8e_scalability_n16_independent

**Label:** M8E population-dependent ABSTRACT resource-allocation demonstration; synthetic performance provider; generic synthetic numerical results (no radar claims, no physical sensing)

**Description:** M8E scalability extension: independent random-search control at population N=16 (dimension 32; default seeded-sampler mode)

## Scope and configuration

- Experiment id: `m8e_scalability_n16_independent` (config fingerprint `de484cfc3b868170`)
- Benchmarks: `corridor_allocation_n16`
- Algorithms: `random_search`
- Seeds: [0, 1, 2]
- Total objective-evaluation budget per run: 40 (ATTEMPTED evaluations; never per block)
- Initial design: 8 (shared across methods per seed; verified from stored records: PASS)
- Candidate pool: 500 per acquisition step
- GP: single_task_gp / matern_5_2 (nu 2.5) / float64 CPU / inferred noise
- Source commit: `e69738aa6a20`; torch 2.15.0+cu132, botorch 0.18.1

## Benchmark definitions and reference solutions

| benchmark | dim | definition | constraints | reference | verification |
|---|---|---|---|---|---|

## Algorithms

- `random_search` — registered in `algorithm_registry` (version recorded per run; existing M5/M6 implementations, no duplication)

## Run statuses (item 12: omissions are explicit)

| status | count |
|---|---|
| completed | 3 |


## Results (per benchmark x method)

### corridor_allocation_n16

| method | n | final mean | final median | final stdev | IQR | gap mean | gap label | closure mean | threshold summary | failures/run | wall mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_search | 3 | 885.1 | 887 | 4.06 | 3.705 | 98.62 | reference_gap | 0.1592 | closure 0.5: 0/3; closure 0.9: 0/3; closure 0.99: 0/3 | 0 | 0.3 |

## Runtime analysis (item 23: partial attribution, unattributed reported)

| benchmark | method | GP fit s | acquisition s | objective s | candidate gen s | feasibility s | wall s | unattributed s |
|---|---|---|---|---|---|---|---|---|
| corridor_allocation_n16 | random_search | n/a | n/a | n/a | n/a | n/a | 0.3 | 0.3 |

Component timers are disjoint by construction; their sum is a PARTIAL attribution. The unattributed remainder (tensor conversion, dataset insertion, incumbent tracking, GP training-tensor preparation, diagnostics, serialization) is reported and NOT claimed to be identified (item 23).

## Limitations

- Descriptive statistics over a small seed sample; uncertainty intervals from bootstrap are NOT evidence of universal superiority (item 21).
- Threshold metrics depend on the frozen threshold definitions in the configuration (item 18).
- Archived pre-M7 records lack per-iteration attempted-evaluation/wall timestamps; attempted-axis and wall-clock convergence are exact only for M7 runner records (item 17).
- Reference gaps on numerical_approximate references are NOT proven optimality regret; values exceeding such references are retained and investigated (item 15).

## Evidence files

- Experiment store: `research_results/m8e_scalability/corridor_optimization/independent` (config, manifest, per-run records, summary)
- This report: `research_results/m8e_scalability/corridor_optimization/independent/reports/report.md` (regenerable from stored data only)
- Figures: `research_results/m8e_scalability/corridor_optimization/independent/figures` (if generated)
- Durable tracked archives: `research_results/` (checksum manifest `ARCHIVE_CHECKSUMS.json`)
