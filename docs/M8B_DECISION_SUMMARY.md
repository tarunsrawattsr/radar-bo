# M8B Decision Summary — all 15 decisions in dependency order

_Generated for the M8A-R1-P acceptance round (2026-11-26) from
`docs/M8B_DECISION_REGISTER.md` (the authoritative, fully-detailed register). This
summary ADOPTS NOTHING: every decision still requires explicit user approval where
marked. Understandable independently of the project conversation._

**Provenance context (what is already approved/resolved):** the user approved the radar
carrier frequency 3.5 GHz, the ordered RCS interval [0.004, 0.007] m² and the system
noise temperature 273 K (`user_approved`); the wavelength is derived (c/f = 0.085654988
m, SI-exact c); the exact constants c = 299,792,458 m/s and k_B = 1.380649e-23 J/K are
canonical. Accepted ambiguity resolutions preserved (NOT reopenable): σ_w read as
table variance 25 (m/s²)²; inverse-SNR measurement variance (Eq. (6) = division,
visually verified); zero-vector initialization as diagnostic-only; discounted-cumulative
budget default; Γ = S_max/S_0 uncapped; dwell set {0.1 … 1.0} s; β = 1e6 as the ICC
reproduction value. The operational scalar RCS stays unresolved (partially resolved by
the approved bounds); 15 register entries are unresolved (14 fully + 1 partial). The
provenance register holds 105 entries; the canonical generator computes the counts.

**M8B RESOLUTION UPDATE (2026-11-26):** the "M8B — Final Parameter Resolution and
Configuration Instructions" explicitly approved a comprehensive parameter set, which
RESOLVES the following decisions at the configuration layer (status lines below are
updated; full detail in `docs/M8B_DECISION_REGISTER.md` and the provenance register,
113 entries / 5 value-None): **DR-01** (reference SNR = 1 (0 dB) as a literature-supported
SYNTHETIC NORMALIZATION, Schöpe 2021 precedent — NOT calibrated physical); **DR-02**
(non-uniform baseline {1, 3, 5} + documented seeded-draw policy); **DR-03**
(measurement-derived finite-difference initialization methodology); **DR-04** (velocity
variance 100 (m/s)^2 applied; published candidate covariance evaluated, NOT auto-adopted);
**DR-05** (P_f = 1e-3 approved); **DR-06** (all hardware/detector PARAMETERS approved —
46 dBm, 14 dBi Tx/Rx, 21 dB loss, electrical phase delay pi*sin(15 deg), S_0 = 0.1 km^2,
scalar RCS 0.005 m^2, P_d = 0.9, P_f = 1e-3, SNR_min = 10.7 dB with Albersheim
compatibility verified — angular beam spacing and beam duration tau_beam remain
UNSUPPLIED, chain ACTIVATION still an M8B decision); **DR-13** (COCO-based
evaluation-budget PROTOCOL resolved; value pending). DR-07/08/09/10/11/12/14/15
UNCHANGED. No physical-model activation; parameter resolution does NOT establish
physical-model validity.

**Presentation order used below** (documents are ordered so each decision appears
after the decisions it depends on; within a JOINT GROUP the order is arbitrary and
carries no precedence):
DR-08 → DR-13 → DR-11 → DR-12 → DR-14 → DR-09 → DR-01 → (DR-03 ↔ DR-04) → DR-02 →
(DR-05 ↔ DR-06) → (DR-10 ↔ DR-07) → DR-15.

**Joint decision groups (mutually dependent — decided together, not in isolation):**

1. **DR-03 ↔ DR-04 — initialization assumptions.** The velocity prior (DR-03) and the
   initialization covariance P₀ (DR-04) must be consistent with each other (a
   measurement-driven mean needs a matching variance); they are one joint decision.
2. **DR-05 ↔ DR-06 — detector and scanning assumptions.** The false-alarm probability
   (DR-05) only becomes operational inside the physical scanning chain (DR-06); DR-06's
   SNR_min in turn depends on the chosen (P_d, P_f) pair — one joint decision.
3. **DR-07 ↔ DR-10 — utility normalization and metric definition.** The β normalization
   proposal (DR-07) is meaningless without the metric it normalizes (DR-10 defines Γ vs
   N_miss-style metrics); any metric switch changes β's semantics — one joint decision.

