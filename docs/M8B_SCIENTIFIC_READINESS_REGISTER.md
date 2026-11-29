# M8B-R1 Scientific Readiness Register (2026-11-26)

_Authorized by the "M8B-R1 — Scientific Readiness and Integration Preflight"
instruction (accepted baseline `6b353947a273c9da28d038db3d8f8b2860292998`).
Readiness classifications (fixed vocabulary, per instruction §6):
**IMPLEMENTED AND SYNTHETICALLY VALIDATED** (ISV) — code exists and passes the
generic synthetic test/validation suites; **IMPLEMENTED BUT INTEGRATION UNVERIFIED**
(IIU) — exists but a composed-workflow validation is added only by M8B-R1;
**CONFIGURATION AVAILABLE** (CA) — validated configuration objects/profiles exist,
nothing executes them scientifically yet; **PROPOSED METHODOLOGY** (PM) — documented
proposal awaiting explicit approval/confirmation; **SCIENTIFICALLY UNRESOLVED**
(SU) — required value/decision does not exist and is not invented;
**OUTSIDE AUTHORIZED SCOPE** (OAS) — explicitly not part of the authorized work.

**No component is classified PHYSICALLY VALIDATED: no physical radar model is
activated anywhere in this repository, and unit tests or configuration validation
never establish physical validity (instruction §6).** Parameter availability is NOT
equated with scientific validity. "Synthetic" below always means the labeled
generic synthetic numerical setting — never operational detection/tracking
performance._

Baseline documents reviewed (treated as accepted): `M8B_PARAMETER_RESOLUTION_REPORT.md`,
`M8B_VERIFICATION_AUDIT.md`, `M8B_DECISION_REGISTER.md`, `M8B_DECISION_SUMMARY.md`,
`PARAMETER_RESOLUTION_REGISTER.md`, `MATHEMATICAL_MODEL_SPECIFICATION.md`,
`ASSUMPTIONS_AND_LIMITATIONS.md` (incl. §16–§17 limitations), `APPLICATION_VALIDATION_PLAN.md`.

## 1. Component register

