# M8B-R1 — Scientific Readiness and Integration Preflight Report (2026-11-26)

## Executive summary

M8B-R1 establishes the reproducible, scientifically defensible integration
foundation using ONLY the existing validated generic components. The generic
stack (configuration → synthetic environment → generic estimation → objective →
constraints → BO/RS engines → experiment runner → accounting → statistics →
persistence) is IMPLEMENTED AND SYNTHETICALLY VALIDATED; the M8B parameter
profiles are CONFIGURATION AVAILABLE (approved assumptions, nothing executing
them scientifically); the physical scanning chain remains SCIENTIFICALLY
UNRESOLVED (two unsupplied quantities + unauthorized activation); corridor
application work remains OUTSIDE AUTHORIZED SCOPE. One integration boundary was
identified, documented and pinned by a test (plain `random_search` is rejected
in `explicit_shared` mode — use the shared-start control there). NO physical
sensing model was activated, NO optimization algorithm was changed, NO new
parameters were introduced, and parameter availability is nowhere equated with
scientific validity. STOP after M8B-R1 — application-specific implementation,
physical-model activation and application-specific optimization experiments are
NOT authorized; the next scope requires a separate review of this readiness
evidence.

## Accepted baseline

`6b353947a273c9da28d038db3d8f8b2860292998` (branch `arena/7ed2bf69-radar-bo`;
the accepted M8B verification-audit state). Environment recovered per §3: the
sandbox venv was rebuilt from the EXISTING lock (`requirements-lock.txt`, no
dependency changes) — recorded versions: Python 3.11.2, botorch 0.18.1, gpytorch
1.15.2, numpy 2.4.6, pydantic 2.14.4 (full set in the machine-readable report);
historical archive integrity re-verified (8/8 checksums OK). No merge into main.

## Documentation review (§4)

