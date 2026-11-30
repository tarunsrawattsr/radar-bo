# Current Milestone Status (2026-11-26, M8D-R1 audit)

**Canonical current-state document.** Historical per-milestone statements live
in the README milestone list and the per-milestone reports under
`research_results/`; they are historical records, not current claims.

## Current status

- **Branch:** `arena/7ed2bf69-radar-bo`. **Published tip at audit start:**
  `e1a93e1` (M8E scalability results). The M8D-R1 audit deliverables and the
  fresh regression evidence are the final commits on top.
- **Latest full-suite regression evidence at audit start:**
  951 passed / 0 failed / 0 skipped / 0 errors, exit 0, 987.0 s, zero
  actionable warnings, clean tested commit `56a904c`
  (`research_results/m8e_headroom_fix_test_report.json`). A fresh
  verification at the consolidation commit is appended as
  `research_results/m8d_r1_regression_report.json` (separate evidence commit;
  the tested commit is preserved unamended).
- **Historical per-milestone counts** (confirmed against stored reports in the
  M8D-R1 audit): M8A-R1 736 · M8A-R1-P 846 · M8B 892 · M8B-R1 898 · M8B-R2
  903 · M8C-1 917 · M8D 939 · M8E 951. These are HISTORICAL — the current
  count is the one above.
- **Archives:** 8/8 SHA-256 checksum verification OK
  (`research_results/` M5/M6/M7 archives + the M8A-R1 test report).

## Milestone ledger (instruction stream)

| Milestone | Scope | Status |
|---|---|---|
| M1–M7 | repository, config/provenance, planar estimation, scanning/allocation/feasibility, generic BO engine, block architectures, comparative framework | Done |
| M8A / M8A-R1 / M8A-R1-P | scientific model review, corrective implementation, parameter resolution (config layer) | Done; evidence limitations recorded |
| M8B (+ verification audit) | parameter resolution & configuration (USER/SUPERVISOR-approved values; synthetic candidates labeled) | Done (configuration layer only) |
| M8B-R1 | scientific readiness & integration preflight | Done (generic synthetic scope) |
| M8B-R2 | executable synthetic demonstration | Done (16-run demo evidence) |
| M8C-1 | numerical experiment execution & comparative evaluation | Done (105-run evidence; re-verified in M8D-R1) |
| M8D | UAV corridor scenario, estimation integration, abstract allocation optimization | Done (physical sensing chain INACTIVE) |
| M8E-labeled (post-M8D instruction) | integration verification, snapshot-linked provider, N=16 scalability | Done (verification scope) |
| M8D-R1 (this audit) | consolidation, regression evidence, scientific readiness audit | Done |
| Roadmap-M8B (physical application optimization) | application-specific optimization with the physical model | NOT STARTED — gated by DR-15 (requires DR-06 activation + explicit approval) |

## Terminology reconciliation

The original roadmap labels M8–M9 (runner package, final documentation) and
an application-optimization stage; the instruction stream used M8A…M8E/M8D-R1
labels for overlapping-but-different scopes. The roadmap-M8 deliverables
(runner, logs, statistics, figures) were delivered via M8B-R1/M8B-R2/M8C-1;
roadmap-M9's unresolved-assumptions documentation was delivered via
M8A/M8B/M8D-R1. "M8B" now consistently means the instruction-stream parameter
resolution; the roadmap's application-optimization stage is labeled
Roadmap-M8B above.

## Scope boundaries in force

- The physical scanning chain is INACTIVE: τ_beam and angular beam spacing
  are UNSUPPLIED (`scanning.beam_duration_s`,
  `scanning.beam_angular_spacing` = None in the provenance register).
- SNR₀ = 1 is a labeled SYNTHETIC normalization candidate, not a calibrated
  physical value.
- All corridor scenario instantiations, the velocity prior and the
  utility-weight composition are labeled `proposed_scenario_setting` /
  `proposed_assumption` (DR-02/DR-03 unresolved).
- Abstract/synthetic optimization results do NOT demonstrate physical radar
  scanning or tracking improvements.
