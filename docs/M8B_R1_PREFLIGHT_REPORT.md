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
3. **Fingerprints identify scientific configurations:** `ExperimentConfig.fingerprint()`
   = sha256 over canonical config content (checkpoint policy excluded as an
   operational resume setting — documented behavior, now exercised by the M8B-R1
   test); equal configs → equal fingerprints; one numeric change → different
   fingerprint; storage location is part of the raw dump but the test demonstrates
   the content-level identity explicitly.
4. **No unapproved inheritance of approvals:** frozen profiles reject tampered
   deserialization; modified M8A values cannot carry approval strings; the M8B
   profile carries its own provenance strings (audit-verified).
5. **Invalid inputs fail before execution:** 14-case negative battery (M8B audit)
   + config validators + runner registry validation (ids validated in the
   constructor before anything executes).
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
classifications: `docs/M8B_SCIENTIFIC_READINESS_REGISTER.md`. Summary:
13 × IMPLEMENTED AND SYNTHETICALLY VALIDATED (the generic stack), 3 × CONFIGURATION
AVAILABLE (M8A profile, M8B profile, SNR₀-normalized chains), 2 × PROPOSED
METHODOLOGY (finite-difference initialization wiring; weight-composition policy —
explicitly NOT approved), 2 × SCIENTIFICALLY UNRESOLVED (physical scanning chain;
evaluation-budget value), 2 × OUTSIDE AUTHORIZED SCOPE (application scenario;
physical-hardware validation). **No component is classified physically validated.**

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
   attempted; evaluation-id correspondence) → archive-store validation → resume
   without repeating completed runs → summary statistics from stored records →
   **cross-execution reproducibility**: two independent executions of the same
   recorded configuration + seeds into separate directories produce IDENTICAL
   per-(method, seed) final incumbents.
2. **Report generation** from persisted records only.
3. **Fingerprint identity/sensitivity** (serialization round-trip; content-level
   equality; numeric-change sensitivity).
4. **Plain-RS + explicit_shared boundary** pinned (`RecordRejected` — see
   findings).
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
checkpoint recovery; audit evaluations tracked on a SEPARATE runner counter and
excluded from optimization budgets and surrogate training (existing M8A tests +
accounting-identity tests). Every reported objective value belongs to its exact
evaluated configuration (evaluation-id correspondence asserted).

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

## Known limitations

1. Plain `random_search` cannot participate in `explicit_shared` matrices
   (documented boundary, pinned by test; use `random_search_shared_start` there).
2. Literature candidates remain bibliographic-identity-only (retained limitation).
3. The original external approval instruction remains unauthenticated
   independently (retained limitation).
4. Parameter availability ≠ scientific validity: nothing physical is validated;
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
