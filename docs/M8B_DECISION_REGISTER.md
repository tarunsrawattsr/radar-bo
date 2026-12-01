# M8B Decision Register (M8A-R1 deliverable)

_One entry per outstanding scientific decision. NOTHING here is adopted: every entry
requires explicit user approval before any code change or experiment uses it. Each
entry states the source-paper evidence (version-explicit), the available alternatives,
their advantages/limitations, a recommendation ONLY where the evidence supports one,
dependencies, required validation, and whether approval is required. Understandable
independently of the project conversation._

Statuses: `UNRESOLVED` (no value; stays None), `RESOLVED-PRESERVED` (accepted
ambiguity resolution, listed for completeness — NOT reopenable without new evidence),
`PROPOSED` (a documented proposal awaiting approval).

_M8A-R1 final pass (2026-11-26): the register was reconciled with the cross-verification
report's DR-01…DR-15 claim — the file ended at DR-14, so the missing outstanding decision
was ADDED as DR-15 (original proposed research scope; nothing adopted). DR-07's
normalization semantics were corrected (normalization rescales terms, not the coefficient;
the tracking term keeps its negative sign under maximization; no automatic transferability
claim; still NOT implemented). All entries still require explicit user approval._

_M8A-R1-P update (2026-11-26): the user approved three numerical research parameters
(carrier frequency 3.5 GHz; RCS interval [0.004, 0.007] m² as ordered bounds; system noise
temperature 273 K) — recorded with `user_approved` provenance in the canonical register;
`scanning.wavelength` is resolved by derivation (c/f). Per-decision impact: DR-06 is
PARTIALLY ADVANCED but STILL BLOCKS M8B (4 hardware symbols, beam spacing, S₀, the
detector triple, and the operational RCS value/distribution remain open); DR-15 is
ADVANCED in evidence (corridor papers reviewed, parameters recorded) but unchanged as a
decision; DR-01–DR-05 and DR-07–DR-14 are UNCHANGED by these approvals. No decision is
marked fully resolved by the approvals; no mathematical model is considered resolved
because individual parameters were approved.

_M8A-R1-P FINAL CORRECTIONS (2026-11-26, review of 02c002c): configuration-layer
hardening only — effective-wavelength resolution (a frequency-derived wavelength now
resolves through `ensure_resolved`), exact-constant enforcement (c and k_B canonical,
overrides rejected), approval-provenance discipline (modified values never inherit the
user-approval record), scalar-vs-interval RCS consistency, and non-finite/assignment
validation. DR statuses are UNCHANGED by these corrections; DR-06 remains partially
advanced and still blocking; no new decision, value or adoption.

_M8A-R1-P ACCEPTANCE ROUND (2026-11-26): `final_updated_paper.pdf` became available
(commit `4603d31`) and was directly verified — its 3.5 GHz FR1 cellular carrier
SUPPORTS the user-approved radar frequency (approval remains the active provenance);
two literature entries added under `comm_scenario_rawat2026.*` (communications domain,
never substituted into the radar model). DR statuses are UNCHANGED. A consolidated
summary of all 15 decisions in dependency order is available in
`docs/M8B_DECISION_SUMMARY.md` (nothing adopted there either)._

_M8B PARAMETER RESOLUTION (2026-11-26): the user's "M8B — Final Parameter Resolution
and Configuration Instructions" explicitly approved a comprehensive parameter set
(user/supervisor approvals recorded in the register). DR-01 is RESOLVED as a
literature-supported SYNTHETIC NORMALIZATION (reference SNR = 1 (0 dB), Schöpe 2021
precedent — explicitly NOT a calibrated physical reference SNR). DR-02 is RESOLVED as
the non-uniform baseline weight set {1, 3, 5} (Lu training weights) with a documented
assignment policy; uniform weights retired as the primary proposed configuration.
DR-03 is RESOLVED as the approved measurement-derived finite-difference methodology
(extended Lu et al., arXiv:2606.05526). DR-04 is RESOLVED as a literature-supported
candidate (velocity variance 100 (m/s)^2/axis applied; the published candidate
covariance diag(10000, 10000, 100, 100) evaluated and NOT auto-adopted; transfer not
assumed). DR-05 is RESOLVED (P_f = 1e-3 approved). DR-06's PARAMETERS are RESOLVED
(peak power 46 dBm, gains 14 dBi, loss 21 dB, electrical phase delay pi*sin(15 deg)
stored separately, S_0 = 0.1 km^2, scalar RCS 0.005 m^2 with preserved bounds,
P_d = 0.9, P_f = 1e-3, SNR_min = 10.7 dB; detector compatibility verified via
Albersheim: 10.723 dB for N=1 nonfluctuating, +0.023 dB) — the ANGULAR beam spacing
and the beam duration tau_beam remain UNSUPPLIED, and CHAIN ACTIVATION remains the
M8B decision. DR-13's SELECTION PROTOCOL is resolved (COCO-based, Hansen et al.
arXiv:1603.08776); the budget VALUE stays pending. DR-07/08/09/10/11/12/14/15 are
UNCHANGED. All unit conversions are programmatic; no physical-model activation;
parameter resolution does NOT establish physical-model validity._


