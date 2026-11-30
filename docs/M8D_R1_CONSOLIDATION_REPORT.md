# M8D-R1 — Repository Consolidation Report (2026-11-26)

Verification-, documentation- and reproducibility-only milestone. No new
algorithms, no physical sensing models, no application-specific optimization,
no numerical parameter assumptions. Machine-readable companion:
`research_results/m8d_r1_audit_report.json`.

## Phase A — Repository and milestone reconciliation

**Delta since the last independently reviewed commit `63d67e4`** (five
commits, all verification-scope work executed under the in-repository label
"M8E", corresponding to the post-M8D integration-verification instruction):

| Commit | Content |
|---|---|
| `7684e91` | M8E integration verification: snapshot-linked provider, corridor-progression tests, scalability configs, dependency register (tested) |
| `e048bf3` | M8E regression evidence: 951/951 on clean `7684e91` |
| `56a904c` | M8E candidate-generator attempt-headroom fix — the ONLY production-code change since `63d67e4` (tested) |
| `e69738a` | M8E regression evidence: 951/951 on clean `56a904c`; partial-store cleanup |
| `e1a93e1` | M8E N=16 scalability results + combined population-scaling figures + results report |

Milestone-by-milestone distinction (implementation / test evidence /
independent acceptance / scientific validation):

| Milestone | Implementation | Test evidence | Independent acceptance | Scientific validation |
|---|---|---|---|---|
| M8A / M8A-R1 | Done | 713→736/736 reports; archives 8/8 | Final PASS recorded at `30d2827` era | None claimed (review + reconciliation scope) |
| M8A-R1-P | Done (config layer) | 769 → 836 → 846 reports | Acceptance + errata commits; evidence limitations RECORDED | Approved-parameter provenance recorded; physical validation NONE |
| M8B parameter resolution | Done (configuration layer only) | 892/892 report | Instruction-recorded approvals (see Phase B limitation) | None claimed |
| M8B verification audit | Documentation audit | — | Review limitations retained (5) | None claimed |
| M8B-R1 preflight | Done | 898/898 on `d3a2e78` | — | Generic synthetic readiness only |
| M8B-R2 demo | Done | 903/903 on `35a3f93`; 16-run demo evidence | — | Synthetic numerical only |
| M8C-1 comparative study | Done | 917/917 on `d4a03fc`; 105-run evidence (this audit re-verified) | — | Synthetic numerical only; descriptive statistics |
| M8D corridor additions | Done | 939/939 on `87029e3`; 45-run integration evidence | — | Scenario simulation + abstract allocation; physical chain INACTIVE |
| M8E-labeled verification (post-M8D instruction) | Done | 951/951 on `7684e91` and `56a904c`; 15-run N=16 evidence | — | Verification scope; no physical claims |

