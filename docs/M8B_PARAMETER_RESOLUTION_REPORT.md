# M8B — Final Parameter Resolution and Configuration Report (2026-11-26)

_Consolidated report for the "M8B — Final Parameter Resolution and Configuration
Instructions" round. SCOPE: parameter resolution, configuration updates, scientific
verification. STOP before application-specific implementation. NO physical-model
activation: every value below lives in the CONFIGURATION layer; parameter resolution
does NOT establish physical-model validity. The paper-reference configurations, the
M8A-R1-P proposed-research profile, the approved baseline, historical archives and
all regression tests are preserved unchanged._

## 1. Finalized parameter values (all conversions PROGRAMMATIC)

| # | Parameter (symbol) | Selected value | Implementation value | Unit | Source / exact reference | Scientific justification | Approval | Applicability | Validation |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Carrier frequency (f) | 3.5 GHz | 3.5e9 Hz | Hz | User approval (M8A-R1-P, reconfirmed M8B); no paper value (Lu Table I symbols only); supporting evidence: Rawat & Bishoyi ANTS 2026 §IV PDF p. 5 | Research assumption for the radar carrier; wavelength derived from it | user_approved | radar domain only | ScanningConfig positive-finite; λ consistency enforced |
| 2 | Wavelength (λ) | c/f | 0.085654988… m (derived) | m | derived_quantity (SI-exact c = 299,792,458 m/s) | Derived from the approved frequency — never an independent input | derived | radar only | `effective_wavelength_m` accessor; cross-field consistency |
| 3 | Peak transmission power (Pₜ) | 46 dBm | 39.81071705534969 W = 10^(46/10)/1000 | W | User/supervisor approval (M8B §1); literature CONTEXT: Benzaghta GLOBECOM 2023 Table I (printed p. 4553) 46 dBm BS power bound (workspace PDF-verified) | Explicitly a POWER parameter (distinct from gain); PEAK pulse power per Table I; enters Eqs. (17)/(19)/(20) as Pₜ·τ_beam | user_approved | radar only; communications value adopted as assumption, NOT validated radar hardware | programmatic conversion helper + tests |
| 4 | Transmit antenna gain (Gₜ) | 14 dBi | 25.118864315095795 = 10^(14/10) | linear | Supervisor-directed (M8B §5/Ref 4); context: Karimi ICC-2023 §IV-A "14 dBi, 43 dBm ∀i" (PDF p. 4 / printed p. 2665) + ICC-2025 "Amax = 14 dBi" | Equal Tx/Rx gains = monostatic radar assumption (Lu Eq. (20) Rₜ = Rᵣ); equipment figure adopted as research assumption | supervisor_approved | radar only; NOT independently validated radar hardware | programmatic conversion + tests |
| 5 | Receive antenna gain (Gᵣ) | 14 dBi | 25.118864315095795 | linear | as above (monostatic equality) | as above | supervisor_approved | radar only | as above |
| 6 | System loss factor (L) | 21 dB | 125.89254117941675 = 10^(21/10) | linear (≥1) | User/supervisor approval (M8B §1); no paper value (Table I symbol only) | Enters the echo-power denominator (Eqs. (17)/(19)/(20)) | user_approved | radar only | ScanningConfig loss ≥ 1 validator |
| 7 | System noise temperature (Tₛ) | 273 K | 273 K | K | User approval (M8A-R1-P, reconfirmed M8B) | Research assumption; noise power k_B·Tₛ basis | user_approved | radar only | preserved |
| 8 | Electrical phase delay (φ) | π·sin(15°) | 0.8131040107032045 rad = π·sin(radians(15°)) | rad | User/supervisor approval (M8B §1); UCA steering-phase grounding: progressive phase Δψ = (2πd/λ)·sinθ; for d = λ/2, Δψ = π·sinθ (Lu §III-A UCA + standard array theory) | ELECTRICAL steering phase — stored SEPARATELY from the angular beam spacing (ScanningConfig misuse guard); arcsin(φ/π) = 15° exactly | user_approved | beam-steering model only; NEVER into Eq. (16) (angular) | guard test + arcsin consistency test |
| 9 | Reference scanning area (S₀) | 0.1 km² | 100000 m² | m² | User/supervisor approval (M8B §1); no paper value (Eq. (21) symbol) | HORIZONTAL GEOGRAPHICAL reference area (NOT solid angle) — consistent with Γ = S_max/S₀, S_max = πR² | user_approved | Eq. (21) normalization only | programmatic km²→m² + tests |
| 10 | Radar cross-section (σ) | 0.005 m² | 0.005 m² | m² | User approval (M8B §1); no paper value (Table I: NONFLUCTUATING σ symbol only) | Operational scalar INSIDE the approved bounds [0.004, 0.007] m² (PRESERVED alongside); recorded honestly: NOT the interval midpoint (0.0055); NO distribution assumed | user_approved | radar range equation only | ScanningConfig scalar-in-bounds validator + tests |
| 11 | RCS bounds (σ_min/σ_max) | 0.004 / 0.007 m² | unchanged | m² | User approval (M8A-R1-P, reconfirmed M8B) | Ordered interval preserved alongside the scalar | user_approved | support of the RCS interval | ordered-bounds validator |
| 12 | Detection probability (P_d) | 0.9 | 0.9 | probability | User/supervisor approval (M8B §1); no paper value (Eq. (21) input) | Shnidman/Albersheim input; compatibility verified with the triple | user_approved | detector model (not implemented) | statistical compatibility check |
| 13 | False-alarm probability (P_f) | 10⁻³ | 0.001 | probability | User/supervisor approval (M8B §1); extended-version CANDIDATE 1e-3 now approved | Resolves DR-05; triple compatible | user_approved | detector model (not implemented) | as above |
| 14 | Minimum detection SNR (SNR_min) | 10.7 dB | 11.748975549395292 = 10^(10.7/10) | linear | User/supervisor approval (M8B §1); detector reference Shnidman 2002 (IEEE TAES 38(3):1059–1064, cited as [12] by Lu) | **Compatibility VERIFIED**: Albersheim (linear detector, NONFLUCTUATING target — Table I-grounded) gives 10.723 dB for N=1 → +0.023 dB agreement; N>1 drops the requirement (8.276/5.963 dB), so N=1 is the recorded interpretation (paper specifies no integration count) | user_approved | detector model (not implemented) | Albersheim computation + tests |
| 15 | Reference SNR (SNR₀) | 1 (0 dB) | 1.0 linear | dimensionless | Literature-supported candidate: Schöpe et al. 2021 (ISIF JAIF 16(1):31–47) precedent, cited by the M8B instruction | **SYNTHETIC NORMALIZATION ONLY** — never a calibrated physical reference SNR; the physical SNR₀ remains unresolved until independently justified | user_approved (candidate designation) | Eq. (5)/(6) synthetic chains; mandatory labeling | register notes + tests |
| 16 | Initial velocity (v₀) | Measurement-derived | methodology `measurement_derived_finite_difference` | — | Extended Lu et al. arXiv:2606.05526 (identity web-verified; facts PDF-verified in earlier milestones); M8B §2 directive | Velocity from VALID observations without ground-truth access (truth-inaccessibility preserved); no configured prior mean needed | user_approved | estimator initialization | methodology recorded; estimator-path wiring = M8B proper |
| 17 | Initial velocity variance (σ²_v) | 100 (m/s)² per axis | 100.0 | (m/s)² | Published candidate covariance (extended Lu, diag(10000,10000,100,100)); M8B §2 | Literature-supported candidate; state ordering [x, y, vx, vy] VERIFIED; consistency evaluated (see §4) | user_approved (candidate) | measurement-driven initialization | consistency math + tests |
| 18 | Initial position variance (σ²_p) | 10000 m² per axis | CANDIDATE — not auto-adopted | m² | Published candidate (as above) | Operational policy keeps POSITION uncertainty observation-derived (self-consistent); the published pair is consistent as an EMPIRICAL choice only (2σ_p²/Δt² = 100 requires Δt ≈ 14.14 s ≫ T₀ = 2.5 s) — transfer NOT assumed (as instructed) | candidate only | evaluation record | consistency math + tests |
| 19 | Target utility weights (w_n) | Non-uniform; set {1, 3, 5} | baseline set [1.0, 3.0, 5.0] + policy `seeded_random_draw_from_set` | dimensionless | Lu ICC 2024 §VI training weights (PDF-verified); M8B §3 approval + §3 policy REQUIREMENT | Paper's own training methodology (weights "selected from the set {1,3,5}") with a fixed recorded seed → reproducible, identical weights under identical comparison conditions; NO invented operational priority rules; uniform RETIRED as primary | SET: user_approved (paper-sourced, explicit directive); POLICY: proposed_assumption (our formalization fulfilling §3's documented-policy requirement — an agent-generated choice is not itself a user approval; pending explicit confirmation — audit reclassification 2026-11-26) | Eq. (23) synthetic configurations | ResourceConfig validators + tests |
| 20 | Trade-off coefficient (β) | 1e6 | 1e6 (ICC reproduction only) | — | Lu Eq. (23) (preserved) | Unchanged: suitability for a modified objective requires independent justification | preserved | ICC reproduction only | unchanged |
| 21 | Θ_max = 1; γ = 0.9; dwell set {0.1…1.0} s (Δτ = 0.1 s) | unchanged | unchanged | — | Lu Eqs. (22)/§V-A.2 (preserved) | Paper-reported; already resolved | preserved | unchanged | unchanged |
| 22 | Evaluation budget | protocol-resolved, value pending | None | count | Hansen et al., COCO, arXiv:1603.08776 (identity web-verified; title clarification recorded) | COCO-based protocol: dimension-dependent preliminary benchmarking → budget fixed BEFORE comparative experiments → equivalent budgets across algorithms; NOT arbitrarily 100 | user_approved (protocol) | BO experiments | protocol entry + tests |
| 23 | BO implementation (GP/BoTorch SingleTaskGP, Matérn-5/2, LogEI, pool 500, normalization, 3 architectures, 10 seeds) | unchanged | unchanged | — | existing validated implementation (Benzaghta settings) | Retained per instruction §4 | preserved | unchanged | existing suite |