---

## DR-01 — Reference SNR (SNR₀)

- **Parameter/assumption:** `tracking.reference_snr` — reference linear SNR in Eq. (5).
- **Status:** RESOLVED (M8B, 2026-11-26) as a literature-supported SYNTHETIC
  NORMALIZATION value: SNR0 = 1 (0 dB), Schöpe et al. (2021) precedent — the physical
  reference SNR remains unresolved until independently justified (register:
  `tracking.reference_snr`, source `paper_schope_2021`).
- **Source-paper evidence:** required by ICC Eq. (5) and used by the extended version;
  absent from ICC (verified against the PDF, M8A-R1) AND from extended Table III
  (verified 2026-11-26). Genuinely missing in both versions.
- **Alternatives:** (a) leave unresolved (current) — synthetic paths needing Eq. (5)
  supply an explicitly synthetic SNR0; (b) derive from a link-budget using the
  Table I symbols — impossible without hardware values (DR-06); (c) approve a
  synthetic scenario value with provenance.
- **Advantages/limitations:** (a) honest, blocks absolute-noise claims; (b) not
  derivable; (c) enables reproduction-flavored experiments but the value remains a
  research assumption, never "the paper's value".
- **Recommendation:** (a) until a physical scenario definition exists; (c) only with
  an explicit labeled value.
- **Dependencies:** independent of DR-06.
- **Required validation:** if (c): sensitivity sweep (log-spaced) before any
  comparative use.
- **Approval required:** YES (any numerical resolution).

## DR-02 — Per-task utility weights w_n

- **Parameter/assumption:** `resource.task_utility_weights` (Eq. (23) aggregate).
- **Status:** RESOLVED (M8B, 2026-11-26): non-uniform approved; baseline set = the Lu
  training weights {1, 3, 5} with the documented `seeded_random_draw_from_set` policy
  (identical weights under identical comparison conditions; no invented priority
  semantics); uniform weights RETIRED as the primary proposed configuration
  (register: `resource.task_utility_weight_set` + `..._assignment_policy`).
- **Source-paper evidence:** symbolic in the model; TRAINING weights drawn from
  {1, 3, 5} (ICC Sec. VI, PDF-verified); TESTING weights time-varying per Eqs. (31)–(32)
  (distance-to-radar/asset rule + approaching-target bonus, cap 10, from ESTIMATED
  quantities) — recorded as register facts (`paper_lu_2024.training_weight_set`,
  `paper_lu_2024.testing_weight_rule`), not adopted.
- **Alternatives:** (a) uniform default (current); (b) reproduce the testing-weight
  rules Eqs. (31)–(32) inside the estimator-facing snapshot layer; (c) sample weights
  from {1,3,5} per training-style scenario; (d) fixed scenario-specific priority vector.
- **Advantages/limitations:** (a) neutral, no false specificity, but no priority
  structure; (b) faithful to the paper's TEST conditions, requires asset definition +
  estimator plumbing; (c) faithful to TRAINING conditions only; (d) arbitrary unless
  scenario-derived.
- **Recommendation:** (b) IF a reproduction-flavored milestone is approved (it is the
  paper's own testing definition and uses estimated quantities, consistent with our
  truth-inaccessibility guarantee); otherwise (a).
- **Dependencies:** (b) requires the asset-location concept (scenario definition).
- **Required validation:** weight-sensitivity study before any comparative claim;
  verify Eq. (31)–(32) implementation against hand-computed cases.
