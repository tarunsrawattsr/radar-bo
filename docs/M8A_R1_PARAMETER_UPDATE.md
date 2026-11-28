# M8A-R1-P — Parameter Resolution and Reference Integration

_Deliverable of the M8A-R1-P instruction (2026-11-26). Status: COMPLETE; STOP after
M8A-R1-P honored — M8B remains gated and no physical radar calculation is activated.
Understandable independently of the project conversation._

**Summary.** The user approved three numerical research parameters (carrier frequency
3.5 GHz, ordered RCS interval [0.004, 0.007] m², system noise temperature 273 K). They
are recorded with a NEW explicit provenance category (`user_approved`), the wavelength
is resolved by DERIVATION from the approved frequency (never an independently editable
input), and the approved values live in a SEPARATED proposed-research profile while the
original paper-reference configuration stays fully unresolved. Four of the five
requested reference documents were present at implementation time, SHA-256-pinned and
reviewed; the fifth (`final_updated_paper.pdf`) was UNAVAILABLE at the time and was
reported as such (nothing inferred from it). **M8A-R1-P acceptance-round update: that
document is NOW available (commit `4603d31`) and was directly verified — see §16 and
`LITERATURE_AND_SOURCE_REGISTER.md` §1.6 [Rawat2026]; all five requested documents are
now available.** Communications-domain parameters from the corridor papers are stored
SEPARATELY (`comm_scenario.*`) and are never substituted into the radar model.
Conflicting literature values are preserved. The canonical provenance register grows
to 102 entries (15 unresolved: 14 fully + 1 partially resolved by the approved RCS
bounds). DR-06 is partially advanced and STILL blocks M8B; no decision is adopted
automatically.

---

## 1. Newly approved parameters

Recorded as **user-approved research assumptions** (provenance source
`user_approved`, approval date 2026-11-26, M8A-R1-P instruction; no paper attribution):

| # | Parameter | Config field | Approved value | SI unit | Register entry |
|---|-----------|--------------|----------------|---------|----------------|
| P1 | Radar carrier frequency f | `ScanningConfig.carrier_frequency_hz` / `ProposedResearchProfile.carrier_frequency_hz` | **3.5e9** (3.5 GHz) | Hz | `scanning.carrier_frequency_hz` |
| P2 | Radar cross-section interval (ordered bounds) | `ScanningConfig.radar_cross_section_bounds_m2` / profile min+max fields | **[0.004, 0.007]** | m² | `scanning.radar_cross_section_bounds_m2` |
| P3 | System noise temperature T_sys | `ScanningConfig.system_temperature` / `ProposedResearchProfile.system_temperature_k` | **273** | K | `scanning.system_temperature` |

Notes on provenance honesty:

- None of the three values is reported in Lu et al. (ICC 2024 Table I lists symbols
  only) or in any other available reference; they are research assumptions supplied by
  explicit user approval — recorded as such, never as paper values.
- The user states the operating frequency "is also supported by the cellular scenario
  in `final_updated_paper.pdf`". That document is **UNAVAILABLE in the workspace**
  (§3, source 5); the statement is preserved as an approval NOTE on
  `scanning.carrier_frequency_hz`, the approval itself is the recorded basis, and NO
  bibliographic detail or parameter from that file is recorded (never inferred).
- Validation: positive + finite frequency and temperature; strictly ordered, positive,
  finite RCS bounds (pydantic validators; tested).

## 2. Derived parameters

| Quantity | Derivation | Value | Status |
|----------|------------|-------|--------|
| Carrier wavelength λ | λ = c / f, with c = 299,792,458 m/s (SI 2019 exact) and f = 3.5 GHz (user-approved) | **0.085654988 m** (exact at this f) | RESOLVED by derivation — `scanning.wavelength` (source `derived_quantity`); exposed as the read-only property `ScanningConfig.derived_wavelength_m` / `ProposedResearchProfile.derived_wavelength_m`; an independently supplied wavelength is accepted ONLY when consistent with c/f (relative tolerance 1e-6), otherwise rejected |
| RCS interval midpoint (σ_min+σ_max)/2 | descriptive statistic of the approved interval | **0.0055 m²** | DESCRIPTIVE ONLY (`ProposedResearchProfile.descriptive_rcs_midpoint_m2`); NOT adopted as the operational RCS (`scanning.radar_cross_section` stays None); no uniform/Gaussian/other RCS distribution is assumed without approval |
| Noise spectral density k_B·T_sys | 1.380649e-23 J/K × 273 K (both resolved constants) | ≈ 3.7692e-21 W/Hz | NOT stored as a register entry and NOT applied to any model — recorded here for completeness; it becomes usable only if a noise-power model is ever approved |

The two exact constants are recorded in the register with `standard_constant`
provenance: `scanning.speed_of_light_m_s` = 299,792,458 m/s (new) and
`scanning.boltzmann_constant` = 1.380649e-23 J/K (pre-existing).

## 3. Parameters extracted from each reference

Workspace inventory at M8A-R1-P time: **4 of the 5 requested documents are AVAILABLE**
(two were uploaded by the user at commit `9eaf98a` during this task); **1 is
UNAVAILABLE**. All four available PDFs are tracked in the repository and pinned by
SHA-256; full texts re-extracted with pymupdf 2.2 (installed to /tmp/pdftools, outside
the project venv/lock — extraction tooling only).

### Source 1 — `Analysis_of_UAV_Corridors_in_Cellular_Networks.pdf` [Corridors2023] — AVAILABLE

- **Bibliographic (footer-verified):** S. Karimi-Bidhendi (UC Irvine), G. Geraci (UPF),
  H. Jafarkhani (UC Irvine), *Analysis of UAV Corridors in Cellular Networks*, 2023
  IEEE ICC (SAC Aerial Communications Track), printed pp. 2662–2667 (6 PDF pages);
  DOI 10.1109/ICC45041.2023.10279606; ISBN 978-1-5386-7462-8/23; IEEE Xplore download
  stamp IIT Jodhpur 2026-05-14.
