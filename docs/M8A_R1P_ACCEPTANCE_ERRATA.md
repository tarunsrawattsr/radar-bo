# M8A-R1-P — Final Acceptance and Documentation Errata (2026-11-26)

_Brief errata record for the final acceptance review of commit `2cad937827cd3622e96
08460ad73c2992a2aff12`. The experimental-provenance correction and the acceptance round
itself are ACCEPTED; the items below are documentation-level corrections only. No
research configuration, approved parameter, provenance category, validator, test
infrastructure or archive was changed beyond the specific corrections listed. STOP —
M8B remains gated on explicit approval of the scientific decisions._

## 1. Corrected literature facts

All corrections verified against direct PDF inspection of `final_updated_paper.pdf`
(sha256 `2999d6c9546ad2c234cc69776cb7329bedbfd7183fd67cb5410cb5a48dbcb1f9`):

- **η = 0.02 is the projected-gradient step size, NOT a claim-priority weight.**
  The paper's own wording: "where ηt > 0 is the step-size, ΠΘ(·) denotes projection
  onto …" (Sections II–III, tilt ascent) and the simulation settings "… R_min^u
  = 10 Mbps, η = 0.02, and barrier coefficient κ = 10" (Section IV "Setup and
  Scenario", PDF p. 5).
  - Canonical register entry `comm_scenario_rawat2026.resource_allocation_settings`:
    value key `priority_epsilon: 0.02` → `step_size_eta: 0.02`; rationale corrected
    (corrected in the canonical generator `radar_bo/config/provenance.py`).
  - Regenerated: `provenance_register.json` and `docs/PARAMETER_RESOLUTION_REGISTER.md`
    (canonical generators — not hand-edited).
  - Corrected in `docs/LITERATURE_AND_SOURCE_REGISTER.md` §1.6 and
    `docs/M8A_R1_PARAMETER_UPDATE.md` §16.
- **Channel-model terminology (Section II, PDF p. 2).** The paper distinguishes:
  LARGE-SCALE power gain G_b,q(θ_b) incorporating path loss, lognormal shadowing and
  antenna gain (for GUE and UAV links alike); SMALL-SCALE fading coefficient h_b,e —
  Rayleigh fading (h ~ CN(0,1)) for GUE links and pure LoS propagation for UAV links
  (|h|² = 1). The earlier formulation "NLoS GUE / pure LoS UAV propagation with path
  loss and lognormal shadowing" wrongly collapsed these two layers and inferred a
  universal GUE NLoS condition from the Rayleigh fading model. Corrected in the
  canonical register entry `comm_scenario_rawat2026.cellular_scenario` rationale,
  `docs/LITERATURE_AND_SOURCE_REGISTER.md` §1.6 and `docs/M8A_R1_PARAMETER_UPDATE.md`
  §16.

## 2. Corrected source references

- **Dwell-time action-set citation (DR-14).** Direct PDF re-inspection of the Lu et al.
  ICC 2024 paper (the radar-model authority; sha256 `53115bd8ba64791bfacd29cc85c7db393
  5548278b3bc115c7d3b8f369df4cfcd`) confirms the dwell set τ ∈ {0.1, 0.2, …, 1.0} s
  (ten levels, quantizing τ ∈ [0.1, 1]) is defined in **Section V ("Constrained Deep
  Reinforcement Learning for Scanning and Multi-Target Tracking"), Subsection A
  ("Proposed CDRL Framework"), item 2) "Action", PDF p. 4 (printed p. 2788)** — i.e.
  the prior citation "Sec. V-A.2" is correct under its standard reading (Section V,
  Subsection A, numbered item 2). The citation has been SPELLed OUT unambiguously in
  `docs/M8B_DECISION_SUMMARY.md`, `docs/M8B_DECISION_REGISTER.md` DR-14,
  `docs/LITERATURE_AND_SOURCE_REGISTER.md` and the register entry
  `resource.dwell_time_action_set`. "Section IV" locations elsewhere in the corpus
  refer to different facts in other papers (Karimi-Bidhendi § IV-A deployment setup,
  ICC 2023/2025; Rawat & Bishoyi § IV setup, ANTS 2026) — not to this fact.
- **Other newly added section references re-verified against the source PDFs — all
  accurate:** ICC Eq. (5) = tracking-phase SNR formulation (DR-01); ICC Eq. (22) =
  budget-constraint optimization problem with the discounted form (DR-08);
  ICC Section VI = training weights {1, 3, 5} (DR-02); ICC § II-A target state
  "on the two-dimensional plane" (planar model, DR-09); ICC Fig. 5 (utility axis
  scaling, DR-07); Benzaghta convergence "in less than 170 iterations" (DR-13);
  Rawat § IV "Setup and Scenario" (PDF p. 5). No further corrections required.