- **Approval required:** YES.

## DR-03 — Measurement-driven initialization velocity prior (mean)

- **Parameter/assumption:** `tracking.measurement_driven_initial_velocity`.
- **Status:** RESOLVED (M8B, 2026-11-26): methodology (b) approved — measurement-driven
  initialization via the extended-Lu finite-difference estimator over valid observations,
  no ground-truth access (register: `tracking.initialization_methodology`); no configured
  prior mean is required anymore.
- **Source-paper evidence:** ICC inits state to zero (diagnostic profile); extended
  version estimates initial velocity from the last two valid measurements (may be
  non-consecutive, e.g. VVXV patterns) — PDF-verified both.
- **Alternatives:** (a) per-scenario synthetic prior (current operational path);
  (b) first-two-observations finite-difference estimator (the extended version's own
  approach); (c) zero-velocity prior with large variance.
- **Advantages/limitations:** (a) simple, honest, but scenario-invented; (b)
  paper-aligned and measurement-driven (no scenario invention), but biased under
  missed detections and noise; (c) robust but slow transients.
- **Recommendation:** (b), mirroring the extended version's documented method.
- **Dependencies:** DR-04 (variance consistency).
- **Required validation:** initialization-transient sensitivity study (assumptions
  §8/V2); bias analysis under missed-detection patterns.
- **Approval required:** YES.

## DR-04 — Initialization covariance P₀ for the operational profile

- **Parameter/assumption:** `tracking.measurement_driven_initial_velocity_variance`
  (+ position-variance companion).
- **Status:** RESOLVED (M8B, 2026-11-26) as a LITERATURE-SUPPORTED CANDIDATE: velocity
  variance 100 (m/s)^2 per axis applied (published candidate diag(10000, 10000, 100, 100),
  state ordering [x, y, vx, vy] verified); the published POSITION block is evaluated,
  NOT auto-adopted (position uncertainty remains observation-derived); transfer to our
  scenario NOT assumed; NEES validation required before comparative use
  (register: `tracking.measurement_driven_initial_velocity_variance` +
  `..._covariance_candidate`).
- **Source-paper evidence:** ICC uses identity P₀ (paper-reference profile,
  PDF-verified); extended version uses empirical diag([10000, 10000, 100, 100])
  (extended Eq. (14), "initialized empirically").
- **Alternatives:** (a) per-scenario values (current); (b) adopt the extended
  diag([1e4, 1e4, 1e2, 1e2]) candidate; (c) tie to the first-observation covariance
  ratio (proposed); (d) identity (paper-reference).
- **Advantages/limitations:** (b) author-sourced for THEIR scenario and unit regime —
  plausible but scenario-dependent; (c) self-consistent with the observation noise
  (no invented constants), needs derivation care; (d) paper-faithful diagnostic only.
- **Recommendation:** (c) for the operational profile (dimensionally self-consistent);
  (b) acceptable as an explicitly labeled reproduction-flavored alternative.
- **Dependencies:** DR-03; note β/cost-scale coupling only through estimator
  transients.
- **Required validation:** V2 estimator-consistency battery (NEES) with the chosen P₀.
- **Approval required:** YES.

## DR-05 — False-alarm probability P_f (candidate)

- **Parameter/assumption:** `scanning.false_alarm_probability`.
- **Status:** RESOLVED (M8B, 2026-11-26): P_f = 1e-3 approved (the extended-version
  candidate became an approved selection); the detector model itself remains NOT
  implemented (activation = M8B decision) — the approved (P_d, P_f, SNR_min) triple is
  statistically compatible (Albersheim N=1 nonfluctuating: 10.723 dB vs 10.7 dB).
- **Source-paper evidence:** no value in the ICC paper; extended version uses
  P_f = 1e-3 in ITS simulations (Sec. III-D, PDF-verified 2026-11-26) with
  uniformly-distributed false-alarm measurements.
- **Alternatives:** (a) stay unresolved (current — no detector implemented);
  (b) adopt P_f = 1e-3 when (and only when) the detector chain (DR-06) is approved.
- **Advantages/limitations:** (a) honest; (b) author-sourced but tied to their
  detector/lookup-table design and scenario.