| # | Component | Implementation status | Configuration status | Source verification | Approval status | Validation evidence | Remaining limitations | Dependencies | Readiness |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Configuration layer — paper-reference profiles (`ScanningConfig`, `TrackingConfig`, `ResourceConfig`, `EnvironmentConfig`, `OptimizationConfig`, `SimulationConfig`) | Complete (validated-reconstruction assignment, exact-constant validators, atomic cross-field rejection) | `X()` constructors = original paper-reference state (unresolved fields `None`) | n/a (our own schema; paper facts separately registered) | Not applicable (no numerical invention) | 86+ config tests; M8A-R1 corrections suite; M8B-R1 audit battery (7/7 PASS) | None known; new fields default to `None` | pydantic | **ISV** |
| 2 | Provenance register (`config/provenance.py` + canonical generator + `provenance_register.json`) | Complete (113 entries / 5 value-None; per-source STATUS taxonomy) | Snapshot regenerated from code; verified equal | Per-entry `reference` fields; five workspace PDFs fully inspected; four external papers bibliographic-only (recorded) | Every approved entry cites its instruction line; two audit reclassifications applied (assignment policy + record = `proposed_assumption`) | `test_provenance.py` (snapshot equality, unresolved listing, require_resolved boundary) | External-paper facts remain subject to direct source verification (retained limitation) | — | **ISV** |
| 3 | M8A-R1-P proposed research profile (`ProposedResearchProfile`) | Complete (frozen; approval-provenance discipline; `experimental_variant`) | User-approved baseline 3.5 GHz / [0.004, 0.007] m² / 273 K; wavelength derived | Instruction record (M8A-R1-P) cited per field | Explicit user approval (M8A-R1-P instruction; instruction authentication itself a retained review limitation) | `test_m8a_r1p_parameter_update.py` (baseline immutability, variation discipline) | Not exercised by any scientific experiment yet (configuration only) | ScanningConfig constants | **CA** |
| 4 | M8B parameter profile (`M8BParameterProfile`) | Complete (frozen; programmatic conversions; `to_*_config` appliers) | Approved scanning/tracking/resource values applied; SNR₀/covariance candidates labeled | Instruction record (M8B) + workspace-PDF context; candidates bibliographic-only | Explicit user/supervisor approvals (instruction §1/§5); SNR₀ + covariance = literature-supported candidates; assignment policy = proposed (NOT approved) | `test_m8b_parameter_resolution.py` (45 tests); M8B-R1 audit battery | Configuration only — no experiment uses these values; detector-consistency check assesses, does not validate | Configs 1–3 | **CA** |
| 5 | Synthetic environment (motion model, target states — `environment/`) | Complete (planar CV model, Eq. (1)–(2)) | `EnvironmentConfig` | Lu ICC 2024 Eqs. (1)–(2) (workspace PDF-verified) | Paper-reported equations; synthetic scenarios labeled | `test_motion_model.py`, `test_state_representation.py`, M3 validation | Synthetic only; no physical target model | numpy | **ISV** |
| 6 | Observation provider (range/azimuth measurement + inverse-SNR noise — `radar/measurement_model.py`, `measurement_noise.py`) | Complete (Eqs. (4), (6)) | `TrackingConfig` (σ²₀/SNR₀ semantics) | Lu Eqs. (4)–(6) PDF-verified; Eq. (6) division semantics accepted | Paper semantics; SNR₀ chain = synthetic normalization (approved candidate; mandatory labeling) | `test_measurement_model.py`, `test_measurement_noise.py`, M3 | Requires SNR₀ for absolute noise: approved synthetic value only — physical SNR₀ unresolved | 5, 12 | **ISV** (synthetic chains), SNR₀ normalization = **CA** |
| 7 | State estimation (EKF + initialization policies — `radar/extended_kalman_filter.py`, `initialization.py`) | Complete (Eqs. (7)–(14); paper/Joseph options; truth-inaccessible init) | `TrackingConfig` policies | Lu Eqs. (7)–(14) PDF-verified; extended-paper initialization = approved methodology (candidate covariance, not auto-adopted) | Initialization methodology approved (M8B §2); policy field = paper default | `test_ekf.py`, `test_initialization.py`, M3 synthetic validation | Finite-difference estimator path not yet wired into an operational experiment (approved methodology, pending wiring) | 5, 6 | **ISV** (diagnostic + measurement-driven policies); wiring = **PM** |
| 8 | Scanning abstraction — paper metric Γ = S_max/S₀ + SYNTHETIC provider (`radar/scanning_model.py`) | Complete (Eq. (21) metric; labeled synthetic linear provider) | Paper Γ: S₀ approved (0.1 km²); SYNTHETIC provider: labeled constants | Lu Eqs. (16)–(21) PDF-verified (symbols); provider constants = experimental settings | S₀ user-approved; provider synthetic (no approval needed, labeled) | `test_scanning_interface.py`, M4 | Eqs. (16)/(19)/(20) physical chain BLOCKED (τ_beam + angular beam spacing unsupplied) | 1 | metric **ISV**; provider **ISV** (synthetic); physical chain **SU** |
| 9 | Objective + constraints + allocation + resource accounting (`optimization/objective.py`, `constraints.py`, `allocation.py`, `resource_accounting.py`) | Complete (Eq. (23) aggregation; feasibility; Eq. (24) convention; budget accounting) | `ResourceConfig` (weights per approved set/policy at composition) | Lu Eqs. (22)–(24) PDF-verified | Paper equations; uniform-retirement policy documented | `test_objective_evaluator.py`, `test_constraints.py`, `test_allocation.py`, `test_resource_accounting.py`, `test_accounting_identities.py` | Per-task weight lists composed at scenario time; β = 1e6 reproduction-only | 1, 3, 8 | **ISV** |
| 10 | BO engine (BoTorch SingleTaskGP, Matérn-5/2, LogEI, candidate generation, dataset) | Complete | `OptimizationConfig` (Nc=500, Benzaghta settings) | Kernel/acquisition settings paper-reported (Benzaghta); engine = ours | Settings paper-sourced; engine ours | `test_surrogate_acquisition.py`, `test_candidates.py`, `test_dataset_conversions.py`, M5 | Budget value pending protocol (not needed for generic runs) | botorch/gpytorch | **ISV** |
| 11 | Optimization architectures (joint / alternating / pair-wise BO; independent RS; shared-start RS) | Complete (one engine; block/scheduling layer; shared-design mode) | Registry-configured; explicit_shared authoritative designs | Ours (methodology) | M6/M7/M8A decisions preserved; no new algorithms in M8B-R1 | M6/M7 archives (220 full + 32 pilot runs); `test_block_bo.py`, `test_reference_solvers_random_search.py`, `test_shared_initial_design.py` | Results are synthetic-only; never operational claims | 10 | **ISV** |
| 12 | Experiment framework (runner, manifest, registries, checkpointing, design store, record validation) | Complete (atomic records; consolidated validation boundary; audit counter) | `ExperimentConfig` | Ours | M7/M8A decisions | `test_m7_integration.py` (workflow, interruption/resume), `test_checkpointing.py`, `test_experiment_matrix.py`, NEW `test_m8b_r1_integration.py` (composed 10-step workflow, final-objective cross-execution reproducibility, resume coverage: reopening completed results / record preservation / no repeated optimization evaluations with audit evaluations reported separately, accounting with stored-objective recomputation, boundary behavior) | FINDING (M8B-R1, documented + pinned by test, not changed): plain `random_search` (no initial phase) combined with `initial_design.mode="explicit_shared"` stores a None design fingerprint and is REJECTED at record validation — the supported shared-mode composition is `random_search_shared_start` + BO; independent RS runs in default (seeded-sampler) mode | 9, 10, 11 | **ISV** (M8B-R1 composed re-verification added) |
| 13 | Statistical analysis + reporting (`metrics.py`, `reporting.py`, `figures.py`) | Complete (paired stats, bootstrap B=10000 seed 2026, Wilcoxon+Holm, convergence curves) | Conventions recorded | Ours | M7 conventions | `test_reporting_sensitivity_simulator.py`, M7 archives | Descriptive-only synthetic claims | 12 | **ISV** |
| 14 | Measurement-driven finite-difference initialization (operational wiring) | NOT wired (policy exists; estimator path for finite-difference velocity pending) | Methodology registered; candidate variance available | Extended Lu (bibliographic-only this round) | Methodology approved (M8B); wiring needs implementation + NEES validation before comparative use | — | Requires DR-04 NEES battery before comparative use | 7 | **PM** |
| 15 | Non-uniform weight composition (per-task lists from {1,3,5} + policy) | Config fields exist; composition at scenario time | Set approved (paper-sourced); POLICY pending explicit confirmation | Lu §VI (workspace-verified) | Set: approved; policy: proposed (audit finding, retained limitation) | `test_m8b_parameter_resolution.py` (fields/policy validators) | Concrete lists never composed in an experiment yet | 9 | **PM** (policy), set = **CA** |
| 16 | SNR₀-normalized absolute-noise chains (Eqs. (5)/(6) with SNR₀ = 1) | Implemented in measurement-noise code; not exercised with the approved synthetic value in an experiment | `M8BParameterProfile.to_tracking_config()` | Schöpe precedent = bibliographic-only; instruction-designated | Synthetic normalization approved; NEVER a calibrated physical SNR₀ | Register notes + tests (labeling) | Mandatory labeling in any output; physical SNR₀ unresolved | 6 | **CA** |
| 17 | Physical scanning chain (Eqs. (16), (17), (19), (20) + Shnidman/Albersheim detector) | NOT implemented (deliberately) | Parameters: hardware/detector resolved; τ_beam + angular beam spacing unsupplied | Lu Table I/Eqs. PDF-verified (symbols); detector math assessed via Albersheim (MATLAB-doc formula, not Shnidman full text) | Parameter approvals recorded; ACTIVATION explicitly not authorized | Detector-consistency evaluation recorded (10.723 vs 10.7 dB) | Two unsupplied quantities block Eqs. (16)/(19)/(20); activation = user decision | 4 | **SU** (activation) |
| 18 | Evaluation budget value for comparative experiments | Protocol resolved (COCO-based); value pending | `optimization.evaluation_budget` = None (by design) | COCO bibliographic-only | Protocol directive approved; value requires pre-registered benchmarking | `experiment.evaluation_budget_protocol` entry + tests | No comparative experiment until the protocol fixes the budget | 12 | **SU** (value), protocol **CA** |
| 19 | Application scenario (UAV-corridor cellular configurations, corridor sensing, application-specific optimization) | Not implemented | Cellular literature parameters stored separately (`comm_scenario.*`) | Five corridor papers (workspace, fully inspected) | Explicitly gated (DR-15) | n/a | Requires explicit user approval + DR-06 activation + application validation plan execution | 17 | **OAS** |
| 20 | Physical-hardware validation (any operational radar claim) | Not applicable | n/a | n/a | n/a | n/a | No physical radar exists in this repository | all | **OAS** |