All other dependency declarations are one-directional (e.g., DR-02 depends on the
DR-15 scenario definition; DR-15 depends on DR-06/DR-10 as gates) or independent
(DR-01, DR-08, DR-09, DR-11, DR-12, DR-13, DR-14).

**Genuine implementation blockers vs later-comparative decisions:** the only decisions
that BLOCK physical-model implementation are the joint groups (DR-03 ↔ DR-04) for
measurement-driven initialization, (DR-05 ↔ DR-06) for the detector/scanning chain, and
DR-01 for any work using the absolute measurement-noise scale. The remaining decisions
(DR-02, DR-07, DR-08, DR-10, DR-11, DR-12, DR-13, DR-14, and DR-09 unless 3-D scenarios
are approved) are needed only when later comparative or application experiments are
designed — they do not block implementation work that stays within the already-approved
synthetic configuration. Nothing in this document resolves or adopts any decision.

Legend for "M8B gate": **mandatory** = must be approved/resolved before the
corresponding M8B work can start; **deferrable** = can be decided later without
blocking the rest of M8B design, as long as the dependent scope is not exercised.

---

## DR-08 — Budget-constraint semantics (independent; foundational)

- **Status:** RESOLVED-PRESERVED (both semantics implemented, never conflated).
- **Approved assumptions:** none new; γ = 0.9 discounted default is the paper default.
- **Evidence:** ICC Eq. (22) discounted form γ = 0.9 (PDF-verified); extended version retains the CMDP framing.
- **Unresolved quantities:** none in the semantics itself.
- **Alternatives:** (a) discounted_cumulative (current default); (b) hard_per_slot (stricter, locally decidable); (c) report both per comparison.
- **Recommendation:** (c) for operational comparisons; (b) only labeled "proposed stricter profile".
- **Dependencies:** none.
- **Required validation:** V3 boundary cases per semantics (already specified).
- **Approval required:** YES, for any switch of the operational default.
- **M8B gate:** deferrable (approval only needed if the default is switched or (b) is used operationally).

## DR-13 — Evaluation-budget policy (independent)

- **Status:** SELECTION PROTOCOL RESOLVED (M8B, COCO-based per Hansen et al.
  arXiv:1603.08776); the concrete budget VALUE remains pending (per-experiment setting,
  fixed via the pre-registered protocol BEFORE comparative experiments; never arbitrary).
- **Approved assumptions:** none (deliberately per-experiment).
- **Evidence:** papers use solver-specific budgets (DQN episodes; Benzaghta convergence ≤ 170 iterations, PDF-verified).
- **Unresolved quantities:** the actual budget value(s) for any M8B experiment family.
- **Alternatives:** (a) fixed pre-registered budgets (current); (b) compute-budget matching (rejected unless justified); (c) convergence-adaptive stopping with caps.
- **Recommendation:** (a) for comparative archives; (c) allowed with `early_completion` metadata and descriptive-only statements.
- **Dependencies:** none.
- **Required validation:** attempted-vs-budget audit per run (automated since the M8A-R1 final pass).
- **Approval required:** YES, per experiment family.
- **M8B gate:** the PROTOCOL is satisfied (resolved + documented); executing it to fix the budget remains required before the FIRST comparative experiment is designed.

## DR-11 — Deterministic direct-search control for future comparisons (independent)

- **Status:** PROPOSED (requirements recorded; nothing adopted).
- **Approved assumptions:** none.
- **Evidence:** none in the papers — our comparison methodology proposal.
- **Unresolved quantities:** whether deterministic direct search enters M8B comparisons and with which settings.
- **Alternatives:** (a) BO vs random search only; (b) add deterministic direct search as an additional arm; (c) defer.
- **Recommendation:** (b) IF M8B includes algorithm-comparison claims; otherwise defer.
- **Dependencies:** none.
- **Required validation:** determinism and accounting audits (framework-level, exist).
- **Approval required:** YES.
- **M8B gate:** deferrable (needed only when comparison arms are fixed).

## DR-12 — Shared-start random search as a standard comparator (independent; implemented)

