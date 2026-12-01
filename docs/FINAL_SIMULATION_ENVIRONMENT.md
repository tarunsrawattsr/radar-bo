# Final Simulation Environment — Authoritative Specification

**Status:** AUTHORITATIVE SPECIFICATION — documented, **NOT activated**.
**Source:** the user's final simulation environment specification
(received 2026-11-26). This document is the single authoritative prose record.
**Activation gate:** CLOSED — blocking specification issues ISS-001…ISS-004,
ISS-006…ISS-011 remain `PENDING` (§5). The configuration layer enforces this
gate (`radar_bo/config/final_environment_config.py`); no experiment may run
under this environment until every blocking issue is approved.
**Relationship to other environments:** this specification REPLACES the
previously proposed simulation environments as the forward-looking research
environment. It is NOT combined with any old environment assumptions. The
historical environments (the M1–M5 synthetic planar scenario and the M8D–M10
corridor scenario) remain preserved solely for reproducibility of historical
results and are documented as HISTORICAL (see
`docs/ENVIRONMENT_DEPENDENCY_INVENTORY.md`).

---

## 4. User requirements — recorded exactly as provided

> The following text is the user's specification, verbatim. No coordinate,
> value, or wording has been corrected, reordered, or interpreted here.

### 4.1 Corridors

- Number of corridors: **4**.
- Permitted corridor heights: **{120, 150} m**.
- Corridor width: **40 m**.
- Corridor length: **800 m**.

The user represents each corridor as a Cartesian product:

`(x₁, x₂) × (y₁, y₂)`

The associated corner coordinates are:

`{(x₁, y₁), (x₁, y₂), (x₂, y₁), (x₂, y₂)}`

User-supplied corridor definitions:

- Corridor 1: `(−400, 400) × (400, 440)`
- Corridor 2: `(−400, −440) × (400, −400)`
- Corridor 3: `(400, 440) × (400, −400)`
- Corridor 4: `(400, −400) × (−400, −440)`

Permitted UAV counts per corridor: **{4, 6, 10}**.

### 4.2 Radar

- User-specified horizontal coordinate: **(0, 0)**.
- Record the user's stated operational requirement separately as a research
  requirement. Do not implement or change resource allocation behaviour during
  this configuration migration.

### 4.3 UAV

- Height: **Same as the associated corridor.**
- Initial position: **Anywhere inside the associated corridor.**
- Permitted initial velocity components:
  - `vₓ,₀ ∈ {0, 1, 2, 3} m/s`.
  - `vᵧ,₀ ∈ {0, 1, 2, 3} m/s`.
- User-specified orientation conditions:
  - Horizontal corridor: `vᵧ,₀ = 0`.
  - Vertical corridor: `vₓ,₀ = 0`.
- Distinguish these user-provided requirements from parameters obtained from
  published literature.

---

## 4R. Research requirement recorded separately (per §4.2)

**REQ-ENV-01 (user research requirement, recorded only — not implemented):**
the radar's horizontal position is fixed at the origin `(0, 0)` as the
user-stated operating point for the final environment. This migration records
the requirement; it does **not** implement or alter any radar resource
allocation, tracking, or scanning behaviour. No application-specific algorithm
was or may be changed under this task.

---

## 5. Specification issue register (ambiguities — NOT silently resolved)

Approval status values: `PENDING` (no user decision yet) · `APPROVED`
(user approved a recorded interpretation) · `REJECTED`.
The original requirement is retained verbatim in every row and in §4.
Interpretations, where any exist, are PROPOSALS only and are not active.