## 2. Summary counts (unique components vs readiness-label assignments)

Each of the 20 components carries exactly ONE PRIMARY classification, so the
primaries sum to 20. Five components ADDITIONALLY carry a SECONDARY label
marking a distinct sub-element at a different readiness level; total
readiness-label assignments = 25 across 20 unique components. Secondary labels
never upgrade a component's readiness, and nothing is classified physically
validated (M8B-R1 correction round: the earlier summary conflated unique
components with multiple label assignments and is superseded by this section).

Primary classifications (component ids from §1):

- **ISV (11):** 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13 — the validated generic
  computational foundation.
- **CA (3):** 3, 4, 16 — approved configuration objects awaiting authorized
  scientific use.
- **PM (2):** 14, 15 — approved-but-unwired methodology; proposed policy.
- **SU (2):** 17 (physical-chain parameters + activation), 18 (budget value).
- **OAS (2):** 19, 20.

Secondary assignments (NOT additional components):

- Component 6: primary ISV (synthetic measurement/estimation chains); secondary
  **CA** for the SNR₀-normalized absolute-noise chain (configuration available,
  not yet exercised in an experiment).
- Component 7: primary ISV (estimator policies); secondary **PM** for the
  finite-difference operational wiring.
- Component 8: primary ISV (metric + synthetic provider); secondary **SU** for
  the physical scanning chain.
