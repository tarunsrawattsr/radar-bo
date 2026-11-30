# M8D-R1-F — Final Acceptance Report (2026-11-26)

Targeted corrections from the independent review of M8D-R1 (reviewed HEAD
`55212505d9ce92efaa7b76ed875eb9f715704413`; latest regression-tested commit
`c09ba2add3c57c8721af5a2c626e9837b4753cd8`). Strictly documentation,
provenance and evidence reconciliation: **no executable source, configuration
or test files change in this milestone** (verified from the commit diff).
Machine-readable companion: `research_results/m8d_r1_final_acceptance_audit.json`.

## Finding-by-finding reconciliation table

| ID | Original claim (M8D-R1) | Independent review finding | Evidence inspected | Correction made | Remaining limitation | Final status |
|---|---|---|---|---|---|---|
| F-01 | "Source PDFs are pinned by SHA-256 but not committed to the repository" | The five reference PDFs ARE tracked in the tree | `git ls-tree -r 5521250` (5 PDFs), blob IDs, working-tree SHA-256 vs registered digests (`docs/M8A_R1_PARAMETER_UPDATE.md`, `docs/M8B_VERIFICATION_AUDIT.md`) | Statements corrected in `docs/REMAINING_ISSUES_REGISTER.md` (#15), `docs/M8D_R1_CONSOLIDATION_REPORT.md` (Phase B), and the audit JSON; full path/blob/digest/match table below (Phase A) | Repository availability, checksum identity and scientific verification remain DIFFERENT properties: verification levels are those recorded in `docs/M8B_VERIFICATION_AUDIT.md`; Schöpe 2021 is NOT among the five PDFs (direct verification still pending); the Lu extended-arXiv version (2606.05526) is not committed — the tracked Lu PDF is the published ICC 2024 version, and the recorded ICC-vs-arXiv differences stand | **Corrected** |
| F-02 | "M8B-R2: 16 completed search runs (14 shared + 4 independent), 2 skipped" | The 14 shared "completed" entries include 2 reference records; the search-run split is wrong | Both M8B-R2 manifests + persisted record files recounted | Corrected accounting: **16 completed search runs = 12 shared + 4 independent**; 2 reference records; 2 legitimately skipped combinations; 0 failed; 20 persisted manifest records (18 completed-run record files). Table below (Phase B); `docs/CURRENT_MILESTONE_STATUS.md` and the audit JSON updated | The generated demo summaries were NOT altered (the arithmetic split is a reporting correction, not a record change); the demos were not rerun | **Corrected** |
| F-03 | "final objective values are direct problem evaluations and are unaffected" (GPyTorch negative-variance warning interpretation) | Overclaim: trajectory/incumbent equivalence under the warning was never demonstrated | Warning origin (`gpytorch/distributions/multivariate_normal.py:375`, clamp to 1e-10), M8C-1/M8D-R1 report classifications, absence of any trajectory-equivalence instrumentation | Qualified four-part interpretation (Phase C below) in the consolidation report, issues register and audit JSON: objective-evaluation correctness at a selected input is verified; surrogate predictive-variance reliability is LIMITED where the clamp fires; influence on subsequent candidate selection is POSSIBLE; trajectory/incumbent equivalence was NOT demonstrated — the effect on comparative results **remains undetermined** | Determining the effect would require dedicated acquisition/trajectory instrumentation (out of scope; not implemented) | **Corrected** |
| F-04 | M8E-labeled work presented as post-M8D verification without an authorization record in the repository | Five M8E commits precede M8D-R1; authorization evidence must be recorded or the work marked "implemented but authorization not independently verified" | Conversation instruction record (Phase D below); no repository-tracked authorization document exists | Authorization documented in the acceptance report + audit JSON with the exact instruction title, date, authorized scope, relationship to M8D, and the explicit proceeding authorization; M8E described as **authorized implementation + verification, NOT documentation-only** (snapshot-provider implementation, candidate-generator default change, tests, configs, results) | The authorization act is conversation-derived and cannot be independently verified from the repository alone | **Not independently verifiable** (authorization act); **Verified** (scope, preservation) |
| F-05 | `configs/m8b_r2_demo.json` listed in the readiness summary | Filename absent from the tracked tree | `ls configs/` → `synthetic_demo_shared.json`, `synthetic_demo_independent.json` (the M8B-R2 demo configs; the M8C-1 backward-compatibility test executes the shared one) | `docs/SCIENTIFIC_READINESS_SUMMARY.md` §3 corrected to the tracked filenames | — | **Corrected** |
| F-06 | Regression evidence traceability | Reviewer confirmed the tested commit `c09ba2a` differs from published HEAD `5521250` only by the appended regression report | `git diff c09ba2a..5521250 --stat` → 1 file (`research_results/m8d_r1_regression_report.json`, +93 lines); report contents | Relationship recorded here and in `docs/CURRENT_MILESTONE_STATUS.md` with execution date (2026-11-26), tested commit, published evidence commit, 951/951, **126 reported warnings** (4 distinct signatures, 0 actionable), zero failures/errors/skips, clean tested tree | Historical per-milestone counts remain labeled historical | **Verified** |
| F-07 | Historical archives unchanged | Re-verify and report actual results | `verify_checksum_manifest()` → `all_ok=True`, 8/8 files OK (re-executed this milestone); `git log` shows no post-publication modifications to any archive or experiment record | Actual results recorded (Phase G) | — | **Verified** |
| F-08 | Two historical regression reports reference tested commits absent from current history | Retain the limitation; do not rewrite history | `git cat-file` checks (`1972d086…`, `1c29557d…` absent) | Limitations preserved verbatim in the issues register and audit JSON | The two commit objects remain unavailable; traceability gap cannot be repaired without rewriting history (prohibited) | **Unresolved** (historical traceability) |
| F-09 | Readiness/status terminology (Phase E) | Distinguish the seven required levels; correct contradictions | All five listed documents reviewed; decision-summary update paragraph verified current (113 entries / 5 value-None; beam spacing and τ_beam unsupplied) | Terminology edits applied (readiness summary §2/§3, current-status ledger rows for M8B-R2/M8E, M8E row now states implementation + authorization status); no "all parameters resolved" claim exists anywhere — required quantities remain explicitly unspecified | Implementation files, passing tests and synthetic executions are still not treated as physical validation anywhere | **Corrected / Verified** |
| F-10 | Warning visibility and classification | The numerical warning must remain visible when the suite passes; never claim all warnings harmless | Generated regression reports classify 4 signatures and keep per-file occurrence counts; nothing is suppressed (`filterwarnings` unchanged) | Documented; no warnings suppressed, no acquisition/hyperparameter/workaround changes, no generated reports altered | gpytorch NumericalWarning remains a live, classified warning in every future run | **Verified** |
| F-11 | This milestone must not change executable content | Verify | `git diff` name-status of the M8D-R1-F commits → only `docs/*.md` and `research_results/m8d_r1_final_acceptance_audit.json` | — | — | **Verified** |

## Phase A — Reference-PDF availability (F-01 evidence)

| Tracked path | Git blob (at 5521250) | Source identity (registered) | SHA-256 of tracked file | Previously registered SHA-256 | Match |
|---|---|---|---|---|---|
| `Analysis_of_UAV_Corridors_in_Cellular_Networks.pdf` | `fa43925694bbd54971427e170407c5ded25b19ba` | Karimi-Bidhendi et al., ICC 2023 | `ad8fe8b1df94b2702cc9d1a8236df99fb0a4076c0d98b64020ca88691eabdfc2` | `ad8fe8b1df94…abdfc2` | **MATCH** |
| `Capacity_and_Coverage_Optimization_of_Cellular_Network_Deployments_for_UAV_Corridors.pdf` | `d60c19a6bd41fb0207a18f7598306d31c1d1f966` | Karimi-Bidhendi et al., ICC 2025 | `93feb159308b4f3532e7caba512a36bdeb0fa5916debba1ec2390ebf3e7d0edd` | `93feb159308b…7d0edd` | **MATCH** |
| `Designing_Cellular_Networks_for_UAV_Corridors_via_Bayesian_Optimization.pdf` | `af323f3e26efcf7ad347d7637d2d0747c48248c9` | Benzaghta et al., GLOBECOM 2023 | `12d157f3828f2d4a85394a3ae3a8da219e76fa2f0787e4cabcacb7c306283843` | `12d157f3828f…06283843` | **MATCH** |
| `Learning-Based_Cognitive_Radar_Resource_Management_for_Scanning_and_Multi-Target_Tracking.pdf` | `c50d83bf8e9ce6aeea489f4868632fe617bef441` | Lu et al., ICC 2024 (radar-model authority) | `53115bd8ba64791bfacd29cc85c7db3935548278b3bc115c7d3b8f369df4cfcd` | `53115bd8ba64…df4cfcd` | **MATCH** |
| `final_updated_paper.pdf` | `be0bb477615579512250e0181ae56d2f12bd6feb` | Rawat & Bishoyi, ANTS 2026 | `2999d6c9546ad2c234cc69776cb7329bedbfd7183fd67cb5410cb5a48dbcb1f9` | `2999d6c9546a…b1f9` | **MATCH** |

All five tracked files match their previously registered digests — no
discrepancy existed, so no previously registered digest was changed. Source
verification levels (per `docs/M8B_VERIFICATION_AUDIT.md`): complete source
inspection recorded for Lu ICC 2024, Karimi-Bidhendi ICC 2023 / ICC 2025,
Benzaghta GLOBECOM 2023, Rawat ANTS 2026; **Schöpe 2021 (SNR₀ precedent) has
NO committed PDF and direct verification remains pending**. Recorded
source-version distinction: the committed Lu PDF is the published ICC 2024
version; the authors' extended arXiv version (2606.05526) is a different
document (not committed) whose value differences were tabulated in M8A and
remain the basis for candidate-vs-adopted distinctions (e.g., P_f, SNR₀).

## Phase B — M8B-R2 record accounting (F-02)

| Category | Shared-mode | Independent-mode | Total |
|---|---|---|---|
| Completed search runs | 12 | 4 | **16** |
| Reference evaluations / reference records | 2 | 0 | 2 |
| Legitimately skipped combinations (`incompatible_combination`) | 2 | 0 | 2 |
| Failed runs | 0 | 0 | 0 |
| **Total persisted manifest records** | **16** | **4** | **20** |
| Persisted completed-run record files | 14 | 4 | 18 |

Shared-mode search runs: joint_bo × (benchmark_a s0,s1; constrained_mixed_8d
s0,s1), alternating_bo × 2, pairwise_bo × 2, random_search_shared_start × 2
on constrained_mixed_8d (4) — 12 total; independent-mode: random_search ×
(benchmark_a s0,s1; constrained_mixed_8d s0,s1) — 4 total. Skipped:
alternating_bo/pairwise_bo × benchmark_a (no recommended grouping).
Reference records (analytic/exact benchmark_a references) are separate from
search runs and are not counted as such. The generated demo summaries were
not altered; original run records preserved; nothing rerun.

## Phase C — Numerical warning interpretation (F-03, qualified)

For the GPyTorch `NumericalWarning` ("Negative variance values detected …
Rounding negative variances up to 1e-10") in the generic numerical evidence:

1. **Objective-evaluation correctness at a selected input:** verified —
   objective values are computed by the deterministic benchmark functions at
   the recorded inputs; stored observations recompute exactly and are finite.
2. **Surrogate predictive-variance reliability:** LIMITED where the warning
   fires — negative posterior variances are clamped to 1e-10 by the library,
   so variance magnitudes at affected points are not numerically reliable.
3. **Influence on subsequent candidate selection:** POSSIBLE — acquisition
   scores use the posterior variance, so clamping can perturb acquisition
   values and therefore later candidate selections in affected iterations.
   Finiteness of recorded objectives does NOT rule this out.
4. **Trajectory/incumbent equivalence:** NOT demonstrated — no experiment or
   instrumentation established that the clamped iterations did or did not
   change selected candidates or incumbent trajectories. **The effect of the
   numerical warning on the recorded comparative results therefore remains
   undetermined.**

The warning stays visible (nothing suppressed; classification retained in
every generated report); no acquisition function, hyperparameter or numerical
workaround was touched; no previously generated regression report was
altered — this section is the supplementary interpretation note.

## Phase D — M8E authorization record (F-04)

- **Instruction title:** "M8E — Application Integration Readiness and
  End-to-End Simulation Verification".
- **Date:** 2026-11-26 (conversation record; arrival after the M8D completion
  report).
- **Authorized scope:** corridor-environment verification ("correct only
  confirmed implementation defects"); end-to-end component integration;
  review of remaining physical-model dependencies; population-dependent
  numerical evaluation with externally configurable population sizes and
  equivalent budgets; numerical results and plots; focused integration tests
  + full regression after production-code changes; completion report; commit
  and push. Explicitly prohibited: repeating completed experiments, rewriting
  BO algorithms, repository audits, inventing parameters, activating
  unvalidated physical sensing, claiming physical scanning/tracking
  improvements.
- **Relationship to the preceding milestone:** followed the completed M8D
  milestone, whose instruction had directed stopping after M8D.
- **Authorization for proceeding beyond the earlier stopping point:** the
  M8E instruction itself is the explicit, separate user authorization for
  new work (including the confirmed-defect production fix) after the M8D
  stop; it was issued after M8D was published and reported.
- **Classification:** authorized implementation + verification (NOT
  documentation-only). The authorization RECORD is conversation-derived:
  **not independently verifiable from the repository alone**. M8E files and
  results are preserved unchanged; nothing was reverted, extended, optimized
  or rerun in M8D-R1-F.

## Phase F — Regression traceability (F-06)

- Regression execution date: **2026-11-26**.
- Tested commit: **`c09ba2add3c57c8721af5a2c626e9837b4753cd8`** (working tree
  clean at execution).
- Published evidence commit: **`55212505d9ce92efaa7b76ed875eb9f715704413`**.
- Independently verified relationship: `c09ba2a..5521250` differs ONLY by the
  appended `research_results/m8d_r1_regression_report.json` — therefore the
  951-test report is acceptable evidence for the executable content of the
  published HEAD.
- Result: **951 passed / 0 failed / 0 errors / 0 skipped**, exit code 0,
  runtime 1466.4 s, **126 reported warnings** (4 distinct third-party
  signatures: torch FutureWarning, botorch InputDataWarning, gpytorch
  NumericalWarning, scipy UserWarning; **0 actionable**). No claim is made
  that the warnings are harmless — the gpytorch numerical warning carries the
  Phase C qualification above.
- Historical per-milestone counts remain labeled HISTORICAL. No new
  regression execution was performed for these documentation corrections.

## Phase G — Evidence preservation (F-07, F-08, F-11)

- Archive checksums re-verified this milestone: **8/8 OK** (M5/M6/M7 archives
  + M8A-R1 test report).
- Original experiment records unchanged (no commits after publication touched
  any record under `research_results/` except the appended M8D-R1 evidence
  and this milestone's audit JSON).
- Historical regression reports unchanged; approval limitations remain
  visible; the tested source commit `c09ba2a` remains retrievable
  (`git cat-file -e` OK).
- No new scientific assumptions introduced; no experiments executed; no
  history rewritten; the two unavailable historical tested-commit limitations
  are retained (F-08).
- M8D-R1-F diff contains only documentation and the machine-readable audit
  JSON — no executable source, configuration or test files (F-11).

## Final status summary

Corrected: F-01, F-02, F-03, F-05, F-09. Verified: F-06, F-07, F-10, F-11
(and the scope half of F-04). Unresolved: F-08 (historical traceability —
retained). Not independently verifiable: F-04 (authorization act,
conversation-derived). Outside scope: determining the undetermined effect of
the gpytorch warning on trajectories (F-03 remaining limitation), physical
sensing activation, any new experiments.

**Repository freeze is in effect after M8D-R1-F** — no further implementation
work, experiments or milestones until explicit approval and independent
review.