- **SHA-256:** `ad8fe8b1df94b2702cc9d1a8236df99fb0a4076c0d98b64020ca88691eabdfc2`.
- **Extracted parameters** (all communications domain; register `comm_scenario_k23.*`):

| Parameter (symbol) | Value | Where (exact) | Applicability here | Approval needed for any use |
|---|---|---|---|---|
| Deployment | hex grid, ISD = 500 m, 19 sites × 3 sectors = 57 BSs, BS height h_B = 25 m | § IV-A + Table I (PDF p. 4, printed p. 2665) | scenario-selection context only | YES |
| BS transmit power ρ_i | 43 dBm (all i) | § IV-A / Table I (printed p. 2665) | cellular only — never into radar | YES |
| Antenna boresight gain A_max | 14 dBi | § IV-B / Table I (printed p. 2665) | cellular only (CONFLICTS with Benzaghta 8 dBi — both preserved) | YES |
| Half-power beamwidths θ_3dB / φ_3dB | 10° / 65° | § IV-B / Table I (printed p. 2665) | cellular only (consistent across the corridor papers) | YES |
| Pathloss a_q | 34.02 dB (UAV corridors, LoS) / 38.42 dB (ground) at 2 GHz carrier | § IV-B, Eq. (18) (PDF pp. 4–5, printed pp. 2665–2666) | cellular only | YES |
| Pathloss slope b_q | 22 (exponent 2.2, UAV) / 30 (exponent 3.0, ground) | § IV-B, Eq. (19) (printed p. 2666) | cellular only | YES |
| Corridor geometry | 4 vertical strips [−320,−280]×[−400,400], [−120,−80]×[−400,400], [80,120]×[−400,400], [280,320]×[−400,400]; heights 150/120/120/150 m | Table I (printed p. 2665) | scenario-selection context only | YES |
| Ground users | uniform on [−750,750]², height 1.5 m; mixing α ∈ {1, 0, 0.5} | § IV-A / Table I | context only | YES |
| Optimizer settings (their method) | initial tilts 0°, random initial partition, η₀ = 0.005, κ = 0.999, ε₁ = 1e-8, ε₂ = 1e-9 | § IV-C (printed p. 2665) | algorithm-internal settings of THEIR quantization method — not parameters of our framework | YES (if ever relevant) |

### Source 2 — `Designing_Cellular_Networks_for_UAV_Corridors_via_Bayesian_Optimization.pdf` [Benz2023] — AVAILABLE

- **Bibliographic (verified in M8A-R1, re-confirmed):** M. Benzaghta, G. Geraci,
  D. López-Pérez, A. Valcarce, *Designing Cellular Networks for UAV Corridors via
  Bayesian Optimization*, IEEE GLOBECOM 2023 (SAC Aerial Communications), printed
  pp. 4552–4557 (6 PDF pages); DOI 10.1109/GLOBECOM54140.2023.10437768; ISBN
  979-8-3503-1090-0/23; download stamp IIT Jodhpur 2026-05-26.
- **SHA-256:** `12d157f3828f2d4a85394a3ae3a8da219e76fa2f0787e4cabcacb7c306283843`.
- **Extracted parameters** (Table I on PDF p. 2, printed p. 4553; BO settings § III-B
  printed p. 4554; register `comm_scenario.*`):

| Parameter (symbol) | Value | Where (exact) | Applicability here | Approval needed |
|---|---|---|---|---|
| Cellular carrier + bandwidth | 10 MHz in the 2 GHz band | Table I (printed p. 4553) | cellular only; DIFFERENT band and domain from the approved 3.5 GHz radar frequency | YES |
| BS max power | 46 dBm [27] | Table I | cellular only (CONFLICTS with 43 dBm in Karimi-2023/2025 — both preserved) | YES |
| BS antenna | HPBW 10°/65°, max gain 8 dBi | Table I | cellular only (gain CONFLICTS with 14 dBi — both preserved) | YES |
| Deployment | hex grid ISD 500 m, 3 sectors/site, BS at 25 m, wrap-around | Table I | context only (consistent with Karimi papers) | YES |
| GUE distribution | 15 per sector on average, at 1.5 m | Table I | context only | YES |
| UAV distribution | uniform in 4 corridors; strips at ±(610–650) m within ±780 m; heights 150/120/120/150 m; 50 UAVs/corridor | Table I | context only (heights consistent with Karimi-2023; x-extents differ) | YES |
| Association / user antenna | RSS (large-scale fading); omni 0 dBi | Table I | cellular only | YES |
| Channel | Urban Macro large-scale; Rayleigh (GUE) / pure LoS (UAV) | Table I | cellular only | YES |
| Thermal noise | −174 dBm/Hz density, 9 dB noise figure | Table I | cellular receiver only — must NOT enter the radar noise model (radar uses k_B·T_sys) | YES |
| BO decision ranges | tilts [−90°, 90°], powers [6, 46] dBm (initial dataset random); prior θ₀ = 0°, p₀ = 46 dBm | § III-B (printed p. 4554) | cellular only | YES |
| BO methodology | Matérn-5/2, MAP hyperparameter fit, EI ξ = 0.01, N_c = 500 (10×50), BoTorch | § III (printed pp. 4554–4555) | ALREADY adapted (register `optimization.kernel/acquisition_xi/num_acquisition_candidates`) | already recorded |

### Source 3 — `Capacity_and_Coverage_Optimization_of_Cellular_Network_Deployments_for_UAV_Corridors.pdf` [Capacity2025] — AVAILABLE

- **Bibliographic (footer-verified):** S. Karimi-Bidhendi (UC Irvine), G. Geraci
  (Telefónica + UPF), H. Jafarkhani (UC Irvine), *Capacity and Coverage Optimization of
  Cellular Network Deployments for UAV Corridors*, 2025 IEEE ICC (SAC Aerial
  Communications Track), printed pp. 4389–4394 (6 PDF pages);
  DOI 10.1109/ICC52391.2025.11161665; ISBN 979-8-3315-0521-9/25; download stamp
  IIT Jodhpur 2026-06-01.