- **Status:** IMPLEMENTED (M8A-R1); its STANDARD USE in comparisons is the decision.
- **Approved assumptions:** none beyond the implementation.
- **Evidence:** none in the papers — our fairness methodology (authoritative shared design evaluated first, remaining budget uniform random).
- **Unresolved quantities:** none technical; only the usage decision.
- **Alternatives:** (a) plain RS only; (b) shared-start RS in every BO comparison; (c) report both side by side.
- **Recommendation:** (c) — report both, labeled.
- **Dependencies:** none (implemented; 12 regression tests).
- **Required validation:** done.
- **Approval required:** YES (for making it a standard arm).
- **M8B gate:** deferrable (needed when comparison arms are fixed).

## DR-14 — Dwell action set for synthetic scenarios (independent)

- **Status:** RESOLVED-PRESERVED (paper-verified discrete set).
- **Approved assumptions:** none (paper value preserved).
- **Evidence:** Lu et al. ICC 2024, Section V, Subsection A, item 2) "Action": dwell τ ∈ [0.1, 1] quantized into ten levels {0.1 … 1.0} s (PDF p. 4 / printed p. 2788 — verified in M8A-R1 and re-verified by direct PDF inspection in the acceptance-errata round); extended version uses continuous τ ∈ [0, T₀] (DDPG).
- **Unresolved quantities:** none for the discrete set; a continuous relaxation would be new.
- **Alternatives:** (a) keep the ICC discrete set (current); (b) add a continuous relaxation under an extended-style labeled configuration.
- **Recommendation:** (a); (b) only explicitly labeled.
- **Dependencies:** none.
- **Required validation:** feasibility/coverage tests exist for the discrete set.
- **Approval required:** YES (for (b)).
- **M8B gate:** deferrable.

## DR-09 — Tracking-state extension (fixed-altitude / 3-D) (scope; independent)

- **Status:** PROPOSED requirements recorded (assumptions §10); nothing implemented.
- **Approved assumptions:** none.
- **Evidence:** ICC model is explicitly planar (PDF-verified § II); the extended UCA model sweeps 360° azimuth — elevation unmeasured.
- **Unresolved quantities:** whether any M8B scenario needs slant range/elevation; the extension's equations and validation battery.
- **Alternatives:** (a) stay planar (current); (b) fixed-altitude extension (slant range + azimuth); (c) general 3-D (requires elevation measurement — observability constraint).
- **Recommendation:** (b) ONLY if an M8B scenario is defined with non-trivial altitude geometry (e.g. corridor altitudes 150/120 m as in the corridor literature); otherwise (a).
- **Dependencies:** none directly; interacts with DR-15 scenario choice.
- **Required validation:** observability analysis + estimator battery re-run for the extension.
- **Approval required:** YES.
- **M8B gate:** deferrable (mandatory only if a 3-D-ish scenario is approved).

## DR-01 — Reference SNR (SNR₀) (independent; fundamental missing parameter)

- **Status:** RESOLVED (M8B) as a literature-supported SYNTHETIC NORMALIZATION value:
  SNR₀ = 1 (0 dB), Schöpe et al. (2021) precedent — explicitly NOT a calibrated
  physical reference SNR; the physical SNR₀ remains unresolved until independently
  justified.
- **Approved assumptions:** none (SNR₀ was NOT among the approved parameters).
- **Evidence:** required by ICC Eq. (5); absent from ICC (PDF-verified) AND from extended Table III (verified) — genuinely missing in both versions.
- **Unresolved quantities:** `tracking.reference_snr` (linear SNR₀).
- **Alternatives:** (a) leave unresolved (current; synthetic paths needing Eq. (5) supply explicitly synthetic SNR0); (b) derive from a link budget with Table I symbols — impossible without hardware values (DR-06); (c) approve a labeled synthetic scenario value.
- **Recommendation:** (a) until a physical scenario exists; (c) only with an explicit label.
- **Dependencies:** independent of DR-06.
- **Required validation:** if (c): log-spaced sensitivity sweep before comparative use.
- **Approval required:** YES (any numerical resolution).
- **M8B gate:** SATISFIED for synthetic-normalization use (labeled SNR₀ = 1); the
  CALIBRATED physical value remains an open scientific item.

## DR-03 — Measurement-driven initialization velocity prior, mean (depends on DR-04)

- **Status:** RESOLVED (M8B): methodology (b) approved — measurement-driven
  initialization via the extended-Lu finite-difference estimator over valid
  observations, no ground-truth access; no configured prior mean is required anymore.
