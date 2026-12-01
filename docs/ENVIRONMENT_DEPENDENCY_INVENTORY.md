# Environment Dependency Inventory — Pre-Migration Review

**Date:** 2026-11-26 · **Branch:** `arena/7ed2bf69-radar-bo`
**Purpose:** inventory of every environment-related component in the repository
(path · responsibility · dependency · proposed migration action) prepared BEFORE
the environment replacement, per the migration task section 2.
**Action vocabulary:** `Remove` (obsolete, no remaining dependencies) ·
`Refactor` (reusable but carries hardcoded environment assumptions) ·
`Preserve` (environment-independent — untouched) · `Archive` (historical
environment material required for reproducibility — retained in place, labelled
historical, no longer presented as the current research environment).

No component was modified by the inventory pass itself.

---

## 1. Environments present in the repository (before this migration)

| # | Environment | Defined by | Status before migration |
| --- | --- | --- | --- |
| E1 | Synthetic planar fixed-population (M1–M5) | `radar_bo/config/environment_config.py` (`EnvironmentConfig`) | active default of `SimulationConfig` |
| E2 | M8D–M10 corridor scenario (750 m × 500 m, offset 250 m, altitudes [150, 120], speeds 5–15 m/s, literature-mapped) | `radar_bo/applications/corridor/scenario.py` (`CorridorScenarioConfig`, `PAPER_RECORDED_GEOMETRY`, `PROPOSED_DEFAULTS`) | active for all M8D–M10 code paths and reconstructions |
| E3 | **FINAL user environment** (4 corridors 800 m × 40 m, heights {120, 150}, radar (0,0), counts {4,6,10}, velocity sets {0..3}) | `docs/FINAL_SIMULATION_ENVIRONMENT.md` + `radar_bo/config/final_environment_config.py` | **documented only — inactive (new)** |

This migration installs E3 as the authoritative *specification* without
combining it with E1/E2 and without activating it (blocking issues pending).

## 2. Inventory table

### 2.1 Configuration layer

| Path | Responsibility | Dependency on environment | Action |
| --- | --- | --- | --- |
| `radar_bo/config/final_environment_config.py` | E3 authoritative values, verbatim corridor capture, issue register, activation gate, environment fingerprint | none (new) | **created (this migration)** |
| `radar_bo/config/spatial_config.py` | generic rectangular-region validation (`RectangularRegion`, `RawRegionDefinition`, `SpatialEnvironmentConfig`) | none (abstract) | **created (this migration)** |
| `radar_bo/config/population_config.py` | generic population settings (permitted counts, uniformity=None unresolved) | none (abstract) | **created (this migration)** |
| `radar_bo/config/initialization_config.py` | generic initialization settings + unresolved-field enforcement | none (abstract) | **created (this migration)** |
| `radar_bo/config/environment_config.py` | E1 synthetic planar scenario (duration 60 s, 1 target, seed 0) | E1 only; consumed by `SimulationConfig`, M3/M4 validation, `test_simulation_config`/`test_provenance` | **Archive** (kept byte-identical; documented as historical E1, no longer described as the current research environment) |
| `radar_bo/config/simulation_config.py` | master nested config (M1–M5 architecture) | composes E1; cross-validation only against paper dwell/T0 | **Archive/Preserve** (unchanged; historical reproducibility) |
| `radar_bo/config/provenance.py` | parameter provenance register | added source `user_final_environment_spec` + `implementation_convention`; 22 new `environment.final.*` entries; all historical entries unchanged | **Refactor** (extend-only) |
| `provenance_register.json` | canonical provenance snapshot | regenerated: 113 → 135 entries, purely additive (verified: 0 changed, 0 removed) | **Refactor** (extend-only) |
| `radar_bo/config/{tracking,scanning,resource,optimization}_config.py`, `m8b_parameter_profile.py`, `proposed_research_profile.py`, `base.py` | model / optimization / experiment configuration (paper parameters, M8B resolutions) | environment-independent | **Preserve** (untouched) |
| `configs/*.json` (15 files: M8C1…M10, examples) | historical experiment configurations | each pinned to its generating environment (E1/E2) | **Archive** (untouched — historical attribution) |