| ID | Original user requirement (verbatim) | Reason for ambiguity | Affected configuration fields | Blocks activation? | User approval status |
| --- | --- | --- | --- | --- | --- |
| ISS-001 | "Corridor 2: (−400, −440) × (400, −400)"; "Corridor 3: (400, 440) × (400, −400)"; "Corridor 4: (400, −400) × (−400, −440)" | Some Cartesian-product intervals have reversed endpoints as written (first endpoint > second on one or both axes). Whether reversed pairs are legal notation or malformed input is not stated. | `spatial.corridors[*].x_interval`, `spatial.corridors[*].y_interval` (raw endpoint pairs) | **YES** | PENDING |
| ISS-002 | "each corridor as a Cartesian product: (x₁, x₂) × (y₁, y₂)" with corners {(x₁,y₁),(x₁,y₂),(x₂,y₁),(x₂,y₂)} | It is not explicit whether `(x₁, x₂)` denotes ORDERED interval bounds (requiring x₁ < x₂) or an unordered corner-pair shorthand. The corner set is mathematically identical either way, but validation semantics differ (§8 forbids silently reordering supplied geometry). | `spatial.corridors[*]` interval semantics; corner derivation | **YES** | PENDING |
| ISS-003 | "Permitted corridor heights: {120, 150} m" | The permitted height SET is given; the assignment of a height to each individual corridor is not. | `spatial.corridors[*].height_m` (per-corridor assignment) | **YES** | PENDING |
| ISS-004 | "Permitted UAV counts per corridor: {4, 6, 10}" | Not stated whether all corridors must use the SAME population count within one experiment, or counts may differ per corridor. | `population.permitted_counts_per_corridor`, `population.uniform_count_within_experiment` | **YES** | PENDING |
| ISS-005 | "vₓ,₀ ∈ {0, 1, 2, 3} m/s; vᵧ,₀ ∈ {0, 1, 2, 3} m/s" (zero included) | Zero initial velocity is explicitly permitted; it is not stated whether a stationary UAV remains valid for the whole mission (e.g. never moves, still tracked/allocated) or only at t = 0. | `initialization.permitted_velocity_components_mps`, future motion/assignment semantics | NO (permitted value is explicit; semantics deferred) | PENDING |
| ISS-006 | "Initial position: Anywhere inside the associated corridor." | The feasible region is clear; the SAMPLING DISTRIBUTION over that region is not specified (uniform? user-provided?). | `initialization.position_distribution` | **YES** | PENDING |
| ISS-007 | (velocity component sets given) | Initial velocity SAMPLING DISTRIBUTION over the permitted sets is not specified (uniform? independent per component?). | `initialization.velocity_distribution` | **YES** | PENDING |
| ISS-008 | (no boundary statement) | Boundary behaviour is not specified: what happens when a UAV reaches a corridor end or wall (wrap, stop, reflect, respawn, exit). | `initialization.boundary_behaviour` | **YES** | PENDING |
| ISS-009 | (no duration statement) | The duration of the simulation is not specified. | `experiment.simulation_duration_s` | **YES** | PENDING |
| ISS-010 | (no travel-direction statement) | The along-track travel direction of UAVs (sign of the initial along-corridor velocity for each corridor) is not specified; the orientation rules fix only the cross-track component to 0. | `initialization.travel_direction` | **YES** | PENDING |
| ISS-011 | (no random-seed statement) | The scenario random seed for the final environment is not specified; existing seeds (e.g. 2026) belong to HISTORICAL environments and must not be silently inherited. | `experiment.scenario_seed` | **YES** | PENDING |

**Interpretation proposals (PROPOSED ONLY — not active, not defaults):**
for ISS-001/ISS-002, one *candidate* reading is that each written pair is an
unordered endpoint pair (so every corridor becomes a well-formed 800 m × 40 m
rectangle: C1 north-horizontal, C4 south-horizontal, C2 west-vertical,
C3 east-vertical under a min/max reading). This candidate is recorded for
review ONLY. It has not been approved, is not implemented, and the validator
deliberately rejects the reversed pairs as written (no silent correction).

**No arbitrary defaults:** every field above remains explicitly `None`
(unresolved) in the configuration layer. `UnresolvedParameterError` is raised
if an experiment requires one.

---

## 6. Provenance classification of this specification (§9)

| Requirement class | Examples from this specification | Register source label |
| --- | --- | --- |
| User-specified environment requirements | corridor count/geometry/width/length/height set, radar (0,0), permitted counts {4,6,10}, velocity sets, orientation rules, UAV height rule, initial-position rule | `user_final_environment_spec` (new provenance source, `provenance_register.json`) |
| Literature-derived parameters | Benzaghta/Karimi/Rawat corridor figures (750 m extent, 500 m ISD, altitudes, UAV counts 5/10/50) — HISTORICAL environment only | `paper_benzaghta_2023`, `paper_karimi_2023`, `paper_karimi_2025`, `paper_rawat_2026` (unchanged) |
| Previously approved research decisions | M8A-R1-P hardware trio (3.5 GHz, RCS, T_sys), M8B parameter resolutions (DR-01…DR-15) | `user_approved`, `supervisor_approved` (unchanged; not reopened) |
| Implementation conventions | config layering, StrictModel extra=forbid, fingerprinting, seed derivation mechanics | code + `implementation_convention` notes (unchanged) |
| Unresolved parameters | ISS-001…ISS-011 fields (duration, distributions, boundary, height assignment, uniformity, seed, direction) | entries with `value: null`, source `user_final_environment_spec`, rationale citing the ISS id |

These values are attributed to **the user's final simulation environment
specification** and are **NOT** attributed to the reference papers; the papers
do not state them.

---

## 7. Activation gate

1. `FinalSimulationEnvironmentConfig.activation_state` is `"inactive"`.
2. The gate function `assert_environment_activation_allowed(...)` raises
   `EnvironmentActivationBlocked` listing every blocking issue whose approval
   status is not `APPROVED` in `SPEC_ISSUES`.
3. Currently **10 blocking issues are `PENDING`** → activation is refused.
4. Activating requires user approval of each blocking issue; approved
   interpretations must be recorded here alongside the verbatim originals
   (§4 is never edited).

*This document records and validates the specification only. No scenario
generator, simulator, or allocation algorithm consumes this environment in
this migration.*