- **Recommendation:** (a) now; (b) bundled with DR-06 approval.
- **Dependencies:** DR-06.
- **Required validation:** Shnidman-lookup implementation tests; false-track rate
  sensitivity.
- **Approval required:** YES.

## DR-06 — Physical scanning chain activation (Eqs. (16)–(20) + Shnidman detector)

- **Parameter/assumption:** the `scanning.*` parameters + detector model.
- **Status:** PARAMETERS RESOLVED (M8B, 2026-11-26); chain ACTIVATION still NOT
  implemented (synthetic provider only, labeled). Approved: peak power 46 dBm (-> W
  programmatic), Tx/Rx gains 14 dBi, loss 21 dB, electrical phase delay pi*sin(15 deg)
  (stored SEPARATELY from the angular beam spacing), S_0 = 0.1 km^2 (horizontal area),
  scalar RCS 0.005 m^2 (inside the preserved bounds), P_d = 0.9, P_f = 1e-3,
  SNR_min = 10.7 dB. STILL UNSUPPLIED: the ANGULAR beam spacing [deg] and the beam
  duration tau_beam (Eqs. (16)/(19)/(20) stay blocked).
  **M8A-R1-P update (2026-11-26): PARTIALLY ADVANCED, still blocking** — three parameters
  are now resolved by explicit user approval (`scanning.carrier_frequency_hz` = 3.5 GHz;
  `scanning.system_temperature` = 273 K; `scanning.radar_cross_section_bounds_m2` =
  [0.004, 0.007] m²) and `scanning.wavelength` is resolved by DERIVATION (c/f =
  0.085654988 m, SI-exact c). REMAINING blockers: peak transmit power P_t, transmit and
  receive antenna gains G_t/G_r, loss factor L, beam angular spacing φ, reference area S₀,
  the detection triple P_d/P_f/SNR_min, and the operational single-value RCS (partially
  resolved: approved interval only; value + distribution decision still requires approval).
- **Source-paper evidence:** ICC Table I lists 10 symbols without values (PDF-verified);
  ICC Eqs. (16)–(20) define the chain; Shnidman's equation [12] gives SNR_min for
  (P_d, P_f); Γ = S_max/S_0 (Eq. (21)) with Γ≈1 meaning the intended coverage is met.
  M8A-R1-P: the three UAV-corridor cellular papers (Benzaghta GLOBECOM 2023;
  Karimi-Bidhendi ICC 2023/2025, all SHA-256-pinned) provide CELLULAR deployment and
  channel parameters (stored under `comm_scenario.*`) — explicitly NOT substituted into
  the radar chain; the Lu et al. ICC 2024 paper remains authoritative for the radar
  equations and reports no values for the remaining symbols.
- **Alternatives:** (a) keep synthetic provider (current); (b) implement the chain
  with author-sourced values where available (extended version has NONE either) plus
  approved scenario values; (c) implement parameterized chain, all parameters
  unresolved-None (runs would fail-fast until resolved).
- **Advantages/limitations:** (a) honest, no physical claims possible; (b) enables
  physical Γ semantics but requires the remaining approvals and risks invented hardware
  values; (c) structurally ready but non-runnable until resolution.
- **Recommendation:** none — this is a scope decision, not a parameter choice.
- **Dependencies:** DR-05; every remaining `scanning.*` resolution (list above).
- **Required validation:** radar-range-equation unit checks against hand-computed
  cases; Γ monotonicity in τ_s; separate synthetic/physical output labeling.
- **Approval required:** YES (M8B gate); the M8A-R1-P approvals did NOT activate any
  physical calculation and do not by themselves resolve this decision.

## DR-07 — β normalization plan

- **Parameter/assumption:** `resource.tracking_scanning_tradeoff` (β = 1e6,
  paper-reported, reproduction-only). Dimension (M8A-R1): weight·m² per unit Γ — NOT
  dimensionless.
- **Status:** RESOLVED-PRESERVED as the reproduction value; the NORMALIZATION plan is
  PROPOSED (not implemented).
- **Source-paper evidence:** ICC β = 1e6 with Fig. 5 utility axis ×10⁶ (PDF-verified);
  extended β = 3e4 with the N_miss metric — β is version- and metric-dependent.