### 2.2 Scenario / application layer (historical E2)

| Path | Responsibility | Dependency | Action |
| --- | --- | --- | --- |
| `radar_bo/applications/corridor/scenario.py` | E2 corridor scenario (geometry defaults, literature-mapped constants) | hardcodes E2 geometry (750/500/250, altitudes, speeds) as defaults | **Archive** (kept identical — M8D–M10 results and the CDF reconstruction depend on these exact defaults; NOT wired to E3) |
| `radar_bo/applications/corridor/radar_objective.py` | Eq. (23) objective + `RadarObjectiveConfig` (duration 100 s, T0 2.5 s, seed 2026) | E2 scenario; historical seeds/defaults | **Archive** (untouched — application algorithm, out of migration scope) |
| `radar_bo/applications/corridor/{estimation,allocation,snapshot_provider,registry,simulation,__main__}.py` | EKF, allocation, registry, M8F/M9 reporting driver | E2 | **Archive** (untouched) |
| `radar_bo/applications/corridor/plots.py` | historical figure generation (reads geometry from config dict — no literal geometry) | E2 naming/layout conventions | **Preserve** (needed to regenerate historical figures) |
| `radar_bo/environment/{motion_model,target_state}.py` | planar CV motion + target state primitives | environment-independent model layer | **Preserve** (untouched) |
| `radar_bo/experiments/{m3_synthetic_validation,m4_integration_validation}.py` | M3/M4 historical validation drivers (E1) | E1 | **Archive** (untouched) |
| `tools/example_dwell_only_joint_bo*.py` | temporary example drivers (E2-based reconstructions) | E2 | **Archive** (untouched) |

### 2.3 Experiment framework (environment-independent)

| Path | Responsibility | Environment dependency | Action |
| --- | --- | --- | --- |
| `radar_bo/experiments/framework/*` (config, checkpointing, matrix, runner, registries, archive_integrity, …) | experiment management, fingerprints, checkpoint/resume, record readers | none — benchmarks carry the environment; framework fingerprints its own scientific config | **Preserve** (untouched; §10 compatibility verified by tests) |
| `radar_bo/optimization/*` (BO engine, GP, acquisition, candidates, …) | generic BO framework | none | **Preserve** (untouched) |
| `radar_bo/statistics/*`, `radar_bo/simulation/*` (if present), `tools/generate_test_report.py` | statistics, test reporting | none | **Preserve** |

### 2.4 Environment-dependent tests

| Path | Responsibility | Action |
| --- | --- | --- |
| `radar_bo/tests/test_simulation_config.py`, `test_provenance.py`, `test_experiment_config.py` | E1 + provenance + framework config behavior | **Preserve** (unchanged — they pin historical behavior; still passing) |
| `radar_bo/tests/test_m8d_corridor_integration.py`, `test_m8e_*`, `test_m8f_radar_objective.py`, `test_m10_dw_power_architecture.py`, `test_m8a_r1p_parameter_update.py` | E2 scenario/objective/M10 behavior | **Archive** (unchanged — protect historical reproducibility) |
| `radar_bo/tests/test_spatial_region_validation.py`, `test_final_environment_config.py` | generic validators + E3 configuration (abstract fixtures) | **created (this migration)** |
| all other `radar_bo/tests/*` (BO, GP, statistics, checkpointing, …) | environment-independent regression | **Preserve** |

### 2.5 Documentation

