# Remaining Issues Register (2026-11-26, M8D-R1 audit)

Open items, blockers and limitations, consolidated from the decision
register, dependency register and this audit. Nothing here is resolved by
assumption; unresolved parameters remain `None` in the provenance register.

## Scientific blockers (physical-model research)

| # | Issue | Decision | Required evidence |
|---|---|---|---|
| 1 | Angular beam spacing UNSUPPLIED | DR-06 | Accepted-source value; explicit activation approval |
| 2 | Beam dwell time τ_beam UNSUPPLIED | DR-06 | Accepted-source value |
| 3 | Physical reference SNR₀ unresolved (SNR₀=1 is synthetic-normalization-only, labeled) | DR-01 | Independent physical justification; direct Schöpe 2021 source verification |
| 4 | Detector model absent (inputs approved; performance NOT validated) | DR-05→DR-06 | Shnidman full-text verification; implementation + consistency tests upon authorized activation |
| 5 | DR-15 scope gate closed | DR-15 | DR-06 activation + explicit user approval |

## Methodological open items

| # | Issue | Decision |
|---|---|---|
| 6 | Per-task utility-weight composition policy | DR-02 (demonstration instantiation labeled `proposed_scenario_setting`) |
| 7 | Measurement-driven initialization wiring into the estimator | DR-03 (methodology approved, wiring pending) |
| 8 | Initialization-covariance adoption | DR-04 (candidate; NEES battery pending) |
| 9 | β normalization plan | DR-07 (proposal only; nothing implemented) |
| 10 | Deterministic direct-search control | DR-11 (proposed, not implemented) |
| 11 | Shared-start RS as a standard arm | DR-12 (implemented; usage decision open) |
| 12 | Evaluation-budget VALUE | DR-13 (protocol resolved, value open) |

## Provenance and evidence limitations

| # | Issue |
|---|---|
| 13 | Approvals are conversation-derived: the repository records their content (provenance strings, register entries) but cannot independently verify the approval act |
| 14 | Two historical regression reports (M8A-R1-P acceptance, M8B parameter resolution) reference tested commits absent from current history — era history corrections; counts match previously reported values; recorded, not repaired |
| 15 | ~~Source PDFs are pinned by SHA-256 but not committed to the repository~~ CORRECTED (M8D-R1-F): all five reference PDFs ARE tracked and their digests match the registered ones — availability and checksum identity verified; scientific verification remains a separate property (Schöpe 2021 not among the committed PDFs; Lu extended-arXiv version not committed) |
| 16 | The pre-metadata M8A-R1 report (713 tests) records no commit field (superseded by the 736-test report at `30d2827`) |

## Statistical and numerical limitations

| # | Issue |
|---|---|
| 17 | n = 5 per M8C-1 cell → descriptive statistics only (Wilcoxon floor p = 0.0625); n = 3 in M8D/M8E scalability cells |
| 18 | GPyTorch negative-variance NumericalWarning: posterior variances clamped to 1e-10. QUALIFIED (M8D-R1-F): objective-evaluation correctness at a selected input is verified, but surrogate variance reliability is limited where the clamp fires, influence on subsequent candidate selection is possible, and trajectory/incumbent equivalence was NOT demonstrated — the effect on comparative results REMAINS UNDETERMINED (see `docs/M8D_R1_FINAL_ACCEPTANCE_REPORT.md` Phase C) |
| 19 | KKT/numerical references are `numerical_approximate` — computed values, never proven global optima |
| 20 | Feasible fraction of the abstract allocation family shrinks √N-like with dimension at fixed budget — larger populations would need reparameterization (a research decision, not applied) |
| 21 | Estimation-error magnitudes are normalization-dependent under SNR₀=1 synthetic normalization |
| 22 | Budget 40 is a demonstration setting, not the DR-13 protocol value |

## Historical record

Earlier limitation registers (M8A-R1-P acceptance errata + final-acceptance
limitations, M8B verification-audit limitations) remain in force and are not
superseded by this register; they are referenced here for completeness.
