# M8E — Integration Verification Results (2026-11-26)

Verification-scope milestone executed on top of the accepted M8D state.
**Scope: integration verification + abstract/synthetic numerical evaluation.
No physical sensing models are active; abstract optimization results do NOT
demonstrate physical radar scanning or tracking improvements.**

## Verification outcomes (sections 2–3)

- **Corridor environment: VERIFIED, no implementation defect found.** The one
  previously-untested property — correct simulation-state progression — is now
  pinned by the exact constant-velocity kinematic identity
  `Δx = dt·(v_x + Δv_x/2)` per axis (acceleration cancels), verified on EVERY
  recorded step of every simulated UAV at 1e-12; deterministic propagation
  matches `F@x` exactly; timestamps monotone; duration → exact step counts;
  persisted scenario/estimation histories complete and aligned. All other §2
  properties were already covered by the M8D test suite (population/geometry
  configurability, seed reproducibility, truth/estimate separation,
  measurement-driven initialization, persistence).
- **End-to-end integration: VERIFIED via the new snapshot-linked provider**
  (`snapshot_provider.py`): utility centers derived from ONE recorded corridor
  snapshot by a labeled deterministic mapping (demonstration choice, not a
  physical model); snapshot CONSISTENCY verified across problem instances,
  evaluations and methods; registry→runner integration end-to-end (stored
  objectives recompute exactly against the same snapshot-derived problem;
  BO results do not exceed the computed KKT reference); reproducible from the
  persisted scenario file. The M8D default provider remains
  snapshot-independent by design (unchanged; its results remain valid).
- **One confirmed implementation defect found and fixed (tested commit
  `56a904c`):** the candidate generator's attempt cap (num_candidates × 50)
  blocked the authorized N=16 execution (only 3 feasible design points in 400
  attempts at ~0.7% box-feasibility). The raised headroom (×1000) is provably
  output-identical for every previously-succeeding generation (deterministic
  stream prefix; cap only truncates when reached); pools at N=16 are now fully
  delivered (16,008/16,008 requested for the inspected run). The intrinsic
  √N-shrinkage of the feasible fraction is documented as a limitation; much
  larger populations would need problem reparameterization (a research
  decision, not applied — comparability with the accepted M8D family
  preserved).

## Population scaling (sections 5–6; N=2/4/8 reused from M8D, N=16 executed new)

15 new completed search runs at N=16 (dimension 32; budget 40 attempted;
seeds 0–2); all stores valid; all per-run verifications passed; equal budgets
and comparison-group equivalence verified; 0 failed runs. Combined means
(n=3 seeds per cell; DESCRIPTIVE only):

| N (dim) | joint BO | alternating BO | pairwise BO | RS controls | reference (KKT) | mean runtime joint / alt / RS |
|---|---|---|---|---|---|---|
| 2 (4) | 154.19 | 154.91 | 154.19 | 151.92 | 156.25 | 27.7 / 27.6 / 0.01 s |
| 4 (8) | 268.39 | 272.99 | 273.13 | 259.37 | 275.39 | 48.8 / 48.9 / 0.02 s |
| 8 (16) | 487.50 | 496.35 | 492.34 | 470.95 | 511.11 | 77.4 / 73.5 / 0.05 s |
| 16 (32) | 889.26 | **918.78** | 897.84 | 885.11 | 983.73 | 171.1 / 78.9 / 0.30 s |

Findings (descriptive, these benchmarks/budget/seeds only): objective closure
degrades with dimension at fixed budget (BO closure ≈0.99 at N=2 → ≈0.90–0.93
at N=16; RS 0.97 → 0.90); block architectures scale better than joint BO at
larger N; joint-BO runtime grows super-linearly from N=8 to N=16 (171 s) while
alternating/pairwise stay ≈70–90 s; random-search controls remain ≈0.3 s.
All abstract allocation feasibility results: every stored observation feasible
(recomputed); infeasible candidates rejected before evaluation and counted
separately (never objective evaluations).

## Generated figures (all reproducible from persisted records)

`research_results/m8e_scalability/corridor_optimization/figures/`:
convergence vs attempted/successful/wall evaluations (n16), final-objective
and reference-gap distributions, evaluation counts, constraint satisfaction,
runtime distributions/decomposition, `performance_vs_population.png` and
`runtime_vs_population.png` spanning N=2→16 (assembled from the persisted M8D
+ M8E summaries; assembly recorded in `population_scaling_table.json`).
Trajectory/estimation figures from the M8D demonstration remain the
environment-verification artifacts (`research_results/m8d_corridor_integration/`).

## Reproduction commands

```bash
.venv/bin/python -m radar_bo.applications.corridor --population-sizes 16 \
    --optimization-config configs/m8e_scalability_n16_shared.json \
    configs/m8e_scalability_n16_independent.json \
    --output-dir research_results/m8e_scalability --skip-scenario --skip-estimation
.venv/bin/python -m pytest radar_bo/tests/test_m8e_integration_verification.py -q
```

## Limitations

n = 3 seeds per cell (descriptive; no significance claims); budget 40 is a
demonstration setting (DR-13 protocol value still pending); KKT references are
numerical_approximate (computed, not proven optima); the snapshot-linked
provider mapping is a labeled demonstration choice; the physical scanning
chain remains INACTIVE (see `docs/M8E_DEPENDENCY_REGISTER.md` for the
outstanding scientific dependencies and the three required distinctions:
electrical phase delay vs angular beam spacing; synthetic vs calibrated SNR;
approved detector inputs vs independently validated detector performance).