| Path | Pre-migration environment content | Action |
| --- | --- | --- |
| `README.md` (§4.4) | presented E1 ("fixed-population synthetic planar… corridor geometry later research features") as the current environment guidance | **Refactor** — rewritten to distinguish E1/E2 (historical) from E3 (authoritative, inactive) |
| `docs/MATHEMATICAL_MODEL_SPECIFICATION.md` | model spec + historical corridor literature mapping | **Refactor** — environment-provenance banner added; model content unchanged |
| `docs/PARAMETER_RESOLUTION_REGISTER.md` | literature corridor figures listed as scenario parameters | **Refactor** — marked historical-context-only; E3 parameters point to the new spec |
| `docs/ASSUMPTIONS_AND_LIMITATIONS.md` | assumptions incl. corridor scenario settings | **Refactor** — new section distinguishing approved user requirements / proposed interpretations / implemented generic functionality / unresolved decisions |
| `docs/M8B_DECISION_REGISTER.md` | DR-15 (research scope on the corridor scenario) etc. | **Refactor** — DR-16 added (environment specification source; prior environment choices superseded for forward work); DR-15 annotated; unrelated DRs untouched |
| `docs/APPLICATION_VALIDATION_PLAN.md` | validation plan referencing corridor application | **Refactor** — status note: E3 documented ≠ validated/implemented |
| `docs/M8D/M8E/M8F/M10_*.md`, `docs/ASSUMPTIONS…` historical sections | describe E2 as the research environment of those milestones | **Archive** — retained verbatim as historical records (required to explain earlier results); only forward-looking "current environment" claims corrected |
| `docs/FINAL_SIMULATION_ENVIRONMENT.md` | — | **created (this migration)** — authoritative E3 specification + issue register |
| `docs/ENVIRONMENT_DEPENDENCY_INVENTORY.md` | — | **created (this migration)** — this file |
| `docs/ENVIRONMENT_MIGRATION_COMPLETION_REPORT.md` | — | **created (this migration)** — §14 completion report |
| published reference PDFs, `docs/LITERATURE_AND_SOURCE_REGISTER.md`, `docs/provenance` records, `research_results/**` | literature & historical evidence | **Preserve** — never deleted (explicit task constraint) |

### 2.6 Obsolete environment assumptions removed from ACTIVE paths

| Assumption | Where it lived | Removal |
| --- | --- | --- |
| "Civilian corridor geometry is a later research feature; synthetic planar is the environment" | `README.md` §4.4 prose | replaced with the three-environment status table |
| Any forward-looking use of E2 literature geometry (750/500) as *the* research environment | implicit in README/docs prose | E2 re-labelled HISTORICAL-only; E3 is authoritative (inactive) |
| (code) — none required | — | **No code defaults were deleted**: E1/E2 defaults are the historical record and are archived-in-place; E3 carries no inherited defaults (test: `test_no_historical_defaults_leak_into_the_new_environment`) |

## 3. Dependency direction after migration

```
docs/FINAL_SIMULATION_ENVIRONMENT.md  (authoritative prose; verbatim §4 + issue register)
        │ mirrors (values defined once in code)
        ▼
radar_bo/config/final_environment_config.py  ──composes──►  spatial / population / initialization (generic)
        │ referenced by
        ▼
radar_bo/config/provenance.py  ──►  provenance_register.json (22 new entries, additive)

historical E1/E2 modules ── unchanged ──► historical results, figures, tests (reproducible)
experiment framework / BO / statistics ── untouched ──► environment-agnostic
```

## 4. Summary of actions

| Action | Count | Examples |
| --- | --- | --- |
| Created | 6 | 4 config modules + 2 docs (spec, inventory) + 2 test files + completion report (report at end) |
| Refactored (extend-only) | 4 | `provenance.py`, `provenance_register.json`, `README.md`, 5 decision/assumption docs |
| Removed | 0 files | only obsolete *prose claims* removed (§2.6); no deletions — every removal candidate had reproducibility dependencies |
| Preserved | ~all framework/BO/statistics/tests | untouched byte-for-byte |
| Archived (in place, relabelled historical) | E1 + E2 code, configs, figures, milestone docs | untouched byte-for-byte |