## 2. Remaining unresolved parameters (never invented)

| Parameter | Unit | Why unresolved |
|---|---|---|
| `scanning.beam_angular_spacing` (φ_deg) | deg | The ANGULAR beam spacing is genuinely unsupplied. The approved π·sin(15°) is the ELECTRICAL steering phase (rad) — Eq. (16) (τ_s = 360°/φ·τ_beam) is dimensionally angular and stays blocked; the distinction is RESOLVED (electrical phase stored separately, misuse guarded) but the angular value itself was not supplied. |
| `scanning.beam_duration_s` (τ_beam) | s | Table I symbol without a value; required by Eq. (16) and as the integration factor Pₜ·τ_beam in Eqs. (19)/(20). Not supplied → None. |
| `resource.task_utility_weights` (per-task list) | — | Resolved AS POLICY: the concrete per-task list is built at scenario composition from the approved set {1,3,5} + the documented policy (recorded per run). None by design, not an open decision. |
| `tracking.measurement_driven_initial_velocity` (prior mean) | (m/s, m/s) | Superseded by the approved measurement-derived methodology — None by design. |
| `optimization.evaluation_budget` | count | Protocol resolved; the VALUE must come from the pre-registered benchmarking in an authorized experiment milestone. |
| Physical reference SNR₀ (calibrated) | — | The approved SNR₀ = 1 is a synthetic normalization; a CALIBRATED physical value remains open until independently justified (instruction §2). |