- **SHA-256:** `93feb159308b4f3532e7caba512a36bdeb0fa5916debba1ec2390ebf3e7d0edd`.
- **Extracted parameters** (Table I on PDF p. 5, printed p. 4393; register
  `comm_scenario_k25.*`):

| Parameter (symbol) | Value | Where (exact) | Applicability here | Approval needed |
|---|---|---|---|---|
| Deployment | 19 sites hex ISD 500 m, 3 sectors/site, N = 57 BSs, h_B = 25 m; fixed existing sites S = {1,8,10,12,14,16,18}, reference bearing 30° | § IV-A + Table I (printed p. 4393) | context only | YES |
| BS power / gain | 43 dBm / 14 dBi (A_max, P_max) | Table I | cellular only (consistent with Karimi-2023, conflicting with Benzaghta — all preserved) | YES |
| Antenna | HPBW 10° / 65° | Table I | cellular only | YES |
| 3D corridors | 4 corridors, 40 m wide strips within ±1000 m extent; heights [135,150] m (two) and [105,120] m (two) | Table I | context only | YES |
| GUE density | 4-component GAUSSIAN mixture over [−750,750]² at 1.5 m; weights 0.35/0.25/0.25/0.15 | Table I | context only; **exact means/covariances are mangled by text extraction — flagged for visual re-verification before ANY use** | YES |
| Mixing ratio r | 0.5 or 1 | Table I | context only | YES |
| Pathloss | a_q 34.02 dB (UMa-AV LoS) / 38.42 dB (UMa NLoS) at 2 GHz; b_q 22 / 30 | Table I (citing 3GPP [7],[8]) | cellular only | YES |
| Their algorithm settings | Algorithm 1 parameters (0.5, 1.0, −5 per text) | § IV-B | algorithm-internal; not our framework's parameters | YES (if ever relevant) |

### Source 4 — `Learning-Based_Cognitive_Radar_Resource_Management_for_Scanning_and_Multi-Target_Tracking.pdf` [Lu2024] — AVAILABLE

- **Bibliographic (verified in M8A-R1):** Z. Lu et al., IEEE ICC 2024, printed
  pp. 2785–2790 (6 PDF pages); DOI 10.1109/ICC51166.2024.10622225; download stamp
  IIT Jodhpur 2026-10-10.
- **SHA-256:** `53115bd8ba64791bfacd29cc85c7db3935548278b3bc115c7d3b8f369df4cfcd`.
- **Extracted parameters:** the complete radar-side harvest (Table II's 14 values,
  Eq. (31)–(32) testing weights, dwell set {0.1..1.0} s, β = 1e6, Eq. (6) =
  σ²₀/SNR_t as a stacked fraction) is ALREADY in the canonical register (verified
  line-by-line in M8A-R1; locations per fact in
  `experiment.m8a_r1_source_verification`). This paper remains **authoritative for
  its radar equations**; M8A-R1-P adds no new value from it (none was approved or
  discovered beyond the recorded facts).

### Source 5 — `final_updated_paper.pdf` — **HISTORICAL: unavailable at implementation time; NOW AVAILABLE and VERIFIED (acceptance round)**

- **Status at M8A-R1-P implementation (HISTORICAL, labeled):** NOT present in the
  workspace (workspace inventory + full filesystem search; the user's upload commit
  `9eaf98a` added the two Karimi-Bidhendi corridor PDFs but not this one). Honest
  handling at the time: reported explicitly; NO bibliographic details, parameters or
  citations were recorded (never inferred, never fabricated).
- **M8A-R1-P ACCEPTANCE ROUND (current):** the file is NOW present (commit `4603d31`)
  and was inspected directly — see §16 for the verification record and the extracted
  parameters; the unavailability limitation is CLOSED.

## 4. Conflicting literature values (all preserved; none selected)

| Quantity | [Benz2023] | [Corridors2023] | [Capacity2025] | Handling |
|---|---|---|---|---|
| Cellular BS transmit power | 46 dBm (Table I, printed p. 4553) | 43 dBm (Table I, printed p. 2665) | 43 dBm (Table I, printed p. 4393) | BOTH values recorded with sources (`comm_scenario.bs_max_power_dbm` = 46; `comm_scenario_k23/k25...bs_tx_power_and_gain` = 43) + explicit "CONFLICT PRESERVED" notes; no selection |
| Cellular BS antenna max gain | 8 dBi (Table I, printed p. 4553) | 14 dBi (printed p. 2665) | 14 dBi (printed p. 4393) | BOTH recorded (`comm_scenario.bs_antenna_max_gain_dbi` = 8; k23/k25 = 14) + conflict notes; no selection |
| Corridor x-extents | ±(610–650) m strips within ±780 m | ±(80–120) / ±(280–320) m strips within ±400 m | ±(730–770) m strips within ±1000 m | Recorded per paper (distinct scenario definitions; never merged) |
| GUE spatial density | 15 per sector on average | uniform | 4-component Gaussian mixture | Recorded per paper |
| Corridor heights | 150/120/120/150 m | 150/120/120/150 m | [105,120] / [135,150] m ranges | Consistent between Benzaghta and Karimi-2023; Karimi-2025 differs — all preserved |

Non-conflicts noted explicitly: the corridor papers' 2 GHz **cellular** carrier is a
DIFFERENT domain and band from the user-approved 3.5 GHz **radar** carrier — neither
evidence against nor a substitute for the approval. Radar-parameter version
differences (ICC vs extended arXiv values) were already documented in M8A
(`PARAMETER_RESOLUTION_REGISTER.md` §5) and are unchanged.

## 5. Updated configuration specifications

All changes are configuration-layer only (no optimizer/radar/simulation imports; no
physical calculation activated):