- **Approved assumptions:** none.
- **Evidence:** ICC initializes state to zero (diagnostic profile, PDF-verified); the extended version estimates initial velocity from the last two valid measurements (possibly non-consecutive) — PDF-verified.
- **Unresolved quantities:** `tracking.measurement_driven_initial_velocity` [m/s].
- **Alternatives:** (a) per-scenario synthetic prior (current operational path); (b) first-two-observations finite-difference estimator (the extended version's own method); (c) zero-velocity prior with large variance.
- **Recommendation:** (b), mirroring the extended version's documented method.
- **Dependencies:** JOINT GROUP with DR-04 — the mean prior and its variance must be chosen consistently (initialization assumptions).
- **Required validation:** initialization-transient sensitivity study; bias analysis under missed-detection patterns.
- **Approval required:** YES.
- **M8B gate:** SATISFIED at the methodology level (approved + recorded); estimator-path wiring is part of M8B proper.

## DR-04 — Initialization covariance P₀, operational profile (depends on DR-03)

- **Status:** RESOLVED (M8B) as a LITERATURE-SUPPORTED CANDIDATE: velocity variance
  100 (m/s)² per axis applied (published candidate diag([10000, 10000, 100, 100]), state
  ordering [x, y, vx, vy] verified); the published POSITION block evaluated, NOT
  auto-adopted; transfer NOT assumed; NEES validation required before comparative use.
- **Unresolved quantities:** `tracking.measurement_driven_initial_velocity_variance` (+ position-variance companion).
- **Alternatives:** (a) per-scenario values (current); (b) adopt the extended diag([1e4, 1e4, 1e2, 1e2]) candidate; (c) tie to the first-observation covariance ratio (proposed); (d) identity (paper-reference diagnostic).
- **Recommendation:** (c) for the operational profile (dimensionally self-consistent); (b) acceptable as a labeled reproduction-flavored alternative.
- **Dependencies:** JOINT GROUP with DR-03 (same initialization-assumption decision); β/cost-scale coupling only through estimator transients.
- **Required validation:** V2 estimator-consistency battery (NEES) with the chosen P₀.
- **Approval required:** YES.
- **M8B gate:** SATISFIED as a candidate (approved + consistency-evaluated); the NEES battery remains required before comparative use.

## DR-02 — Per-task utility weights w_n (depends on the scenario/asset definition)

- **Status:** RESOLVED (M8B): non-uniform approved; baseline = the Lu training weight set
  {1, 3, 5} with the documented `seeded_random_draw_from_set` policy (identical weights
  under identical comparison conditions; no invented priority semantics); the uniform
  default is RETIRED as the primary proposed configuration.
- **Approved assumptions:** none (the uniform default is a labeled software default, not an approval).
- **Evidence:** symbolic in the model; ICC TRAINING weights drawn from {1, 3, 5} (Sec. VI, PDF-verified); TESTING weights time-varying per Eqs. (31)–(32) (distance rule + approaching-target bonus, cap 10, from ESTIMATED quantities) — recorded as register facts, NOT adopted.
- **Unresolved quantities:** `resource.task_utility_weights`.
- **Alternatives:** (a) uniform default (current); (b) reproduce testing-weight rules Eqs. (31)–(32); (c) sample from {1,3,5} (training-style); (d) fixed scenario-specific priority vector.
- **Recommendation:** (b) IF a reproduction-flavored milestone is approved; otherwise (a).
- **Dependencies:** (b) needs the asset-location concept (scenario definition, DR-15).
- **Required validation:** weight-sensitivity study; Eq. (31)–(32) hand-computed checks.
- **Approval required:** YES.
- **M8B gate:** conditionally mandatory — required before any weighted multi-target comparison; deferrable for equal-priority scenarios.

## DR-05 — False-alarm probability P_f (candidate) (depends on DR-06)

- **Status:** RESOLVED (M8B): P_f = 1e-3 approved (the extended-version candidate became
  an approved selection); the detector MODEL remains NOT implemented (activation = M8B
  decision); the approved (P_d, P_f, SNR_min) triple is statistically compatible
  (Albersheim N=1 nonfluctuating: 10.723 dB vs approved 10.7 dB).
- **Approved assumptions:** none.
- **Evidence:** no value in the ICC paper; the extended version uses P_f = 1e-3 (candidate-only) — recorded as a CANDIDATE, never adopted.
- **Unresolved quantities:** `scanning.false_alarm_probability`.
- **Alternatives:** (a) keep unresolved (current); (b) adopt P_f = 1e-3 only when (and only when) the detector chain (DR-06) is approved.
- **Recommendation:** (a) now; (b) bundled with DR-06 approval.
- **Dependencies:** JOINT GROUP with DR-06 — P_f only becomes operational inside the physical scanning chain; SNR_min depends on the chosen (P_d, P_f) pair (detector and scanning assumptions).
- **Required validation:** detector-chain consistency tests (once implemented).
- **Approval required:** YES.
- **M8B gate:** an implementation blocker for any detector-chain work — jointly with DR-06; deferrable while the synthetic provider is used.

## DR-06 — Physical scanning chain activation (Eqs. (16)–(20) + Shnidman detector) — CORE BLOCKER

- **Status:** PARAMETERS RESOLVED (M8B); chain ACTIVATION still NOT implemented (synthetic
  provider only, labeled). Approved: peak power 46 dBm (programmatic W), Tx/Rx gains
  14 dBi (supervisor-directed), loss 21 dB, electrical phase delay pi*sin(15 deg) stored
  separately, S₀ = 0.1 km² (horizontal area), scalar RCS 0.005 m² (inside preserved
  bounds), P_d = 0.9, P_f = 1e-3, SNR_min = 10.7 dB. STILL UNSUPPLIED: the ANGULAR beam
  spacing [deg] and the beam duration τ_beam (Eqs. (16)/(19)/(20) stay blocked).
- **Approved assumptions (relevant subset):** carrier frequency 3.5 GHz, system temperature 273 K, RCS interval [0.004, 0.007] m² (user-approved); wavelength derived (c/f). These do NOT activate the chain.
- **Evidence:** ICC Table I lists 10 symbols without values (PDF-verified); Eqs. (16)–(20) define the chain; Shnidman's equation [12] gives SNR_min for (P_d, P_f); Γ = S_max/S_0 (Eq. (21)). The five reference papers provide NO radar hardware values (the corridor papers are cellular; their parameters are stored separately under `comm_scenario.*` and never substituted).
- **Unresolved quantities:** `scanning.beam_angular_spacing` (φ_deg — the ANGULAR spacing; the approved π·sin(15°) is the ELECTRICAL steering phase, stored separately) and `scanning.beam_duration_s` (τ_beam). The operational scalar RCS is RESOLVED (0.005 m², no distribution).
- **Alternatives:** (a) keep synthetic provider (current); (b) implement the chain with author-sourced values where available (NONE in either paper version) plus approved scenario values; (c) implement parameterized with everything unresolved (fail-fast).
- **Recommendation:** none — a scope decision, not a parameter choice.
- **Dependencies:** JOINT GROUP with DR-05 (detector and scanning assumptions); every remaining `scanning.*` resolution (list above).
- **Required validation:** radar-range-equation unit checks vs hand-computed cases; Γ monotonicity in τ_s; separate synthetic/physical output labeling.
- **Approval required:** YES (M8B gate).
- **M8B gate:** **MANDATORY before any physical-model integration or application-specific optimization** (the core scientific-assumption gate); deferrable ONLY if M8B stays purely synthetic.

## DR-10 — Scanning-metric definition for any future corridor-style problem (depends on DR-06)

- **Status:** UNRESOLVED (ICC Γ semantics preserved; corridor-style alternatives recorded).
- **Approved assumptions:** none.
- **Evidence:** ICC Γ = S_max/S_0, uncapped, Eq. (21); the extended version REPLACES the metric with N_miss (undetected-target count) and U = −Σw c − β·N_miss (Eq. (19)) — a DIFFERENT metric, documented not reconciled.
- **Unresolved quantities:** which metric any corridor-style M8B problem uses.
- **Alternatives:** (a) keep Γ (current); (b) extended N_miss style; (c) corridor percentile-SINR metric (different units, needs its own machinery).
- **Recommendation:** (a) for ICC-faithful work; (c) only for an explicitly approved corridor problem.
- **Dependencies:** JOINT GROUP with DR-07 (metric definition ↔ normalization); DR-06 for (b) physical meaning.
- **Required validation:** metric-level property tests before use.
- **Approval required:** YES.
- **M8B gate:** deferrable unless a corridor-style problem is approved (then mandatory with DR-15).

## DR-07 — β normalization plan (depends on DR-10, DR-06)

- **Status:** RESOLVED-PRESERVED as the reproduction value; the normalization plan is PROPOSED (NOT implemented).
- **Approved assumptions:** β = 1e6 is preserved as the ICC reproduction value (paper-reported; dimension weight·m² per unit Γ — NOT dimensionless).
- **Evidence:** ICC β = 1e6 with Fig. 5 utility axis ×10⁶ (PDF-verified); extended β = 3e4 with N_miss — β is version- and metric-dependent.
- **Unresolved quantities:** whether to normalize for any NEW scenario family; the reference scales (c_ref, Γ_ref) if so.
- **Alternatives:** (a) literal β for reproduction only (current); (b) normalized form with explicit reference scales — NOTE (M8A-R1 final pass): normalization rescales TERMS, not the coefficient; the tracking term KEEPS its NEGATIVE sign under maximization; no automatic transferability claim; (c) per-scenario β re-tuning sweeps.
- **Recommendation:** (a) strictly for ICC reproduction; (b) only as a reviewed proposal for new families; (c) honest per-scenario default. No favorable-optimizer-driven coefficient selection (prohibited).
- **Dependencies:** JOINT GROUP with DR-10 (utility normalization ↔ metric definition — one decision); DR-06 (physical Γ semantics).
- **Required validation:** ranking invariance under scale changes; β log-decade sensitivity.
- **Approval required:** YES.
- **M8B gate:** deferrable for ICC-reproduction scope; mandatory before any new scenario family adopts a different β/normalization.

## DR-15 — Original proposed research scope (application to the physical radar corridor scenario) — THE GATE

- **Status:** OUT OF SCOPE for M1–M8A by explicit gate decisions; ADVANCED IN EVIDENCE (five references reviewed and SHA-256-pinned; three radar parameters user-approved; corridor geometries recorded under `comm_scenario.*`) but UNCHANGED as a decision.
- **Approved assumptions:** the three user-approved radar parameters + derived wavelength (above); NOTHING about the application scope itself is approved.
- **Evidence:** the five available references describe cellular scenarios (Benzaghta GLOBECOM 2023 Table I; Karimi-Bidhendi ICC 2023 Table I printed p. 2665 and ICC 2025 Table I printed p. 4393; Rawat & Bishoyi ANTS 2026 Section IV PDF p. 5 — all PDF-verified; Lu et al. ICC 2024 remains the radar-model authority). The repository implements NO physical scenario; all executed experiments are synthetic with explicit no-radar-claims labels.
- **Unresolved quantities:** the application decision itself; all DR-06 dependencies; the scenario definition (which corridor geometry, which objective).
- **Alternatives:** (a) keep synthetic-only scope until every physical parameter is resolved (current default); (b) application experiment AFTER DR-06 approval AND user-supplied hardware values (never invented); (c) a narrow pilot reproducing a published cellular scenario configuration under an explicitly labeled configuration.
- **Recommendation:** none beyond default (a) — depends on user-supplied parameter availability and research priorities.
- **Dependencies:** DR-06, DR-10, all unresolved `scanning.*` parameters, and the M8B approval gate itself.
- **Required validation:** for (b)/(c): the end-to-end validation plan (`docs/APPLICATION_VALIDATION_PLAN.md`) plus scenario-specific falsifiable checks; none executable until dependencies resolve.
- **Approval required:** YES (explicit user approval; M9 checklist item).
- **M8B gate:** **MANDATORY — this IS the M8B gate.** M8B does not start without explicit approval of the scientific assumptions and proposed model specifications (DR-01…DR-15).

---

## Cross-cutting honesty notes

1. No decision above is resolved by the three user-approved parameters alone; DR-06
   explicitly remains open with its remaining-dependency list.
2. Literature equipment differences (46 vs 43 dBm; 8 vs 14 dBi; differing corridor
   layouts) are ALTERNATIVE SYSTEM CONFIGURATIONS across the five references — never
   merged, never silently selected, never substituted into the radar model.
3. All communications-domain parameters live under `comm_scenario.*` (16 entries) and
   are context only.
4. The provenance register (105 entries, 15 unresolved) is computed by the canonical
   generator; `docs/PARAMETER_RESOLUTION_REGISTER.md` is its regenerated companion.
5. `final_updated_paper.pdf` is now available and verified (its DOI is pending —
   recorded as a limitation); the historical unavailability statements are preserved
   and clearly labeled.
