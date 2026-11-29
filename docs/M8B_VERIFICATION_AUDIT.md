# M8B Parameter-Resolution Update — Verification and Approval Audit (2026-11-26)

_Verification-only audit of the parameter-resolution round (reviewed commit
`f9ae6785103777484347be17ab3f98205891567e`, accepted baseline `1789695`). No new
parameters, physical models or application-specific optimization were introduced; two
provenance classifications were CORRECTED as findings of this audit (item 2), and the
reporting terminology was clarified (item 5). STOP after this audit — no
physical-model integration or application-specific optimization._

## 1. Approval evidence (every `user_approved` / `supervisor_approved` entry)

The single approval record for the M8B round is the user's instruction **"M8B — Final
Parameter Resolution and Configuration Instructions" (2026-11-26)** — §1 table
("user-approved and supervisor-approved research parameters"), §2 (tracking), §3
(resource), §4 (BO), §5 ("Record the following as explicitly selected research
assumptions"). Mapping (verified programmatically against the register):

| Register entry | Classification | Exact instruction support |
|---|---|---|
| `scanning.peak_transmit_power` (46 dBm) | user_approved | §1 table row "Peak transmission power … 46 dBm"; §5 list "Peak transmission power: 46 dBm" |
| `scanning.loss_factor` (21 dB) | user_approved | §1 table "System loss factor … 21 dB"; §5 list "System loss factor: 21 dB" |
| `scanning.electrical_phase_delay_rad` (π·sin 15°) | user_approved | §1 table "Phase delay … π sin(15°)"; §5 list "Phase delay: π sin(15°)" |
| `scanning.reference_area` (0.1 km²) | user_approved | §1 table "Reference scanning area … 0.1 km²"; §5 list "Reference scanning area: 0.1 km²" |
| `scanning.radar_cross_section` (0.005 m²) | user_approved | §1 table "Radar cross-section … 0.005 m²"; §5 list "Scalar RCS: 0.005 m²" |
| `scanning.detection_probability` (0.9) | user_approved | §1 table "Detection probability … 0.9"; §5 list "Detection probability: 0.9" |
| `scanning.false_alarm_probability` (1e-3) | user_approved | §1 table "False-alarm probability … 10⁻³"; §5 list "False-alarm probability: 0.001" |
| `scanning.required_detection_snr` (10.7 dB) | user_approved | §1 table "Minimum detection SNR … 10.7 dB"; §5 list "Minimum detection SNR: 10.7 dB" |
| `scanning.transmit_antenna_gain` / `.receive_antenna_gain` (14 dBi) | **supervisor_approved** | §5 text: "Equal radar transmit and receive gains are adopted as supervisor-directed research assumptions, not as independently validated radar hardware specifications"; §5 list "Transmit and receive antenna gains: 14 dBi each" |
| `tracking.initialization_methodology` | user_approved | §2 directive: "Follow the methodology described in the extended Lu et al. paper (arXiv:2606.05526). Use valid observations to initialize the target position and velocity without accessing simulated ground truth." |
| `resource.task_utility_weight_set` ({1, 3, 5}) | paper_lu_2024 source, user-approved AS BASELINE | §3: "Use the original Lu et al. ICC 2024 training weight set {1, 3, 5} as the literature-supported synthetic baseline"; §5 list "Non-uniform target utility weights" |
| **`resource.task_utility_assignment_policy`** | **RECLASSIFIED → proposed_assumption (audit finding)** | §3 only REQUIRES a "justified assignment policy … documented separately"; the specific choice `seeded_random_draw_from_set` is OUR formalization (justified by the paper's own training methodology). An agent-generated methodological choice is NOT itself a user approval; pending explicit confirmation. |
| **`experiment.m8b_parameter_resolution`** | **RECLASSIFIED → proposed_assumption (audit finding)** | Documentation RECORD of the round's counts (matching the `experiment.m8a_r1p_reference_integration` precedent); not a user-approved parameter. |
| `experiment.evaluation_budget_protocol` | paper_hansen_coco_2016 source (methodology) | §4 directive: "Follow the dimension-dependent experimental benchmarking methodology described in Hansen et al., COCO…" |
| `tracking.reference_snr` (1 (0 dB)) | paper_schope_2021 source (candidate designation) | §2: "Use this only as a literature-supported synthetic normalization value. Do not represent it as a calibrated physical reference SNR for our radar." |
| `tracking.measurement_driven_initial_velocity_variance` (100) + `..._covariance_candidate` | paper_lu_extended_2026 source (candidates) | §2: "Evaluate the published candidate initial covariance P₀ = diag(10000, 10000, 100, 100) … Do not automatically assume that the published empirical covariance transfers to our scenario." |

**Distinction categories (as required):** *explicit user approvals* — the §1/§5
scanning parameters, the initialization methodology directive, the weight-set
directive, the SNR₀ designation, the COCO protocol directive; *explicit supervisor
approvals* — the equal 14 dBi Tx/Rx gains (inside the same instruction); *literature-
reported values* — Lu ICC 2024 Table II, Benzaghta 46 dBm (context), Karimi 14 dBi
(context), weight set {1,3,5}; *derived quantities* — wavelength c/f and every
programmatic unit conversion; *synthetic assumptions* — SNR₀ = 1 (0 dB) (explicitly
non-calibrated); *proposed methodological choices* — the assignment policy (now
reclassified), the repository's config-layer conventions; *unverified literature
candidates* — the extended-Lu covariance candidate (bibliographic identity only this
round); *unresolved* — angular beam spacing, beam duration τ_beam, calibrated physical
SNR₀, evaluation-budget value, and all DR-07/08/09/10/11/12/14/15 decisions.

## 2. Source-verification limitations (no full-text verification claimed for unavailable sources)

| Reference | Edition used | Location precision | Verification level |
|---|---|---|---|
| Lu et al., ICC 2024 | Workspace PDF, sha256 `53115bd8…` | Table I (PDF p. 3); Eqs. (16)–(21) (PDF pp. 3–4); §VI weights (PDF p. 5); §V-A.2 "Action" (PDF p. 4) | **Complete source inspection** (text extraction + targeted equation/section checks) |
| Karimi-Bidhendi et al., ICC 2023 | Workspace PDF, `ad8fe8b1…` | §IV-A "14 dBi, 43 dBm ∀i" (PDF p. 4 / printed p. 2665) | **Complete source inspection** |
| Karimi-Bidhendi et al., ICC 2025 | Workspace PDF, `93feb159…` | "antenna gain of Amax = 14 dBi" (PDF p. 4 / printed p. 4393) | **Complete source inspection** |
| Benzaghta et al., GLOBECOM 2023 | Workspace PDF, `12d157f3…` | 46 dBm (Table I, printed p. 4553; §III prose) | **Complete source inspection** |
| Rawat & Bishoyi, ANTS 2026 | Workspace PDF, `2999d6c9…` | §II/§IV (PDF pp. 2–5) | **Complete source inspection** (M8A-R1-P round) |
| Lu et al. extended, arXiv:2606.05526 | NOT in workspace | candidate covariance diag(10000, 10000, 100, 100) — location recorded from earlier-milestone verification | **Bibliographic identity verified only** (web, this round); the covariance fact was PDF-verified in EARLIER milestones, not re-verified this round |
| Schöpe et al. 2021 (ISIF JAIF 16(1):31–47) | NOT in workspace | n/a | **Bibliographic identity verified only** (TU Delft records). **Unverified claim: that the paper contains a reference-SNR = 1 precedent** — recorded from the user instruction's citation, NOT checked against the paper |
| Shnidman 2002 (IEEE TAES 38(3):1059–1064) | NOT in workspace | cited as [12] by Lu (workspace-verified reference list) | **Bibliographic verification only.** The detector-consistency NUMBER was computed with **Albersheim's equation** (a separate closed-form approximation, formula taken from the MATLAB `albersheim` documentation fetched this round) — NOT from Shnidman's paper; Shnidman's own equation/table was not inspected |
| Hansen et al., COCO, arXiv:1603.08776 | NOT in workspace | n/a | **Bibliographic identity verified only.** The five-step budget protocol is OUR formalization modeled on the COCO experimental-procedure methodology — the specific steps are not quotations from the paper |

## 3. Configuration-validation findings (all PASS, run this audit)

1. **Previously accepted profiles unchanged:** `ScanningConfig()` leaves every
   hardware/detector field `None` (including the new `electrical_phase_delay_rad` and
   `beam_duration_s`); `ProposedResearchProfile()` is the exact immutable M8A-R1-P
   baseline (`is_user_approved_baseline` true); `TrackingConfig()`/`ResourceConfig()`
   keep paper-reference defaults (SNR₀ None, policy None, β = 1e6, discounted
   cumulative). `radar_bo/{radar,optimization,environment,simulation}` are
   byte-identical to the accepted baseline (`git diff 1789695 f9ae678` over those
   trees is empty); archives 8/8 checksums verified.
2. **Approved parameters retain provenance:** the M8A entries (frequency, bounds,
   temperature) keep `user_approved` records; the supervisor gains carry
   `supervisor_approved` with the literature-context caveat.
3. **No silent approval inheritance:** the M8B profile is frozen (a tampered
   deserialization is rejected); `ProposedResearchProfile` still rejects modified
   values carrying approval strings; the M8B profile carries its OWN provenance
   strings and never reuses the M8A approval note.
4. **Invalid configurations rejected:** 14-case negative battery (RCS outside bounds
   both sides, P_d = 1, P_f = 0, negative loss dB, NaN power, non-exact constants,
   phase-delay-in-beam-spacing misuse, beam spacing > 360°, loss < 1 linear, policy
   without set, negative weight, negative variance) — all rejected.
5. **Serialization identity:** `model_validate_json(model_dump_json())` equality holds
   for the M8B profile and all three applied configs (including the new fields).
6. **Synthetic assumptions cannot pass as calibrated:** the SNR₀ record carries the
   mandatory "SYNTHETIC NORMALIZATION … never be represented as a calibrated physical
   reference SNR" labeling; the covariance candidate carries "NOT auto-adopted".
7. **Unresolved explicitly identifiable:** exactly 5 value-None entries listed by
   `unresolved_names()`; `ensure_resolved` still fails clearly for
   `beam_angular_spacing`/`beam_duration_s`.

## 4. Remaining unresolved scientific decisions and quantities

- **Unsupplied model parameters (never invented):** `scanning.beam_angular_spacing`
  (deg) and `scanning.beam_duration_s` (τ_beam) — Eqs. (16)/(19)/(20) stay blocked.
- **Calibrated physical reference SNR₀** — the approved 1 (0 dB) is synthetic
  normalization only.
- **Evaluation-budget value** — protocol resolved; value pending pre-registered
  benchmarking.
- **Unchanged decisions:** DR-07 (β normalization), DR-08 (budget semantics), DR-09
  (tracking state), DR-10 (scanning metric), DR-11 (direct search), DR-12
  (shared-start RS usage), DR-14 (dwell set), DR-15 (application scope — THE gate);
  plus the DR-06 chain-ACTIVATION decision and the confirmation of the proposed
  assignment policy (audit finding).

## 5. Test-evidence traceability

- **Tested commit:** `1c29557` (clean tree; recorded in
  `research_results/m8b_parameter_resolution_test_report.json`, 892 passed / 0 failed).
- **Published commit:** `f9ae678` — the amendment of `1c29557`.
- **Every changed file between the tested and published trees**
  (`git diff --name-only 1c29557 f9ae678`): `docs/M8B_PARAMETER_RESOLUTION_REPORT.md`;
  `research_results/m8b_parameter_resolution_test_report.json`. **No source or test
  file differs** — the tested implementation and the published implementation are
  identical in executable content.
- **Limitation (recorded):** `1c29557` itself was not pushed and is not retrievable
  from the remote (same pattern as the accepted-round limitation recorded in
  `ASSUMPTIONS_AND_LIMITATIONS.md` §16.1); it remains retrievable in the local object
  store.
- **Policy adopted (per instruction):** from now on the tested commit is PRESERVED
  and regression evidence is APPENDED in a separate commit — the tested implementation
  commit is never amended away. (This audit's own changes are appended as a separate
  commit; no full-suite rerun was performed for documentation-only corrections.)

## 6. Repository status and commit identifier

- Branch `arena/7ed2bf69-radar-bo` (never main); base reviewed commit `f9ae678`;
  this audit appends one documentation-only commit (audit report, the two provenance
  reclassifications, regenerated `provenance_register.json` +
  `docs/PARAMETER_RESOLUTION_REGISTER.md` with the clarified STATUS taxonomy, focused
  provenance suites rerun: **239 passed** — the full suite was NOT rerun).
- Final pushed commit: recorded in the conversation completion report and
  `git log -1 origin/arena/7ed2bf69-radar-bo`.

**Terminology note (item 5):** the register document now reports a per-source STATUS
(populated-approved / populated-paper-reported / populated-candidate /
methodology-resolved / populated-proposed / unresolved) instead of a bare
RESOLVED/UNRESOLVED flag, with the explicit caution that **the number of non-null
register entries is NOT a measure of scientific-model completeness** and that **no
parameter is physically validated** (the physical model is not activated).

## 7. Acceptance (2026-11-26)

This verification and approval audit was ACCEPTED by the independent review of
`7869e30b1620885c237b76cd29174e8b9584efc4`, within its documented scope (all
deliverables acknowledged: approval-provenance mapping; two corrected
classifications; source-verification limitations; status taxonomy;
configuration-validation findings; 113/5 register; 239 focused tests;
tested-commit relationship; evidence preservation). Five review limitations are
RETAINED in `ASSUMPTIONS_AND_LIMITATIONS.md` §17. The current implementation is
preserved; the policy "preserve the tested commit, append evidence in a separate
commit" is in force; STOP — no additional development milestone is authorized.