- **`radar_bo/config/scanning_config.py`**
  - New optional fields: `carrier_frequency_hz: float | None` (positive-finite when
    supplied), `radar_cross_section_bounds_m2: tuple[float, float] | None`
    (strictly ordered, positive, finite).
  - New module constant `SPEED_OF_LIGHT_M_S = 299792458.0` (SI 2019 exact), alongside
    the existing Boltzmann constant.
  - New derived accessor `ScanningConfig.derived_wavelength_m -> float | None`
    (λ = c/f from the configured frequency; None when unresolved).
  - New model validator: an independently supplied `wavelength` must match the derived
    c/f within 1e-6 relative tolerance, else the configuration is REJECTED
    ("wavelength must be derived from carrier_frequency_hz") — the wavelength is never
    an independently editable input.
  - `validate_assignment=True` keeps the invariants intact on mutation (assignment of
    an inconsistent wavelength raises).
  - `_UNITS` / `RESOLVABLE_FIELDS` extended (unit-aware unresolved errors).
  - Module docstring documents the M8A-R1-P layering.
- **`radar_bo/config/proposed_research_profile.py` (NEW)** —
  `ProposedResearchProfile` StrictModel carrying the four approved values with
  explicit provenance strings (serialized with the model), the exact SI constants,
  the read-only `derived_wavelength_m` and `descriptive_rcs_midpoint_m2` properties,
  and `to_scanning_config()` which applies ONLY the approved values
  (frequency + bounds + temperature) — the operational `radar_cross_section` and every
  paper parameter stay None, so `ensure_resolved` keeps failing clearly for anything
  unapproved. Positive/finite/ordered validation on all four value fields.
- **`radar_bo/config/provenance.py`** — `ProvenanceSource` Literal extended with
  `user_approved`, `derived_quantity`, `paper_karimi_2023`, `paper_karimi_2025`
  (+ module docstring); `build_default_provenance` updated (§6).
- **JSON round-trip:** `ProposedResearchProfile.model_dump_json` /
  `model_validate_json` and `ScanningConfig.model_dump_json` /
  `model_validate_json` round-trip losslessly (tested), including the provenance
  strings and the bounds tuple.
- **Profile separation:** `ScanningConfig()` with no arguments remains the ORIGINAL
  paper-reference profile (every Table I parameter None); the approved values exist
  ONLY in the proposed-research profile and in profiles derived from it. Register
  entries distinguish `user_approved` (P1–P3) from paper values; the paper-reference
  profile maps to the unchanged `paper_lu_2024` unresolved entries.

## 6. Updated provenance register (`provenance_register.json`)

The register is the generated snapshot of `build_default_provenance()`
(`python -m radar_bo.config.provenance`); it was regenerated from code, not hand-edited.

- **102 entries** (was 84): +18 new entries, 0 removed.
  - `scanning.carrier_frequency_hz` (user_approved, 3.5e9 Hz)
  - `scanning.radar_cross_section_bounds_m2` (user_approved, [0.004, 0.007] m²)
  - `scanning.speed_of_light_m_s` (standard_constant, 299792458 m/s)
  - `scanning.wavelength` — RECLASSIFIED: unresolved → **resolved by derivation**
    (source `derived_quantity`, value 0.085654988 m, rationale records the c/f
    derivation and the consistency rule)
  - `scanning.system_temperature` — RECLASSIFIED: unresolved → **resolved by user
    approval** (273 K)
  - `scanning.radar_cross_section` — value stays None; rationale now records
    "PARTIALLY RESOLVED": approved interval bounds, operational point value NOT
    selected, midpoint descriptive only, no distribution assumed
  - 9 × `comm_scenario.*` (Benzaghta cellular scenario: carrier/bandwidth, BS power,
    BS gain, HPBW, deployment geometry, user distribution, channel+association,
    BO action ranges)
  - 2 × `comm_scenario_k23.*`, 2 × `comm_scenario_k25.*` (Karimi papers)
  - `experiment.m8a_r1p_reference_integration` (availability + SHA-256 + locations)
- **Unresolved: 15** (was 17): `scanning.wavelength` and `scanning.system_temperature`
  resolved; of the 15, `scanning.radar_cross_section` is PARTIALLY resolved (approved
  bounds) and 14 are fully unresolved (list in §7). The full-resolution-path document
  `docs/PARAMETER_RESOLUTION_REGISTER.md` was REGENERATED from the register by the
  existing generator (`radar_bo/experiments/m8a_generate_parameter_register.py`,
  updated classifications + M8A-R1-P status + the Eq. (6) extraction-artifact
  correction carried over from the M8A-R1 final pass).
- Every `comm_scenario.*` entry carries the domain-separation note: "NOT applicable to
  the radar model and NEVER substituted into it; deployment geometry may inform future
  scenario selection; any future use requires separate approval."

## 7. Complete remaining unresolved parameter list

Classification per the instruction (§8): resolved-by-approval / resolved-by-reference /
derivable / partially resolved / still unresolved.