Register status: **113 entries / 5 value-None** (2 genuinely unsupplied model
parameters, 2 by-design Nones from policy/methodology resolutions, 1 pending
protocol) — programmatic counts from the canonical generator; snapshot verified
equal to `build_default_provenance()`.

## 3. Scientific verification (instruction §6, items 1–10)

1. **Papers reopened/verified:** Lu ICC 2024, Karimi ICC 2023, Karimi ICC 2025,
   Benzaghta GLOBECOM 2023, Rawat & Bishoyi ANTS 2026 — all IN the workspace
   (SHA-256-pinned; extracts regenerated byte-identical). Extended Lu
   (arXiv:2606.05526), Schöpe 2021, Shnidman 2002, Hansen COCO (arXiv:1603.08776):
   NOT in the workspace; bibliographic identities web-verified (recorded limitation
   — direct verification of those PDFs pending).
2. **Exact references recorded** per fact (see §1 table + register `reference` fields).
3. **Dimensions/unit conversions verified programmatically:** 10^(x/10) conversions,
   π·sin(radians(15°)), km²→m², c/f — implementation values computed at access time,
   never hard-coded (tests assert exact float equality with the conversion expressions).
4. **Phase delay vs beam spacing RESOLVED:** Eq. (16) (τ_s = 360°/φ·τ_beam) requires an
   ANGULAR φ; the approved π·sin(15°) is an ELECTRICAL steering phase (Δψ = (2πd/λ)sinθ
   = π·sinθ for the standard half-wavelength spacing d = λ/2; arcsin(φ/π) = 15° exactly) —
   grounded in Lu §III-A UCA beam steering + standard array theory. Stored in the NEW
   field `electrical_phase_delay_rad`, separate from `beam_angular_spacing` (a cross-field
   guard rejects the exact misuse; tests enforce it).