README corrections completed (historical statements preserved and labeled):
suite count 836 → 951 with pointer to `docs/CURRENT_MILESTONE_STATUS.md`;
the contradictory status line ("M8B requires explicit approval; M8/M9 NOT
started") replaced by the current status; roadmap-M8B row disambiguated from
instruction-stream M8B (terminology collision); roadmap M8/M9 rows reconciled
(runner/statistics/figures delivered via M8B-R1/M8B-R2/M8C-1;
unresolved-assumptions documentation delivered via M8A/M8B/M8D-R1) with the
remaining roadmap item (physical-model application) gated by DR-15;
provenance-register counts updated (84/17 after M8A-R1 → 113/5 after the
M8A-R1-P + M8B resolutions).

## Phase B — Approval and provenance audit

- Provenance register: 113 entries, **5 unresolved (`None`)** —
  `scanning.beam_angular_spacing`, `scanning.beam_duration_s`,
  `tracking.measurement_driven_initial_velocity`,
  `resource.task_utility_weights`, `optimization.evaluation_budget`.
  Regeneration from the config layer reproduces the committed JSON
  byte-equivalently (sort-key equality) — configuration identity verified.
- M8B profile values carry per-value provenance strings distinguishing
  USER/SUPERVISOR-APPROVED, SUPERVISOR-DIRECTED (with literature CONTEXT kept
  separate from adoption), LITERATURE-SUPPORTED CANDIDATE (SNR₀=1, P₀), and
  derived-quantity origins (programmatic conversions, derived λ, S₀ area
  semantics).
- Agent-generated decisions are NOT classified as user-approved: DR-09/10/11
  remain PROPOSED; M8D corridor speeds/offsets/distributions, the velocity
  prior and the weights composition are labeled `proposed_scenario_setting` /
  `proposed_assumption`.
- Recorded limitations (not independently verifiable from the repository):
  the user/supervisor instruction texts are conversation records — the
  repository records their content as provenance strings and register
  entries, not the approval act itself. No missing approval was retrofitted;
  nothing was invented or adopted.
  *(CORRECTION, M8D-R1-F: the earlier statement that the pinned source PDFs
  are "not committed" was factually wrong — all five PDFs ARE tracked and
  their digests match the registered ones; see
  `docs/M8D_R1_FINAL_ACCEPTANCE_REPORT.md` Phase A.)*

## Phase C — Regression evidence verification

All 13 stored regression reports were mapped to their tested commits (see
the audit JSON `phase_c_regression_evidence.stored_reports`). The
previously reported counts are confirmed against the stored reports: M8A-R1-P
846, M8B 892, M8B-R1 898 (`d3a2e78`), M8B-R2 903 (`35a3f93`), M8C-1 917
(`d4a03fc`); M8D 939 (`87029e3`); M8E 951 (`7684e91`, `56a904c`).

**Finding:** two reports (`m8a_r1p_acceptance_test_report.json` →
`1972d086…`, `m8b_parameter_resolution_test_report.json` → `1c29557d…`)
reference tested commit objects that are NOT present in the current branch
history — a provenance-documentation gap from history corrections during
those eras. The counts match the previously reported values and the
implementation states survive as current-history era commits (`63969ad` /
`2cad937` / `899f485` / `1789695` for M8A-R1-P; `7869e30` / `6b35394` /
`f9ae678` for M8B). Recorded as a limitation; not treated as evidence loss.

**Current status:** fresh full-suite regression evidence at this
consolidation commit is appended in the subsequent evidence commit
(`research_results/m8d_r1_regression_report.json`), per the
preserved-tested-commit policy. The M8E evidence (951/951 on clean
`56a904c`, exit 0, 987.0 s, zero actionable warnings) remained the latest
full-suite evidence at audit start.

## Phase D — Numerical warning audit (M8C-1 report)

Four distinct warning signatures, 121 occurrences across 13 test files:

| Signature | Class | Assessment |
|---|---|---|
| `FutureWarning` torch (`torch.jit.script` deprecation) | informational dependency | no effect on results |
| `InputDataWarning` botorch (unit-cube scaling advisory) | informational dependency | advisory; inputs are the registered benchmark domains |
| `UserWarning` scipy (`delta_grad == 0.0` in L-BFGS) | informational/numerics of the reference solver | known linear-objective behavior of the KKT reference; reference values independently verified |
| `NumericalWarning` gpytorch — "Negative variance values detected … Rounding negative variances up to 1e-10" | **numerical** | see below |

GPyTorch negative-variance warning: origin
`gpytorch/distributions/multivariate_normal.py:375` — GP posterior marginal
variance construction during acquisition evaluation; affected test instance
verified live:
`test_m8c1_executable_workflow.py::TestBackwardCompatibilityAndSelection::test_existing_m8b_r2_demo_config_still_executes`.
The library clamps negative variances to 1e-10, so acquisitions remain
well-defined. Recorded outputs remain finite and valid: all 4,200 recorded
M8C-1 objective observations are finite (recomputed from stored records in
this audit); M8D/M8E stores passed all per-run verifications including
finiteness and recomputation checks. **Interpretation limitation (QUALIFIED, M8D-R1-F):** the
clamp affects variance-based quantities. Objective-evaluation correctness at
a selected input is verified (deterministic functions, finite recomputed
values); however the surrogate's predictive variance is NOT numerically
reliable where the clamp fires, the influence on subsequent candidate
selection is POSSIBLE (acquisition scores use the variance), and
trajectory/incumbent equivalence was NOT demonstrated — the effect on the
recorded comparative results **remains undetermined**. Nothing was
suppressed; no algorithm setting or hyperparameter was modified.

## Phase E — Generic experimental evidence audit

M8C-1 claims re-verified programmatically from manifests, stored records and
summaries (no reruns, no matrix extension):

| Claim | Verified |
|---|---|
| Five synthetic benchmarks | ✓ (benchmark_a, benchmark_b, separable_4d, coupled_4d, constrained_mixed_8d) |
| Five seeds per method | ✓ (seeds 0–4) |
| 105 completed search runs | ✓ (+5 reference runs separately identified) |
| 4,200 attempted objective evaluations | ✓ (= 55 BO × 40 + 50 RS × 40; = recorded observations; all finite) |
| Zero failed runs | ✓ (`n_failed_attempts` = 0 across all records) |
| Four skipped combinations | ✓ (alternating_bo, pairwise_bo × benchmark_a/b; `incompatible_combination` with recorded reasons) |
| 200 separately accounted audit evaluations | ✓ (`shared_initialization_verification.audit_objective_evaluations` = 200; note recorded: never enter the GP dataset or any run's budget) |

Documentation checks: the shared-start vs independent random-search stream
identity is verified from records and documented (M8C-1 report, issue 4.4) —
NOT presented as independent evidence; the identical 4-dimension
alternating/pairwise partitions are documented as a structural property to
prevent misreading identical columns as duplication; every
`numerical_approximate` reference carries the computed-not-proven-optimum
note; per-run budget compliance is recorded `True` for every comparison
group. M8B-R2 evidence re-verified: 16 completed search runs, stores valid,
equal budgets, stream-identity verification documented from the M8B-R2
records. *(CORRECTION, M8D-R1-F: the correct split is **12 shared + 4
independent** search runs — the earlier "14 shared" included 2 reference
records; full accounting: 12+2 reference+2 skipped = 16 shared manifest
records, 4 independent, 0 failed. See `docs/M8D_R1_FINAL_ACCEPTANCE_REPORT.md`
Phase B.)*

## Phase F — Scientific readiness and scope reconciliation

`docs/SCIENTIFIC_READINESS_SUMMARY.md` now classifies all components into the
six required categories; `docs/REMAINING_ISSUES_REGISTER.md` lists open items.
All 15 decisions DR-01–DR-15 were reviewed and their statuses retained
(resolved / resolved-as-candidate / proposal / gate) — unresolved decisions
remain unresolved (see the audit JSON `phase_f_scientific_readiness`).
Implementation files are not treated as validation evidence anywhere.

## Phase G — Historical evidence preservation

All 8 accepted archives verify against the stored SHA-256 checksum manifest
(`verify_checksum_manifest()` → `all_ok = True`); per-file SHA-256 digests and
the last commit touching each file are recorded in the audit JSON. No
historical results were overwritten, regenerated or removed; earlier
limitations are retained. Missing or inaccessible evidence: none. The only
inconsistency is the Phase C provenance-documentation gap (two tested
commits absent from current history).