- **Alternatives:** (a) keep literal β for reproduction only (current); (b) normalized
  utility (wᵀc)/c_ref + Γ/Γ_ref with explicit reference scales — NOTE (M8A-R1 final
  pass): normalization changes the SCALES of the two terms, NOT the tradeoff
  coefficient itself; β does not automatically become dimensionless or transferable
  by rescaling the terms, the tracking term KEEPS its NEGATIVE sign under
  maximization (it is a cost; normalization must never flip it), and any
  transferability claim for the resulting coefficient VALUE would still require
  separate validation; (c) per-scenario re-tuned β sweeps.
- **Advantages/limitations:** (a) faithful, non-transferable; (b) scale-robust form
  with explicit reference-scale choices (c_ref, Γ_ref) that are themselves
  assumptions — it does NOT by itself make β transferable, and the coefficient value
  would still need re-validation per scenario family; (c) honest per-scenario
  calibration, expensive.
- **Recommendation:** (a) strictly for ICC reproduction; for any NEW scenario family,
  the normalized FORM (b) may be considered only as a proposal — with explicit
  reference scales, the tracking term kept negative under maximization, and no
  automatic transferability claim; (c) remains the honest per-scenario default. No
  favorable-optimizer-driven coefficient selection (prohibited). NOT implemented —
  the normalization is a proposal only and must not be implemented without separate
  review and approval (M8A-R1 final pass reaffirms this).
- **Dependencies:** DR-10 (metric definition), DR-06 (physical Γ semantics).
- **Required validation:** show ranking invariance under scale changes; β
  log-decade sensitivity reported.
- **Approval required:** YES.

## DR-08 — Budget-constraint semantics for future experiments

- **Parameter/assumption:** `discounted_cumulative` (ICC Eq. (22), paper default,
  locally non-decidable) vs `hard_per_slot` (proposed BO-profile, locally decidable).
- **Status:** RESOLVED-PRESERVED (both implemented, non-equivalent, never conflated).
- **Source-paper evidence:** ICC Eq. (22) is the discounted form with γ = 0.9
  (PDF-verified); the extended version retains the CMDP framing.
- **Alternatives:** (a) discounted default (current) — paper-faithful, but BO
  candidates cannot be locally feasibility-checked; (b) hard_per_slot — decidable,
  stricter; (c) report both for every future comparative experiment.
- **Advantages/limitations:** (b) enables the M8A hard-per-slot profile but excludes
  allocations Eq. (22) would allow; (c) transparent but doubles cost.
- **Recommendation:** (c) whenever comparisons are reported operationally; (b) only
  with the labeling "proposed stricter profile".
- **Dependencies:** none new.
- **Required validation:** V3 boundary cases (already specified) per semantics.
- **Approval required:** YES (for any switch of the operational default).

## DR-09 — Tracking-state extension (fixed-altitude / 3-D)

- **Parameter/assumption:** planar 4-D state (current) vs fixed-altitude 6-D vs
  general 3-D.
- **Status:** PROPOSED requirements recorded (assumptions §10); nothing implemented.
- **Source-paper evidence:** ICC model is explicitly planar (PDF-verified §II); the
  extended UCA model sweeps 360° azimuth — elevation unmeasured.
- **Alternatives:** (a) stay planar (current); (b) fixed-altitude extension (slant
  range + azimuth); (c) general 3-D (requires elevation measurement — observability
  constraint).
- **Advantages/limitations:** (b) moderate change, scenario-relevant for UAV
  altitudes; (c) partially unobservable without elevation sensors — structural risk.
- **Recommendation:** (b) only if a UAV-altitude scenario is approved, AFTER the
  recorded requirements (measurement model first, observability check, Q/R
  dimensional redo, new references — no reuse of planar references).
- **Dependencies:** scenario definition; new benchmark references.
- **Required validation:** observability analysis; full dimensional re-analysis;
  fresh synthetic validation battery.
- **Approval required:** YES.

## DR-10 — Scanning-metric definition for any future corridor-style problem

- **Parameter/assumption:** Γ = S_max/S_0 (ICC Eq. (21), implemented, ICC-faithful)
  vs missed-count N_miss (extended Eq. (19)) vs corridor SINR-statistics
  ([Benz2023] domain: median/bottom-percentile dB).
