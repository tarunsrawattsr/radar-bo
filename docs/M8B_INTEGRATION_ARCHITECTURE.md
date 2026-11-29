# M8B-R1 Generic Integration Architecture (2026-11-26)

_Requires NO new code: this document specifies the EXISTING component interfaces of
the validated generic stack (instruction §7: "Reuse the existing implementation;
avoid duplicating algorithms or introducing unnecessary abstraction layers"). No
physical-model implementation is introduced or implied. All interfaces are the
ones exercised by the M1–M8A suites and re-verified by the M8B-R1 composed
integration test (`radar_bo/tests/test_m8b_r1_integration.py`)._

Global conventions: SI units; double precision; angles in radians (except
`beam_angular_spacing`/dwell config notes in degrees where the paper uses degrees);
randomness always through explicit integer seeds (master seed → deterministic
per-run/per-repetition derivation); errors are raised, never swallowed (invalid
inputs fail before experiment execution); every module graph is layered
(`test_layer_separation.py`: BO engine never imports radar/environment modules).

## 1. Configuration layer — `radar_bo/config/*`

- **Input contract:** keyword construction or `model_validate_json` of strict
  pydantic models (`StrictModel`, `extra="forbid"`). Specialized constructors:
  `ProposedResearchProfile.experimental_variant(**overrides)`;
  `M8BParameterProfile.to_scanning_config()/.to_tracking_config()/.to_resource_config()`.
- **Output contract:** immutable/validated model instances; unresolved fields are
  `None` and stay `None` (never defaulted). `ensure_resolved(names)` /
  `ProvenanceRegister.require_resolved(*names)` fail with `UnresolvedParameterError`
  listing missing fields + units.
- **Identity note (M8B-R1 correction round):** `ExperimentConfig.fingerprint()`
  hashes the full declared dump minus the checkpoint-resume policy; the declared
  `output_dir` is execution-DIRECTORY identity (part of the hash, NOT a
  scientific parameter). Scientific-content equality is asserted by normalizing
  the storage location on both sides; a storage-location-only change also
  changes the hash. The fingerprint implementation is NOT redesigned (documented
  boundary, pinned by `test_m8b_r1_integration.py`).
- **Array dimensions:** scalar fields; tuples for ordered pairs
  (`radar_cross_section_bounds_m2`); 4×4 lists for covariances.
- **Units:** SI (Hz, m, m², K, W, s, linear ratios; dB/dBi/km² only as
  approval-domain inputs converted programmatically).
- **Ownership of configuration:** each layer references exactly one authoritative
  model (e.g. revisit interval only in `TrackingConfig`; simulation cross-validates
  equality rather than redefining).
- **Randomness management:** none (configuration is deterministic).
- **Error handling:** `ValidationError` at construction AND on assignment
  (validated-reconstruction `__setattr__` in `ScanningConfig` — a failed
  cross-field assignment leaves the object unchanged); exact-constant overrides
  rejected; approval-provenance discipline enforced (baseline/variation classes).
- **Dependencies:** pydantic, numpy (covariance validators).
- **Existing tests:** `test_*_config.py` (12 files), `test_m8a_r1p_parameter_update.py`,
  `test_m8b_parameter_resolution.py`, M8B-R1 audit battery.

## 2. Synthetic environment — `radar_bo/environment/`

- **Input contract:** `ConstantVelocityMotionModel` stepping `TargetState` vectors
  with process noise; seeds supplied by the scenario/runner.
- **Output contract:** `TargetState` (true state, dim `STATE_DIMENSION = 4`,
  `[x, y, vx, vy]` [m, m, m/s, m/s]); `GaussianState` (mean + 4×4 covariance) for
  estimates. True states are structurally inaccessible to estimator/optimizer
  (guarded by tests).
- **Dimensions:** state 4; 2-D plane.
- **Units:** m, m/s; process noise per `maneuverability_noise` ((m/s²)²
  interpretation switch).
- **Ownership:** `EnvironmentConfig` (num targets, seed).
- **Randomness:** seeded `numpy` generators; per-target derivation deterministic.
- **Error handling:** `as_vector`/`validate_covariance` raise on shape/PSD violations.
- **Dependencies:** numpy.
- **Tests:** `test_motion_model.py`, `test_state_representation.py`, M3.

## 3. Observation provider — `radar_bo/radar/measurement_model.py`, `measurement_noise.py`

- **Input contract:** true `TargetState` (or estimate for Jacobians) + sensor
  geometry; noise scale from Eq. (5)/(6): σ²ₜ = σ²₀/SNRₜ with SNRₜ from dwell
  time/range.
- **Output contract:** `Observation` [range r ≥ 0 m, azimuth θ ∈ (−π, π] rad];
  additive noise drawn with the configured semantics (inverse-SNR accepted
  paper reading).
- **Dimensions:** measurement dimension 2 (`TrackingConfig.measurement_dimension`).
- **Units:** m, rad, (m², rad²) variances.
- **Ownership:** `TrackingConfig` (σ²_r,0, σ²_θ,0, r₀, τ₀, SNR₀ where supplied).
- **Randomness:** seeded; noise draws reproducible from recorded seeds.
- **Error handling:** geometry errors (e.g. origin singularity) raise
  `MeasurementGeometryError` instead of producing NaN/inf.
- **Dependencies:** numpy.
- **Tests:** `test_measurement_model.py`, `test_measurement_noise.py` (incl.
  inverse-SNR semantics), M3.

## 4. Generic state-estimation interface — `radar_bo/radar/extended_kalman_filter.py`, `initialization.py`

- **Input contract:** `ExtendedKalmanFilter.predict(estimate, F, Q)` /
  `.update(prior_estimate, observation)`; `initialize_estimator(policy,
  tracking_config, observation | None)` with policies
  `paper_zero_identity` (diagnostic) / `measurement_driven` (operational,
  observation-only) / `experimental_custom`.
- **Output contract:** `GaussianState` (4-mean, 4×4 covariance); NEES-ready
  covariance hygiene (symmetrized, never clipped).
- **Dimensions:** 4×4 throughout (planar CV).
- **Units:** m, m/s, rad; covariances in squared units.
- **Ownership:** `TrackingConfig` (P₀ options, covariance-update method,
  velocity-prior fields — unresolved stay `None` and raise informative errors).
- **Randomness:** none inside the filter (deterministic given inputs).
- **Error handling:** `EstimatorInitializationError` for unresolved priors;
  `MeasurementGeometryError` at singular geometry.
- **Dependencies:** numpy.
- **Tests:** `test_ekf.py`, `test_initialization.py` (incl. truth-inaccessibility
  structural guard), M3.

## 5. Objective interface — `radar_bo/optimization/objective.py`, `radar_bo/optimization/bo/problem.py`

- **Input contract:** `ObjectiveEvaluator` composes a `TrackingCostProvider`
  (Protocol: `tracking_costs(...) -> per-task cost vector`) + a scanning-performance
  model; `OptimizationProblem.objective(x) -> float`, `.evaluate(x) -> float`
  (validated + evaluation-id stamped), `.is_feasible(x) -> bool`,
  `.constraint_violation(x) -> float`.
- **Output contract:** scalar objective U = −Σₙ wₙ·cₙ + β·Γ (Eq. (23), maximized);
  `EvaluationResult` records complete evaluated configurations; providers are
  clearly labeled (`SnapshotDiagnosticTrackingCostProvider`,
  `SyntheticLinearTrackingCostProvider` — synthetic testing values, never radar
  physics).
- **Dimensions:** x ∈ ℝ^d (benchmark-defined: 2–16 in the registered families);
  per-task cost vector length N (tasks).
- **Units:** task-dependent synthetic; Γ dimensionless; β weight·m² per unit Γ
  (ICC reproduction only).
- **Ownership:** resource config owns weights/budget semantics; problem owns its
  bounds/feasibility.
- **Randomness:** none in the evaluator (deterministic candidate evaluation —
  recorded policy `objective.randomness_policy`).
- **Error handling:** objective exceptions become recorded `FailureRecord`s in the
  engine (never silent); invalid vectors rejected by `validate_vector`.
- **Dependencies:** numpy, config layer.
- **Tests:** `test_objective_evaluator.py`, `test_optimization_problem.py`,
  `test_metrics.py` consumers.

## 6. Constraint interface — `radar_bo/optimization/constraints.py`

- **Input contract:** `ConstraintManager(resource_config, num_tasks,
  revisit_interval_s).check_allocation(ResourceAllocation) -> FeasibilityReport`
  (+ `check_configuration()` static validity).
- **Output contract:** `FeasibilityReport` (per-violation `ViolationDetail`s,
  feasibility verdict); dwell membership into the discrete action set enforced
  exactly (no snapping).
- **Dimensions:** allocation vectors of length N (one dwell per task) + scan time.
- **Units:** seconds; normalized budget Στ/T₀ (Θ_max = 1).
- **Ownership:** `ResourceConfig` (action set, Θ_max, semantics).
- **Randomness:** none.
- **Error handling:** violations are REPORTED (feasibility), not raised; an
  allocation violating the hard per-slot budget is infeasible even though the
  Eq. (24) clipping would make it look feasible (raw deficit recorded).
- **Dependencies:** config layer.
- **Tests:** `test_constraints.py`, `test_allocation.py`, `test_resource_accounting.py`.

## 7. Optimization engine — `radar_bo/optimization/bo/*`

- **Input contract:** `BayesianOptimizer(problem, OptimizationConfig,
  reference_objective=..., seed=...)`; `RandomSearchOptimizer(...)` (independent)
  and shared-start control (authoritative design evaluated first, remaining budget
  uniform random); block/scheduling layer implements alternating/pair-wise
  architectures on ONE engine.
- **Output contract:** `OptimizationResult` — complete evaluated configurations
  (`observations: [ObservationRecord(config, value, evaluation_id)]`),
  `failures: [FailureRecord]`, `n_initial_evaluations`, `n_bo_evaluations`,
  `incumbent_history` (monotone best-OBSERVED only), `best_config`, diagnostics.
- **Dimensions:** dataset x ∈ ℝ^(n×d), y ∈ ℝⁿ; candidate pool Nc = 500.
- **Units:** problem units.
- **Ownership:** `OptimizationConfig` (budget, pool, kernel/acquisition settings);
  problem owns the objective.
- **Randomness:** single integer seed drives initial design, acquisition
  tie-breaking and restarts — fully recorded for reproduction.
- **Error handling:** GP-fitting failures recorded with classification
  (`repeated_objective_failures` etc.); failed evaluations consume budget and
  NEVER enter the training dataset; audit recomputations never enter GP/budgets.
- **Dependencies:** botorch, gpytorch, numpy (`.detach()` before `.numpy()` for
  LogEI).
- **Tests:** `test_bo_loop.py`, `test_surrogate_acquisition.py`,
  `test_candidates.py`, `test_block_bo.py`, `test_reference_solvers_random_search.py`,
  `test_shared_initial_design.py`, M5/M6/M7 suites.

## 8. Experiment runner — `radar_bo/experiments/framework/runner.py` (+ `matrix.py`, registries, `initial_design_store.py`)

- **Input contract:** `ExperimentRunner(ExperimentConfig, BenchmarkRegistry,
  AlgorithmRegistry).execute()`; benchmarks/methods accessed ONLY through the
  registries (registered definitions unchanged); `initial_design.mode` =
  `explicit_shared` for authoritative shared designs.
- **Output contract:** manifest of run specs (deterministic run ids; incompatible
  combinations SKIPPED with recorded reasons); per-run atomic JSON records;
  consolidated summary with status counts; fairness verification
  (`verify_shared_initialization`); consolidated record-validation boundary
  (`validate_complete_record`: spec + config fingerprint + environment metadata +
  budget + design fingerprint). Fairness verification includes objective AUDIT
  recomputation of the authoritative design rows on fresh deterministic
  problems — audit evaluations are counted separately
  (`shared_initialization_verification.audit_objective_evaluations`) and never
  enter any run's budget or the GP dataset.
- **Dimensions:** matrix = benchmarks × algorithms × seeds (+ dimensions).
- **Units:** benchmark units; budgets in evaluation counts.
- **Ownership:** `ExperimentConfig` owns the single configuration fingerprint.
- **Randomness:** `config.seeds` → deterministic per-run seeds and per-(benchmark,
  dimension, seed) authoritative designs (SHA-256-fingerprinted, reloaded
  unchanged on resume).
- **Error handling:** corrupted/incompatible stored records REJECTED explicitly
  (`RecordRejected`); interrupted `running` records detected and re-executed;
  failures classified COMPLETED-early when legitimate stopping criteria fired.
- **Dependencies:** engine (7), registries, checkpoint store (11).
- **Tests:** `test_m7_integration.py` (workflow, interruption/resume, rejection),
  `test_experiment_matrix.py`, `test_shared_initial_design.py`,
  `test_m8a_r1_corrections.py` + the new composed M8B-R1 test
  (`test_m8b_r1_integration.py`).
- **Documented boundary (M8B-R1 preflight finding, behavior preserved):**
  `initial_design.mode="explicit_shared"` requires every search method in the
  matrix to carry the authoritative-design fingerprint; plain `random_search`
  has no initial phase and is therefore REJECTED at the RUNTIME record-validation
  boundary (record check 8 — shared initial-design fingerprint — at record
  adoption DURING `execute()`; `RecordRejected: initial-design fingerprint
  mismatch`). The constructor's PRE-EXECUTION validation (registry ids) does
  NOT screen this combination: the framework does NOT support unrestricted
  method/mode combinations. Supported shared-mode composition is
  `random_search_shared_start` + BO; plain `random_search` belongs in default
  (seeded-sampler) mode. Pinned by
  `test_plain_rs_with_explicit_shared_mode_is_rejected_explicitly`.

## 9. Evaluation accounting — `radar_bo/optimization/resource_accounting.py`, engine budget fields, runner audit counter

- **Input contract:** allocations + config; engine call records; the runner's
  independent AUDIT objective-evaluation counter (verification recomputations).
- **Output contract:** Στ, normalized usage Στ/T₀, raw time deficit;
  `n_initial_evaluations` + `n_bo_evaluations ≤ budget`; failure counts; audit
  evaluations reported SEPARATELY (excluded from optimization budgets and
  surrogate-training observations).
- **Dimensions:** per-slot/per-run scalars and vectors (N tasks).
- **Units:** seconds; counts.
- **Ownership:** `ResourceConfig`/`OptimizationConfig`.
- **Randomness:** none.
- **Error handling:** over-budget attempts recorded; identities asserted in tests
  (`test_accounting_identities.py`): every reported objective value belongs to its
  exact evaluated configuration (evaluation-id correspondence).
- **Dependencies:** config layer.
- **Tests:** `test_accounting_identities.py`, `test_resource_accounting.py`,
  `test_bo_loop.py` budget/failure tests, M8B-R1 composed test.

## 10. Statistical analysis — `radar_bo/experiments/framework/metrics.py`

- **Input contract:** per-seed final incumbents per method (`dict[int, float]`),
  convergence histories, paired-difference settings (B = 10000, seed 2026, tie
  tolerance 1e-9).
- **Output contract:** `describe` summaries; paired differences + effect size;
  bootstrap CIs; Wilcoxon signed-rank + Holm correction; threshold/level analyses;
  convergence curves from incumbent history (exact placement).
- **Dimensions:** n-repetitions vectors.
- **Units:** objective units; counts (evaluations-to-level).
- **Ownership:** `ExperimentConfig.statistics`.
- **Randomness:** bootstrap seeded (2026) — reproducible.
- **Error handling:** insufficient/missing repetitions raise; tie handling
  explicit.
- **Dependencies:** numpy/scipy-free (rank implementation in-repo).
- **Tests:** `test_reporting_sensitivity_simulator.py`, M7 statistical conventions.

## 11. Result persistence — `radar_bo/experiments/framework/checkpointing.py`, `archive_integrity.py`, `reporting.py`

- **Input contract:** `CheckpointStore(output_dir).initialize(config, specs,
  compatibility)`; record save/load/resume; `validate_experiment_store`;
  `generate_report(store_dir)`; `write/verify_checksum_manifest`.
- **Output contract:** atomic JSON records (write → verify → rename); manifests;
  consolidated summaries; report documents; checksum manifests (8/8 historical
  archives verified).
- **Dimensions:** one record per run; one store per experiment directory.
- **Units:** n/a (JSON documents).
- **Ownership:** the store owns its directory; records are immutable once completed
  (repair paths explicit).
- **Randomness:** none.
- **Error handling:** atomic writes leave valid JSON even on interruption; corrupted
  or incompatible records rejected on resume (fingerprint mismatch), never silently
  accepted.
- **Dependencies:** stdlib JSON, config fingerprints.
- **Tests:** `test_checkpointing.py`, `test_archive_integrity.py`, M7/M8A suites.

## Layer diagram (data flow)

```
[1 Configuration] → [8 Runner: ExperimentConfig → manifest → per-run seeds/designs]
        ↓                                   ↓
[2 Synthetic environment] → [3 Observations] → [4 State estimation] → (tracking costs)
        ↓                                   ↓
[6 Constraints] → [5 Objective evaluator] ← [9 Accounting]
                            ↓
        [7 Optimization engine (BO/RS/shared-start, architectures)]
                            ↓
        [11 Persistence (atomic records, fingerprints)] → [10 Statistics] → report
```

Radar-side modules (2–4) feed only the LABELED synthetic providers used by the
generic objective; the BO engine never imports them (structural layer-separation
tests). No physical sensing model exists in this graph.