- Component 15: primary PM (composition policy); secondary **CA** for the
  approved weight set.
- Component 18: primary SU (budget value); secondary **CA** for the resolved
  COCO-based protocol.

## 3. Documentation-consistency findings (§4 review; nothing silently changed)

1. `M8B_DECISION_SUMMARY.md` still describes DR-03's operational path as "the
   diagnostic paper-reference profile" in one gate line — superseded by the M8B
   methodology resolution but harmless because the DR-03 status line itself is
   updated; left as-is (historical phrasing inside an updated section).
2. `PARAMETER_RESOLUTION_REGISTER.md` regenerated per-source STATUS wording
   supersedes the bare RESOLVED/UNRESOLVED wording quoted in some older documents
   (`M8A_R1_PARAMETER_UPDATE.md` §16 counts); historical documents are labeled
   historical and were not rewritten (per the accepted historical-statement policy).
3. No inconsistency found between `MATHEMATICAL_MODEL_SPECIFICATION.md`'s scanning
   abstraction (synthetic provider, Eqs. (16)–(20) unimplemented) and the M8B
   parameter state — the spec's "NOT implemented" statements remain true after the
   configuration-only M8B round; this register makes the distinction explicit
   (configuration available ≠ implemented/activated).
4. `APPLICATION_VALIDATION_PLAN.md` stages V1–V5 remain correctly gated on
   DR-06/DR-15 approvals; no conflict with M8B-R1's generic scope.