All eight documents reviewed and treated as the accepted baseline; findings
recorded in `M8B_SCIENTIFIC_READINESS_REGISTER.md` §3 (historical phrasing left
labeled; no silent assumption changes; the model-spec's "physical chain NOT
implemented" statements remain true after the configuration-only M8B round).

## Configuration compatibility findings (§5)

All eight required properties verified — programmatically during the audit and
now pinned by `test_m8b_r1_integration.py` + the existing suites:

1. **Profiles independently identifiable:** `ScanningConfig()`/`TrackingConfig()`/
   `ResourceConfig()` = paper-reference state; `ProposedResearchProfile` = M8A-R1-P
   approved baseline (`is_user_approved_baseline`); `M8BParameterProfile` = M8B
   resolutions — three distinct, separately importable artifacts.
2. **Serialization preserves values + metadata:** `model_validate_json(model_dump_json())`
   equality for all profiles and applied configs (incl. provenance strings).
3. **Fingerprints identify declared configurations (identity distinction,
   M8B-R1 correction round):** `ExperimentConfig.fingerprint()` = sha256 over
   the canonical dump minus the checkpoint policy (an operational resume
   setting — documented behavior, exercised by the M8B-R1 test). The declared
   `output_dir` is execution-DIRECTORY identity: it is part of the hash but is
   NOT a scientific parameter. Scientific-CONTENT equality is asserted by
   normalizing the storage location on both sides (composed test), and the
   sensitivity test changes ONE numerical field with the execution directory
   HELD FIXED; a storage-location-only change also changes the hash (asserted,
   pinning the distinction). The fingerprint implementation is NOT redesigned.
4. **No unapproved inheritance of approvals:** frozen profiles reject tampered
   deserialization; modified M8A values cannot carry approval strings; the M8B
   profile carries its own provenance strings (audit-verified).
5. **Invalid inputs rejected at the appropriate boundary:** 14-case negative
   battery (M8B audit) + config validators reject invalid CONFIGURATIONS before
   execution; runner registry ids are validated in the constructor
   (pre-execution). Method/mode COMPATIBILITY is not fully pre-executable
   knowledge: the plain-`random_search` + `explicit_shared` incompatibility is
   rejected at the RUNTIME record-validation boundary during `execute()`
   (`RecordRejected`) — the framework does not support unrestricted
   combinations (see §7 findings and Known limitations).
6. **Unresolved fields explicitly identifiable:** exactly 5 register value-None
   entries; `ensure_resolved` fails clearly for `beam_angular_spacing`/
   `beam_duration_s` even with the M8B profile applied (composed test).
7. **Synthetic ≠ physical:** SNR₀ record carries mandatory synthetic-normalization
   labeling; covariance candidate "NOT auto-adopted"; synthetic providers carry
   labeled constants; audit re-verified the labeling boundary programmatically.
8. **Historical configurations reproducible:** archives 8/8; fingerprint-stability
   verified; frozen-trajectory and backward-compat tests unchanged and passing.

**NOT done (per instruction §5):** no missing physical parameter was populated.

## Component readiness classifications (§6)

Full per-component register with the required nine fields and the six fixed
classifications: `docs/M8B_SCIENTIFIC_READINESS_REGISTER.md`. Corrected summary
(M8B-R1 correction round — unique components vs label assignments): each of the
20 components carries exactly ONE PRIMARY classification, so the primaries sum
to 20: **11 × IMPLEMENTED AND SYNTHETICALLY VALIDATED** (components 1, 2, 5–13 —
the generic stack), **3 × CONFIGURATION AVAILABLE** (3, 4, 16), **2 × PROPOSED
METHODOLOGY** (14, 15 — explicitly NOT approved), **2 × SCIENTIFICALLY
UNRESOLVED** (17 physical scanning chain; 18 evaluation-budget value), **2 ×
OUTSIDE AUTHORIZED SCOPE** (19, 20). FIVE components additionally carry a
SECONDARY sub-element label (6 +CA, 7 +PM, 8 +SU, 15 +CA, 18 +CA): 25 label
assignments across 20 unique components. **No component is classified
physically validated; no count conflates unique components with multiple label
assignments; no classification was upgraded.**

## Integration-interface inventory (§7)

`docs/M8B_INTEGRATION_ARCHITECTURE.md` documents the eleven existing interface
layers (configuration, synthetic environment, observation provider, generic
state estimation, objective, constraints, optimization engine, experiment runner,
evaluation accounting, statistical analysis, result persistence) with input/output
contracts, dimensions, units, configuration ownership, randomness management,
error handling, dependencies and existing tests for each. Reuse only — no new
algorithms, no unnecessary abstraction layers.

## Synthetic integration-test results (§8)

New file `radar_bo/tests/test_m8b_r1_integration.py` — 6 tests, all passing
(focused run: ~25 s), closing the identified gaps WITHOUT duplicating existing
coverage:

1. **Composed 10-step workflow** (one test, end-to-end): validated ExperimentConfig
   → registered reproducible synthetic problem → authoritative shared initial
   design (explicit_shared, fingerprinted) → joint BO + shared-start RS execution
   → complete evaluated configurations in atomic records → evaluation accounting
   (each search run attempted exactly the budget; observations + failures =
   attempted; stored objectives recomputed from the stored configurations —
   benchmark_a is deterministic and noise-free) → archive-store validation →
   resume coverage, four distinct properties (reopening completed results;
   preservation of existing result records; zero repeated OPTIMIZATION
   evaluations proven by unchanged accounting content and store re-validation —
   the unchanged file count retained only as necessary-not-sufficient;
   AUDIT evaluations reported on a separate counter) → summary statistics from
   stored records → **final-objective reproducibility**: two independent
   executions of the same recorded configuration + seeds into separate
   directories produce IDENTICAL per-(method, seed) final incumbent objective
   values (complete trajectory/configuration-sequence reproducibility is NOT
   claimed).
2. **Report generation** from persisted records only.
3. **Fingerprint identity/sensitivity** (serialization round-trip; content-level
   equality; single-numerical-field sensitivity with the execution directory
   held fixed; execution-directory identity distinguished and pinned).
4. **Plain-RS + explicit_shared boundary** pinned at the RUNTIME record-validation
   boundary (`RecordRejected` during `execute()`; pre-execution validation does
   not screen the combination — see findings/limitations).
5. **M8B configuration does not unlock the physical chain** (approved set
   resolves; unsupplied quantities keep failing clearly).
6. **Optimization defaults preserved** (Nc = 500, Matérn-5/2; all five
   architectures still registered).

No association with operational detection/tracking performance is made or implied.

## Optimization architecture preservation (§9)

Unchanged by this milestone: joint/alternating/pair-wise BO, independent random
search, shared-start random search, GP (BoTorch SingleTaskGP, Matérn-5/2),
LogEI acquisition, candidate generation — verified registered and untouched
(`git diff` over `radar_bo/optimization` vs the accepted baseline is empty; the
new test asserts registry availability). No defaults were changed; no algorithm
was added.

## Experimental accounting validation (§10)

Verified via existing suites + the composed test: initial-design/attempted/
successful/failed evaluation counts; evaluation-budget consumption (exact:
attempted == budget per search run); feasibility rejection; current-configuration
vs global-incumbent semantics; early stopping (COMPLETED-early classification);
checkpoint recovery — interrupted-run detection/redone-once and missing-record
repair covered by the EXISTING suites
(`test_m7_integration.py::test_interrupted_run_detected_and_redone_once`,
`test_resume_does_not_repeat_completed_runs`, `test_checkpointing.py`); the
composed M8B-R1 resume step covers the COMPLETED-resume case only; audit
evaluations tracked on a SEPARATE runner counter and excluded from optimization
budgets and surrogate training (existing M8A tests + accounting-identity tests).

Objective-value ↔ exact-configuration correspondence — evidence chain (M8B-R1
correction: a correctly sized configuration vector and an evaluation-ID prefix
alone do NOT establish this property):
1. Benchmark implementations are verified against analytic/known references,
   including recomputation of registry reference values at their recorded
   configurations (`test_benchmarks.py`, `test_benchmarks_highdim.py`);
2. the runner's fairness verification RECOMPUTES the authoritative design rows'
   objectives on independent fresh problem instances (audit;
   `statistics.audit_recompute_initial_objectives`, default True) and compares
   them to the stored initial objectives (`verify_shared_initialization`),
   with audit evaluations counted separately and excluded from budgets/GP;
3. archive validation (`validate_run_record`) enforces incumbent correspondence
   (`final_objective` must be an OBSERVED value matching a stored configuration
   within 1e-12), per-observation feasibility recomputation, evaluation-id
   uniqueness, accounting identities and reference-objective consistency
   (recorded 10.0 = registry analytic reference);
4. the composed M8B-R1 test ALSO recomputes every stored observation's
   objective from its stored configuration for the deterministic, noise-free
   benchmark_a (exact within 1e-12).

Qualification where evidence is incomplete: for NOISY problems, stored
objectives are stochastic samples — value recomputation is not meaningful and
the audit path declines it by design; the value-level property above is
verified for deterministic problems. No numerical algorithm was modified.

## Generic comparison-readiness assessment (§11)

READY for scientifically fair comparisons: equal, explicitly declared budgets
(per-run accounting); consistent benchmark definitions (single registry);
controlled seeds (deterministic run ids + per-run derivation); authoritative
shared initial designs (SHA-256-fingerprinted, reloaded unchanged, fairness-
verified from stored records); equivalent feasibility conditions (per-benchmark
problem definitions); consistent objective definitions; explicit failed-run
handling; per-run persistence; reproducible aggregate statistics (seeded
bootstrap 2026, Wilcoxon+Holm). The shared-start/independent random-search
distinction is preserved (separate algorithm ids; trajectory verification).
NOT executed: any new large-scale matrix; NO application-specific budget was
selected (the budget VALUE remains pending the COCO-based protocol — §12).

## Outstanding scientific decisions (§12) — DR-01…DR-15 status table

| ID | Current status | Approval evidence | Remaining dependencies | Affects authorized generic scope | Deferrable | Required evidence before future adoption |
|---|---|---|---|---|---|---|
| DR-01 reference SNR₀ | RESOLVED as synthetic normalization (1 (0 dB), Schöpe precedent); physical SNR₀ open | M8B instruction §2 (explicit) | Direct verification of Schöpe (retained limitation); physical justification for any calibrated value | No (labeling enforced) | Yes | Direct source check; independent physical justification |
| DR-02 utility weights | SET resolved (paper {1,3,5}, user-approved baseline); per-task composition pending | M8B instruction §3 | Policy confirmation; scenario composition | No (generic runs use benchmark objectives, not task weights) | Yes | Explicit confirmation of the policy; weight-sensitivity study before comparative claims |
| DR-03 init velocity | Methodology resolved (measurement-derived finite difference) | M8B instruction §2 | Estimator-path wiring; transient-sensitivity study | No | Yes | NEES/estimator battery; wiring review |
| DR-04 initial covariance | Resolved as candidate (velocity variance applied; published covariance NOT auto-adopted) | M8B instruction §2 (evaluate, don't transfer) | Consistency evaluation recorded; transfer decision open | No | Yes | NEES battery under chosen initialization |
| DR-05 false-alarm P_f | RESOLVED (1e-3 approved) | M8B instruction §1/§5 | Detector model activation (DR-06) | No | Yes | Detector-chain consistency tests upon activation |
| DR-06 scanning chain | PARAMETERS resolved; τ_beam + angular beam spacing UNSUPPLIED; ACTIVATION unauthorized | M8B instruction §1/§5 (parameters); activation NOT granted | Two unsupplied quantities; explicit user activation decision | No (synthetic scope unaffected) | The activation CANNOT be deferred if application work is next | Supplied quantities + user activation approval + range-equation unit checks |
| DR-07 β normalization | Preserved (ICC reproduction value; proposal only) | M8A-R1 final-pass review | Metric/scenario decisions (DR-10) | No | Yes | Ranking-invariance + log-decade sensitivity analyses |
| DR-08 budget semantics | Preserved (both implemented, distinct) | Original M8A user decision | — | No | Yes | V3 boundary cases per semantics |
| DR-09 tracking state | Preserved (planar) | Original milestone gates | Scenario altitude requirements | No | Yes | Observability analysis if extended |
| DR-10 scanning metric | Preserved (Γ = S_max/S₀) | Paper + M8A review | Corridor-problem approval for alternatives | No | Yes | Metric property tests before alternatives |
| DR-11 deterministic direct search | Proposed (not implemented) | — (agent proposal; NOT approved) | Comparison-arm decisions | No | Yes | Explicit user approval + determinism audits |
| DR-12 shared-start RS usage | Implemented; standard-use decision open | Implementation accepted; usage decision open | Comparison design | No (comparison runs only) | Yes | User approval for making it a standard arm |
| DR-13 evaluation budget | PROTOCOL resolved (COCO-based); value pending | M8B instruction §4 | Protocol execution in an authorized milestone | No (generic tests use explicit small budgets) | The VALUE cannot be deferred past the first comparative experiment | Pre-registered benchmarking evidence per the protocol |
| DR-14 dwell set | Preserved (paper-verified {0.1…1.0} s) | Paper-reported (PDF-verified) | — | No | Yes | — (only continuous-relaxation adoption would need approval) |
| DR-15 application scope | UNCHANGED — THE gate | No approval granted | DR-06 activation + all physical dependencies | No (explicitly outside M8B-R1) | No | Explicit user approval of the application scope |

The agent-proposed utility-assignment policy remains `proposed_assumption` (NOT
adopted, per instruction §12). Unverified literature candidates (Schöpe, Shnidman,
COCO, extended Lu) remain candidates — NOT converted into established source facts.

## Regression-test evidence (§13–§14)

- Added ONLY where gaps existed: 6 composed integration tests (file above); no
  redundant tests. Executable source code was NOT modified — the new file is test
  code only; docs are documentation.
- Focused runs first: config/provenance/M8B/framework suites all green (239 +
  framework subsets; final counts in the evidence commit).
- M8B-R1 correction round (evidence-quality): test assertions refined only
  (fingerprint sensitivity isolated to a single numerical field; resume
  evidence upgraded from file counts to accounting content + store
  re-validation + audit-counter distinction; per-observation objective
  recomputation added). Focused machine-readable evidence for the corrected
  file is appended in a separate subsequent commit
  (`research_results/m8b_r1_correction_focused_test_report.json`); a full-suite
  rerun is NOT required — test + documentation changes only.
- Full regression suite: EXECUTED against the identifiable implementation commit
  per §14 (the workflow/persistence layers interact with the new test file, so a
  full run provides the milestone's machine-readable evidence): result appended
  in a SEPARATE evidence commit — `research_results/m8b_r1_preflight_test_report.json`
  with tested commit, source-tree id, working-tree cleanliness, Python version,
  dependency versions, executed command, totals, failure totals, exit code,
  runtime and warning categories. The tested implementation commit is PRESERVED
  (not amended).

## Historical evidence preservation (§15)

Archive checksums verified 8/8 (M5/M6/M7 + M8A-R1 archives unchanged); no
historical experiment regenerated; previously accepted regression reports
(`m8a_r1p_acceptance_test_report.json`, `m8b_parameter_resolution_test_report.json`,
…) untouched; the new evidence file is a NEW artifact (historical results not
overwritten); no large-scale matrices executed.

## Modified-file inventory (this milestone)

- NEW: `docs/M8B_SCIENTIFIC_READINESS_REGISTER.md`, `docs/M8B_INTEGRATION_ARCHITECTURE.md`,
  `docs/M8B_R1_PREFLIGHT_REPORT.md`, `radar_bo/tests/test_m8b_r1_integration.py`,
  `research_results/m8b_r1_preflight_test_report.json` (evidence commit).
- MODIFIED: `README.md` (milestone row).
- M8B-R1 correction round: MODIFIED `radar_bo/tests/test_m8b_r1_integration.py`
  (assertion refinement only), `docs/M8B_SCIENTIFIC_READINESS_REGISTER.md`,
  `docs/M8B_R1_PREFLIGHT_REPORT.md`, `docs/M8B_INTEGRATION_ARCHITECTURE.md`,
  `README.md`; NEW `research_results/m8b_r1_correction_focused_test_report.json`
  (subsequent evidence commit). No executable source code modified.

## Known limitations

1. Framework method/mode combinations are NOT unrestricted: plain
   `random_search` cannot participate in `explicit_shared` matrices, and the
   incompatibility is detected at the RUNTIME record-validation boundary
   (during `execute()`), not by pre-execution configuration validation
   (documented boundary, pinned by test; use `random_search_shared_start`
   there). Behavior preserved; no runner redesign in this milestone.
2. `ExperimentConfig.fingerprint()` hashes the declared dump minus the
   checkpoint policy, so the declared `output_dir` (execution-directory
   identity, not a scientific parameter) is part of the hash; scientific
   equality is asserted by normalizing the storage location. Implementation
   preserved by instruction (no redesign in the correction round).
3. The composed reproducibility claim is FINAL-OBJECTIVE reproducibility only;
   complete trajectory/configuration-sequence reproducibility is not verified
   by it. (Exact shared START configurations across methods remain verified by
   the existing fairness verification: row-wise 1e-12 comparison against the
   persisted authoritative design.)
4. Objective-value recomputation applies to deterministic problems; for noisy
   problems stored objectives are stochastic samples and the audit path
   declines recomputation by design.
5. Literature candidates remain bibliographic-identity-only (retained limitation).
6. The original external approval instruction remains unauthenticated
   independently (retained limitation).
7. Parameter availability ≠ scientific validity: nothing physical is validated;
   all results remain generic synthetic numerical experiments.

## Exact tested and published commits

- **Tested commit (implementation + tests):** `d3a2e788f8d64e20b27bc7328d50a2a85f5f9d44`
  (clean tree at test time; recorded in the evidence JSON's `source` block) —
  PRESERVED unamended. Full suite: **898 passed / 0 failed / 0 skipped** in
  1030.3 s (846 accepted + 45 M8B parameter-resolution + 6 M8B-R1 + 1 net from
  updated register-state tests), exit code 0; environment Python 3.11.2 with the
  locked dependency set; warning categories recorded (3 expected third-party
  signature groups, zero actionable).
- **Published commit:** the evidence-commit hash = branch tip at push time
  (`git log -1 origin/arena/7ed2bf69-radar-bo`).

## Addendum — evidence-quality corrections (2026-11-26; reviewed commit `89f68f8`)

Concise record of the "M8B-R1 — Final Integration Evidence Corrections"
instruction. The implementation/evidence commit policy was independently
verified and accepted; only the limited test-evidence and documentation
corrections below were performed. Production implementation, parameter
profiles, provenance register and historical evidence untouched; no
physical-model changes, no new sensing capabilities, no application-specific
optimization.

1. **Corrected readiness counts.** 20 unique components, exactly ONE PRIMARY
   classification each: 11 ISV (1, 2, 5–13), 3 CA (3, 4, 16), 2 PM (14, 15),
   2 SU (17, 18), 2 OAS (19, 20) — primaries sum to 20. FIVE components
   additionally carry a SECONDARY sub-element label (6 +CA, 7 +PM, 8 +SU,
   15 +CA, 18 +CA): 25 label assignments across 20 unique components. The
   earlier "13 ISV / 3 CA / 2 PM / 2 SU / 2 OAS" summary conflated unique
   components with multiple readiness-label assignments and is superseded
   (register §2 rewritten; this report's §6 corrected; README row corrected).
   No classification was upgraded; nothing is classified physically validated.

2. **Clarified integration-test coverage (resume).** The composed resume step
   asserts FOUR distinct properties: (a) reopening completed results (status
   counts); (b) preservation of existing result records (FULL record-content
   equality after the resumed execution); (c) zero repeated OPTIMIZATION
   evaluations — proven by unchanged per-run accounting content, a post-resume
   whole-store re-validation (evaluation-id uniqueness, accounting identities,
   incumbent correspondence) and no new records; the unchanged file count is
   retained only as necessary-but-NOT-sufficient corroboration; (d) AUDIT
   evaluations are a SEPARATE counter — the resumed execution's only objective
   evaluations are fresh audit recomputations of the authoritative design rows
   (`shared_initialization_verification.audit_objective_evaluations` == 6 =
   2 seeds × 3 rows), which never enter any run's budget or the GP dataset.
   Interrupted-run recovery is NOT re-claimed by the composed test: it remains
   covered by the existing checkpoint regression evidence
   (`test_m7_integration.py::test_interrupted_run_detected_and_redone_once`,
   `::test_resume_does_not_repeat_completed_runs`, `test_checkpointing.py`).

3. **Corrected reproducibility claims.** The composed comparison establishes
   FINAL-OBJECTIVE reproducibility: identical per-(method, seed) final incumbent
   objective values across independent executions into separate directories.
   Complete trajectory or configuration-sequence reproducibility is NOT claimed.
   Exact shared START configurations across methods remain verified by the
   existing fairness verification (row-wise 1e-12 comparison against the
   persisted authoritative design). All validation stays on generic synthetic
   benchmarks.

4. **Clarified objective-accounting evidence.** A correctly sized configuration
   vector and an evaluation-ID prefix do NOT independently establish
   objective-value ↔ exact-configuration correspondence. The stronger property
   rests on: analytic benchmark verification including reference-value
   recomputation at recorded configurations (`test_benchmarks.py`,
   `test_benchmarks_highdim.py`); the runner's audit recomputation of
   authoritative design rows (`verify_shared_initialization` +
   `_recompute_authoritative_objectives`, audit counter separate from budgets);
   archive validation (incumbent correspondence within 1e-12, per-observation
   feasibility recomputation, evaluation-id uniqueness, reference-objective
   consistency); and the composed test's NEW per-observation recomputation for
   the deterministic noise-free benchmark_a. Qualification: for NOISY problems,
   stored objectives are stochastic samples and the audit path declines
   recomputation by design. No numerical algorithm modified.

5. **Documented framework limitations.** Method/mode combinations are NOT
   unrestricted: plain `random_search` cannot participate in `explicit_shared`
   matrices, and the incompatibility is rejected at the RUNTIME record-validation
   boundary (record check 8, at record adoption during `execute()`); the
   constructor's pre-execution validation (registry ids) does NOT screen the
   combination. `ExperimentConfig.fingerprint()` includes the declared
   `output_dir` — execution-DIRECTORY identity, distinguished from scientific
   configuration identity in test/docstring/register/architecture doc/report;
   the fingerprint implementation was NOT redesigned. Runner and comparison
   methods unchanged.

6. **Focused test results.** Assertions were modified, so the affected generic
   integration tests were executed:
   `research_results/m8b_r1_correction_focused_test_report.json` —
   **6 passed / 0 failed / 0 skipped, exit code 0**, 26.3 s, Python 3.11.2 with
   the locked dependency set, zero actionable warning categories, on the clean
   corrections commit below. No full-suite rerun performed (test +
   documentation changes only, per the correction instruction §8).

7. **Exact tested and published commits.**
   - Full-suite tested commit (accepted implementation, 898/898):
     `d3a2e788f8d64e20b27bc7328d50a2a85f5f9d44` — PRESERVED unamended.
   - Correction-round tested commit (docs + test-assertion corrections, clean at
     focused-test time): `a21df68186cd9ab43432deabd930c4b675592177`.
   - Evidence/published commit: this commit (appends the focused evidence JSON
     and this addendum in a SEPARATE subsequent commit per the accepted policy;
     hash = `git log -1 origin/arena/7ed2bf69-radar-bo` after push).