- **Status:** Γ implemented + synthetic provider (labeled); others NOT implemented.
- **Source-paper evidence:** ICC Γ with Γ≈1 semantics (PDF-verified); the AUTHORS
  THEMSELVES replaced Γ with N_miss in the extended version — direct evidence the
  metric is scenario-definitional; [Benz2023] uses mean-SINR mixes in dB.
- **Alternatives:** (a) Γ (current); (b) N_miss reproduction (needs a detection
  model → DR-06); (c) corridor percentile-SINR metric (different units, needs its own
  normalization + β-compatibility statement per assumptions §11).
- **Advantages/limitations:** (a) implemented and ICC-faithful but physically
  meaningless until DR-06; (b) operationally meaningful, heavier machinery; (c)
  matches the BO paper's domain, incompatible units with the radar utility.
- **Recommendation:** keep (a) for the reproduced problem; any corridor metric (c)
  must define quantity/statistic/normalization/β-compatibility in its specification
  before implementation.
- **Dependencies:** DR-06 for (b); DR-07 for any β coupling.
- **Required validation:** units/normalization statement review; synthetic outputs
  never labeled as detection performance.
- **Approval required:** YES.

## DR-11 — Deterministic direct-search control for future comparisons

- **Parameter/assumption:** the missing control method identified by the honest
  BO-suitability review (assumptions §14): cheap deterministic benchmarks are the
  regime where direct methods compete.
- **Status:** PROPOSED (not implemented).
- **Source-paper evidence:** [Benz2023] motivates BO for expensive/stochastic
  objectives (PDF-verified); our benchmarks are cheap/deterministic — the paper's
  own framing does NOT cover our regime. README non-negotiable: "BO's benefit
  relative to direct optimization must be measured, especially for inexpensive
  objectives."
- **Alternatives:** (a) coordinate/pattern search on the same budget; (b) enumeration
  where the discrete space is small; (c) scipy Nelder-Mead/L-BFGS-B adapted to
  constraints (complete-vector feasibility).
- **Advantages/limitations:** (a) budget-fair, structure-agnostic, cheap; (b) exact
  but only for tiny spaces; (c) established but constraint handling needs care and
  it is not budget-comparable per iteration.
- **Recommendation:** (a), implemented against the shared problem interface with the
  shared-initial-design harness (it can consume the shared design as its starting
  point — separately identified, like random_search_shared_start).
- **Dependencies:** none (reuses existing harness).
- **Required validation:** its own determinism/reproducibility tests; pre-registered
  comparison protocol (V4).
- **Approval required:** YES (any new algorithm entering comparisons).

## DR-12 — Shared-start random search as a standard comparator

- **Parameter/assumption:** `random_search_shared_start` (M8A-R1: authoritative
  shared design evaluated first, remaining budget uniform random; separately
  identified from plain `random_search`, which stays independent).
- **Status:** IMPLEMENTED (M8A-R1) — usage in future comparisons is the decision.
- **Source-paper evidence:** none — this is OUR fairness methodology (proposed),
  built so comparisons isolate the search strategy from the initial phase.
- **Alternatives:** (a) plain RS only (independent comparator, current default);
  (b) shared-start RS in every BO comparison (isolates strategy from initial design);
  (c) both reported side by side.
- **Advantages/limitations:** (b) removes initial-design confounding but makes RS
  "helped" by BO-designed starts — no longer a fully independent baseline; (a) keeps
  independence but conflates initial-phase quality; (c) transparent, slightly more
  compute.
- **Recommendation:** (c) — report both, with (b) labeled as shared-start and (a) as
  the independent baseline.
- **Dependencies:** none (implemented).
- **Required validation:** done (12 R1 regression tests; identical initial phase
  verified vs BO).
- **Approval required:** YES (for making it a standard comparison arm).

## DR-13 — Evaluation-budget policy

- **Parameter/assumption:** `optimization.evaluation_budget` (unresolved by design;
  per-experiment setting).
- **Status:** SELECTION PROTOCOL RESOLVED (M8B, 2026-11-26, COCO-based per Hansen et al.
  arXiv:1603.08776 — dimension-dependent preliminary benchmarking, budget fixed BEFORE
  comparative experiments, equivalent budgets across algorithms, never arbitrary);
  the concrete budget VALUE remains pending (per-experiment setting). M8A-R1 fixed the
  framework so legitimate early stopping (patience/runtime/iteration caps) is
  classified COMPLETED-early, not failed.
