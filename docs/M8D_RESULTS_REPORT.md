# M8D — Corridor Integration Execution Report (2026-11-26)

Concise record of the executed M8D demonstration (entry point
`python -m radar_bo.applications.corridor`, committed optimization configs,
executed at published commit `df8088f`, tested implementation commit
`87029e3`). **Scope labels throughout: planar computer-based scenario
simulation; synthetic estimation integration; ABSTRACT resource-allocation
optimization. No physical sensing models are active and no result is radar
performance.**

## Scope distinctions (explicit, per instruction §12)

1. **Completed scenario simulation** — configurable N-UAV corridor generator
   over the EXISTING planar constant-velocity model (4-D states preserved).
   Corridor geometry uses PAPER-RECORDED provenance-register values
   (ground extent 750 m; ISD 500 m as the cross-track mapping; corridor
   altitudes 150/120 m recorded as metadata only). UAV speeds, duration,
   time step, corridor offset, position distribution and heading model are
   EXPLICITLY LABELED `proposed_scenario_setting` (require approval — no
   arbitrary values are presented as sourced). Executed: N = 5, 100 steps,
   dt = 1 s, seed 2026; per-UAV streams independently recorded.
2. **Completed synthetic numerical integration** — the EXISTING EKF with the
   EXISTING measurement-driven initialization policy (labeled proposed
   velocity prior; the approved finite-difference wiring remains pending),
   existing range/azimuth model and SNR-based noise model (approved SNR₀ = 1
   synthetic normalization, labeled). Executed over the same scenario:
   population mean position error 36.44 m (median 10.98 m), velocity error
   8.61 m/s (prior-driven; absolute error magnitudes are normalization-
   dependent because SNR₀ = 1 is a synthetic normalization, not a calibrated
   physical SNR — the labeling exists precisely for this reason). Ground
   truth isolated from the estimator.
3. **Completed abstract optimization demonstration** — 2N-dimensional
   abstract allocation (two labeled abstract variables per task), synthetic
   performance provider, abstract shared budget, non-uniform approved weight
   set {1, 3, 5} with the composition labeled as a DEMONSTRATION
   INSTANTIATION of the PROPOSED policy (DR-02: proposed_assumption). All
   five existing architectures executed through the existing runner;
   KKT water-filling reference (numerical_approximate, never a proven
   optimum).
4. **Outstanding physical-model research (NOT executed)** — the physical
   scanning chain (Eqs. (16)/(17)/(19)/(20)) remains INACTIVE: τ_beam and
   angular beam spacing are unsupplied and activation is a separate user
   decision (DR-06); no power-dependent sensing optimization was performed;
   no end-to-end physical radar resource-allocation model is claimed
   validated.

## Executed optimization results (3 seeds, budget 40 attempted per run)

45 completed search runs; 0 failed; stores valid; fairness verified; equal
budgets and comparison-group budget equivalence verified; all per-run
verifications passed (objective recomputation exact).

| population (dimension) | joint BO | alternating BO | pairwise BO | random search (both controls) | reference (KKT) |
|---|---|---|---|---|---|
| N=2 (4d) | 154.19 | **154.91** | 154.19 | 151.92 | 156.250 |
| N=4 (8d) | 268.39 | 272.99 | **273.13** | 259.37 | 275.385 |
| N=8 (16d) | 487.50 | **496.35** | 492.34 | 470.95 | 511.111 |

Mean final-objective closure to the reference: BO 0.954–0.992 (best: N=2
alternating 0.991, N=4 pairwise 0.992, N=8 alternating 0.971), random-search
controls 0.921–0.972. Findings are DESCRIPTIVE (n = 3 seeds; no significance
claims); budget 40 is a demonstration setting, not the DR-13 protocol budget;
the abstract results must not be interpreted as physical radar detection or
tracking performance.

Execution-time finding (recorded, corrected before publishing): the first
M8D optimization execution exposed a defect in the NEW KKT reference solver
(m1-then-m2 center concatenation vs per-task interleaved variable order) —
methods exceeded the reference. Fixed (`87029e3`) with a regression test
(independent KKT recomputation + random-sampling dominance check); all
optimization stores were re-executed fresh at the corrected commit.

## Runtime attribution (means, measured)

BO per run: 26.7–89.7 s, dominated by candidate generation and GP fitting;
random-search controls ≤ 0.1 s. Feasibility rejections recorded per run
(never objective evaluations); no failed objective evaluations occurred.

## Deliverable locations

- Scenario: `research_results/m8d_corridor_integration/corridor_scenario/`
  (scenario_result.json + trajectory figure).
- Estimation: `research_results/m8d_corridor_integration/corridor_estimation/`
  (estimation_result.json + trajectory/error figures).
- Optimization: `research_results/m8d_corridor_integration/corridor_optimization/`
  (shared + independent stores, demo_summary.json, 20 figures incl.
  convergence vs attempted/successful/wall evaluations, final-objective and
  reference-gap distributions, evaluation counts, constraint satisfaction,
  runtime distributions/decomposition, performance_vs_population.png).
- Configs: `configs/m8d_corridor_allocation_{shared,independent}.json`
  (+ CLI-configurable scenario overrides).
- Tests: `radar_bo/tests/test_m8d_corridor_integration.py` (22 focused tests).
- Regression evidence: `research_results/m8d_corridor_integration_test_report.json`
  (939/939 on tested commit `87029e3`).