5. **Synthetic vs physical reference SNR distinguished:** register source
   `paper_schope_2021`, mandatory-labeling note, "never be represented as a calibrated
   physical reference SNR".
6. **Detection-parameter statistical compatibility VERIFIED:** Albersheim's equation
   (A = ln(0.62/P_f); B = ln(P_d/(1−P_d)); SNR_dB = −5log₁₀N + [6.2 + 4.54/√(N+0.44)]·
   log₁₀(A + 0.12AB + 1.7B)) gives **10.723 dB for (0.9, 1e-3, N=1)** vs the approved
   **10.7 dB (+0.023 dB — compatible)**; the nonfluctuating-target assumption is
   PAPER-grounded (Table I: σ is the nonfluctuating RCS). Assumptions recorded (linear
   detector, N=1, iid Gaussian noise); fluctuating-target (Swerling) or N>1 integration
   would require re-evaluation via Shnidman's equation.
7. **Initialization consistency verified:** finite-difference velocity variance
   2σ_p²/Δt² — the published pair (1e4 m², 100 (m/s)²) is consistent as an EMPIRICAL
   choice only for Δt ≈ 14.14 s (≫ T₀ = 2.5 s): recorded as NOT an identity, transfer
   NOT assumed (as instructed); position uncertainty stays observation-derived; state
   ordering [x, y, vx, vy] VERIFIED against the repository implementation.
8. **Weight-assignment methodology justified:** `seeded_random_draw_from_set`
   (the paper's own training methodology, fixed recorded seed; alternatives switchable,
   never silent; identical weights under identical comparison conditions; no invented
   priority semantics).
9. **Evaluation-budget protocol established** (COCO-based, five-step, pre-registered;
   equivalent budgets; value pending).
10. **Additional required parameters identified (not supplied):** angular beam spacing
    φ_deg (Eq. (16)), beam duration τ_beam (Eqs. (16)/(19)/(20)) — both newly and
    explicitly registered as unsupplied; Rₜ/Rᵣ are per-target scenario inputs (already
    structural). With the M8B approvals, Eqs. (17)–(21) hardware/detector inputs are
    complete except τ_beam; Eq. (16) needs both missing quantities.

**Literature discrepancies discovered (recorded, none blocking):**
- The instruction's quoted φ = 0.813104 rad matches the programmatic
  π·sin(15°) = 0.8131040107 rad at 7-digit rounding (no discrepancy).
- The instruction's quoted SNR_min linear 11.748976 matches 10^(1.07) at 7-digit
  rounding (no discrepancy).
- The approved scalar σ = 0.005 m² is NOT the interval midpoint (0.0055 m²) — recorded
  as the approval's selection (bounds preserved).
- The instruction's COCO title ("COCO: The Experimental Procedure") is the
  methodology's name; the arXiv:1603.08776 paper title is "COCO: a platform for
  comparing continuous optimizers in a black-box setting" (bibliographic clarification).
- 46 dBm (radar Pₜ approval) and 14 dBi (gains) match COMMUNICATIONS-equipment figures
  in Benzaghta/Karimi — adopted as explicitly supervisor-directed research assumptions,
  not validated radar hardware (never substituted automatically).

## 4. Updated decision statuses (DR-01 … DR-15)

| Decision | Status after M8B resolution |
|---|---|
| DR-01 (SNR₀) | RESOLVED as synthetic normalization (Schöpe precedent); physical SNR₀ open |
| DR-02 (weights) | RESOLVED: non-uniform {1,3,5} + documented policy; uniform retired |
| DR-03 (init velocity) | RESOLVED: measurement-derived finite-difference methodology approved |
| DR-04 (P₀) | RESOLVED as candidate: velocity variance applied; covariance evaluated, NOT auto-adopted; NEES required before comparative use |
| DR-05 (P_f) | RESOLVED: 1e-3 approved; detector model still not implemented |
| DR-06 (scanning chain) | PARAMETERS RESOLVED; angular beam spacing + τ_beam unsupplied; ACTIVATION = M8B decision |
| DR-07 (β) | unchanged (ICC-reproduction value preserved) |
| DR-08 (budget semantics) | unchanged (both semantics preserved) |
| DR-09 (tracking state) | unchanged (planar) |
| DR-10 (scanning metric) | unchanged (Γ preserved) |
| DR-11 (direct search) | unchanged |
| DR-12 (shared-start RS) | unchanged |
| DR-13 (evaluation budget) | PROTOCOL RESOLVED (COCO); value pending |
| DR-14 (dwell set) | unchanged (paper-verified set) |
| DR-15 (application scope) | unchanged — THE gate: explicit user approval still required |

