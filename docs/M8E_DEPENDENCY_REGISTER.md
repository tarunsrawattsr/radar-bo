# M8E — Dependency Register: Outstanding Scientific Dependencies (2026-11-26)

Concise register of the components that require additional scientific evidence
before further physical-model work (M8E instruction §4). Approved numerical
parameters are PRESERVED unchanged; nothing here invents values or activates
unvalidated components. Full decision provenance: `docs/M8B_DECISION_REGISTER.md`,
`docs/M8B_DECISION_SUMMARY.md`, `docs/M8B_R1_PREFLIGHT_REPORT.md` (§12 table).

## Required distinctions (explicit)

1. **Electrical phase delay ≠ angular beam spacing.** The electrical phase
   delay `φ = π·sin(15°) ≈ 0.8131 rad` is RESOLVED (approved, programmatic
   conversion) and stored SEPARATELY from the angular beam spacing. The
   **angular beam spacing is UNSUPPLIED** — no accepted source value exists in
   the register — and it (together with the beam dwell time τ_beam, also
   unsupplied) blocks the physical scanning chain Eqs. (16)/(17)/(19)/(20).
   These are two distinct quantities; resolving one does not resolve the other.
2. **Synthetic reference SNR ≠ calibrated SNR.** `SNR₀ = 1` is an approved
   SYNTHETIC-NORMALIZATION-ONLY candidate (Schöpe 2021 precedent,
   bibliographic-only: direct source verification still pending). It is NOT a
   calibrated physical SNR₀; all absolute estimation-error magnitudes under it
   are normalization-dependent. A physical SNR₀ remains unresolved and requires
   independent physical justification (DR-01).
3. **Approved detector inputs ≠ independently validated detector performance.**
   P_f = 1e-3 (approved), P_d = 0.9 (paper-reported), SNR_min 10.7 dB
   (compatibility-assessed via Albersheim's equation: computed 10.7231 dB,
   Δ +0.0231 dB — formula-level consistency only). The Shnidman detector full
   text is NOT verified (literature candidate, bibliographic identity), no
   detector model is implemented, and NO detector performance is validated.
   Detector-chain consistency tests remain a prerequisite of any activation.

## Components requiring additional scientific evidence

| Component / decision | Status | Required additional evidence |
|---|---|---|
| Physical scanning chain (DR-06 activation) | INACTIVE (deliberately) | Two unsupplied quantities (τ_beam, angular beam spacing) from accepted sources; explicit user activation approval; range-equation unit checks |
| Physical reference SNR₀ (DR-01 physical value) | Unresolved (synthetic value labeled) | Independent physical justification + direct Schöpe source verification |
| Utility-weight composition policy (DR-02) | `proposed_assumption` (set {1,3,5} approved) | Explicit confirmation of the per-task composition policy; weight-sensitivity study before comparative claims |
| Measurement-driven initialization wiring (DR-03) | Methodology approved; estimator wiring pending | Wiring implementation + NEES/estimator battery before comparative use |
| Initialization covariance transfer (DR-04) | Candidate evaluated, NOT auto-adopted | NEES battery under the chosen initialization |
| Detector model (DR-05 → DR-06) | Inputs approved; model absent | Implementation + consistency tests upon authorized activation |
| β normalization (DR-07) | ICC reproduction value; proposal only | Ranking-invariance + log-decade sensitivity analyses |
| Evaluation-budget VALUE (DR-13) | Protocol resolved (COCO-based); value pending | Pre-registered benchmarking evidence per the protocol |
| Deterministic direct search (DR-11) | Proposed, not implemented | Explicit user approval + determinism audits |
| Shared-start RS as standard arm (DR-12) | Implemented; usage decision open | User approval for standard-arm use |
| Application scope (DR-15) | THE gate — no approval granted | DR-06 activation + all physical dependencies + explicit user approval |
| Literature candidates (Schöpe, Shnidman, COCO, extended Lu) | Bibliographic identity only | Direct source verification before any status upgrade |

## Integration-verification scope note (M8E)

The M8E demonstrations are (a) planar computer-based scenario simulation,
(b) synthetic estimation integration, (c) ABSTRACT resource-allocation
optimization with synthetic performance providers (M8D default and M8E
snapshot-linked mapping). None of these validate physical radar sensing, and
abstract optimization results do NOT demonstrate physical radar scanning or
tracking improvements.