| Register entry | Symbol | Classification | Notes |
|---|---|---|---|
| `scanning.carrier_frequency_hz` | f | **Resolved by user approval** | 3.5e9 Hz (2026-11-26) |
| `scanning.system_temperature` | T_sys | **Resolved by user approval** | 273 K (2026-11-26) |
| `scanning.radar_cross_section_bounds_m2` | [σ_min, σ_max] | **Resolved by user approval** | [0.004, 0.007] m² |
| `scanning.wavelength` | λ | **Derivable from resolved quantities (resolved)** | c/f; derived, not editable |
| `scanning.radar_cross_section` | σ | **PARTIALLY RESOLVED** | bounds approved; operational point value AND any distribution decision require separate approval |
| `scanning.peak_transmit_power` | P_t | Still unresolved | hardware; never defaulted |
| `scanning.transmit_antenna_gain` | G_t | Still unresolved | hardware |
| `scanning.receive_antenna_gain` | G_r | Still unresolved | hardware (monostatic) |
| `scanning.loss_factor` | L | Still unresolved | hardware (linear ≥ 1) |
| `scanning.beam_angular_spacing` | φ | Still unresolved | scan-plan interpretation flagged |
| `scanning.reference_area` | S₀ | Still unresolved | Eq. (21) normalization |
| `scanning.detection_probability` | P_d | Still unresolved | detector assumption preserved |
| `scanning.false_alarm_probability` | P_f | Still unresolved | detector assumption preserved (extended version's 1e-3 remains a CANDIDATE, unapproved) |
| `scanning.required_detection_snr` | SNR_min | Still unresolved | Shnidman settings unspecified |
| `tracking.reference_snr` | SNR₀ | Still unresolved | absent from ICC AND extended versions |
| `tracking.measurement_driven_initial_velocity` | v prior mean | Still unresolved | initialization uncertainty preserved |
| `tracking.measurement_driven_initial_velocity_variance` | v prior var | Still unresolved | initialization uncertainty preserved |
| `resource.task_utility_weights` | w_n | Still unresolved | per-scenario decision |
| `optimization.evaluation_budget` | — | Still unresolved by design | per-experiment setting |

Register counts: 102 entries, **15 with value None** (`scanning.radar_cross_section`
being the partially resolved one). No arbitrary numerical defaults were assigned to
any missing radar parameter; detector assumptions, radar hardware characteristics,
reference SNR, initialization uncertainty and resource-accounting conventions are
preserved untouched.

## 8. Updated DR-01 … DR-15 decision summary

Per-decision impact of the approvals (full register: `docs/M8B_DECISION_REGISTER.md`):

| DR | Decision | M8A-R1-P impact | Status | Still blocks M8B? | Additional approval needed |
|----|----------|-----------------|--------|-------------------|----------------------------|
| DR-01 | Reference SNR (SNR₀) | none (not approved, not derivable) | UNRESOLVED | YES | SNR₀ value (or synthetic scenario value) |
| DR-02 | Per-task utility weights w_n | none | UNRESOLVED | YES (for weighted comparisons) | w_n choice |
| DR-03 | Measurement-driven initialization velocity prior | none | UNRESOLVED | YES (for operational synthetic estimation) | prior mean/variance |
| DR-04 | Initialization covariance P₀ (operational profile) | none | UNRESOLVED | YES (same scope) | P₀ choice |
| DR-05 | False-alarm probability P_f (candidate) | none | UNRESOLVED | YES (bundled with DR-06) | P_f value |
| DR-06 | Physical scanning chain activation | **PARTIALLY ADVANCED**: f, T_sys, RCS bounds approved; λ derived. Remaining: P_t, G_t, G_r, L, φ, S₀, P_d/P_f/SNR_min, operational RCS value/distribution | UNRESOLVED (chain NOT implemented) | **YES — still blocking** | the remaining parameters + implementation approval |
| DR-07 | β normalization plan | none (RCS bounds touch neither β nor Γ semantics) | RESOLVED-PRESERVED + PROPOSED (not implemented) | YES (for any new scenario family) | normalization proposal |
| DR-08 | Budget-constraint semantics | none | RESOLVED-PRESERVED | YES (for hard_per_slot usage) | per-profile approval |
| DR-09 | Tracking-state extension (3-D) | none | UNRESOLVED | YES (for 3-D scenarios) | scope approval |
| DR-10 | Scanning-metric definition | corridor papers' geometry recorded as scenario-selection CONTEXT (comm_scenario.*); decision unchanged | UNRESOLVED | YES (for corridor-style problems) | metric choice |
| DR-11 | Deterministic direct-search control | none | PROPOSED | YES (for future comparisons) | approval |
| DR-12 | Shared-start RS as standard comparator | none | IMPLEMENTED (usage = decision) | YES (for standard use) | usage approval |
| DR-13 | Evaluation-budget policy | none | UNRESOLVED by design | YES (per experiment family) | budget policy |
| DR-14 | Dwell action set | none | RESOLVED-PRESERVED | YES (for continuous relaxation) | (b)-option approval |
| DR-15 | Original proposed research scope | **ADVANCED IN EVIDENCE**: parameters approved + four corridor papers reviewed/pinned; decision itself unchanged | OUT OF SCOPE (recorded) | YES — M8B gate unchanged | explicit M8B approval |

Guardrail honored: **no decision is marked fully resolved because individual
parameters were approved**, and no mathematical model is considered resolved — DR-06
explicitly remains open with its remaining-dependency list updated.

## 9. Recommended alternatives for outstanding decisions (NOT adopted)

Recommendations below restate the register's evidence-based positions; NOTHING is
adopted and every item requires explicit approval:

1. **Operational RCS (completing DR-06's partial resolution):** (a) approve a single
   representative value inside [0.004, 0.007] m² for a labeled scenario; (b) approve a
   bounded uniform distribution over the interval WITH an explicit stochastic-objective
   consequence analysis; (c) defer (current default). The interval midpoint (0.0055 m²)
   is available as a descriptive candidate for (a) but carries NO automatic weight.
2. **DR-01 SNR₀:** (a) locate a stated value in an accessed copy of a source (none found
   in ICC or extended versions so far); (b) approve an explicitly [synthetic]-labeled
   SNR0 for synthetic runs; (c) keep unresolved (current).
3. **Remaining hardware symbols (P_t, G_t, G_r, L, φ, S₀):** (a) user-supplied
   hardware/scenario values; (b) values traced to a specific published radar scenario
   (none available in the verified sources); (c) keep the chain unimplemented (current).
4. **Detector triple (P_d, P_f, SNR_min):** (a) bundle with DR-06 implementation
   approval; (b) adopt the extended version's P_f = 1e-3 as a CANDIDATE (still
   unapproved); (c) keep unresolved (current).
5. **w_n, velocity prior, budget policy:** see DR-02/DR-03/DR-04/DR-13 alternatives in
   the register; unchanged by this task.
6. **Corridor scenario selection (DR-10/DR-15):** the recorded `comm_scenario.*`
   geometries (three distinct corridor layouts) can seed a future scenario-choice
   decision; no layout is preferred by this task and any selection requires the M8B
   gate.

## 10. Modified-file inventory

Committed together in ONE commit on `arena/7ed2bf69-radar-bo` (parent `9eaf98a`,
the user's reference upload):

| File | Change |
|------|--------|
| `radar_bo/config/provenance.py` | `ProvenanceSource` Literal + 4 new categories; docstring; `build_default_provenance`: reclassified wavelength/system_temperature/radar_cross_section, new frequency/bounds/speed-of-light entries, 13 `comm_scenario.*` entries, `experiment.m8a_r1p_reference_integration` |
| `radar_bo/config/scanning_config.py` | `carrier_frequency_hz`, `radar_cross_section_bounds_m2` fields + validators; `SPEED_OF_LIGHT_M_S`; `derived_wavelength_m` property; wavelength/frequency consistency validator; `_UNITS`/`RESOLVABLE_FIELDS`; docstring |
| `radar_bo/config/proposed_research_profile.py` | NEW — separated user-approved profile |
| `radar_bo/config/__init__.py` | exports: `ProposedResearchProfile`, `SPEED_OF_LIGHT_M_S` |
| `radar_bo/experiments/m8a_generate_parameter_register.py` | classifications + M8A-R1-P status text + Eq. (6) artifact correction |
| `radar_bo/tests/test_provenance.py` | contract updates (approved/derived entries; new positive test) |
| `radar_bo/tests/test_m8a_r1p_parameter_update.py` | NEW — 31 focused tests (§11) |
| `provenance_register.json` | regenerated snapshot (102 entries) |
| `docs/PARAMETER_RESOLUTION_REGISTER.md` | regenerated from the register (existing generator) |
| `docs/M8B_DECISION_REGISTER.md` | DR-06 partially-advanced update; DR-15 evidence update; header note |
| `docs/LITERATURE_AND_SOURCE_REGISTER.md` | §1.4 [Corridors2023], §1.5 [Capacity2025], §1.6 [FinalPaper] UNAVAILABLE |
| `docs/MATHEMATICAL_MODEL_SPECIFICATION.md` | §7 parameter-state update (approved/derived/unresolved) |
| `docs/ASSUMPTIONS_AND_LIMITATIONS.md` | new class (F) user-approved assumptions |
| `docs/APPLICATION_VALIDATION_PLAN.md` | Stage V1 progress note |
| `README.md` | M8A-R1-P row, test count, gate note |
| `research_results/m8a_r1p_test_report.json` | NEW — machine-readable full-suite report (§11) |
| `this document` | NEW — `docs/M8A_R1_PARAMETER_UPDATE.md` |

(Working-tree PDFs `Analysis_of_UAV_Corridors…pdf` and
`Capacity_and_Coverage…pdf` were already committed by the user at `9eaf98a`.)

## 11. Full regression-test results

- **Command:** `.venv/bin/python tools/generate_test_report.py --output
  research_results/m8a_r1p_test_report.json --junit results/m8a_r1p_junit.xml`
  (i.e. `python -m pytest -q --junitxml=results/m8a_r1p_junit.xml`).
- **Result: 769 collected, 769 passed, 0 failed, 0 errors, 0 skipped; exit code 0;
  wall 791.2 s** (pytest tail: "769 passed, 91 warnings in 790.30s").
- Machine-readable report: `research_results/m8a_r1p_test_report.json` (JUnit:
  `results/m8a_r1p_junit.xml`; archived stdout: `results/m8a_r1p_junit_stdout.txt`).
  Recorded environment: source tree = parent commit `9eaf98a` + exactly the 15 M8A-R1-P
  dirty paths; Python 3.11.2 (CPython); torch 2.15.0, botorch 0.18.1, gpytorch 1.15.2,
  numpy 2.4.6, scipy 1.17.1, pydantic 2.14.4, linear-operator 0.6.1, pytest 9.2.0.
- **Focused new tests (31)** in `radar_bo/tests/test_m8a_r1p_parameter_update.py`:
  approved-value exactness and validation (positive/finite/ordered); derived wavelength
  exactness (c/f), read-only-ness and consistency rejection; JSON round-trips (profile
  + scanning config); paper-reference vs proposed-profile separation; midpoint NOT
  adopted operationally; no RCS distribution assumed; physical calculations stay
  inactive (UnresolvedParameterError persists); register counts (102/15), provenance
  categories, domain separation of all `comm_scenario.*` entries, conflict preservation,
  cellular-never-enters-radar, unavailable-document recording, and SHA-256 integrity of
  all four pinned PDFs (recomputed in-test).
- **Warnings (91):** unchanged signature set from the M8A-R1 final pass — all
  `expected_library`, zero actionable, all occurrences reconciled
  (torch `jit.script` FutureWarning; scipy `delta_grad` note; botorch input-scaling
  advisory raised by ONE deliberate documentation test). Nothing suppressed.
- No M5–M7 historical experiment was repeated (test suite only).

## 12. Archive-integrity results

`research_results/ARCHIVE_CHECKSUMS.json` re-verified after all changes:
**8/8 archives OK** (m5_synthetic_bo_validation, m6_block_architecture_full_evidence,
m6_block_architecture_pilot_evidence, m7_m6_review_corrections, m7_m6_review_profiling,
m7_paired_comparative_summary, m7_sensitivity_pilot, m8a_r1_test_report) — all
historical archives unchanged; the new M8A-R1-P report is a NEW artifact and the
historical first-pass report was NOT modified. Additionally, the four reference PDFs'
SHA-256 digests recorded in the register were re-verified in-test against file content.

## 13. Limitations

1. **`final_updated_paper.pdf`** — UNAVAILABLE at implementation time (recorded
   explicitly; no parameter or citation existed in the repository then). **M8A-R1-P
   acceptance round: now available and directly verified (§16)**; the DOI is still
   pending (IEEE ANTS 2026 publication forthcoming) — recorded as a limitation, not
   invented.
2. **GUE Gaussian-mixture extraction is lossy** for [Capacity2025] (minus signs
   collapsed by text extraction): component weights/structure recorded; exact means and
   covariances flagged for visual re-verification before any use.
3. **Operational RCS remains unresolved** (partially resolved by bounds): no point
   value, no distribution; the midpoint is descriptive only. Any completion requires
   explicit approval.
4. **No physical radar calculation is activated** by the approved parameters: the
   radar range/detector chain (Eqs. (16)–(20) + Shnidman) is unimplemented, and
   `ensure_resolved` keeps failing for the unapproved parameters.
5. **Communications parameters are context only**: recorded values (including the two
   conflicting power/gain pairs) must never be substituted into the radar model;
   `comm_scenario.*` entries enforce this with explicit notes (tested).
6. **k_B·T_sys is not stored** as a register entry (descriptive only in §2) — it
   becomes a register quantity only if a noise-power model is approved.
7. **The regression suite ran against the pre-commit tree** (parent `9eaf98a` + the 15
   dirty M8A-R1-P paths, as recorded in the report's `source` block); the M8A-R1-P
   commit freezes exactly that tree plus the report itself. The report generator
   records this honestly (`dirty: true`).
8. **pytest warning aggregation** collapses repeated warnings per test file; the
   report records both per-file occurrence counts (summing to pytest's 91) and the
   distinct signature lines (3), with the accounting note in the report JSON.
9. **Text-extraction caveat (standing):** equation forms read from extracted text are
   never authoritative (M8A-R1 final-pass lesson); the stacked-fraction reading of ICC
   Eq. (6) rests on the 300-dpi visual render, and the same visual-verification
   standard is flagged wherever extraction was ambiguous.

## 14. Git commit and repository status

- **Branch:** `arena/7ed2bf69-radar-bo` (the session's working branch; never renamed).
- **Parent commit:** `9eaf98a` ("Add files via upload" — the user's two corridor-PDF
  uploads on top of the M8A-R1 final-pass commit `6aef5dd`).
- **This deliverable and all §10 changes are committed together in ONE commit** on
  that branch and pushed to `origin/arena/7ed2bf69-radar-bo`; the exact commit SHA is
  recorded in the commit/push output (this document cannot contain its own hash — the
  hash is stated in the accompanying session report and visible via
  `git log --oneline -2`).
- **Repository status at commit time:** clean tracked tree after commit; untracked
  regenerable artifacts only (`results/` is gitignored; `notes/paper_extracts/` is
  gitignored).
- **STOP:** M8A-R1-P ends here. M8B, physical model integration and application-specific
  optimization experiments remain gated on explicit user approval (DR-01…DR-15; DR-06
  still blocking). No further work was started.

---

## 15. M8A-R1-P FINAL TARGETED CORRECTIONS (independent review of commit `02c002c`)

The independent GitHub review provisionally accepted the M8A-R1-P implementation and
required targeted corrections. All findings are resolved as follows (regression tests
in `radar_bo/tests/test_m8a_r1p_parameter_update.py`, classes TestEffectiveWavelengthResolution,
TestExactPhysicalConstants, TestApprovalProvenanceDiscipline, TestRcsScalarIntervalConsistency,
TestNumericalValidationHardening):

| Review § | Finding | Resolution |
|---|---|---|
| 2 | `ensure_resolved` treated a frequency-derived wavelength as unresolved (stored attribute None) | `ScanningConfig.effective_wavelength_m` is now THE single authoritative accessor (derived c/f when a frequency is configured; stored legacy wavelength otherwise; None = unresolved); `ensure_resolved` resolves `wavelength` through it — the approved proposed profile resolves the wavelength, the original unresolved reference profile does not (tested); legacy stored wavelengths (without a frequency) keep working; derived and stored representations cannot silently disagree (consistency validator + validated-reconstruction assignment); documentation corrected (stored field = consistency-checked mirror, legacy-only without a frequency) |
| 3 | The proposed profile permitted alternative physical-constant values | Constants are CANONICAL in `scanning_config.py` (`SPEED_OF_LIGHT_M_S` = 299792458 m/s, `BOLTZMANN_CONSTANT_J_PER_K` = 1.380649e-23 J/K) and imported by the profile — identical in both models; explicit validators reject ANY override (incorrect/zero/negative/NaN/inf) at construction AND deserialization; frozen models prevent post-construction mutation; frozen-field behavior alone is not relied on |
| 4 | Modified numerical values inherited the user-approved provenance strings | Approval-provenance validator: the exact baseline keeps the approval record; ANY modified value MUST carry the explicit experimental-variation provenance (auto-attached by `ProposedResearchProfile.experimental_variant(...)`, rejected otherwise); the model is FROZEN (no post-construction mutation); no variation is activated; newly approved configurations become a new baseline only via a reviewed code change of constants + approval strings together |
| 5 | No scalar-vs-interval RCS consistency | Cross-field validator: a scalar RCS supplied with bounds must be finite, positive and INSIDE the interval (boundary values accepted); contradictory combinations rejected; default operational scalar stays unresolved; midpoint still never auto-selected; no distribution introduced |
| 6 | Generic positive validator did not reject NaN/+inf; model-validator failures could leave a mutated configuration | Every physical field now rejects non-finite values explicitly (including loss-factor finiteness — NaN comparisons would silently pass a bare `< 1` check); derived wavelength finiteness guarded; ScanningConfig field assignment is now VALIDATED RECONSTRUCTION (dump → apply one change → validate complete candidate → atomic adopt), so failed cross-field assignments leave the configuration exactly unchanged (tested); unresolved None values preserved |
| 7 | `final_updated_paper.pdf` unavailable; Capacity2025 GUE mixture documented from malformed text extraction; "conflict" wording | AT THAT TIME `final_updated_paper.pdf` was UNAVAILABLE — the explicit limitation was preserved and nothing was fabricated (no title/authors/checksum/parameters were recorded for it; **superseded by the acceptance-round verification, §16**); the Capacity2025 Gaussian-mixture parameters were verified VISUALLY from a 450-dpi render (`notes/paper_extracts/capacity2025_table1_mixture_zoom.png`) and recorded exactly in the NEW register entry `comm_scenario_k25.gue_density_mixture` (π = 0.35/0.25/0.25/0.15; μ = [−375,−225]/[150,375]/[375,−375]/[−300,300] m; isotropic Σ = 5/4.2/3.2/3.8 ×10⁴ m²; weights sum to 1.0); equipment-specification differences across papers are now documented as ALTERNATIVE SYSTEM CONFIGURATIONS, not scientific contradictions |

**Provenance register: 103 entries (was 102; +1 `comm_scenario_k25.gue_density_mixture`),
15 unresolved** — counts computed programmatically at regeneration time by the canonical
generator (`python -m radar_bo.config.provenance`; the generated
`docs/PARAMETER_RESOLUTION_REGISTER.md` header states the counts). All unapproved physical
parameters remain unresolved; no M8B work, no new infrastructure milestone, no additional
scientific assumption adopted.

**Regression evidence (review §9):** focused configuration tests run FIRST (137 tests
across the four affected test files — all passing); then the complete suite
(`research_results/m8a_r1p_final_test_report.json`); historical archive checksums
re-verified (8/8). The report records the exact tested tree (see its `source` block).

---

## 16. M8A-R1-P ACCEPTANCE ROUND — remaining minor correction and reference integration

Independent GitHub verification accepted the M8A-R1-P implementation (previously
accepted commit `63969ad`); the user uploaded `final_updated_paper.pdf` (commit
`4603d31`). This round performs ONLY the remaining minor provenance correction and the
reference integration.

### 16.1 Minor experimental-provenance correction (review item 3)

`ProposedResearchProfile._provenance_matches_configuration_class` now POSITIVELY
requires the designated `_EXPERIMENTAL_VARIATION_NOTE` record in ALL provenance fields
for any modified numerical configuration (the previous version only rejected the
approval strings). Smallest compatible correction — no new provenance infrastructure:

- the exact approved baseline must carry the exact approval record (unchanged);
- modified values with the approval strings, strings CLAIMING user approval
  ("USER-APPROVED …"), empty strings, arbitrary strings and mixed
  approved/experimental classifications are ALL rejected;
- the existing `experimental_variant()` constructor is preserved and remains the
  supported way to build variations; no variation is activated.

### 16.2 Newly available reference verified (review item 5)

`final_updated_paper.pdf` (SHA-256 `2999d6c9546ad2c234cc69776cb7329bedbfd7183fd67cb5410cb5a48dbcb1f9`,
uploaded at commit `4603d31`) was inspected directly:

- **Title:** *Coexistence-Aware Antenna Tilt and Resource Allocation for
  Cellular-Connected UAV Corridors*.
- **Authors:** Tarun Singh Rawat (Dept. of Electrical Engineering, IIT Jodhpur) and
  Pradyumna Kumar Bishoyi (Dept. of Electronics Engineering, IIT Jodhpur).
- **Publication status:** accepted for publication in the IEEE ANTS 2026 Conference
  (WS-08) (footer-verified on every page); arXiv preprint arXiv:submit/8329051 [cs.NI],
  4 Nov 2026; 6 PDF pages, no printed page numbers (preprint layout). **DOI: not yet
  available (publication pending) — reported as a limitation, not invented.**
- **3.5 GHz verification:** CONFIRMED — "5G NR FR1 carrier at 3.5 GHz with a channel
  bandwidth of 100 MHz and subcarrier spacing of 30 KHz" (Section IV, PDF p. 5; FR1 in
  Section II-A, PDF p. 2). This SUPPORTS the user-approved radar carrier frequency;
  **the user approval remains the active research provenance** (review item 7).
- **Extracted parameters (communications domain, register `comm_scenario_rawat2026.*`,
  2 new entries — full details and exact locations in
  `LITERATURE_AND_SOURCE_REGISTER.md` §1.6 [Rawat2026]):** carrier 3.5 GHz FR1, 100 MHz
  bandwidth, 30 kHz SCS; 19 sites, ISD 500 m, 3 sectors/BS at 0°/120°/240°; BS antenna
  14 dBi, HPBW 10°/65°; BS power 43 dBm across PRBs; omni UE antennas; 50 GUEs/BS; two
  corridors at 150 m/120 m with 5/10 UAVs; small-scale fading: Rayleigh for GUE links,
  pure LoS propagation for UAV links; large-scale power gains incorporate path loss,
  lognormal shadowing, and antenna gain (§ II-B, PDF p. 2 — no universal GUE-NLoS
  assumption is inferred from the Rayleigh fading model); N_b = 275 PRBs/BS; D_cell =
  50 ms (M/G/1); R_min^u = 10 Mbps; projected-gradient step size η = 0.02 (the
  tilt-optimization step size, NOT a priority weight — acceptance-errata correction);
  barrier coefficient 10; water-filling / weighted-Talmud PRB allocation;
  projected-gradient tilt adaptation. Tilt bounds remain symbolic in the paper
  (Eq. (15), no numeric values). All stored SEPARATELY from the radar configuration; no
  corridor scenario or sensing capability is activated (review item 6); equipment
  overlaps/differences across the FIVE references remain ALTERNATE SYSTEM
  CONFIGURATIONS.
- **All previously unavailable-source statements are corrected** (review item 8) in:
  `radar_bo/config/proposed_research_profile.py` (approval note),
  `radar_bo/config/provenance.py` (frequency rationale + integration record),
  `provenance_register.json` (regenerated from code),
  `docs/PARAMETER_RESOLUTION_REGISTER.md` (regenerated by the canonical generator),
  this document (§16.2, limitation 1), and the regression tests
  (`test_all_requested_documents_now_available`, five-PDF SHA-256 map). Historical
  statements are preserved and clearly labeled as historical.

### 16.3 Updated provenance counts (computed programmatically)

`provenance_register.json` regenerated from `build_default_provenance()`:
**105 entries (was 103; +2 `comm_scenario_rawat2026.*`), 15 unresolved** — counts
computed programmatically at regeneration time; snapshot verified equal to the code
register; `docs/PARAMETER_RESOLUTION_REGISTER.md` regenerated by the canonical
generator (its header states the computed counts). Approved parameters unchanged
(3.5e9 Hz, [0.004, 0.007] m², 273 K, exact c and k_B, derived wavelength); operational
scalar RCS still unresolved; no RCS distribution; all unapproved physical parameters
unresolved.

### 16.4 Scientific decision summary

`docs/M8B_DECISION_SUMMARY.md` created (review item 9): all 15 decisions in dependency
order with status, approved assumptions, evidence, unresolved quantities, alternatives,
recommendations, dependencies, required validation, approval requirements and
M8B-blocking classification. Nothing adopted.