## 5. Validation and regression results

- Focused suites (config/provenance/M8B): **250 passed** (incl. the new
  `test_m8b_parameter_resolution.py`, 45 tests: conversions, phase-delay separation +
  misuse guard, Albersheim compatibility, initialization-consistency mathematics,
  weight policy, budget protocol, register integrity, paper-reference preservation).
- Full regression: **892 passed / 0 failed / 0 skipped** in 1151.6 s on the clean,
  unmodified commit `1c29557` (the parameter-resolution commit itself; verified
  `git status` clean before the run) — machine-readable report with source-tree
  (commit/tree/dirty flag), Python, platform and dependency metadata:
  `research_results/m8b_parameter_resolution_test_report.json`. The 892 = the
  accepted 846 + 45 new M8B verification tests + 1 net count from the updated
  register-state tests.
- Archive integrity: unchanged (M1–M7 + M8A archives untouched; no historical rerun).

## 6. Files modified

`radar_bo/config/scanning_config.py` (electrical_phase_delay_rad + beam_duration_s
fields, Eq.-16 interpretation resolution, misuse guard); `radar_bo/config/resource_config.py`
(weight set + assignment policy + validators); `radar_bo/config/tracking_config.py`
(SNR₀/initialization description updates); `radar_bo/config/m8b_parameter_profile.py`
(NEW: M8BParameterProfile with programmatic conversions + appliers);
`radar_bo/config/provenance.py` (5 new source categories, 4 new reference constants,
resolved M8B entries, integration record); `radar_bo/experiments/m8a_generate_parameter_register.py`
(classification + resolution-path updates); `provenance_register.json` +
`docs/PARAMETER_RESOLUTION_REGISTER.md` (regenerated, 113/5);
`radar_bo/tests/test_provenance.py`, `radar_bo/tests/test_m8a_r1p_parameter_update.py`
(updated to the resolved state); `radar_bo/tests/test_m8b_parameter_resolution.py` (NEW);
`docs/M8B_DECISION_REGISTER.md`, `docs/M8B_DECISION_SUMMARY.md` (DR status updates);
`docs/LITERATURE_AND_SOURCE_REGISTER.md` (§5: six M8B reference groups);
`README.md` (milestone row); this report (NEW).

## 7. Commit

The parameter-resolution work is committed on `arena/7ed2bf69-radar-bo` (never main).
- **Exact tested commit:** `1c29557` (clean tree at test time; recorded in the JSON
  report's `source` block).
- **Final pushed commit:** the test report + this line were amended into the same
  commit (`git commit --amend`), so the tested tree differs from the pushed tree ONLY
  by `research_results/m8b_parameter_resolution_test_report.json` (verified via
  `git diff --name-only`); the pushed hash is recorded in the conversation completion
  report and `git log -1 origin/arena/7ed2bf69-radar-bo`.

## 8. Prerequisites for M8B — assessment

**Satisfied:** the radar/scanning hardware and detector parameters, the tracking
initialization methodology and covariance candidates, the reference-SNR normalization,
the non-uniform weight baseline with its assignment policy, and the evaluation-budget
protocol are resolved, validated at the configuration layer, and fully provenanced.

**Remaining before application-specific implementation (M8B proper):**
1. `scanning.beam_angular_spacing` (deg) and `scanning.beam_duration_s` (τ_beam) must be
   supplied and justified (Eqs. (16)/(19)/(20) stay blocked otherwise);
2. a calibration/justification for a PHYSICAL reference SNR₀ (the approved 1 (0 dB) is
   synthetic normalization only);
3. activation of the physical scanning chain (Eqs. (16)–(20) + detector) and the
   application scenario — still gated by the user's explicit approval (DR-06 activation
   + DR-15 scope);
4. execution of the pre-registered COCO-based budget protocol before the first
   comparative experiment;
5. NEES/estimator-consistency battery under the chosen initialization before
   comparative use.

**Parameter resolution does NOT establish physical-model validity** (instruction §8):
the model remains unactivated; all experiments to date are synthetic with explicit
no-radar-claims labels.