- **Source-paper evidence:** papers use solver-specific budgets (DQN episodes /
  BO iterations ≤ 170 for Benzaghta convergence, PDF-verified).
- **Alternatives:** (a) fixed per-experiment budgets, pre-registered (current);
  (b) compute-budget matching (equal wall-clock instead of equal evaluations) —
  rejected for comparability reasons unless separately justified; (c) convergence-
  adaptive stopping (patience) with budget caps.
- **Advantages/limitations:** (a) clean attribution, arbitrary magnitudes;
  (b) resource-realistic but conflates algorithm and implementation speed; (c)
  realistic but complicates paired statistics (different attempted counts per arm —
  now measurable thanks to the R1 classification).
- **Recommendation:** (a) for comparative archives; (c) allowed with
  `early_completion` metadata and descriptive-only statements.
- **Dependencies:** none.
- **Required validation:** attempted-vs-budget audit per run (now automated).
- **Approval required:** YES (per experiment family).

## DR-14 — Dwell action set for synthetic scenarios

- **Parameter/assumption:** `resource.dwell_time_action_set` = {0.1 … 1.0} s
  (Lu et al. ICC 2024, Section V, Subsection A, item 2) "Action", PDF p. 4 —
  PDF-verified in M8A-R1 and re-verified by direct PDF inspection in the
  M8A-R1-P acceptance-errata round; register was always correct — the M8A DOCUMENTS
  wrongly said "{0, 0.5, …, 25}" and were corrected in M8A-R1).
- **Status:** RESOLVED-PRESERVED (paper-verified set).
- **Source-paper evidence:** ICC action definition, ten levels in [0.1, 1] s;
  extended version uses continuous τ ∈ [0, T₀] (DDPG).
- **Alternatives:** (a) keep the ICC discrete set (current); (b) add a continuous
  relaxation for extended-style experiments.
- **Advantages/limitations:** (a) paper-faithful; discrete granularity bounds the
  achievable allocation; (b) matches the extended solver's space but departs from the
  ICC formulation and changes feasibility structure.
- **Recommendation:** (a); (b) only under an explicitly labeled extended-version-style
  configuration.
- **Dependencies:** none.
- **Required validation:** feasibility/coverage tests already exist for the discrete
  set.
- **Approval required:** YES (for (b)).

## DR-15 — Original proposed research scope (application to the physical radar corridor scenario)

- **Parameter/assumption:** the ORIGINAL proposed research direction — applying the
  validated framework to the physical radar power-allocation / UAV-corridor sensing
  scenario (application-specific optimization, corridor sensing optimization,
  large-scale application experiments).
- **Status:** OUT OF SCOPE for M1–M8A by explicit gate decisions; recorded here as an
  outstanding decision so the register represents ALL outstanding scientific
  decisions (added in the M8A-R1 final pass; nothing adopted). **M8A-R1-P update
  (2026-11-26): ADVANCED in evidence — three radar parameters are now user-approved
  (frequency, RCS bounds, system temperature), the wavelength is derived, and FOUR
  UAV-corridor reference papers are reviewed and SHA-256-pinned with their deployment
  parameters recorded under `comm_scenario.*`; the decision itself is UNCHANGED and
  still requires explicit user approval (M8B gate).**
- **Source-paper evidence:** the available source papers describe physical scenario
  setups (ICC: radar sensing/tracking parameters, Table II; Benzaghta GLOBECOM: corridor
  geometry, Table I — hex ISD 500 m, 4 corridors, 50 UAVs/corridor, 3 sectors/site,
  46 dBm, PDF-verified; Karimi-Bidhendi ICC 2023/2025: corridor deployment geometry and
  3GPP channel parameters, PDF-verified, SHA-256-pinned; `final_updated_paper.pdf`
  UNAVAILABLE in the workspace — reported, not inferred). The repository currently
  implements NO physical scenario:
  all executed experiments are synthetic benchmarks with explicit no-radar-claims
  labels.
