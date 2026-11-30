# Scientific Readiness Summary (2026-11-26, M8D-R1 audit)

Classifies every component of the repository into the six required
categories. **The existence of implementation files is not evidence of
scientific or physical validation** — validation categories below refer only
to recorded synthetic numerical evidence.

## 1. Implemented and synthetically validated components

(generic synthetic numerical evidence exists; no physical validation claimed)

- Planar constant-velocity motion model + linear KF/EKF (Eqs. 1–15): unit +
  integration suites; exact kinematic progression identity verified on all
  recorded corridor histories (M8E tests); measurement-driven initialization
  of position/velocity; synthetic-only observation stack.
- Generic BO engine: dataset, Matérn-5/2 GP surrogate, acquisition, candidate
  pools, stopping; joint / alternating / pairwise block architectures;
  explicit-shared initial-design interface with persisted SHA-256-fingerprint
  designs; checkpointed runner with record validation, resume adoption and
  failure/retry separation.
- Benchmarks + references: synthetic A/B/C (analytic/exact references),
  4/8/16-D families, constrained mixed-integer 8-D; KKT water-filling
  reference for the abstract allocation family (variable-order defect found
  in execution and fixed with an independent-computation test).
- Statistics/figures: per-method descriptions, paired comparisons
  (bootstrap/Wilcoxon/Holm), runtime decomposition, n-labeled figures — all
  reproducible from persisted records.
- Executable workflows: M8B-R2 demo (16 completed search runs = 12 shared +
  4 independent, plus 2 reference records and 2 skips — corrected split per
  M8D-R1-F), M8C-1 comparative study (105-run evidence re-verified in
  M8D-R1), M8D corridor integration (45 runs), M8E snapshot-linked provider +
  N=16 scalability (15 runs; M8E executed under a separate explicit
  instruction whose authorization act is conversation-derived — not
  independently verifiable from the repository).

## 2. Implemented components with unverified integration

- Physical-model interfaces that exist but have never executed end-to-end:
  scanning-metric Γ path (implemented + synthetic provider labeled) awaits
  the physical chain; Shnidman-detector consistency path is NOT implemented
  (inputs only).
- Snapshot-linked provider mapping (M8E): implemented and integration-tested;
  the MAPPING itself is a labeled demonstration choice (not validated as
  task-relevant).
- Corridor estimation chain: executed synthetically (N=5, 100 steps), but
  error magnitudes are normalization-dependent under SNR₀=1; no estimator
  tuning battery (NEES) run — DR-04 battery pending.

## 3. Available configurations (no validation claim implied)

- `configs/synthetic_demo_shared.json`, `configs/synthetic_demo_independent.json` (M8B-R2 demo; the M8C-1 backward-compatibility test executes the shared one), `configs/m8c1_comparative_{shared,independent}.json`,
  `configs/m8d_corridor_allocation_{shared,independent}.json`,
  `configs/m8e_scalability_n16_{shared,independent}.json` — each executed at
  a recorded tested commit; configurations are available evidence, not
  validation.

## 4. Proposed methodologies (nothing adopted)

- DR-02 per-task utility-weight composition (M8D uses a labeled demonstration
  instantiation); DR-03 estimator-side finite-difference initialization
  wiring; DR-07 β normalization plan; DR-09 3-D tracking extension; DR-10
  additional scanning-metric definitions; DR-11 deterministic direct-search
  control; DR-12 shared-start RS as a standard arm (implemented, adoption
  decision open); DR-13 budget VALUE selection per the resolved protocol.

## 5. Scientifically unresolved quantities and decisions

- `scanning.beam_angular_spacing`, `scanning.beam_duration_s` (τ_beam) —
  UNSUPPLIED; block the physical chain (DR-06).
- Physical reference SNR₀ (DR-01); direct Schöpe 2021 source verification.
- `resource.task_utility_weights` composition; `optimization.evaluation_budget`
  value; `tracking.measurement_driven_initial_velocity` wiring.
- DR-04 initialization-covariance adoption (candidate, not auto-adopted).
- DR-15 scope gate: physical-model application requires DR-06 activation +
  explicit user approval.

## 6. Components outside the authorized scope

- Physical radar scanning/sensing activation; detector performance validation;
  any application-specific optimization for the physical corridor scenario;
  physical interpretation of abstract results; any claim that abstract
  optimization results demonstrate physical radar scanning or tracking
  improvements. All remain outside scope absent DR-06 activation and the
  DR-15 gate.

## M8D deliverable inventory (verified, not modified)

`radar_bo/applications/corridor/` (scenario, estimation, allocation,
registry, plots, simulation, snapshot_provider), committed corridor/scalability
configs, `research_results/m8d_corridor_integration/` (45 runs, 20 figures,
scenario/estimation artifact sets), `research_results/m8e_scalability/`
(15 runs, combined population-scaling figures), results reports
(`docs/M8D_RESULTS_REPORT.md`, `docs/M8E_RESULTS_REPORT.md`), focused test
suites (22 M8D + 12 M8E). Documented claims: scenario simulation,
synthetic estimation integration, ABSTRACT allocation optimization — with the
explicit scope distinctions preserved verbatim in those reports.