## 3. Clarified decision dependencies (`docs/M8B_DECISION_SUMMARY.md`)

- The earlier "strict dependency order" claim is corrected: the list is a PRESENTATION
  order, and three JOINT DECISION GROUPS are mutually dependent and must be decided
  together: **(DR-03 ↔ DR-04)** initialization assumptions; **(DR-05 ↔ DR-06)** detector
  and scanning assumptions; **(DR-07 ↔ DR-10)** utility normalization ↔ metric
  definition. Per-decision dependency fields now reference the joint groups.
- Remaining dependency declarations reviewed for consistency: DR-02 → DR-15 (scenario
  definition), DR-15 → DR-06/DR-10 (gates); DR-01, DR-08, DR-09, DR-11, DR-12, DR-13,
  DR-14 independent. No other mutual dependencies exist.
- Blocker classification added: only the joint groups (DR-03 ↔ DR-04), (DR-05 ↔ DR-06)
  and DR-01 block physical-model implementation; DR-02, DR-07, DR-08, DR-10, DR-11,
  DR-12, DR-13, DR-14 (and DR-09 unless 3-D scenarios are approved) are needed only for
  later comparative/application experiments. **No decision is resolved or adopted.**

## 4. Provenance counts

Unchanged by the errata: **105 entries, 15 unresolved** (no entry added or removed;
only field values/wording corrected). Snapshot regenerated from the canonical
generator and verified equal to `build_default_provenance()`;
`docs/PARAMETER_RESOLUTION_REGISTER.md` regenerated (header 105/15).

## 5. Focused test results

Canonical provenance generator was modified, so the focused provenance suites were run
(required); the full 846-test suite was NOT rerun (documentation-level corrections
only): `test_provenance.py` + `test_m8a_r1p_parameter_update.py` +
`test_scanning_resource_config.py` → **147 passed, 0 failed**.

## 6. Tested-commit relationship

- The acceptance-round regression report (`research_results/m8a_r1p_acceptance_test_
  report.json`, 846 passed / 0 failed) records tested commit
  `1972d08671cdbd057df242513b949de6f096219e`; the reviewed development commit is
  `2cad937827cd3622e9608460ad73c2992a2aff12`.
- Relationship: `2cad937` is the immediate amendment of `1972d08` — the tested commit
  plus ONLY the test-report JSON. Verified programmatically:
  `git diff --name-only 1972d08 2cad937` = `research_results/m8a_r1p_acceptance_test_
  report.json` (nothing else). **All executable source and test files are identical
  between the tested and reviewed commits.**
- Accessibility: `1972d08` remains retrievable in the local object store (verified
  `git cat-file -t` = commit; reachable via the branch reflog). It was never pushed —
  `2cad937` (its published amendment) is the authoritative record on the remote. This
  is recorded as a minor traceability limitation, not an evidence gap: the tested tree
  is exactly reconstructible as `2cad937` minus the report file.

## 7. Final pushed commit

The acceptance-errata commit containing this document is the branch HEAD at push time
(exact hash in the conversation completion report and `git log -1 origin/arena/
7ed2bf69-radar-bo`). Base: reviewed commit `2cad937`. Branch `arena/7ed2bf69-radar-bo`
only (never main).

_Preserved unchanged: all approved research parameters (3.5e9 Hz; RCS interval
[0.004, 0.007] m²; T_sys = 273 K; exact c and k_B; derived wavelength); the
paper-reference profile; the immutable approved baseline; the corrected
experimental-provenance validator; all unresolved physical parameters; the historical
research archives (8/8 checksums verified this round); the estimator and optimization
implementation. STOP after these documentation corrections — M8B requires explicit
authorization following the scientific decision review._

## 8. Final acceptance and development freeze (2026-11-26)

M8A-R1-P and this errata round were formally ACCEPTED by the independent review of
`899f485dd4e175cbe5628f3392453a076cb0fa12` (deliverables acknowledged: corrected
experimental-provenance validation; five-reference integration; corrected literature
parameter attribution; updated decision dependencies; 105/15 provenance register;
846 passing full-suite tests; 147 passing focused regression tests; preserved
historical archives). Three remaining evidence limitations are recorded in
`ASSUMPTIONS_AND_LIMITATIONS.md` §16 (unpushed tested commit `1972d08`; the reported
Lu-2024 PDF checksum discrepancy — byte-level, not necessarily content-level; the
grouped presentation order of the decision summary) with NO corrective work
authorized. Development is FROZEN: no new milestone, no parameter changes, no new
physical assumptions, no historical reruns, no M8B. The next stage is the user's
review of `docs/M8B_DECISION_SUMMARY.md` and `docs/M8B_DECISION_REGISTER.md`; all
further implementation work stops until explicit instructions are provided.
