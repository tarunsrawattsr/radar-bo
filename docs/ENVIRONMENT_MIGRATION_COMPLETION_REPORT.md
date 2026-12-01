# Environment Migration Completion Report

_Environment replacement and configuration migration — full accounting of the
change set, for review at the specification approval gate. Application
experiments were NOT performed; the final environment is INACTIVE._

**Branch:** `arena/7ed2bf69-radar-bo (base `321e167` of `main`)
**Date:** 2026-11-26

---

## 1. Previous environment architecture

| Layer | Location | Role (historical) |
| --- | --- | --- |
| E1 synthetic planar environment | `radar_bo/config/environment_config.py` (`EnvironmentConfig`) | Scenario ID, grid, N_T=1, T_sim=60 s, seed 0, revisit 2.5 s; `simulation_config.py` (`SimulationConfig`) held simulation dimensions (both pydantic `StrictModel`, cross-validated). Used by M1–M5, the M8B synthetic pilots, the C2.4/C3 workflow, and M8C1. |
| E2 literature-mapped corridor environment | `configs/*_experiment_config.json` → `experiment_config.py` (`ExperimentConfig`) → `applications/corridor/scenario.py` | 60 m grid / 10 s horizon / T_sim 200 s (or 100 s for M9/M10); `corridor_geometry()` hard-coded 750 m extent, 500 m ISD, offset (250, 0), heights [150, 120], seed 2026. Used by M8D–M10. |
| Literature geometry | papers + `provenance.py` `literature.*` entries | Benzaghta GLOBECOM Table I (PDF-verified), Karimi-Bidhendi (deployment configs), etc. — **distinct from the user's final specification.** |

Architectural problems addressed: one monolithic E1 config conflated six
responsibilities; the E2 environment was hard-coded in application code with
no validation layer; literature values were used as if they were the research
environment definition; no activation gate existed; the new specification's
ambiguities had nowhere to live.

## 2. New environment specification status

- Recorded **verbatim** in `docs/FINAL_SIMULATION_ENVIRONMENT.md` §4 (§4R for
  REQ-ENV-01), provenance source `user_final_environment_spec` — **not
  attributed to any paper**.
- **Documented, generic-layer implemented, INACTIVE.** `activation_state`
  defaults to `"inactive"`; `assert_environment_activation_allowed()` blocks
  activation with **10 pending blocking issues** (ISS-001…ISS-004,
  ISS-006…ISS-011) plus every unresolved parameter. Only ISS-005
  (stationary-travelling semantics) is non-blocking, and it too is pending.
- Reversed corridor endpoints (ISS-001/ISS-002) are retained **as specified**;
  the validation layer refuses to reorder them (`validated_regions_from_raw`
  reports corridors 2–4 as invalid instead of silently swapping bounds).
- The corner-vs-bounds distinction, height assignments, uniformity question,
  zero-velocity and travel-direction questions, boundary behaviour,
  simulation duration, and scenario seed are all **unresolved and
  non-defaulted** (`None` + `UnresolvedParameterError` on use).

## 3. Configuration architecture changes

New single-authority modules under `radar_bo/config/`:

| Module | Responsibility | Key types |
| --- | --- | --- |
| `spatial_config.py` | spatial environment | `RawRegionDefinition` (verbatim retention, order-preserving), `RectangularRegion` (finite / lo<hi / degenerate / dimensionality validators), `SpatialEnvironmentConfig` (duplicate-id + cross-field dimension consistency), `validated_regions_from_raw()` (collects ALL region errors, never mutates geometry) |
| `population_config.py` | object population | `PopulationConfig` (per-corridor counts ≥ 1; uniformity `None` = unresolved) |
| `initialization_config.py` | initialization | `InitializationConfig` (height assignments, position/velocity rules and distributions, `OrientationRule`, boundary behaviour — all unresolved → `None`), `require_resolved()` gate |
| `final_environment_config.py` | experiment + provenance + activation | spec constants (single source), `SPEC_ISSUES` (ISS-001…011), `EnvironmentActivationBlocked`, `assert_environment_activation_allowed()`, `environment_fingerprint()` (sha256 of the canonical dump) |

Cross-cutting: `provenance.py` gained `user_final_environment_spec` and
`implementation_convention` sources and 22 `environment.final.*` entries;
`__init__.py` exports the new surface. Framework `ExperimentConfig`,
simulation/model/optimization configs are **unchanged** (framework
`fingerprint()` deliberately untouched — no historical store can break).

## 4. Files added / removed / modified / preserved

Full path-by-path table: `docs/ENVIRONMENT_DEPENDENCY_INVENTORY.md`.

- **Added (8):** `docs/FINAL_SIMULATION_ENVIRONMENT.md`,
  `docs/ENVIRONMENT_DEPENDENCY_INVENTORY.md`,
  `docs/ENVIRONMENT_MIGRATION_COMPLETION_REPORT.md` (this file),
  `radar_bo/config/{spatial,population,initialization,final_environment}_config.py`,
  `radar_bo/tests/test_spatial_region_validation.py`,
  `radar_bo/tests/test_final_environment_config.py`.
- **Modified (9):** `README.md` (§4.4 rewritten; obsolete claim removed),
  `radar_bo/config/__init__.py`, `radar_bo/config/provenance.py` (additive),
  `provenance_register.json` (113 → 135 entries, additive-only, diff-verified),
  `docs/{MATHEMATICAL_MODEL_SPECIFICATION,PARAMETER_RESOLUTION_REGISTER,
  ASSUMPTIONS_AND_LIMITATIONS,M8B_DECISION_REGISTER,
  APPLICATION_VALIDATION_PLAN}.md` (migration status notes; DR-16 added;
  DR-15 annotated), and the two provenance count-guard tests (expected counts
  extended; historical assertions preserved).
- **Removed (0 files):** no historical file, result, or evidence was deleted
  or modified. Only obsolete *prose* was removed (README §4.4's "civilian
  corridor geometry … later research features, not necessary to validate the
  optimizer").
- **Preserved unchanged:** `environment_config.py`/`simulation_config.py`
  (E1), `applications/corridor/*` (E2), `experiments/framework/*`,
  `optimization/*`, `environment/motion_model.py`+`target_state.py`,
  `configs/*.json`, all `research_results/**`, the four PDFs,
  `SIMULATION_EVIDENCE_INVENTORY.md`, all prior docs not listed above.
- **Archived:** E1/E2 remain active-code (needed for historical workflows) but
  are labelled HISTORICAL in README §4.4 and the register notes.

## 5. Preserved components and reproducibility impact

- **Historical results:** untouched — M8F 39+9 runs / 33 figures, M10 39+9+12
  runs / 54 PNG, the example deliverable (11 files), all evidence JSONs.
  No historical benchmark was re-executed.
- **Reproducibility:** unchanged — historical readers, checkpoint resume of
  historical stores, and the M3/M4 synthetic workflows are covered by the
  passing suite. The framework fingerprint was NOT altered, so every existing
  `store` still matches its recorded `fingerprint` (checkpoint tests green).
- **New fingerprint:** `environment_fingerprint()` hashes only the E3 config
  layer; any future change to spec values/interpretations changes it. Binding
  it into the framework's `ExperimentConfig` is deferred to activation (a
  framework fingerprint change would invalidate historical stores —
  documented as a required versioned integration at the activation gate).

## 6. Removed assumptions and outdated documentation

- Removed: README §4.4's claim that civilian corridor geometry/variable
  population are "later research features, not necessary to validate the
  optimizer"; any presentation of the literature-mapped corridor as the
  current forward environment (now explicitly HISTORICAL in README §4.4,
  the decision register, the parameter register, and the assumptions doc).
- The E2 750/500/[150,120] figures remain ONLY as historical-record
  definitions and literature provenance entries — never as defaults of the
  new configuration.

## 7. Remaining ambiguities and parameters awaiting approval

Issue register `docs/FINAL_SIMULATION_ENVIRONMENT.md` §5 (approval status
column):

| Issue | Subject | Blocks activation |
| --- | --- | --- |
| ISS-001 | corridor-coordinate direction ambiguity (reversed endpoints as specified) | YES |
| ISS-002 | corner-vs-bounds semantics | YES |
| ISS-003 | corridor ↔ height assignment | YES |
| ISS-004 | equal population per experiment | YES |
| ISS-005 | stationary vs travelling with zero velocity | no |
| ISS-006 | UAV initial position sampling | YES |
| ISS-007 | UAV initial velocity sampling | YES |
| ISS-008 | boundary behaviour | YES |
| ISS-009 | simulation duration | YES |
| ISS-010 | horizontal/vertical travel direction rule | YES |
| ISS-011 | scenario seed | YES |

**Nothing is adopted for any of these.** Interpretation *candidates* are
proposals only (documented in §5/§6 of the spec doc). Pre-existing scientific
decisions DR-01…DR-15 are untouched; DR-16 records that the user specification
is the authoritative environment source (authority question resolved; the
above interpretations remain open).

## 8. Test and regression results (actually executed)

Environment: Python 3.11.2; numpy 2.4.6, torch 2.15.0+cu132, gpytorch 1.15.2,
botorch 0.18.1, scipy 1.17.1, pydantic 2.14.4; source tree = branch
`arena/7ed2bf69-radar-bo` at the migration commit (tree fingerprint =
git tree id recorded with the commit).

| Stage | Command | Result |
| --- | --- | --- |
| Focused new tests | `pytest radar_bo/tests/test_spatial_region_validation.py radar_bo/tests/test_final_environment_config.py` | **50 passed**, 2.82 s |
| Focused touched areas | `pytest radar_bo/tests/test_provenance.py test_simulation_config.py test_checkpointing.py` | **43 passed**, 4.59 s |
| Fixed count-guard files | `pytest test_m8a_r1p_parameter_update.py test_m8b_parameter_resolution.py` | **153 passed**, 0.39 s |
| **Full regression (first run)** | `tools/generate_test_report.py` | **1075 tests: 1072 passed, 3 failed** (the provenance count-guard tests asserting 113/5 — fixed as above; report `/tmp/env_migration_test_report.json`) |
| **Full regression (final)** | `tools/generate_test_report.py` | **1075 tests: 1075 passed, 0 failed, 0 errors, 0 skipped**, 1226.0 s, exit 0 (`/tmp/env_migration_test_report_final.json`, JUnit `results/env_migration_final_junit.xml`) |

Coverage of the requested generic suites: schema validation (missing/reversed/
degenerate/dimensionality/duplicate-id), rectangle fixtures, unresolved-
parameter errors, serialization round-trip, environment-fingerprint
sensitivity (value change and geometry-interpretation change both alter it;
corridor count is fixed by spec), generic-experiment reproducibility, new-
config checkpoint incompatibility (`RecordRejected`), historical-reader
backward compatibility, no-historical-defaults-leak, and removal of the
obsolete README claim — all green in the final run.

## 9. Historical archive verification

- `research_results/ARCHIVE_CHECKSUMS.json`: all **8/8 registered artifacts
  re-computed — sha256 + byte-size VERIFIED**.
- Store inventories: M8F shared 39 / independent 9 / figures 33; M10 shared 39
  / independent 9 / baseline 12 / PNG 54 — all match the recorded evidence
  (`docs/M8F_M10_RESULTS_REPORT.md`); example deliverable 11 files intact.
- `git status` shows changes ONLY in the migration file set (17 files); no
  historical result, config, or evidence file is touched.

## 10. Git branch and final commit id

- Branch: `arena/7ed2bf69-radar-bo`
- Content commit (all migration files): **`80df9ef`**
  ("Environment replacement: final user spec + configuration migration
  (inactive)"), pushed to `origin/arena/7ed2bf69-radar-bo`. This line's own
  commit records the id of that content commit.

## 11. Application experiments: NOT performed

No corridor/application experiment, no M8B experiment, no benchmark re-run,
no historical result regeneration was executed. The final environment remains
`activation_state = inactive` behind the gate; activation is blocked until the
user approves the blocking issues in the spec document's §5 register.
**Stop point: specification approval gate — awaiting review.**