- **Alternatives:** (a) keep the synthetic-only scope until every physical parameter
  the scenario needs is resolved (current default — 12 `scanning.*` parameters and
  `tracking.reference_snr` remain UNRESOLVED-by-design in the provenance register);
  (b) application experiment AFTER (i) the physical scanning chain (DR-06) is
  approved AND (ii) the missing physical values are SUPPLIED by the user (never
  invented, never replaced by arbitrary constants, illustrative assumptions never
  presented as standard values); (c) a narrow pilot reproducing a published scenario
  configuration (e.g. Benzaghta Table I geometry with BO over tilts/powers) under an
  explicitly labeled configuration.
- **Advantages/limitations:** (a) honest to current evidence; no physical claims;
  (b) fulfils the original research aim but requires hardware-level inputs the
  repository cannot derive; (c) feasible with published parameters but is a
  reproduction of ANOTHER paper's scenario, not the ICC tracking task, and must not
  be presented as validation of the physical model.
- **Recommendation:** none beyond the default (a) — the choice between (b) and (c)
  depends on user-supplied parameter availability and research priorities; the
  repository deliberately does not recommend an application timeline.
- **Dependencies:** DR-06 (physical chain), DR-10 (corridor metric), all unresolved
  `scanning.*` parameters, and the M8B approval gate itself (no M8B work starts
  without explicit approval of the scientific assumptions and proposed model
  specifications).
- **Required validation:** for (b)/(c): end-to-end validation plan
  (`docs/APPLICATION_VALIDATION_PLAN.md`) plus scenario-specific falsifiable checks;
  none executable until the dependencies are resolved.
- **Approval required:** YES (explicit user approval; M9 checklist item in README).

- **ENVIRONMENT SUPERSESSION NOTE (configuration migration, 2026-11-26):** the
  ENVIRONMENT definition that this scope would apply to is no longer the
  literature-mapped M8D–M10 corridor geometry: the user's FINAL simulation
  environment specification (4 corridors 800 m × 40 m, heights {120, 150} m,
  radar (0, 0), counts {4, 6, 10}) is now the authoritative forward-looking
  environment source (see DR-16 and `docs/FINAL_SIMULATION_ENVIRONMENT.md`).
  Historical M8D–M10 results remain attributable to the configuration under
  which they were generated (unchanged). DR-15's SCOPE decision itself is
  UNCHANGED and still requires explicit approval.

## DR-16 — Source of authority for the simulation environment definition

- **Parameter/assumption:** which document/definition governs the simulation
  environment (geometry, populations, initialization rules) for FUTURE work.
- **Status:** RESOLVED-PRESERVED (2026-11-26): the user's final simulation
  environment specification received in the environment-replacement task is the
  AUTHORITATIVE source, recorded verbatim in
  `docs/FINAL_SIMULATION_ENVIRONMENT.md` with provenance source
  `user_final_environment_spec`. This resolves ONLY the question of authority.
  The specification's interpretation ambiguities (issue register ISS-001…ISS-011
  in that document) remain UNRESOLVED and BLOCK activation — they are separate
  outstanding items awaiting explicit user approval, and nothing about them is
  adopted here.
- **Source-paper evidence:** none — these values are user-specified and are NOT
  attributed to any reference paper (the papers do not state them). The
  literature-mapped corridor figures (Benzaghta/Karimi/Rawat: 750 m extent,
  500 m ISD, heights, counts 5/10/50) remain recorded as HISTORICAL context for
  the M8D–M10 environment only.
- **Superseded prior decisions/assumptions:** any prior forward-looking reading
  of the M8D–M10 literature-mapped corridor geometry (E2) or the synthetic
  planar environment (E1) as "the current research environment" is SUPERSEDED.
  Historical environments remain preserved in place for reproducibility; no
  historical result, record, or configuration was modified.
- **Alternatives:** (a) adopt the user specification as authoritative with an
  explicit issue register and closed activation gate (APPROVED approach —
  implemented); (b) merge old and new environment assumptions (REJECTED by the
  migration task: "Do not combine old and new environment assumptions").
- **Dependencies:** ISS-001…ISS-011 (activation gate), DR-15 (application
  scope), DR-06 (physical chain — unchanged), model/optimization decisions
  (unchanged).
- **Required validation:** generic configuration tests
  (`test_spatial_region_validation.py`, `test_final_environment_config.py`) —
  executed in the migration regression; application-level validation of E3 is
  NOT started (out of scope until the gate opens).
- **Approval required:** interpretation approvals for each blocking ISS item
  before activation; the authority question itself is already user-directed.
