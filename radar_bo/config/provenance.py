"""Parameter provenance register.

One authoritative record of every parameter: name, value, units, source,
rationale, sensitivity range and notes (README section 4.6). Sources are
strictly separated:

* ``paper_lu_2024``      — values reported in Lu et al., ICC 2024.
* ``paper_benzaghta_2023`` — methodological settings in Benzaghta et al., GLOBECOM 2023.
* ``paper_karimi_2023``  — values reported in Karimi-Bidhendi et al., ICC 2023
  (UAV corridor analysis; communications domain).
* ``paper_karimi_2025``  — values reported in Karimi-Bidhendi et al., ICC 2025
  (capacity/coverage optimization; communications domain).
* ``paper_rawat_2026``   — values reported in Rawat & Bishoyi, IEEE ANTS 2026
  (coexistence-aware tilt + PRB allocation; communications domain; the
  repository owner's own paper — provenance kept distinct from user approvals).
* ``standard_constant``  — physics constants with exact SI definitions.
* ``proposed_assumption`` — our documented proposals (incl. ambiguity defaults).
* ``experimental_setting`` — experimental settings with no paper basis.
* ``user_approved``      — values EXPLICITLY approved by the user as research
  assumptions (M8A-R1-P, 2026-11-26); distinct from paper values and from
  proposed assumptions, which always require separate approval.
* ``supervisor_approved`` — values approved as supervisor-directed research
  assumptions (M8B parameter resolution, 2026-11-26): selected by the user/
  supervisor instruction, optionally matching communications-literature
  equipment figures, but NOT independently validated radar hardware.
* ``paper_lu_extended_2026`` — values from the extended Lu et al. paper
  (arXiv:2606.05526, "Constrained Deep Reinforcement Learning for Cognitive
  Radar Resource Management" — identity web-verified 2026-11-26; the extended
  version whose facts were PDF-verified in earlier milestones).
* ``paper_schope_2021``  — the Schöpe et al. (2021) constrained-POMDP radar
  resource-management paper (ISIF Journal of Advances in Information Fusion
  16(1):31-47): precedent source for the synthetic reference-SNR
  normalization.
* ``paper_shnidman_2002`` — Shnidman (2002), "Determination of required SNR
  values" (IEEE Trans. AES 38(3):1059-1064): the detector-requirement reference
  cited as [12] by Lu et al.; used to ASSESS detector-model consistency.
* ``paper_hansen_coco_2016`` — Hansen et al., COCO (arXiv:1603.08776;
  Optimization Methods and Software 36(1):114-144): evaluation-budget
  benchmarking methodology.
* ``derived_quantity``   — values computed exactly from resolved quantities
  (e.g. wavelength from the approved carrier frequency and the SI-exact speed
  of light); not independently editable inputs.
* ``user_final_environment_spec`` — requirements from the user's FINAL simulation
  environment specification (docs/FINAL_SIMULATION_ENVIRONMENT.md, 2026-11-26);
  attributed ONLY to that specification, never to the reference papers.
* ``implementation_convention`` — configuration-layer conventions (gates,
  identifiers, fingerprinting) that are neither paper values nor user-approved
  scientific assumptions.

Unresolved parameters keep ``value=None`` and are preserved, never invented;
experiments call :meth:`ProvenanceRegister.require_resolved` and fail clearly
when they need an unresolved value.

Regenerate the JSON snapshot at the repository root::

    python -m radar_bo.config.provenance [output_path]
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal

from pydantic import Field

from radar_bo.config.base import StrictModel, UnresolvedParameterError
from radar_bo.config.final_environment_config import (
    CORRIDOR_COUNT,
    CORRIDOR_LENGTH_M,
    CORRIDOR_WIDTH_M,
    PERMITTED_CORRIDOR_HEIGHTS_M,
    PERMITTED_UAV_COUNTS_PER_CORRIDOR,
    PERMITTED_VELOCITY_COMPONENTS_MPS,
    RADAR_HORIZONTAL_POSITION_M,
    RAW_CORRIDOR_DEFINITIONS,
    SPEC_DATE,
    SPEC_ID,
    SPEC_SOURCE,
)
from radar_bo.config.m8b_parameter_profile import M8BParameterProfile
from radar_bo.config.scanning_config import SPEED_OF_LIGHT_M_S
from radar_bo.config.simulation_config import SimulationConfig

ProvenanceSource = Literal[
    "paper_lu_2024",
    "paper_lu_extended_2026",
    "paper_benzaghta_2023",
    "paper_karimi_2023",
    "paper_karimi_2025",
    "paper_rawat_2026",
    "paper_schope_2021",
    "paper_shnidman_2002",
    "paper_hansen_coco_2016",
    "standard_constant",
    "proposed_assumption",
    "experimental_setting",
    "user_approved",
    "supervisor_approved",
    "derived_quantity",
    "user_final_environment_spec",
    "implementation_convention",
]

ProvenanceValue = float | int | str | list[float] | dict[str, float] | None


class ProvenanceEntry(StrictModel):
    """One parameter: value, units, source, rationale, sensitivity range, notes."""

    name: str = Field(description="Dotted config path, e.g. 'tracking.reference_range_variance'.")
    value: ProvenanceValue = Field(default=None, description="Parameter value; None while unresolved.")
    unit: str | None = Field(default=None, description="SI unit string, e.g. 'm^2', 's', 'rad^2', 'W'.")
    source: ProvenanceSource = Field(description="Strictly separated source category.")
    reference: str | None = Field(default=None, description="Paper location, e.g. 'Lu et al. Table II, p. 2789'.")
    rationale: str | None = Field(default=None, description="Why this value / why unresolved.")
    sensitivity_range: tuple[float, float] | None = Field(
        default=None, description="PROPOSED sweep range for sensitivity studies, when meaningful."
    )
    notes: list[str] = Field(default_factory=list, description="Deviations, ambiguities, caveats.")

    @property
    def resolved(self) -> bool:
        return self.value is not None


class ProvenanceRegister(StrictModel):
    """Ordered, JSON-serializable register of :class:`ProvenanceEntry` items."""

    entries: list[ProvenanceEntry] = Field(default_factory=list)

    def register(self, entry: ProvenanceEntry) -> None:
        if any(e.name == entry.name for e in self.entries):
            raise ValueError(f"Duplicate provenance entry: {entry.name!r}.")
        self.entries.append(entry)

    def get(self, name: str) -> ProvenanceEntry:
        for entry in self.entries:
            if entry.name == name:
                return entry
        raise KeyError(f"No provenance entry named {name!r}. Registered names: {[e.name for e in self.entries]}")

    def require_resolved(self, *names: str) -> dict[str, ProvenanceValue]:
        """Return ``{name: value}`` or raise :class:`UnresolvedParameterError`.

        The error lists every unresolved name with its unit and the register's
        rationale, so a missing paper parameter fails clearly instead of being
        silently fabricated.
        """
        missing: dict[str, str] = {}
        rationale: list[str] = []
        for name in names:
            entry = self.get(name)  # KeyError for unknown names: no silent pass
            if not entry.resolved:
                missing[name] = entry.unit or "unspecified"
                if entry.rationale:
                    rationale.append(f"  - {name}: {entry.rationale}")
        if missing:
            guidance = "See the provenance register (provenance_register.json)." + (
                "\nWhy unresolved:\n" + "\n".join(rationale) if rationale else ""
            )
            raise UnresolvedParameterError(missing, guidance=guidance)
        return {name: self.get(name).value for name in names}

    def unresolved_names(self) -> list[str]:
        return [e.name for e in self.entries if not e.resolved]

    def save_json(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.model_dump_json(indent=2), encoding="utf-8")
        return path


def _entry(
    name: str,
    value: ProvenanceValue,
    unit: str | None,
    source: ProvenanceSource,
    reference: str | None = None,
    rationale: str | None = None,
    sensitivity: tuple[float, float] | None = None,
    notes: list[str] | None = None,
) -> ProvenanceEntry:
    return ProvenanceEntry(
        name=name,
        value=value,
        unit=unit,
        source=source,
        reference=reference,
        rationale=rationale,
        sensitivity_range=sensitivity,
        notes=notes or [],
    )


_LU = "Z. Lu et al., IEEE ICC 2024, DOI 10.1109/ICC51166.2024.10622225"
_BENZ = "M. Benzaghta et al., IEEE GLOBECOM 2023, DOI 10.1109/GLOBECOM54140.2023.10437768"
_KARIMI23 = (
    "S. Karimi-Bidhendi, G. Geraci, H. Jafarkhani, 'Analysis of UAV Corridors in Cellular "
    "Networks', IEEE ICC 2023 (SAC Aerial Communications Track), DOI 10.1109/ICC45041.2023.10279606, "
    "printed pp. 2662-2667"
)
_KARIMI25 = (
    "S. Karimi-Bidhendi, G. Geraci, H. Jafarkhani, 'Capacity and Coverage Optimization of Cellular "
    "Network Deployments for UAV Corridors', IEEE ICC 2025 (SAC Aerial Communications Track), "
    "DOI 10.1109/ICC52391.2025.11161665, printed pp. 4389-4394"
)
_RAWAT26 = (
    "T. S. Rawat, P. K. Bishoyi, 'Coexistence-Aware Antenna Tilt and Resource Allocation "
    "for Cellular-Connected UAV Corridors', accepted for publication in the IEEE ANTS 2026 "
    "Conference (WS-08); arXiv preprint arXiv:submit/8329051 [cs.NI], 4 Nov 2026; 6 PDF pages, "
    "no printed page numbers (preprint layout); DOI not yet available (conference "
    "publication pending)"
)
_LU_EXT = (
    "Z. Lu, M. C. Gursoy, C. K. Mohan, P. K. Varshney, 'Constrained Deep Reinforcement "
    "Learning for Cognitive Radar Resource Management', arXiv:2606.05526 (June 2026) — "
    "the extended version of the ICC 2024 paper; bibliographic identity verified via the "
    "web (2026-11-26); the PDF is NOT in the workspace (facts recorded here were "
    "PDF-verified in earlier milestones against the extended version, and the arXiv "
    "identity is recorded as user-supplied and web-confirmed)."
)
_SCHOPE = (
    "M. Schöpe, H. Driessen, A. Yarovoy, 'A Constrained POMDP Formulation and Algorithmic "
    "Solution for Radar Resource Management in Multi-Target Tracking', ISIF Journal of "
    "Advances in Information Fusion, vol. 16, no. 1, pp. 31-47, June 2021 — bibliographic "
    "identity web-verified (2026-11-26); the PDF is NOT in the workspace."
)
_SHNIDMAN = (
    "D. Shnidman, 'Determination of required SNR values [radar detection]', IEEE "
    "Transactions on Aerospace and Electronic Systems, vol. 38, no. 3, pp. 1059-1064, "
    "2002 — cited as reference [12] by Lu et al. (ICC 2024); the PDF is NOT in the "
    "workspace."
)
_COCO = (
    "N. Hansen, A. Auger, R. Ros, O. Mersmann, T. Tušar, D. Brockhoff, 'COCO: a platform "
    "for comparing continuous optimizers in a black-box setting', arXiv:1603.08776; "
    "Optimization Methods and Software 36(1):114-144 — bibliographic identity "
    "web-verified (2026-11-26); the PDF is NOT in the workspace. The user instruction "
    "calls the methodology 'COCO: The Experimental Procedure' — the experimental "
    "procedure is the benchmarking methodology defined by this paper."
)
_RAWAT26_PDF = (
    "final_updated_paper.pdf, sha256=2999d6c9546ad2c234cc69776cb7329bedbfd7183fd67cb5410cb5a48dbcb1f9"
)
_COMM_DOMAIN_NOTE = (
    "Communications-domain parameter: NOT applicable to the radar model and NEVER substituted "
    "into it (M8A-R1-P task section 6). Deployment geometry and corridor dimensions may inform "
    "future scenario selection; cellular transmit power, antenna gain, bandwidth, receiver noise "
    "figure, SINR thresholds and PRB parameters must not be imported into the radar model. Any "
    "future use requires separate approval."
)


def build_default_provenance(config: SimulationConfig | None = None) -> ProvenanceRegister:
    """Build the default register; values are read from ``config`` (defaults if None).

    Sensitivity ranges are PROPOSED (documented experimental choices), never
    paper-reported: the papers provide no sensitivity analyses.
    """
    c = config if config is not None else SimulationConfig()
    t, s, r, o, e = c.tracking, c.scanning, c.resource, c.optimization, c.environment
    reg = ProvenanceRegister()
    _m8b = M8BParameterProfile()  # M8B-approved resolutions (2026-11-26 instruction)

    # ---- Lu et al. Table II (p. 2789), paper-reported ------------------------
    reg.register(_entry(
        "tracking.reference_range_variance", t.reference_range_variance, "m^2", "paper_lu_2024",
        reference=f"{_LU}; Table II, p. 2789",
        rationale="Variance of range measurement at reference SNR (Eq. (6) mapping).",
        sensitivity=(10.0, 1000.0), notes=["Already a variance; never squared again."]))
    reg.register(_entry(
        "tracking.reference_angle_variance", t.reference_angle_variance, "rad^2", "paper_lu_2024",
        reference=f"{_LU}; Table II, p. 2789",
        rationale="Variance of azimuth measurement at reference SNR (Eq. (6) mapping); radians.",
        sensitivity=(1e-5, 1e-2)))
    reg.register(_entry(
        "tracking.maneuverability_noise", t.maneuverability_noise, "(m/s^2)^2", "paper_lu_2024",
        reference=f"{_LU}; Table II, p. 2789; Eq. (3)",
        rationale="TERMINOLOGY (M4 review): the interpretations are distinguished by the "
                  "process-noise covariance MULTIPLIER. 'table_variance' -> multiplier 25 "
                  "(sigma_w = 25 read as the acceleration-noise variance per Table II units "
                  "and prose); 'equation_literal' -> multiplier 625 (= 25 squared, Eq. (3) as "
                  "printed). The multiplier is applied to the structured Eq. (3) matrix "
                  "directly; no further squaring occurs. M8A-R1 (source-PDF verification): the "
                  "ICC Table II row reads literally 'sigma_w ((m/s^2)^2) 25' — the paper's own "
                  "unit annotation declares the tabulated quantity a VARIANCE (units "
                  "(m/s^2)^2), which supports the table_variance reading; the accepted "
                  "resolution and both implementations are PRESERVED unchanged.",
        sensitivity=(5.0, 625.0),
        notes=["Switchable: tracking.maneuverability_noise_interpretation in "
               "{'table_variance', 'equation_literal'}; both implemented, default documented, "
               "sensitivity to be tested (README section 4.1).",
               "M3 review decision: 'table_variance' accepted as the default based on Table II "
               "units and prose; the default is NOT an author-confirmed correction of the paper."]))
    reg.register(_entry(
        "tracking.reference_distance", t.reference_distance, "m", "paper_lu_2024",
        reference=f"{_LU}; Table II, p. 2789; Eq. (5)", rationale="Reference range r0 in the SNR model.",
        sensitivity=(1000.0, 10000.0)))
    reg.register(_entry(
        "tracking.reference_dwell_time", t.reference_dwell_time, "s", "paper_lu_2024",
        reference=f"{_LU}; Table II, p. 2789; Eq. (5)", rationale="Reference dwell time tau0 in the SNR model.",
        sensitivity=(0.1, 1.0)))
    reg.register(_entry(
        "tracking.revisit_interval", t.revisit_interval, "s", "paper_lu_2024",
        reference=f"{_LU}; Table II, p. 2789",
        rationale="Revisit interval T0; single authoritative source is TrackingConfig (README 4.6).",
        sensitivity=(0.5, 5.0)))
    reg.register(_entry(
        "tracking.reference_snr", _m8b.reference_snr, "linear SNR", "paper_schope_2021",
        reference=(
            f"Precedent source: {_SCHOPE} — cited by the M8B Final Parameter Resolution "
            "instruction (2026-11-26) as the precedent for reference SNR = 1. Eq. (5) context: "
            f"{_LU}. The value is a literature-supported SYNTHETIC NORMALIZATION value, NOT a "
            "calibrated physical reference SNR for this radar."
        ),
        rationale=(
            "RESOLVED (M8B) as a SYNTHETIC NORMALIZATION candidate: SNR0 = 1 (0 dB), linear. "
            "The instruction designates the Schöpe et al. (2021) constrained-POMDP radar "
            "resource-management paper as the precedent for reference SNR = 1 and requires it "
            "to be used ONLY as a literature-supported synthetic normalization value — it must "
            "never be represented as a calibrated physical reference SNR for our radar. The "
            "PHYSICAL reference SNR remains unresolved until independently justified. The "
            "paper-reference TrackingConfig default stays None; the M8BParameterProfile "
            "applies 1.0."
        ),
        notes=[
            "MANDATORY LABELING: any output using this value must label it as the synthetic "
            "normalization SNR0 = 1 (0 dB), never as the paper's or the radar's calibrated "
            "reference SNR.",
            "Eq. (5)/Eq. (6) chains using SNR0 therefore produce SYNTHETIC-normalized "
            "measurement variances; absolute-noise claims remain blocked.",
            "The Schöpe PDF is NOT in the workspace: the precedent is recorded from the "
            "instruction's citation with web-verified bibliographic identity; direct "
            "verification of the paper is pending (recorded limitation).",
        ]))
    reg.register(_entry(
        "resource.dwell_time_action_set", r.dwell_time_action_set, "s", "paper_lu_2024",
        reference=(f"{_LU}; Section V, Subsection A, item 2) 'Action' (PDF p. 4) — the ten-level "
                "set quantizes tau in [0.1, 1]; M8A-R1 verified against the source PDF and "
                "re-verified directly in the M8A-R1-P acceptance-errata round"),
        rationale="Dwell-time actions tau^n_t in {0.1, 0.2, ..., 1.0} s (ten levels, 0.1 s steps, "
                  "range [0.1, 1] quantized), as stated in the ICC paper's action definition. "
                  "M8A-R1 correction: an earlier M8A document wrongly attributed a "
                  "'{0, 0.5, ..., 25.0}' set to Table II; the register value was always "
                  "{0.1..1.0} and the DOCUMENTS were corrected, not the register."))
    reg.register(_entry(
        "resource.normalized_time_budget_threshold", r.normalized_time_budget_threshold, "dimensionless",
        "paper_lu_2024", reference=f"{_LU}; Eq. (22)",
        rationale="Theta_max = 1, normalized time-budget threshold."))
    reg.register(_entry(
        "resource.tracking_scanning_tradeoff", r.tracking_scanning_tradeoff,
        "(m^2 * weight) per unit Gamma", "paper_lu_2024",
        reference=f"{_LU}; Eq. (23); M8A-R1: dimensional interpretation verified against Eq. (21) and the Table II value",
        rationale="beta = 1e6 weights scanning reward against tracking cost. Reproduction only; "
                  "recalibrate if metric definitions change.",
        notes=[
            "M8A-R1 dimensional correction: Gamma = S_max/S_0 (Eq. (21)) is DIMENSIONLESS "
            "(m^2/m^2), so the scanning term beta*Gamma carries whatever dimension beta has. "
            "For the Eq. (23) sum to be coherent, beta must carry the tracking-term dimension "
            "(weight x m^2) per unit Gamma — beta is NOT dimensionless. Its magnitude is "
            "scale-relative: with tracking costs O(10-100) m^2 near r_0, beta=1e6 makes the "
            "scanning term dominate by ~4 orders of magnitude at Gamma=O(1) (consistent with "
            "the paper's Fig. 5 utility axis being scaled by 1e6). Any change of cost scale, "
            "metric, or Theta_max changes the effective trade-off; beta=1e6 must not be "
            "carried into new configurations as a default.",
            "Units of the two weighted terms are not matched by construction in the paper."]))
    reg.register(_entry(
        "resource.discount_factor", r.discount_factor, "dimensionless", "paper_lu_2024",
        reference=f"{_LU}; Eq. (22)", rationale="gamma = 0.9 in the discounted cumulative budget.",
        sensitivity=(0.5, 0.99)))

    # ---- Lu et al. scanning model: unspecified (Table I symbols only) --------
    _scan_ref = f"{_LU}; Eqs. (16)-(21), Table I (symbols only, no values)"
    _scan_note = "Unspecified in the paper; preserved as None, never invented (README non-negotiables)."
    # M8B parameter resolution (2026-11-26): the hardware/detector parameters were
    # RESOLVED as explicitly selected research assumptions — they are registered as
    # RESOLVED entries in the dedicated M8B section below (with programmatically
    # converted implementation values) and are therefore NOT in this None-loop.
    # Genuinely unsupplied quantities stay here: the angular beam spacing and the
    # beam duration tau_beam.
    for name, unit, extra in [
        ("beam_angular_spacing", "deg",
         "RESOLVED INTERPRETATION (M8B, 2026-11-26): the paper calls phi the 'phase delay "
         "between adjacent radar beams' but Eq. (16) (tau_s = 360 deg/phi * tau_beam) requires "
         "an ANGULAR quantity; the approved pi*sin(15 deg) value is an ELECTRICAL steering "
         "phase stored SEPARATELY in scanning.electrical_phase_delay_rad. The angular beam "
         "spacing itself is UNSUPPLIED and stays None (never invented)."),
        ("beam_duration_s", "s",
         "tau_beam in Eq. (16) ('the time duration of each beam') and the integration factor "
         "Pt*tau_beam in Eqs. (19)-(20). Table I lists the symbol without a value; UNSUPPLIED."),
    ]:
        reg.register(_entry(f"scanning.{name}", getattr(s, name), unit, "paper_lu_2024",
                            reference=_scan_ref, rationale=extra or "Unspecified by the paper.",
                            notes=[_scan_note]))

    # ---- M8A-R1-P: user-approved research assumptions + derived quantities ----
    # (the operational single-value RCS stays UNRESOLVED: only the ordered
    # interval was approved; the midpoint is descriptive only; no distribution
    # is assumed; physical radar calculations stay inactive)
    _freq = s.carrier_frequency_hz if s.carrier_frequency_hz is not None else 3.5e9
    reg.register(_entry(
        "scanning.radar_cross_section", _m8b.radar_cross_section_m2, "m^2", "user_approved",
        reference=(
            "User approval, M8B Final Parameter Resolution instruction (2026-11-26): scalar sigma "
            "= 0.005 m^2; no paper value (Lu et al. Table I lists the symbol sigma only, described "
            "as the target's NONFLUCTUATING radar cross section)."
        ),
        rationale=(
            "RESOLVED (M8B): the OPERATIONAL scalar RCS is approved as 0.005 m^2, INSIDE the "
            "user-approved ordered interval [0.004, 0.007] m^2 "
            "(scanning.radar_cross_section_bounds_m2), which is PRESERVED alongside. Recorded "
            "honestly: the selected scalar is NOT the interval midpoint (0.0055 m^2) — the "
            "approval selected 0.005 and that selection rules. NO RCS probability distribution "
            "(uniform/Gaussian/other) is assumed (never supplied, never invented). History: the "
            "ordered interval was approved first (M8A-R1-P, 2026-11-26) with the operational "
            "value unresolved; the M8B instruction approved the scalar."
        ),
        notes=[
            "Table I describes sigma as the NONFLUCTUATING RCS — the nonfluctuating "
            "(Swerling-0-type) assumption is PAPER-grounded; this matters for the "
            "detector-consistency evaluation (see scanning.required_detection_snr).",
            "Physical radar calculations remain INACTIVE (configuration layer only).",
        ]))

    # ---- M8B parameter resolution (2026-11-26): resolved scanning entries -----
    # Implementation values are PROGRAMMATIC conversions of the approved
    # selection units (dBm/dBi/dB/km^2/deg/dB), taken from the M8BParameterProfile
    # (single source of truth) — never hard-coded rounded decimals.
    reg.register(_entry(
        "scanning.peak_transmit_power", _m8b.peak_transmit_power_w, "W (peak pulse power)", "user_approved",
        reference=(
            "User/supervisor approval, M8B Final Parameter Resolution instruction (2026-11-26): "
            "PEAK transmission power selected as 46 dBm (implementation value 10**(46/10)/1000 W "
            "computed programmatically). No radar-paper value (Lu et al. Table I symbols only). "
            f"Literature CONTEXT: {_BENZ}, Table I (printed p. 4553) reports a 46 dBm BS "
            "transmit-power bound (communications equipment, verified in the workspace PDF) — "
            "adopted as a research assumption, NOT validated radar hardware."
        ),
        rationale=(
            "RESOLVED (M8B): peak transmit power 46 dBm -> 39.81071705534969 W (programmatic). "
            "A POWER parameter — explicitly distinct from antenna gain (instruction §1). Peak "
            "pulse power enters the echo-power Eqs. (17)/(19)/(20) as the factor Pt*tau_beam "
            "(tau_beam itself remains unsupplied)."
        ),
        notes=[
            "Peak pulse power and average transmitted power are distinct quantities "
            "(ResourceConfig note preserved); no average-power field is set.",
            "Physical radar calculations remain INACTIVE (configuration layer only).",
        ]))
    reg.register(_entry(
        "scanning.transmit_antenna_gain", _m8b.transmit_antenna_gain_linear, "linear (dimensionless)", "supervisor_approved",
        reference=(
            "Supervisor-directed research assumption (M8B instruction, 2026-11-26): 14 dBi -> "
            "linear 10**(14/10) = 25.118864315095795 (programmatic). Literature CONTEXT: "
            f"{_KARIMI23} Section IV-A ('14 dBi, 43 dBm forall i', PDF p. 4 / printed p. 2665) "
            f"and {_KARIMI25} ('antenna gain of Amax = 14 dBi', PDF-verified) report the same "
            "maximum BS antenna gain for CELLULAR equipment — adopted for the radar as an "
            "explicitly supervisor-directed research assumption, NOT an independently validated "
            "radar hardware specification (instruction §5, Reference 4)."
        ),
        rationale=(
            "RESOLVED (M8B): transmit antenna gain 14 dBi -> 25.118864315095795 linear "
            "(programmatic). Equal Tx/Rx gains are supervisor-directed research assumptions "
            "(monostatic radar, Lu et al. Eq. (20) Rt = Rr)."
        ),
        notes=[
            "The five corridor papers' equipment differences remain ALTERNATIVE SYSTEM "
            "CONFIGURATIONS (Benzaghta 8 dBi vs Karimi/Rawat 14 dBi); the supervisor "
            "selection picks one configuration for the research radar and replaces "
            "nothing silently in the literature record.",
            "Physical radar calculations remain INACTIVE (configuration layer only).",
        ]))
    reg.register(_entry(
        "scanning.receive_antenna_gain", _m8b.receive_antenna_gain_linear, "linear (dimensionless)", "supervisor_approved",
        reference=(
            "Supervisor-directed research assumption (M8B instruction, 2026-11-26): 14 dBi -> "
            "linear 10**(14/10) = 25.118864315095795 (programmatic); same literature context "
            "as scanning.transmit_antenna_gain (Karimi-Bidhendi ICC 2023/2025 report 14 dBi "
            "maximum BS antenna gain)."
        ),
        rationale=(
            "RESOLVED (M8B): receive antenna gain 14 dBi -> 25.118864315095795 linear "
            "(programmatic). Monostatic radar: Gr = Gt = 14 dBi as supervisor-directed "
            "research assumptions, not validated radar hardware."
        ),
        notes=[
            "Physical radar calculations remain INACTIVE (configuration layer only).",
        ]))
    reg.register(_entry(
        "scanning.loss_factor", _m8b.system_loss_linear, "linear, >= 1", "user_approved",
        reference=(
            "User/supervisor approval, M8B instruction (2026-11-26): system loss factor L "
            "selected as 21 dB -> linear 10**(21/10) = 125.89254117941675 (programmatic). No "
            "radar-paper value (Lu et al. Table I lists L without a value)."
        ),
        rationale=(
            "RESOLVED (M8B): system loss factor 21 dB -> 125.89254117941675 linear (>= 1, "
            "validated). Enters the echo-power Eqs. (17)/(19)/(20) denominator. The dB value "
            "is the SELECTED parameter; the linear value is the implementation value "
            "(programmatic conversion)."
        ),
        notes=[
            "Physical radar calculations remain INACTIVE (configuration layer only).",
        ]))
    reg.register(_entry(
        "scanning.electrical_phase_delay_rad", _m8b.electrical_phase_delay_rad, "rad", "user_approved",
        reference=(
            "User/supervisor approval, M8B instruction (2026-11-26): phase delay phi = "
            "pi*sin(15 deg), computed PROGRAMMATICALLY as math.pi*math.sin(math.radians(15.0)) "
            "= 0.8131040107032045 rad (the instruction's quoted 0.813104 matches at 7-digit "
            "rounding). Antenna-model grounding: the progressive steering phase of a uniformly "
            "spaced array is Delta_psi = (2*pi*d/lambda)*sin(theta); for the standard "
            "half-wavelength spacing d = lambda/2, Delta_psi = pi*sin(theta) — so the approved "
            "value corresponds to a 15 deg steering direction (arcsin(phi/pi) = 15 deg exactly), "
            f"consistent with the UCA beam steering of {_LU} Section III-A. Stored SEPARATELY "
            "from the angular beam spacing (ScanningConfig cross-field guard rejects the "
            "misuse)."
        ),
        rationale=(
            "RESOLVED (M8B): the ELECTRICAL phase delay is pi*sin(15 deg) rad, computed "
            "programmatically (never a hard-coded rounded value). DISTINCTION RESOLVED "
            "(instruction §6.4): Eq. (16) (tau_s = 360 deg/phi * tau_beam) is dimensionally an "
            "ANGULAR-spacing formula, while pi*sin(15 deg) is an ELECTRICAL steering phase — "
            "the two are related through the antenna model (a steering phase selects a beam "
            "DIRECTION; the beam SPACING is the angular separation between successive beams "
            "during the 360 deg sweep) and are NOT interchangeable. The angular beam spacing "
            "itself remains UNSUPPLIED (see scanning.beam_angular_spacing)."
        ),
        notes=[
            "Stored in ScanningConfig.electrical_phase_delay_rad (new field); "
            "beam_angular_spacing stays None — the phase-delay value is never inserted into "
            "the degrees-denominated field (guarded + tested).",
            "Physical radar calculations remain INACTIVE (configuration layer only).",
        ]))
    reg.register(_entry(
        "scanning.reference_area", _m8b.reference_area_m2, "m^2", "user_approved",
        reference=(
            "User/supervisor approval, M8B instruction (2026-11-26): reference scanning area "
            "S0 selected as 0.1 km^2 -> 100000 m^2 (programmatic km^2->m^2). No radar-paper "
            "value (Lu et al. Table I lists S0 without a value)."
        ),
        rationale=(
            "RESOLVED (M8B): S0 = 0.1 km^2 = 100000 m^2, treated as a HORIZONTAL GEOGRAPHICAL "
            "reference area, NOT a search solid angle (instruction §1). Consistent with the "
            "paper's Eq. (21) semantics: Gamma = S_max/S_0 with S_max = pi*R^2 (theoretical "
            "maximum detectable AREA from Eq. (20)), so Gamma approx 1 means the intended "
            "region is coverable with the required detection reliability."
        ),
        notes=[
            "Physical radar calculations remain INACTIVE (configuration layer only).",
        ]))
    reg.register(_entry(
        "scanning.detection_probability", _m8b.detection_probability, "probability", "user_approved",
        reference=(
            "User/supervisor approval, M8B instruction (2026-11-26): Pd = 0.9. No radar-paper "
            "value (Lu et al. Eq. (21) requires Pd/Pf without fixing them)."
        ),
        rationale=(
            "RESOLVED (M8B): detection probability Pd = 0.9 — Shnidman/Albersheim input of "
            "Eq. (21). Statistical compatibility with the approved Pf and SNR_min verified "
            "(see scanning.required_detection_snr)."
        ),
        notes=[
            "Physical radar calculations remain INACTIVE (configuration layer only).",
        ]))
    reg.register(_entry(
        "scanning.false_alarm_probability", _m8b.false_alarm_probability, "probability", "user_approved",
        reference=(
            "User/supervisor approval, M8B instruction (2026-11-26): Pf = 1e-3. No radar-paper "
            "value; NOTE: the extended Lu et al. version used Pf = 1e-3 as a CANDIDATE value "
            "(recorded in earlier milestones) — the M8B approval now SELECTS it."
        ),
        rationale=(
            "RESOLVED (M8B): false-alarm probability Pf = 0.001. This also resolves the "
            "formerly-candidate extended-version value (decision DR-05): the candidate became "
            "an approved selection. Compatibility with Pd and SNR_min verified (see "
            "scanning.required_detection_snr)."
        ),
        notes=[
            "Physical radar calculations remain INACTIVE (configuration layer only).",
        ]))
    reg.register(_entry(
        "scanning.required_detection_snr", _m8b.required_detection_snr_linear, "linear SNR", "user_approved",
        reference=(
            "User/supervisor approval, M8B instruction (2026-11-26): minimum detection SNR "
            "selected as 10.7 dB -> linear 10**(10.7/10) = 11.748975549395292 (programmatic). "
            f"Detector-model reference: {_SHNIDMAN} (cited as [12] by {_LU}, Eq. (21)). "
            "Consistency verification (2026-11-26, this resolution): Albersheim's equation "
            "(closed-form approximation for a LINEAR detector and a NONFLUCTUATING target in "
            "iid Gaussian noise, valid for noncoherent integration of N samples; A = "
            "ln(0.62/Pf), B = ln(Pd/(1-Pd)), SNR_dB = -5*log10(N) + (6.2 + 4.54/sqrt(N+0.44)) "
            "* log10(A + 0.12*A*B + 1.7*B)) gives 10.723 dB for N = 1 — the approved 10.7 dB "
            "agrees within +0.023 dB (inside the approximation's stated accuracy)."
        ),
        rationale=(
            "RESOLVED (M8B): required detection SNR 10.7 dB -> 11.748975549395292 linear "
            "(programmatic). STATISTICAL COMPATIBILITY VERIFIED: (Pd=0.9, Pf=1e-3) requires "
            "10.723 dB for single-sample (N=1) noncoherent detection of a NONFLUCTUATING "
            "target — the approved 10.7 dB is compatible (+0.023 dB). The nonfluctuating "
            "assumption is PAPER-grounded (Table I: sigma is the target's nonfluctuating RCS). "
            "For N > 1 noncoherently integrated samples the requirement DROPS (N=2: 8.276 dB; "
            "N=4: 5.963 dB), so the approved value corresponds to N=1 — the paper specifies NO "
            "integration setting, and N=1 is the recorded interpretation (no invented "
            "integration count)."
        ),
        notes=[
            "Detector-consistency ASSUMPTIONS recorded: linear detector, nonfluctuating "
            "target, N=1, iid Gaussian noise. A fluctuating-target (Swerling) model or "
            "N>1 integration would change the required SNR — if M8B adopts either, this "
            "entry must be re-evaluated (Shnidman's equation covers the fluctuating cases).",
            "The consistency check ASSESSES the approved triple; it does not replace the "
            "approval as provenance, and parameter resolution does NOT establish "
            "physical-model validity (instruction §8).",
            "Physical radar calculations remain INACTIVE (configuration layer only).",
        ]))
    reg.register(_entry(
        "scanning.carrier_frequency_hz", _freq, "Hz", "user_approved",
        reference=(
            "User approval, M8A-R1-P instruction (2026-11-26); no paper source (Lu et al. Table I "
            "symbols only). SUPPORTING EVIDENCE (M8A-R1-P acceptance round): final_updated_paper.pdf "
            f"({_RAWAT26}) reports a 5G NR FR1 cellular carrier at 3.5 GHz (Section IV, PDF p. 5) — "
            "verified directly in the PDF; the approval remains the active research provenance."
        ),
        rationale=(
            "USER-APPROVED radar carrier frequency f = 3.5 GHz (3.5e9 Hz). M8A-R1-P acceptance "
            "round: final_updated_paper.pdf is NOW available in the workspace and was directly "
            "verified — it reports a 3.5 GHz cellular operating frequency (supporting evidence; "
            "the earlier unavailability limitation is closed). The user approval remains the "
            "active research provenance; the paper is supporting evidence, not the source of the "
            "approval. Positive-finite validation enforced in ScanningConfig."
        ),
        notes=[
            "The UAV-corridor cellular papers use a 2 GHz carrier (communications domain): a "
            "DIFFERENT band for a different domain — neither evidence against nor a substitute "
            "for the approved radar frequency.",
            "Configuration: ScanningConfig.carrier_frequency_hz; wavelength is DERIVED from it "
            "(ScanningConfig.derived_wavelength_m = c/f), never an independently editable input.",
        ]))
    reg.register(_entry(
        "scanning.radar_cross_section_bounds_m2", [0.004, 0.007], "m^2", "user_approved",
        reference="User approval, M8A-R1-P instruction (2026-11-26); no paper source (Lu et al. Table I symbols only)",
        rationale=(
            "USER-APPROVED ordered radar cross-section interval [sigma_min, sigma_max] = "
            "[0.004, 0.007] m^2. Strictly ordered, positive, finite (validated in "
            "ScanningConfig.radar_cross_section_bounds_m2)."
        ),
        notes=[
            "M8B update (2026-11-26): the OPERATIONAL scalar RCS is NOW RESOLVED "
            "(scanning.radar_cross_section = 0.005 m^2, user-approved) INSIDE these preserved "
            "bounds. Note recorded honestly: the selected scalar is NOT the interval midpoint "
            "(0.0055 m^2) — the approval selected 0.005.",
            "No RCS distribution (uniform/Gaussian/other) is assumed without separate approval.",
        ]))
    reg.register(_entry(
        "scanning.system_temperature", s.system_temperature if s.system_temperature is not None else 273.0,
        "K", "user_approved",
        reference=(
            "User approval, M8A-R1-P instruction (2026-11-26); paper symbol Ts "
            f"({_LU}; Eqs. (16)-(21), Table I — symbol only, no value)"
        ),
        rationale=(
            "USER-APPROVED system noise temperature T_sys = 273 K (positive, finite; validated "
            "in ScanningConfig). The paper reports the symbol Ts with no value; the approval "
            "supplies the research value and is recorded as such."
        ),
        notes=[
            "Boltzmann constant k_B is an SI-exact standard constant (see scanning.boltzmann_constant); "
            "the product k_B*T_sys (~3.77e-21 W/Hz) is trivially derivable when a noise-power model "
            "is ever approved — no radar equation is activated by this approval.",
        ]))
    reg.register(_entry(
        "scanning.wavelength",
        (s.wavelength if s.wavelength is not None
         else SPEED_OF_LIGHT_M_S / _freq),
        "m", "derived_quantity",
        reference=(
            "Derived: lambda = c/f with c = 299,792,458 m/s (SI 2019 exact) and f = 3.5 GHz "
            "(user-approved, M8A-R1-P). Paper symbol lambda "
            f"({_LU}; Eqs. (16)-(21), Table I — symbol only, no value)"
        ),
        rationale=(
            "DERIVED, not independently editable: the wavelength is computed from the "
            "user-approved carrier frequency and the SI-exact speed of light "
            "(ScanningConfig.derived_wavelength_m = c/f = 0.085654988 m at 3.5 GHz). An "
            "independently stored wavelength is accepted only when consistent with c/f "
            "(relative tolerance 1e-6) and rejected otherwise."
        ),
        notes=[
            "M8A-R1-P change: previously unresolved (paper symbol only); now resolved by "
            "derivation from the approved frequency. Not a hardware measurement.",
        ]))

    # ---- Standard constants ---------------------------------------------------
    reg.register(_entry(
        "scanning.boltzmann_constant", s.boltzmann_constant, "J/K", "standard_constant",
        reference="SI 2019 exact definition",
        rationale="Boltzmann constant k = 1.380649e-23 J/K; a standard physical constant, not a fitted parameter."))
    reg.register(_entry(
        "scanning.speed_of_light_m_s", SPEED_OF_LIGHT_M_S, "m/s", "standard_constant",
        reference="SI 2019 exact definition",
        rationale="Speed of light in vacuum c = 299,792,458 m/s; a standard physical constant (SI 2019 exact), used ONLY to derive the wavelength from the approved carrier frequency."))

    # ---- Initialization: paper-reported + flagged degenerate geometry --------
    reg.register(_entry(
        "tracking.initialization_policy", t.initialization_policy, None, "paper_lu_2024",
        reference=f"{_LU}; p. 2786 (x0 = 0 vector, P0 = I_4)",
        rationale="DEGENERATE GEOMETRY: the paper initializes the estimate at the origin, where the "
                  "range/azimuth measurement is singular (atan2(0, 0) undefined; measurement Jacobian "
                  "degenerate). 'paper_zero_identity' reproduces the paper and is retained as a "
                  "documented DIAGNOSTIC mode; it must never silently produce NaN/inf or an "
                  "artificial Jacobian (an update at the origin raises MeasurementGeometryError).",
        notes=["M3 review (instruction 3.3): the OPERATIONAL estimator uses the "
               "'measurement_driven' policy, initializing from the first supplied observation "
               "plus explicitly configured velocity prior assumptions; the true state is never "
               "accessible to initialization.",
               "No numerical initial-covariance values are attributed to the paper beyond x0 = 0, "
               "P0 = I_4."]))
    reg.register(_entry(
        "tracking.measurement_driven_initial_velocity", t.measurement_driven_initial_velocity,
        "(m/s, m/s)", "proposed_assumption",
        reference="M3 review instruction 9 (no paper value); superseded by the M8B methodology resolution",
        rationale=(
            "RESOLVED-BY-METHODOLOGY (M8B, 2026-11-26): the user approved the extended-Lu "
            "measurement-driven initialization (velocity derived from valid observations "
            "WITHOUT ground-truth access; see tracking.initialization_methodology), so no "
            "configured prior MEAN is required and this field stays None BY DESIGN — not a "
            "gap. Under the superseded M3-era path (a configured prior mean) synthetic "
            "experiments would have supplied labeled synthetic values."
        ),
        notes=[
            "Value stays None intentionally: the approved methodology derives velocity from "
            "observations; a configured prior mean is no longer part of the operational path.",
        ]))
    reg.register(_entry(
        "tracking.measurement_driven_initial_velocity_variance", _m8b.candidate_velocity_variance_m2_per_s2,
        "(m/s)^2", "paper_lu_extended_2026",
        reference=(
            f"{_LU_EXT} — the published candidate initial covariance P0 = diag(10000, 10000, "
            "100, 100) (velocity block 100 (m/s)^2 per axis; recorded facts of the extended "
            "version verified in earlier milestones; bibliographic identity web-verified "
            "2026-11-26). Selected by the M8B instruction as a literature-supported candidate."
        ),
        rationale=(
            "RESOLVED (M8B) as a LITERATURE-SUPPORTED CANDIDATE: velocity variance per axis "
            "= 100 (m/s)^2 (isotropic), from the published candidate initial covariance. The "
            "instruction explicitly requires NOT assuming the published empirical covariance "
            "transfers to our scenario — the consistency evaluation is recorded in "
            "tracking.measurement_driven_initial_covariance_candidate, and the operational "
            "policy's POSITION uncertainty remains derived from the first observation's "
            "covariance (conceptually separate, unchanged)."
        ),
        notes=[
            "State ordering verified: the repository's planar CV state is [x, y, vx, vy] "
            "(TrackingConfig.state_dimension description and radar/environment target-state "
            "implementation) — matching the published candidate's ordering assumption.",
            "The paper-reference TrackingConfig default stays None; the M8BParameterProfile "
            "applies 100.0.",
        ]))
    reg.register(_entry(
        "tracking.covariance_update_method", t.covariance_update_method, None, "proposed_assumption",
        reference=f"{_LU}; Eq. (13)",
        rationale="NUMERICAL STABILITY option: default 'paper_equation_13' applies Eq. (13) as "
                  "printed, P_{t|t} = (I - K_t H_t) P_{t|t-1}. 'joseph' uses the "
                  "form-preserving PSD update P = (I-KH) P (I-KH)^T + K R K^T, mathematically "
                  "equivalent for the exact Kalman gain; equivalence is tested under valid "
                  "numerical conditions.",
        notes=["Posterior covariances are symmetrized against floating-point drift; covariance "
               "eigenvalues are never clipped to conceal defects."]))
    reg.register(_entry(
        "tracking.initialization_methodology",
        "measurement_derived_finite_difference",
        None, "user_approved",
        reference=(
            f"{_LU_EXT} — the extended paper's documented initialization methodology (facts of "
            "the extended version verified in earlier milestones: initial velocity estimated "
            "from the last two valid measurements, which may be non-consecutive); selected by "
            "the M8B Final Parameter Resolution instruction (2026-11-26)."
        ),
        rationale=(
            "RESOLVED (M8B): measurement-driven initialization follows the extended Lu et al. "
            "methodology — target position and velocity are initialized from VALID OBSERVATIONS "
            "without accessing simulated ground truth (the truth-inaccessibility guarantee of "
            "the existing measurement-driven policy is preserved: the initializer's signature "
            "has no truth input). Position from the first observation (existing operational "
            "policy); velocity via the finite-difference estimator over the last two valid "
            "observations. This resolves the former DR-03 decision (the paper-aligned, "
            "measurement-driven option was selected)."
        ),
        notes=[
            "State ordering verified before implementation (instruction §2): the repository's "
            "planar CV state is [x, y, vx, vy] (TrackingConfig.state_dimension and the "
            "radar/environment target-state implementation) — matching the published "
            "candidate-covariance ordering.",
            "Wiring the estimator path for the finite-difference policy is part of M8B proper; "
            "this entry records the APPROVED METHODOLOGY (configuration layer).",
            "Initialization consistency validation (velocity variance vs finite-difference "
            "propagation of the observation noise) is recorded in "
            "tracking.measurement_driven_initial_covariance_candidate.",
        ]))
    reg.register(_entry(
        "tracking.measurement_driven_initial_covariance_candidate",
        {"position_variance_m2_per_axis": _m8b.candidate_position_variance_m2,
         "velocity_variance_m2s_per_axis": _m8b.candidate_velocity_variance_m2_per_s2},
        "mixed", "paper_lu_extended_2026",
        reference=(
            f"{_LU_EXT} — the published candidate initial covariance P0 = diag(10000, 10000, "
            "100, 100) for state ordering [x, y, vx, vy]. Selected by the M8B instruction as a "
            "candidate to EVALUATE, explicitly NOT auto-adopted."
        ),
        rationale=(
            "CANDIDATE (M8B): the published empirical initial covariance, recorded for "
            "evaluation. The instruction requires verifying initialization consistency "
            "(including the relationship between measurement-derived velocity and its "
            "covariance) and NOT assuming the published empirical covariance transfers to our "
            "scenario. Consistency evaluation (2026-11-26, this resolution): a finite-difference "
            "velocity estimate v = (p2 - p1)/Delta_t from two position measurements with "
            "per-axis variance sigma_p^2 has variance 2*sigma_p^2/Delta_t^2 per axis — with the "
            "PUBLISHED position variance (1e4 m^2) this matches the published velocity variance "
            "(100 (m/s)^2) only for Delta_t = sqrt(2*1e4/100) = 14.14 s, which is of the order "
            "of the 2.5 s revisit interval only within a factor of ~6 — i.e. the published "
            "pair is CONSISTENT AS AN EMPIRICAL CHOICE for their scenario's geometry and noise "
            "levels but NOT derivable as an identity; transfer to our scenario is therefore "
            "NOT assumed (as instructed). The operational policy keeps POSITION uncertainty "
            "derived from the first observation's covariance (self-consistent by construction), "
            "with the velocity variance supplied separately (100 (m/s)^2 candidate)."
        ),
        notes=[
            "The velocity-variance field (100 (m/s)^2) IS applied by the M8BParameterProfile "
            "(literature-supported candidate); the POSITION block of the published candidate "
            "is NOT applied (the operational policy derives position uncertainty from the "
            "observation) — recorded honestly as an evaluated-but-not-transferred candidate.",
            "Validation required before comparative use (decision DR-04, preserved): "
            "estimator-consistency battery (NEES) under the chosen initialization.",
        ]))

    # ---- Eq. (6): consolidated semantics (M3 review, instruction 3.2) --------
    reg.register(_entry(
        "tracking.measurement_variance_semantics",
        "sigma^2_{r|theta,t} = sigma^2_{r|theta,0} / SNR_t (reference variance divided by linear SNR)",
        None, "paper_lu_2024",
        reference=f"{_LU}; Eq. (6) and surrounding prose, p. 2787",
        rationale="Owner-reviewed reading of Eq. (6). Evidence: (a) the paper prose directly below "
                  "Eq. (6) states the variance DECREASES with longer dwell time or closer target "
                  "'according to equations (5) and (6)'; (b) SNR grows with dwell time and "
                  "proximity per Eq. (5); (c) standard radar behaviour. Only the inverse reading "
                  "satisfies all three.",
        notes=["EXTRACTION HISTORY (settled): an early plain-text PDF extraction juxtaposed "
               "sigma^2_{.,0} and SNR_t on one line, producing a transient multiplication "
               "reading that contradicted the same paper's prose. Re-inspection with "
               "layout-aware extraction and the M3/M4 reviews identified this as a PDF-"
               "EXTRACTION ARTIFACT, not an unresolved mathematical ambiguity; the division "
               "semantics is the accepted paper reading and inverse-SNR scaling is NOT "
               "classified as a proposed deviation.",
               "Implemented in radar_bo/radar/measurement_noise.py; requires the unresolved SNR0 "
               "(see tracking.reference_snr)."]))

    # ---- Benzaghta et al.: methodological settings ---------------------------
    reg.register(_entry(
        "optimization.kernel", o.kernel, None, "paper_benzaghta_2023",
        reference=_BENZ,
        rationale="Matern-5/2 kernel; our harness is a methodological adaptation, not an exact "
                  "reproduction of that paper's algorithm (README research foundations)."))
    reg.register(_entry(
        "optimization.acquisition_xi", 0.01, "dimensionless", "paper_benzaghta_2023",
        reference=_BENZ,
        rationale="Expected-improvement exploration parameter xi = 0.01 reported by Benzaghta et al. "
                  "NOT carried as a configuration field: the installed BoTorch "
                  "LogExpectedImprovement (verified at runtime) accepts NO exploration-offset "
                  "parameter, so the M5 engine uses conventional LogEI without xi. This entry "
                  "preserves the paper value in the provenance record only (methodological "
                  "adaptation); no no-effect configuration parameter is retained.",
        sensitivity=(0.0, 0.1)))
    reg.register(_entry(
        "optimization.num_acquisition_candidates", o.num_acquisition_candidates, "count",
        "paper_benzaghta_2023", reference=_BENZ,
        rationale="Acquisition candidate pool Nc = 500 per iteration."))
    reg.register(_entry(
        "optimization.search_mode", o.search_mode, None, "proposed_assumption",
        reference=_BENZ,
        rationale="'joint' is the default harness mode. Benzaghta et al. update one BS at a time "
                  "(block-wise); 'alternating' mirrors that scheme and 'coordinate' is experimental.",
        notes=["Adaptation, not reproduction: the paper's block-wise scheme is per-BS in their "
               "problem, not a generic harness mode."]))

    # ---- M8A-R1-P: cellular-scenario parameters from the UAV-corridor papers --
    # Stored SEPARATELY under the comm_scenario.* namespace: communications
    # domain, never substituted into the radar model (task section 6).
    # Conflicting values across papers are PRESERVED (never silently selected).
    reg.register(_entry(
        "comm_scenario.cellular_carrier_ghz", 2.0, "GHz", "paper_benzaghta_2023",
        reference=f"{_BENZ}; Table I (PDF p. 2, printed p. 4553), '10 MHz in the 2 GHz band'",
        rationale="Cellular carrier frequency of the Benzaghta UAV-corridor BO scenario.",
        notes=[_COMM_DOMAIN_NOTE,
               "DIFFERENT domain and band from the user-approved 3.5 GHz radar carrier frequency "
               "(scanning.carrier_frequency_hz): neither evidence against nor a substitute."]))
    reg.register(_entry(
        "comm_scenario.cellular_bandwidth_mhz", 10.0, "MHz", "paper_benzaghta_2023",
        reference=f"{_BENZ}; Table I (PDF p. 2, printed p. 4553)",
        rationale="Cellular operating bandwidth of the Benzaghta scenario.", notes=[_COMM_DOMAIN_NOTE]))
    reg.register(_entry(
        "comm_scenario.bs_max_power_dbm", 46.0, "dBm", "paper_benzaghta_2023",
        reference=f"{_BENZ}; Table I (PDF p. 2, printed p. 4553), 'BS max power 46 dBm [27]'",
        rationale="Cellular BS maximum transmit power in the Benzaghta scenario.",
        notes=[_COMM_DOMAIN_NOTE,
               "ALTERNATIVE SYSTEM CONFIGURATION (not a scientific contradiction): Karimi-Bidhendi "
               "et al. specify 43 dBm in both their papers "
               "(comm_scenario_k23.bs_tx_power_and_gain, comm_scenario_k25.bs_tx_power_and_gain); "
               "the papers describe different deployment scenarios/equipment assumptions. All "
               "alternatives are preserved with their sources; no selection is made."]))
    reg.register(_entry(
        "comm_scenario.bs_antenna_max_gain_dbi", 8.0, "dBi", "paper_benzaghta_2023",
        reference=f"{_BENZ}; Table I (PDF p. 2, printed p. 4553), 'max. gain: 8 dBi'",
        rationale="Cellular BS antenna maximum boresight gain in the Benzaghta scenario.",
        notes=[_COMM_DOMAIN_NOTE,
               "ALTERNATIVE SYSTEM CONFIGURATION (not a scientific contradiction): Karimi-Bidhendi "
               "et al. specify A_max = 14 dBi in both their papers. All alternatives are preserved "
               "with their sources; no selection is made."]))
    reg.register(_entry(
        "comm_scenario.bs_hpbw_deg", {"vertical": 10.0, "horizontal": 65.0}, "deg",
        "paper_benzaghta_2023",
        reference=f"{_BENZ}; Table I (PDF p. 2, printed p. 4553), 'Vert./Horiz. HPBW: 10 deg / 65 deg'",
        rationale="Cellular BS antenna half-power beamwidths (consistent across all three "
                  "available UAV-corridor papers).", notes=[_COMM_DOMAIN_NOTE]))
    reg.register(_entry(
        "comm_scenario.deployment_geometry",
        {"isd_m": 500.0, "bs_height_m": 25.0, "sectors_per_site": 3.0, "n_sites": 19.0, "n_bss": 57.0},
        "mixed", "paper_benzaghta_2023",
        reference=(f"{_BENZ}; Table I (PDF p. 2, printed p. 4553) — hexagonal grid ISD 500 m, three "
                   "sectors per site, BS at 25 m, wrap-around; consistent with "
                   f"{_KARIMI23} Table I (printed p. 2665) and {_KARIMI25} Table I (printed p. 4393)"),
        rationale="Cellular deployment geometry shared by the available UAV-corridor papers "
                  "(19 sites, 57 BSs). May inform future scenario selection.",
        notes=[_COMM_DOMAIN_NOTE]))
    reg.register(_entry(
        "comm_scenario.user_distribution",
        {"gue_per_sector": 15.0, "gue_height_m": 1.5, "uav_per_corridor": 50.0,
         "n_corridors": 4.0, "corridor_heights_m_1": 150.0, "corridor_heights_m_2": 120.0,
         "corridor_heights_m_3": 120.0, "corridor_heights_m_4": 150.0},
        "mixed", "paper_benzaghta_2023",
        reference=f"{_BENZ}; Table I (PDF p. 2, printed p. 4553)",
        rationale="GUE distribution (15 per sector at 1.5 m) and UAV distribution (uniform in "
                  "four aerial corridors at heights 150/120/120/150 m, 50 UAVs per corridor).",
        notes=[_COMM_DOMAIN_NOTE,
               "Corridor heights are CONSISTENT with Karimi-Bidhendi 2023 Table I; corridor "
               "x-extents DIFFER between the papers (Benzaghta strips at +/-610-650 m within "
               "+/-780 m; Karimi-2023 strips at +/-80-120 m and +/-280-320 m within +/-400 m; "
               "Karimi-2025 strips at +/-730-770 m within +/-1000 m) — preserved as distinct "
               "per-paper scenario definitions, never merged."]))
    reg.register(_entry(
        "comm_scenario.channel_and_association",
        {"thermal_noise_density_dbm_per_hz": -174.0, "noise_figure_db": 9.0, "ue_antenna_gain_dbi": 0.0},
        "mixed", "paper_benzaghta_2023",
        reference=(f"{_BENZ}; Table I (PDF p. 2, printed p. 4553) — RSS-based association, omni "
                   "0 dBi user antenna, Urban Macro large-scale fading, Rayleigh (GUEs) / pure "
                   "LoS (UAVs), -174 dBm/Hz + 9 dB NF"),
        rationale="Cellular channel model, association rule and receiver noise parameters.",
        notes=[_COMM_DOMAIN_NOTE,
               "Noise figure/density are CELLULAR receiver parameters — must not be substituted "
               "into the radar noise model (radar uses k_B * T_sys with the user-approved 273 K)."]))
    reg.register(_entry(
        "comm_scenario.bo_action_ranges",
        {"tilt_min_deg": -90.0, "tilt_max_deg": 90.0, "power_min_dbm": 6.0, "power_max_dbm": 46.0,
         "initial_tilt_deg": 0.0, "initial_power_dbm": 46.0},
        "mixed", "paper_benzaghta_2023",
        reference=f"{_BENZ}; Section III-B (PDF p. 3, printed p. 4554)",
        rationale="BO decision-variable ranges of the Benzaghta scenario: tilts drawn in "
                  "[-90, 90] deg and powers in [6, 46] dBm for the initial dataset; prior mean "
                  "theta_0 = 0 deg, p_0 = 46 dBm.",
        notes=[_COMM_DOMAIN_NOTE]))
    reg.register(_entry(
        "comm_scenario_k23.bs_tx_power_and_gain",
        {"bs_tx_power_dbm": 43.0, "antenna_max_gain_dbi": 14.0},
        "mixed", "paper_karimi_2023",
        reference=f"{_KARIMI23}; Table I (PDF p. 4, printed p. 2665), 'Amax, rho_i: 14 dBi, 43 dBm'",
        rationale="Cellular BS transmit power (43 dBm) and maximum boresight antenna gain "
                  "(14 dBi) of the ICC 2023 UAV-corridor analysis case study.",
        notes=[_COMM_DOMAIN_NOTE,
               "ALTERNATIVE SYSTEM CONFIGURATION vs Benzaghta (46 dBm / 8 dBi): the papers "
               "describe different deployment scenarios/equipment assumptions; all alternatives "
               "are recorded with their sources; no selection is made."]))
    reg.register(_entry(
        "comm_scenario_k23.pathloss_model",
        {"a_q_uav_los_db": 34.02, "a_q_gue_db": 38.42, "b_q_uav": 22.0, "b_q_gue": 30.0},
        "mixed", "paper_karimi_2023",
        reference=(f"{_KARIMI23}; Section IV-B / Eqs. (18)-(19) (PDF pp. 4-5, printed pp. 2665-2666) — "
                   "3GPP UMa at 2 GHz carrier, LoS condition"),
        rationale="3GPP pathloss parameters: a_q = 34.02 dB (UAV corridors) / 38.42 dB (ground); "
                  "b_q = 22 (pathloss exponent 2.2) / 30 (exponent 3.0).",
        notes=[_COMM_DOMAIN_NOTE]))
    reg.register(_entry(
        "comm_scenario_k23.case_study_geometry",
        {"corridor_heights_m_1": 150.0, "corridor_heights_m_2": 120.0, "corridor_heights_m_3": 120.0,
         "corridor_heights_m_4": 150.0, "ground_extent_m": 750.0, "ground_height_m": 1.5},
        "mixed", "paper_karimi_2023",
        reference=(f"{_KARIMI23}; Section IV-A / Table I (PDF p. 4, printed p. 2665) — four vertical "
                   "corridor strips [-320,-280]x[-400,400], [-120,-80]x[-400,400], [80,120]x[-400,400], "
                   "[280,320]x[-400,400]; ground users uniform on [-750,750]^2"),
        rationale="Case-study geometry of the ICC 2023 corridor analysis (deployment geometry may "
                  "inform future scenario selection).",
        notes=[_COMM_DOMAIN_NOTE,
               "Optimizer settings of that paper (initial tilts 0 deg, random initial partition, "
               "learning rate 0.005, kappa 0.999, eps thresholds 1e-8/1e-9) are algorithm-internal "
               "settings of THEIR method, not parameters of our framework."]))
    reg.register(_entry(
        "comm_scenario_k25.bs_tx_power_and_gain",
        {"bs_tx_power_dbm": 43.0, "antenna_max_gain_dbi": 14.0},
        "mixed", "paper_karimi_2025",
        reference=f"{_KARIMI25}; Table I (PDF p. 5, printed p. 4393), 'Amax and P: 14 dBi and 43 dBm'",
        rationale="Cellular BS transmit power and antenna gain of the ICC 2025 capacity/coverage "
                  "optimization case study (consistent with Karimi-2023, conflicting with Benzaghta "
                  "46 dBm / 8 dBi — all preserved).",
        notes=[_COMM_DOMAIN_NOTE]))
    reg.register(_entry(
        "comm_scenario_k25.gue_density_mixture",
        {"mixture_components": 4.0, "pi_1": 0.35, "mu_1_x_m": -375.0, "mu_1_y_m": -225.0, "Sigma_1_m2": 50000.0,
         "pi_2": 0.25, "mu_2_x_m": 150.0, "mu_2_y_m": 375.0, "Sigma_2_m2": 42000.0,
         "pi_3": 0.25, "mu_3_x_m": 375.0, "mu_3_y_m": -375.0, "Sigma_3_m2": 32000.0,
         "pi_4": 0.15, "mu_4_x_m": -300.0, "mu_4_y_m": 300.0, "Sigma_4_m2": 38000.0,
         "mixing_ratio_r_1": 0.5, "mixing_ratio_r_2": 1.0},
        "mixed", "paper_karimi_2025",
        reference=(f"{_KARIMI25}; Table I, lambda_G(q) row (PDF p. 5, printed p. 4393) — "
                   "Gaussian mixture over Q_G: sum_i pi_i N(mu_i, Sigma_i)"),
        rationale=(
            "GUE spatial density of the ICC 2025 case study, VERIFIED VISUALLY from a 450-dpi "
            "render of the printed table (evidence: notes/paper_extracts/capacity2025_table1_"
            "mixture_zoom.png) — the earlier text extraction was malformed (minus signs "
            "collapsed) and was NOT relied upon. Components: pi_1=0.35, mu_1=[-375,-225], "
            "Sigma_1=5e4*I; pi_2=0.25, mu_2=[150,375], Sigma_2=4.2e4*I; pi_3=0.25, mu_3=[375,-375], "
            "Sigma_3=3.2e4*I; pi_4=0.15, mu_4=[-300,300], Sigma_4=3.8e4*I (covariances isotropic, "
            "units m^2). User density lambda(q) = r*lambda_G + (1-r)*lambda_U with r = 0.5 or 1. "
            "Weights sum to 1.0 (checked)."
        ),
        notes=[_COMM_DOMAIN_NOTE,
               "Exact mixture parameters were documented ONLY after visual verification of the "
               "printed table (M8A-R1-P final corrections §7); the malformed text extraction is "
               "preserved nowhere as evidence."]))
    reg.register(_entry(
        "comm_scenario_k25.case_study_geometry",
        {"corridor_height_low_m": 105.0, "corridor_height_high_m": 120.0,
         "corridor_height_alt_low_m": 135.0, "corridor_height_alt_high_m": 150.0,
         "ground_extent_m": 750.0, "ground_height_m": 1.5, "mixing_ratio_r_1": 0.5,
         "mixing_ratio_r_2": 1.0},
        "mixed", "paper_karimi_2025",
        reference=(f"{_KARIMI25}; Table I / Section IV-A (PDF p. 5, printed p. 4393) — four 3D corridors "
                   "(40 m wide strips within +/-1000 m extent; heights [135,150] m for two corridors, "
                   "[105,120] m for the other two); GUEs on [-750,750]^2 at 1.5 m"),
        rationale="Case-study geometry of the ICC 2025 deployment-optimization paper.",
        notes=[_COMM_DOMAIN_NOTE,
               "GUE density is a 4-component GAUSSIAN mixture — exact parameters now VERIFIED "
               "VISUALLY and recorded in comm_scenario_k25.gue_density_mixture (M8A-R1-P final "
               "corrections).",
               "Pathloss parameters identical to Karimi-2023 (34.02/38.42 dB, exponents 2.2/3.0, "
               "UMa-AV LoS / UMa NLoS at 2 GHz); fixed sites S = {1,8,10,12,14,16,18} with "
               "reference bearing 30 deg."]))

    # ---- M8A-R1-P acceptance round: the repository owner's own paper ---------
    # (final_updated_paper.pdf, now available and directly verified; §5-§6 of
    # the acceptance instruction). Communications domain, stored SEPARATELY.
    reg.register(_entry(
        "comm_scenario_rawat2026.cellular_scenario",
        {"carrier_ghz_fr1": 3.5, "channel_bandwidth_mhz": 100.0, "subcarrier_spacing_khz": 30.0,
         "n_sites": 19.0, "sectors_per_bs": 3.0, "sector_azimuths_deg_1": 0.0,
         "sector_azimuths_deg_2": 120.0, "sector_azimuths_deg_3": 240.0, "isd_m": 500.0,
         "bs_antenna_max_gain_dbi": 14.0, "antenna_hpbw_vertical_deg": 10.0,
         "antenna_hpbw_horizontal_deg": 65.0, "bs_tx_power_dbm": 43.0,
         "gue_per_bs": 50.0,
         "n_corridors": 2.0, "corridor_1_altitude_m": 150.0, "corridor_2_altitude_m": 120.0,
         "corridor_1_uavs": 5.0, "corridor_2_uavs": 10.0},
        "mixed", "paper_rawat_2026",
        reference=(
            f"{_RAWAT26}; Section II (system model, PDF pp. 2-3) and Section IV 'Setup and "
            f"Scenario' + Figure 2 caption (PDF p. 5); file {_RAWAT26_PDF}"
        ),
        rationale=(
            "Cellular scenario of the repository owner's own UAV-corridor paper, verified "
            "directly in the PDF (M8A-R1-P acceptance round, §5): 5G NR FR1 carrier at 3.5 GHz, "
            "100 MHz channel bandwidth, 30 kHz subcarrier spacing; 19-site deployment, ISD "
            "500 m, three sectors per BS at 0/120/240 deg; BS antenna 14 dBi max gain with "
            "10 deg (vertical) / 65 deg (horizontal) HPBW; BS transmit power 43 dBm distributed "
            "uniformly across PRBs; omnidirectional UE antennas; 50 GUEs per BS; two UAV "
            "corridors at 150 m and 120 m altitude with 5 and 10 UAVs; small-scale fading: "
            "Rayleigh for GUE links (h ~ CN(0, 1)) and pure LoS propagation for UAV links "
            "(|h|^2 = 1); large-scale power gains incorporate path loss, lognormal shadowing, "
            "and antenna gain (Section II, PDF p. 2)."
        ),
        notes=[_COMM_DOMAIN_NOTE,
               "The paper's 3.5 GHz FR1 cellular carrier SUPPORTS the user-approved radar "
               "carrier frequency (scanning.carrier_frequency_hz); the approval remains the "
               "active provenance — the paper is supporting evidence, not the source of the "
               "approval, and nothing from it enters the radar model.",
               "Equipment specifications overlap with Karimi-2023/2025 (14 dBi, 43 dBm, "
               "10/65 deg HPBW, ISD 500 m) and differ from Benzaghta (46 dBm, 8 dBi) — "
               "documented as ALTERNATIVE SYSTEM CONFIGURATIONS across the five references."]))
    reg.register(_entry(
        "comm_scenario_rawat2026.resource_allocation_settings",
        {"prb_budget_per_bs": 275.0, "gue_delay_bound_ms": 50.0, "min_uav_rate_mbps": 10.0,
         "step_size_eta": 0.02, "barrier_coefficient": 10.0},
        "mixed", "paper_rawat_2026",
        reference=(
            f"{_RAWAT26}; Section IV 'Setup and Scenario' (PDF p. 5) and Sections II-III "
            f"(PDF pp. 2-4); file {_RAWAT26_PDF}"
        ),
        rationale=(
            "Resource-allocation experimental settings of the paper: per-BS PRB budget "
            "Nb = 275 (100 MHz / 30 kHz SCS); GUE mean-delay bound D_cell = 50 ms (M/G/1 "
            "queuing model); minimum UAV corridor rate 10 Mbps; projected-gradient step size "
            "eta = 0.02 (the step size of the tilt-optimization ascent, NOT a priority "
            "weight — corrected in the acceptance-errata round); barrier coefficient 10; "
            "PRB allocation by water-filling when feasible and by the weighted "
            "Talmud (bankruptcy) rule under scarcity; antenna tilts adapted by projected "
            "gradient ascent."
        ),
        notes=[
            "Allocation regimes: water-filling (feasible regime) / weighted Talmud rule (PRB "
            "scarcity); queuing model: M/G/1 per-BS GUE aggregation.",
            _COMM_DOMAIN_NOTE,
               "These are the paper's OWN method settings (techno-economic PRB allocation); "
               "they describe a DIFFERENT optimization problem from this repository's BO "
               "framework and are recorded as literature context only."]))

    # ---- M8A-R1-P: reference-document integration record ----------------------
    reg.register(_entry(
        "experiment.m8a_r1p_reference_integration",
        {"available_pdfs": 5.0, "unavailable_pdfs": 0.0, "comm_scenario_entries": 16.0},
        "count", "proposed_assumption",
        reference="M8A-R1-P instruction (2026-11-26); workspace inventory + SHA-256 checksums",
        rationale=(
            "Reference-document review for M8A-R1-P. AVAILABLE in the workspace (all tracked at "
            "commit 9eaf98a or earlier): "
            "[1] Analysis_of_UAV_Corridors_in_Cellular_Networks.pdf sha256=ad8fe8b1df94b2702cc9d1a8236df99fb0a4076c0d98b64020ca88691eabdfc2 "
            "(Karimi-Bidhendi/Geraci/Jafarkhani, IEEE ICC 2023, DOI 10.1109/ICC45041.2023.10279606, 6 PDF pages = printed pp. 2662-2667, download stamp IIT Jodhpur 2026-05-14); "
            "[2] Designing_Cellular_Networks_for_UAV_Corridors_via_Bayesian_Optimization.pdf sha256=12d157f3828f2d4a85394a3ae3a8da219e76fa2f0787e4cabcacb7c306283843 "
            "(Benzaghta et al., IEEE GLOBECOM 2023, DOI 10.1109/GLOBECOM54140.2023.10437768, 6 PDF pages = printed pp. 4552-4557, stamp 2026-05-26); "
            "[3] Capacity_and_Coverage_Optimization_of_Cellular_Network_Deployments_for_UAV_Corridors.pdf sha256=93feb159308b4f3532e7caba512a36bdeb0fa5916debba1ec2390ebf3e7d0edd "
            "(Karimi-Bidhendi/Geraci/Jafarkhani, IEEE ICC 2025, DOI 10.1109/ICC52391.2025.11161665, 6 PDF pages = printed pp. 4389-4394, stamp 2026-06-01); "
            "[4] Learning-Based_Cognitive_Radar_Resource_Management_for_Scanning_and_Multi-Target_Tracking.pdf sha256=53115bd8ba64791bfacd29cc85c7db3935548278b3bc115c7d3b8f369df4cfcd "
            "(Lu et al., IEEE ICC 2024, DOI 10.1109/ICC51166.2024.10622225, 6 PDF pages = printed pp. 2785-2790, stamp 2026-10-10); "
            "[5] final_updated_paper.pdf sha256=2999d6c9546ad2c234cc69776cb7329bedbfd7183fd67cb5410cb5a48dbcb1f9 "
            "(M8A-R1-P ACCEPTANCE ROUND: previously unavailable, NOW present and directly verified — T. S. Rawat & P. K. Bishoyi, "
            "'Coexistence-Aware Antenna Tilt and Resource Allocation for Cellular-Connected UAV Corridors', accepted for publication in the IEEE ANTS 2026 "
            "Conference (WS-08); arXiv preprint arXiv:submit/8329051 [cs.NI], 4 Nov 2026; 6 PDF pages, no printed page numbers (preprint layout); DOI not yet "
            "available (publication pending) — reported as a limitation, not invented). All FIVE requested documents are available; parameters extracted from [5] "
            "are recorded under comm_scenario_rawat2026.* (communications domain; the 3.5 GHz FR1 cellular carrier SUPPORTS the user-approved radar frequency, "
            "whose active provenance remains the user approval). "
            "HISTORICAL NOTE (preserved, labeled): at the original M8A-R1-P implementation and the final-corrections pass this document was "
            "reported explicitly; its content could NOT be reviewed and NO parameter or citation "
            "from it is recorded (the user's statement that it supports the approved 3.5 GHz "
            "frequency is preserved as an approval note, not as verified source evidence)."
        ),
        notes=[
            "Extracted fulltexts: notes/paper_extracts/{analysis_uav_corridors,benzaghta2023_globecom,"
            "capacity_coverage_uav_corridors,lu2024_icc}_fulltext.txt (pymupdf 2.2 installed to "
            "/tmp/pdftools, outside the project venv and lock; extraction tooling only).",
            "Communications-domain parameters are stored under comm_scenario.* and are NEVER "
            "substituted into the radar model (task section 6); the Lu et al. ICC 2024 paper "
            "remains authoritative for its radar equations.",
            "M8A-R1-P FINAL CORRECTIONS: differences in literature-reported equipment "
            "specifications are documented as ALTERNATIVE SYSTEM CONFIGURATIONS (not scientific "
            "contradictions); the Capacity2025 GUE Gaussian-mixture parameters were verified "
            "VISUALLY (450-dpi render) before being recorded.",
            "M8A-R1-P ACCEPTANCE ROUND: final_updated_paper.pdf is NOW AVAILABLE and verified "
            "(see rationale) — the earlier 'remains UNAVAILABLE' statement is superseded and "
            "preserved above as a historical, clearly labeled record. Full-text extraction: "
            "notes/paper_extracts/final_updated_paper_fulltext.txt.",
            "Conflicting cellular values (BS power 46 vs 43 dBm; antenna gain 8 vs 14 dBi) are "
            "PRESERVED with their sources; no selection was made.",
        ]))

    # ---- M4: scanning metric, remaining time, aggregation design -------------
    reg.register(_entry(
        "scanning.area_ratio_metric", "Gamma = S_max / S_0 (uncapped)", None, "paper_lu_2024",
        reference=f"{_LU}; Eq. (21)",
        rationale="Eq. (21) implemented as a pure metric accepting a modeled detectable area and a "
                  "strictly positive reference area; the ratio is NOT capped at one. Physical "
                  "scanning calculations (Eqs. (16)-(20)) are NOT implemented: their parameters are "
                  "unspecified (Table I).",
        notes=["The paper's S0 remains unresolved (scanning.reference_area); the metric raises a "
               "parameter-resolution error rather than substituting a default."]))
    reg.register(_entry(
        "resource.remaining_scanning_time_convention",
        "tau_s = T0 * max(0, 1 - sum(tau)/T0)", "s", "paper_lu_2024",
        reference=f"{_LU}; Eq. (24)",
        rationale="Paper's own nonnegative remaining-time convention implemented verbatim in the "
                  "resource accountant. The RAW time deficit is recorded alongside so an over-budget "
                  "allocation is never silently made valid by the clipping; feasibility is judged "
                  "separately by the constraint manager.",
        notes=["M4: an allocation violating the proposed hard per-slot budget is reported infeasible; "
               "the Eq. (24) clipping does not rescue it."]))
    reg.register(_entry(
        "objective.eq23_aggregation",
        "U = -sum_n w_n c^n_t + beta * Gamma(tau_s)", None, "paper_lu_2024",
        reference=f"{_LU}; Eq. (23)",
        rationale="Aggregation structure implemented by the objective evaluator over explicit "
                  "component interfaces (tracking-cost provider, scanning-performance model). No GP "
                  "training, acquisition optimization or BO candidate generation inside the evaluator.",
        notes=["Single-slot objective; the paper's long-term discounted CMDP objective remains a "
               "recorded deviation (README section 14)."]))
    reg.register(_entry(
        "resource.task_utility_weight_set", _m8b.task_utility_weight_set, "dimensionless", "paper_lu_2024",
        reference=(
            f"{_LU}; Section VI (Numerical Results) — the TRAINING weight set ('the weights w^n_t "
            "assigned for tracking the targets are selected from the set {1, 3, 5}'; PDF-verified "
            "in M8A-R1). Selected by the M8B instruction (2026-11-26) as the literature-supported "
            "synthetic baseline."
        ),
        rationale=(
            "RESOLVED (M8B): non-uniform target weights approved; the baseline SET is the "
            "paper's own training weight set {1, 3, 5}. UNIFORM weights are RETIRED as the "
            "primary proposed configuration. Individual target priorities carry NO invented "
            "operational priority semantics (instruction §3); the paper's TESTING weight rules "
            "(Eqs. (31)-(32)) remain recorded facts, NOT adopted (they belong to the paper's "
            "test conditions)."
        ),
        notes=[
            "Per-task concrete lists are built from this set under the documented assignment "
            "policy (resource.task_utility_assignment_policy) at scenario composition; "
            "comparisons must use identical weights under identical scenario conditions "
            "(instruction §3), and the concrete assignment must be recorded in run metadata.",
            "This resolves the former DR-02 decision as a literature-supported synthetic "
            "baseline (the uniform default remains only a labeled software fallback).",
        ]))
    reg.register(_entry(
        "resource.task_utility_assignment_policy", "seeded_random_draw_from_set", None, "proposed_assumption",
        reference=(
            "M8B Final Parameter Resolution instruction (2026-11-26) §3: 'Document the "
            "weight-assignment methodology separately. Individual target priorities must have a "
            "justified assignment policy, and comparisons must use identical weights under "
            "identical scenario conditions. Do not invent operational target-priority rules "
            "without supporting evidence.' — the instruction REQUIRES a documented, justified "
            "policy; this specific policy is OUR formalization fulfilling that requirement "
            "(audit reclassification 2026-11-26: an agent-generated methodological choice is "
            "NOT itself a user approval)."
        ),
        rationale=(
            "PROPOSED METHODOLOGICAL CHOICE (M8B round): 'seeded_random_draw_from_set' — each "
            "target's weight is drawn from the approved set with a FIXED scenario seed, "
            "recorded in run metadata. Justification: this reproduces the paper's own TRAINING "
            "methodology ('weights ... are selected from the set {1, 3, 5}'), so no operational "
            "priority rule is invented; the fixed recorded seed makes comparisons reproducible "
            "and guarantees identical weights under identical scenario conditions. "
            "Alternatives implemented as switchable config options (never silently selected): "
            "'cycled_from_set' (deterministic w_n = set[(n-1) mod len(set)]) and "
            "'scenario_explicit' (a scenario definition supplies the vector, recorded). "
            "Pending explicit user confirmation of the specific policy."
        ),
        notes=[
            "No target-priority SEMANTICS are claimed: the weights are a synthetic baseline "
            "for the weighted tracking aggregate, not operational priorities.",
        ]))
    reg.register(_entry(
        "resource.task_utility_weights", r.task_utility_weights, "dimensionless", "proposed_assumption",
        reference=f"{_LU}; Eq. (23) weights w_n",
        rationale=(
            "Per-task weights of the weighted tracking aggregate. RESOLVED AS POLICY (M8B): the "
            "non-uniform baseline is resource.task_utility_weight_set = {1, 3, 5} applied "
            "through resource.task_utility_assignment_policy; this per-task field stays None "
            "until a scenario fixes the task count N and the composition builds the concrete "
            "assignment (recorded per run). The former uniform default (None = uniform) is "
            "RETIRED as the primary proposed configuration; it remains only a labeled software "
            "fallback. When supplied, weights must be finite, non-negative and match the task "
            "count."
        ),
        notes=[
            "Value None by DESIGN (scenario-dependent composition), not an open scientific "
            "decision: the SET and the POLICY are resolved (M8B).",
        ]))

    # ---- M4: synthetic testing components (clearly labeled) -------------------
    reg.register(_entry(
        "scanning.synthetic_linear_scanning_model",
        {"area_rate_m2_per_s": 2000.0, "reference_area_m2": 4000.0},
        "m^2/s, m^2", "experimental_setting",
        rationale="SYNTHETIC scanning response S_det(tau_s) = k_synth * tau_s with gamma = S_det / "
                  "S0_synth, for software integration tests ONLY. Constants are synthetic testing "
                  "values, not radar physics; outputs must never be presented as validated coverage, "
                  "detectable range or detection probability.",
        notes=["Deterministic; documented numerical domain tau_s >= 0 finite; invalid inputs rejected."]))
    reg.register(_entry(
        "objective.randomness_policy", "common_random_numbers", None, "proposed_assumption",
        rationale="Candidate evaluations rebuild the NumPy generator from the snapshot's CAPTURED "
                  "state, so all candidates see identical random realizations and evaluation order "
                  "cannot change outcomes. An independent-realizations policy would draw fresh "
                  "entropy per evaluation; CRN is the documented M4 default and is recorded in "
                  "every evaluation result."))

    # ---- M4: software design decisions ---------------------------------------
    reg.register(_entry(
        "allocation.discrete_membership_policy", "exact_match_no_snapping", None, "proposed_assumption",
        rationale="Flat-vector dwell values must match the configured action set EXACTLY "
                  "(tolerance 1e-12); near-members are rejected with the nearest member reported "
                  "for diagnosis. No snapping, rounding, clipping or repair (M4 instruction 9)."))
    reg.register(_entry(
        "objective.snapshot_truth_exclusion", "frozen_snapshot_is_estimator_facing", None, "proposed_assumption",
        rationale="The frozen snapshot carries posterior means/covariances, time, task ids and the "
                  "captured generator state; TRUE simulated states are deliberately NOT copied into "
                  "snapshots, so candidate-evaluation components cannot receive ground truth through "
                  "the snapshot interface. Truth stays in the authoritative SimulationState.",
        notes=["Snapshot integrity is content-hashed (sha256) and re-verified after every evaluation."]))
    reg.register(_entry(
        "objective.tracking_provider_m4_scope",
        "snapshot_diagnostic_eq14 (allocation-independent)", None, "proposed_assumption",
        rationale="M4 tracking-cost retrieval uses the paper's Eq. (14) on the snapshot's CURRENT "
                  "posteriors - allocation-independent by design. A candidate's effect on FUTURE "
                  "tracking requires simulation advancement (M5+); a synthetic allocation-dependent "
                  "provider exists for aggregation testing only (clearly labeled synthetic)."))

    # ---- M5: generic BO engine design decisions (application-free) -----------
    reg.register(_entry(
        "bo.problem_interface.scope", "application_free", None, "proposed_assumption",
        rationale="The generic problem interface (dimension, variable names/types/bounds, discrete "
                  "values, instantaneous feasibility, scalar objective, direction, noise declaration, "
                  "evaluation ids) imports NOTHING from the radar/environment/simulation layers "
                  "(enforced by test_layer_separation). Evaluation ids have the format "
                  "'{problem_id}_eval_{counter:05d}_{uuid8}'."))
    reg.register(_entry(
        "bo.benchmarks.a_b_c.origin", "synthetic_self_defined_for_verification", None, "proposed_assumption",
        rationale="Benchmarks A/B/C are synthetic problems defined in M5 to VERIFY the generic BO "
                  "engine (analytic/enumeration-checkable optima). They are NOT taken from "
                  "Benzaghta et al. or Lu et al.; the M4 diagnostic tracking provider is NOT used "
                  "as a BO benchmark (M5 instruction 5)."))
    reg.register(_entry(
        "bo.benchmark_a.reference", {"f_star": 10.0, "u_star": 3.5, "v_star": 7.2}, "dimensionless",
        "proposed_assumption",
        rationale="Synthetic continuous quadratic benchmark A: f(u,v) = 10 - (u-3.5)^2 - (v-7.2)^2 "
                  "on [-10,10]^2, maximize. Analytic exact reference derived independently "
                  "(vertex of the concave quadratic); verified by tests with math.isclose.",
        notes=["verification_method = analytic_exact; used as the BO gap reference in the M5 "
               "validation experiment."]))
    reg.register(_entry(
        "bo.benchmark_b.reference", {"f_star": 11.0, "d_star": 2.0, "x_star": 2.0}, "dimensionless",
        "proposed_assumption",
        rationale="Synthetic constrained mixed-variable benchmark B: discrete d in {0.5,1.0,1.5,2.0}, "
                  "continuous x in [0,10], constraint x + 3d <= 8, objective f = 4d + x^2/4 "
                  "(maximize). Enumeration over the 4 discrete values with the analytic clamped "
                  "inner optimum (x* = min(10, 8 - 3d)) gives per-d optima 3.0/6.0/9.0/11.0; "
                  "f* = 11.0 at (d=2.0, x=2.0).",
        notes=["verification_method = enumeration_exact (per-d values independently derived)."]))
    reg.register(_entry(
        "bo.benchmark_c.reference", "numerical_approximate (computed by the reference solver at run time)", None,
        "proposed_assumption",
        rationale="Synthetic multimodal benchmark C on [-2.5,2.5]^2 (sum of Gaussian bumps). NO "
                  "analytic optimum is claimed: the reference is computed numerically (differential "
                  "evolution plus a dense grid scan) by an independent solver and recorded with the "
                  "result; it may be exceeded by BO because it is approximate.",
        notes=["verification_method = numerical_approximate; the reference VALUE is never assumed, "
               "only computed and recorded."]))
    reg.register(_entry(
        "bo.duplicate_tolerance", 1e-9, "dimensionless", "proposed_assumption",
        rationale="Exact-match tolerance for duplicate-configuration detection (dataset insert and "
                  "pool generation). Deterministic problems never re-evaluate a known configuration; "
                  "noisy problems may repeat deliberately (allow_duplicates). Duplicates are never "
                  "silently merged."))
    reg.register(_entry(
        "bo.feasibility_tolerance", 1e-9, "dimensionless", "proposed_assumption",
        rationale="Numerical tolerance of the instantaneous constraint check in the generic problem "
                  "interface. Synthetic problems define their OWN explicit constraints (M4 review "
                  "3.1: per-action feasibility is distinct from discounted-budget feasibility)."))
    reg.register(_entry(
        "bo.consecutive_failure_cap", 3.0, "count", "proposed_assumption",
        rationale="Maximum consecutive objective/GP-fitting failures before the loop stops "
                  "(prevents unlimited failure loops; failures consume budget by documented policy)."))
    reg.register(_entry(
        "bo.initial_design_sampling", "seeded_uniform_feasible_random", None, "experimental_setting",
        rationale="The initial design is seeded uniform random sampling over the feasible region "
                  "(provisional size 30, README BOConfig experimental). Deliberately NOT Latin "
                  "hypercube or Sobol (explicit M5 instruction: initial design is random sampling, "
                  "distinct from the acquisition search)."))
    reg.register(_entry(
        "bo.refit_policy", "fresh_refit_per_observation", None, "experimental_setting",
        rationale="M5 initial GP-fitting policy: a fresh fit_gpytorch_mll refit after each successful "
                  "new observation (no warm-start; warm-starting would be a different, explicitly "
                  "identified and tested strategy)."))
    reg.register(_entry(
        "bo.selection_policy", "argmax_finite_log_ei_first_index_tiebreak", None, "proposed_assumption",
        rationale="Candidates are scored as a batch of single candidates (k, 1, d) against the "
                  "installed single-candidate LogExpectedImprovement (q=1 verified at runtime); "
                  "selection is argmax over FINITE log-domain scores with deterministic first-index "
                  "tie-breaking; non-finite scores are masked and reported, never repaired."))
    reg.register(_entry(
        "bo.failures_policy", "consume_budget_log_separately", None, "proposed_assumption",
        rationale="Failed objective-evaluation attempts consume the evaluation budget (real "
                  "evaluation cost), are recorded as explicit failure records with preserved "
                  "tracebacks, and NEVER enter the training dataset (M4 review 3.2 semantics)."))
    reg.register(_entry(
        "bo.incumbent_policy", "best_observed_never_predicted", None, "proposed_assumption",
        rationale="The incumbent is the best successfully OBSERVED feasible configuration (exact "
                  "vector preserved); it is NEVER replaced by an unevaluated GP prediction. "
                  "Termination is never described as proof of global convergence."))
    reg.register(_entry(
        "experiment.m5_synthetic_validation_budget", {"evaluation_budget": 100.0, "initial_design": 30.0},
        "count", "experimental_setting",
        rationale="Provisional synthetic budgets for the M5 generic-validation experiment only "
                  "(benchmarks A/B/C x seeds 0-9 x BO vs random search). Not paper-derived; the "
                  "general evaluation_budget remains UNRESOLVED and is set per experiment.",
        sensitivity=(30.0, 300.0)))

    # ---- M6: block architectures (application-free) ---------------------------
    reg.register(_entry(
        "bo.blocks.representation", "variable_blocks_index_based", None, "proposed_assumption",
        rationale="A block names an ordered subset of decision-variable indices; block metadata "
                  "(ids, active/fixed indices) is recorded as evaluation metadata, NEVER as GP "
                  "input features. Blocks must not overlap; uncovered variables stay fixed at the "
                  "current configuration and are reported. Full coverage is validated only when "
                  "required."))
    reg.register(_entry(
        "bo.scheduling.strategy", "deterministic_cyclic", None, "proposed_assumption",
        rationale="Blocks are visited in given order, repeating; one complete cycle = every block "
                  "visited or skipped once. Joint = one full-dimension block (M5 baseline); "
                  "alternating = two user-defined blocks; pair-wise ('coordinate') = at least two "
                  "two-variable blocks (two two-variable blocks match both readings; the declared "
                  "search_mode resolves the ambiguity)."))
    reg.register(_entry(
        "bo.current_config_vs_incumbent", "two_distinct_objects", None, "proposed_assumption",
        rationale="The CURRENT CONFIGURATION is the feasible complete vector around which block "
                  "candidates are built; the GLOBAL INCUMBENT is the best successfully evaluated "
                  "feasible configuration of the whole run. Both always refer to actual stored "
                  "observations; neither is ever replaced by an unevaluated GP prediction; they "
                  "are maintained independently and may differ."))
    reg.register(_entry(
        "bo.acceptance_policy", "improvement_only_current_config", None, "proposed_assumption",
        rationale="PROPOSED implementation choice: the current configuration is updated only when "
                  "a verified evaluation improves its value by more than the configured tolerance "
                  "improvement_tolerance (default 0). Exploratory evaluations that do not improve "
                  "remain in the shared dataset. Non-improving-acceptance policies are separate "
                  "experiments, not mixed with the primary comparison."))
    reg.register(_entry(
        "bo.evaluations_per_block_visit", 1.0, "count", "experimental_setting",
        rationale="Primary M6 strategy: ONE acquisition-selected evaluation per block visit "
                  "(which is NOT an exact block maximization). Configurable for later "
                  "experiments; all evaluations share the global budget.",
        sensitivity=(1.0, 5.0)))
    reg.register(_entry(
        "bo.full_gp_dimension_vs_block_dimension", "gp_trains_full_d", None, "proposed_assumption",
        rationale="ONE shared GP trains on ALL successful COMPLETE configurations (M x d, full "
                  "dimension) regardless of active block size; only the acquisition-SEARCH "
                  "dimension shrinks per block. Reducing the block dimension does not reduce GP "
                  "training cost. Separate per-block GPs would be a distinct, unapproved method."))
    reg.register(_entry(
        "bo.benchmark_stagnation_lp.reference", {"f_star": 9.6, "a_star": 1.6, "b_star": 0.0}, "dimensionless",
        "proposed_assumption",
        rationale="Synthetic block-stagnation LP (dim 4): max 3a1 + b1 + 3a2 + b2 s.t. "
                  "a1+b1+a2+b2 <= 3.2, all in [0, 1.6]. Analytic exact LP optimum 9.6 at "
                  "(1.6, 0, 1.6, 0) via the fractional-knapsack greedy argument. From budget-tight "
                  "configurations the alternating a/b grouping provably cannot improve while the "
                  "joint optimum exists (demonstrated in tests)."))
    reg.register(_entry(
        "bo.highdim_benchmarks.origin", "synthetic_self_defined_4_8_16", None, "proposed_assumption",
        rationale="M6 synthetic benchmarks in dimensions 4/8/16: separable quadratic (analytic "
                  "exact f* = 10d), coupled quadratic via fixed PD mixing matrix (analytic exact "
                  "f* = 20), constrained mixed 2-discrete + continuous with shared budget "
                  "(numerical_approximate reference via enumeration + KKT multiplier bisection), "
                  "and the block-stagnation LP (analytic exact). All parameters synthetic; none "
                  "from the reference papers."))
    reg.register(_entry(
        "experiment.m6_block_architecture_budget", {"evaluation_budget": 100.0, "initial_design": 30.0},
        "count", "experimental_setting",
        rationale="Primary M6 comparison settings inherited from M5: budget 100 total ATTEMPTED "
                  "objective evaluations (NOT per block), initial design 30, pool 500 per search, "
                  "seeds 0-9. The budget is shared across architectures for fairness.",
        sensitivity=(30.0, 300.0)))

    # ---- Experimental settings ------------------------------------------------
    reg.register(_entry(
        "optimization.num_initial_observations", o.num_initial_observations, "count", "experimental_setting",
        rationale="Initial space-filling design size; no paper default (README BOConfig proposes 30).",
        sensitivity=(10, 60)))
    reg.register(_entry(
        "optimization.evaluation_budget", o.evaluation_budget, "count", "experimental_setting",
        rationale=(
            "UNRESOLVED by design (M8B, 2026-11-26): the evaluation budget must be determined "
            "through the pre-registered benchmarking protocol "
            "(experiment.evaluation_budget_protocol, following Hansen et al. COCO) and fixed "
            "BEFORE comparative experiments, with equivalent budgets across compared "
            "algorithms. NOT arbitrarily finalized (the instruction explicitly forbids fixing "
            "it at 100 evaluations without experimental justification). "
            "OptimizationConfig.ensure_ready fails clearly otherwise; per-experiment settings "
            "are recorded in the experiment archives (e.g. the M5 setting 100 = a "
            "benchmark-specific setting, not a general default)."
        ),
        notes=[
            "Value None by design pending the protocol execution in an authorized experiment "
            "milestone; the SELECTION PROTOCOL is resolved (M8B).",
        ]))
    reg.register(_entry(
        "experiment.evaluation_budget_protocol",
        "dimension-dependent preliminary benchmarking per the COCO experimental procedure: "
        "(1) for each benchmark family and dimension, run preliminary benchmarking across "
        "candidate budgets; (2) fix the budget where the quality-vs-budget progression "
        "stabilizes for the family, BEFORE any comparative experiment; (3) pre-register the "
        "fixed budget and the justification in the experiment archive; (4) use EQUIVALENT "
        "evaluation budgets for all compared algorithms on the same problem; (5) report "
        "budgets explicitly with every result.",
        None, "paper_hansen_coco_2016",
        reference=(
            f"{_COCO} — selected by the M8B instruction (2026-11-26) as the methodology for "
            "justifying optimization evaluation budgets (instruction §4)."
        ),
        rationale=(
            "RESOLVED (M8B): the reproducible evaluation-budget selection protocol is "
            "established per the COCO experimental procedure. Any final budget must be "
            "justified experimentally under this protocol and fixed before comparative "
            "experiments; the protocol execution itself is part of a future authorized "
            "experiment milestone (not this configuration-resolution round)."
        ),
        notes=[
            "This establishes the PROTOCOL (decision DR-13's methodology dimension); the "
            "concrete budget value stays unresolved (optimization.evaluation_budget).",
        ]))
    reg.register(_entry(
        "environment.num_targets", e.num_targets, "count", "experimental_setting",
        rationale="Fixed-population synthetic scenario (README 4.4); paper's population is not "
                  "specified for reproduction."))
    reg.register(_entry(
        "environment.random_seed", e.random_seed, None, "experimental_setting",
        rationale="Master seed for reproducibility; per-repetition seeds derived deterministically."))
    reg.register(_entry(
        "experiment.repetitions", c.experiment.repetitions, "count", "experimental_setting",
        rationale="Independent repetitions for statistical reporting; no paper default."))
    reg.register(_entry(
        "resource.time_budget_semantics", r.time_budget_semantics, None, "proposed_assumption",
        reference=f"{_LU}; Eq. (22)",
        rationale="Default reproduces the paper's discounted cumulative budget. The proposed "
                  "'hard_per_slot' alternative is STRICTER (per-slot bound vs discounted cumulative "
                  "bound); recorded as a deviation whenever used.",
        notes=["M3 review (instruction 3.4): 'hard_per_slot' is reserved for the proposed BO "
               "configuration profile (M4+); no resource allocation or budget optimization is "
               "implemented in M3."]))

    # ---- M7: experimental framework and scientific evaluation -----------------
    reg.register(_entry(
        "experiment.m7_runner_architecture",
        {"checkpoint_per_run_files": 1.0, "atomic_write": 1.0, "resume_compatibility_checks": 7.0},
        "policy", "proposed_assumption",
        rationale="M7 experiment runner: per-run atomic JSON records (tmp + os.replace), manifest with "
                  "explicit statuses (pending/running/completed/failed/skipped + reasons), resume "
                  "compatibility verified against configuration fingerprint, benchmark/algorithm versions, "
                  "dependency versions, seeds and run ids; corrupted/incompatible records are REJECTED, "
                  "never silently combined.",
        notes=["Layer separation: the experiment layer never carries radar configuration."]))
    reg.register(_entry(
        "experiment.m7_shared_initialization_policy",
        {"policy": 1.0},
        "policy", "proposed_assumption",
        rationale="Fairness (item 10): all methods for one (benchmark, seed) run with the same seed "
                  "through the same deterministic sampler; the runner then VERIFIES identical initial "
                  "configurations AND identical observed values directly from the stored records "
                  "(seeds alone are never trusted). Random search has no initial-design phase by "
                  "construction and is excluded from the comparison, reported explicitly.",
        notes=["Deviation documented: initial designs are NOT injected into the engine; the engine's "
               "seeded sampler IS the shared design, verified post hoc from records."]))
    reg.register(_entry(
        "experiment.m7_statistical_conventions",
        {"bootstrap_replications": 10000.0, "bootstrap_seed": 2026.0, "paired_tie_tolerance": 1e-9,
         "confidence_level": 0.95},
        "setting", "proposed_assumption",
        rationale="M7 statistics: paired comparisons preserve seed-level pairing; ties use the engine "
                  "duplicate tolerance 1e-9; bootstrap resamples COMPLETE seed-level pairs with a "
                  "documented seed (2026) and B=10000; Wilcoxon two-sided signed-rank on non-zero "
                  "differences, Holm-corrected when presented as a family; p-values complement effect "
                  "sizes and CIs and never imply practical significance alone.",
        notes=["Descriptive over 10 seeds; a narrow interval is NOT evidence of universal superiority."]))
    reg.register(_entry(
        "experiment.m7_threshold_definitions",
        {"gap_closure_fractions": 0.9},
        "fraction", "proposed_assumption",
        rationale="M7 threshold metrics: fractions of the INITIAL REFERENCE GAP (0.5/0.9/0.99 by "
                  "default), frozen before new comparative experiments; unreached thresholds are "
                  "reported explicitly (never interpolated); the initial-design-already-meets case "
                  "is flagged. Distinct from the M6 threshold convention (fraction of f*).",
        sensitivity=(0.5, 0.99)))
    reg.register(_entry(
        "experiment.m7_runtime_accounting",
        {"stage_timers": 5.0, "unattributed_reported": 1.0},
        "policy", "proposed_assumption",
        rationale="M7 runtime decomposition: five disjoint stage timers (GP fit, candidate generation, "
                  "feasibility validation, acquisition scoring, objective evaluation) plus explicit "
                  "unattributed overhead = wall - sum(components). FINDING: the archived M6 generation "
                  "timer INCLUDED nested feasibility validation; the boundary is fixed for M7+ records "
                  "(disjoint), historical values are preserved unchanged and corrected only in derived "
                  "artifacts. The decomposition is never claimed to sum exactly to wall time.",
        notes=["Serialization, tensor conversion, dataset insertion, incumbent tracking and GP "
               "training-tensor preparation are NOT separately timed."]))
    reg.register(_entry(
        "experiment.m7_candidate_profiling_baseline",
        {"algorithm_baseline": 1.0},
        "policy", "proposed_assumption",
        rationale="M6 candidate-generation algorithm is preserved UNCHANGED as the versioned baseline; "
                  "profiling distinguishes PROVEN finite-space exhaustion (all-discrete blocks with "
                  "enumerable combinations) from sampling failure (continuous spaces: an empty pool "
                  "does not prove an empty feasible set). Any future faster generator must be a new "
                  "explicitly versioned implementation.",
        notes=["M6 measured (mean across 10 seeds, constrained_mixed_8d): alternating generation "
               "251.5 s incl. nested feasibility 67.4 s (corrected derived value 184.1 s); joint 77.4 s; "
               "pairwise 103.9 s."]))
    reg.register(_entry(
        "experiment.m7_validation_matrix",
        {"benchmarks": 2.0, "seeds": 3.0, "evaluation_budget": 40.0, "initial_design": 10.0},
        "count", "experimental_setting",
        rationale="M7 limited validation matrix (item 26): benchmark_a (2-D) + constrained_mixed_8d, "
                  "methods RS/joint/alternating/pairwise/reference, seeds 0-2, budget 40 total "
                  "(initial 10). Purpose: validate the INFRASTRUCTURE (runner, checkpoint/resume, "
                  "metrics, reporting), NOT algorithm superiority. The 230 archived M6 runs are "
                  "NOT repeated.",
        notes=["Manifest records 2 incompatible combinations as skipped with reasons "
               "(benchmark_a defines no recommended block groupings)."]))
    reg.register(_entry(
        "experiment.m7_milestone_reconciliation",
        {"instruction_stream_milestones": 9.0, "original_roadmap_milestones": 8.0},
        "count", "proposed_assumption",
        rationale="Milestone numbering reconciliation: the original README roadmap has EIGHT milestones "
                  "(M1 repo/env, M2 config/provenance, M3 estimation, M4 interfaces, M5 generic BO, "
                  "M6 verification of BO components, M7 architectures validation, M8 runner package + "
                  "analysis, M9 final docs in the instruction stream). The instruction stream's M7 "
                  "(experimental framework) maps onto the README roadmap's M8 'runner package' plus "
                  "parts of M7 'analysis extensions'; the instruction stream carries one additional "
                  "milestone (M9 final documentation) beyond the roadmap's eight. Every deviation is "
                  "documented in the README.",
        notes=["No milestone renumbering was applied to existing artifacts; existing archives keep "
               "their original M5/M6 labels."]))

    # ---- M8A: scientific model review and parameter resolution -----------------
    reg.register(_entry(
        "experiment.m8a_run_count_reconciliation",
        {"archived_full_matrix_records": 220.0, "pilot_records": 32.0},
        "count", "proposed_assumption",
        rationale="M8A item 3.2 reconciliation: the durable M6 full-matrix archive contains exactly "
                  "220 records (160 primary = 4 benchmarks x 4 methods x 10 seeds + 60 dimension-study "
                  "= 2 x 3 x 10) and the pilot archive 32 records. The '230 runs' figure quoted in the "
                  "M6/M7 narrative summaries was an ARITHMETIC/REPORTING ERROR (correct count 220); "
                  "the archives themselves were always internally consistent and were validated as "
                  "such by the M7 independent checks. No records are missing or invented.",
        notes=["Corrected via documentation only; historical archive values untouched."]))
    reg.register(_entry(
        "experiment.m8a_r1_source_verification",
        {"pdfs_reextracted": 2.0, "icc_pages": 6.0, "globecom_pages": 6.0},
        "count", "proposed_assumption",
        rationale="M8A-R1 Phase A: both original research PDFs (uploaded to the repository root at "
                  "commit 321e167 and tracked since) were re-extracted to notes/paper_extracts/ "
                  "(pypdf 7.2.0 installed to a scratch directory OUTSIDE the project venv and lock; "
                  "documented requirement: no PDF tool existed in the environment) and verified "
                  "line-by-line: equations (1)-(32), Table I (10 symbols, no values), Table II "
                  "(14 values), the reference list (14 entries), author names, venue, pages and "
                  "DOIs. Footer-verified DOIs: 10.1109/ICC51166.2024.10622225 (ICC 2024) and "
                  "10.1109/GLOBECOM54140.2023.10437768 (GLOBECOM 2023, pp. 4552-4557). IEEE Xplore "
                  "download stamps in the PDF footers: IIT Jodhpur, 2026-10-10 (ICC) and "
                  "2026-05-26 (GLOBECOM). All M8A documents were corrected accordingly; no "
                  "numerical assumptions were introduced.",
        notes=["Finding: the ICC paper's own Table II row reads 'sigma_w ((m/s^2)^2) 25' — the "
               "unit annotation supports the table_variance reading; the accepted resolution is "
               "preserved unchanged.",
               "Finding: ICC Eq. (6) is PRINTED as sigma^2 = sigma^2_0 * SNR (multiplication) "
               "while the paper's own prose says variance DECREASES with dwell time and the "
               "extended version divides; the inverse_snr operational resolution is preserved.",
               "Finding: the ICC dwell action set is {0.1..1.0} s (Section V, Subsection A, item 2) "
               "'Action', PDF p. 4 — re-verified directly in the acceptance-errata round; "
               "the M8A documents that said otherwise were corrected (register value was "
               "always right)."]))

    # ---- M8A-R1 Phase A: the radar paper's weight definitions (recorded FACTS;
    # ---- NOT adopted as operational defaults — task_utility_weights stays None) --
    reg.register(_entry(
        "paper_lu_2024.training_weight_set", [1.0, 3.0, 5.0], "dimensionless", "paper_lu_2024",
        reference=f"{_LU}; Section VI (Numerical Results), M8A-R1 verified against the source PDF",
        rationale="TRAINING weights: 'During the training, the weights w^n_t assigned for tracking "
                  "the targets are selected from the set {1, 3, 5}, and DQN is trained using "
                  "targets with different trajectories and weights.' Recorded as a paper fact "
                  "for reproduction purposes; this repository's operational default remains the "
                  "labeled uniform default (resource.task_utility_weights = None) — NOT changed "
                  "by this record.",
        notes=["Adopting {1,3,5} (or any sampled rule) as an operational default would be a "
               "proposed numerical selection requiring separate review + approval."]))
    reg.register(_entry(
        "paper_lu_2024.testing_weight_rule",
        "Eq. (31): w_n = min{10, 4 + 10000/d0} if d0 <= 10000 else 1, with d0 = min(d_n_r, d_n_a) "
        "(estimated distances to radar and to asset); Eq. (32): w_n = min{10, w_n + 5} if "
        "A_n < 0 else w_n, with A_n = x_n . xdot_n (position dot velocity; A_n < 0 = target "
        "approaching the radar). Weights are TIME-VARYING during tests, computed from ESTIMATED "
        "positions/velocities, capped at 10.",
        "definition", "paper_lu_2024",
        reference=f"{_LU}; Section VI, Eqs. (31)-(32), M8A-R1 verified against the source PDF",
        rationale="TESTING weights: the ICC paper defines time-varying test weights from estimated "
                  "distances (radar/asset) and the approaching-target velocity rule. Recorded as "
                  "a paper fact; the definition uses ESTIMATED quantities (compatible with our "
                  "truth-inaccessibility guarantee). Not adopted as an operational default.",
        notes=["Both definitions use estimated (not true) quantities, so a faithful reproduction "
               "would compute weights inside the estimator-facing snapshot layer."]))
    reg.register(_entry(
        "experiment.m8a_shared_initial_design_interface",
        {"engine_parameter": 1.0, "framework_mode": 1.0},
        "policy", "proposed_assumption",
        rationale="M8A item 3.3: BayesianOptimizer accepts initial_design_configs (validated immutable "
                  "explicit shared design: exact count, dimension, finiteness and feasibility enforced "
                  "fail-fast; input never mutated; pool report records the explicit mode with zero "
                  "sampling cost). The experiment framework gains initial_design.mode='explicit_shared': "
                  "one deterministic design per (benchmark, dimension, seed) is generated from the "
                  "registry sampler and passed UNCHANGED to every applicable method, guaranteeing "
                  "identical initial configurations AND observed values by construction (still verified "
                  "from stored records). Default None preserves M5/M6 seeded behavior bit-for-bit "
                  "(frozen-trajectory regression test passes unchanged).",
        notes=["Historical optimization trajectories and archives are unaffected."]))
    reg.register(_entry(
        "experiment.m8b_parameter_resolution",
        {"register_entries_total": float(len(reg.entries) + 1),
         "scanning_resolved": 11.0,
         "tracking_resolved": 2.0,
         "resource_resolved": 2.0,
         "references_workspace_verified": 4.0,
         "references_identity_verified_web": 4.0,
         "detector_consistency_delta_db": 0.0231},
        "counts", "proposed_assumption",
        reference=(
            "M8B Final Parameter Resolution instruction (2026-11-26) — the configuration/"
            "provenance-resolution round; STOP before application-specific implementation. "
            "DOCUMENTATION RECORD (audit reclassification 2026-11-26): this entry records the "
            "round's outcome counts; its classification is 'proposed_assumption' (matching the "
            "M8A-R1-P record precedent) — the record itself is not a user-approved parameter."
        ),
        rationale=(
            "M8B integration record. RESOLVED as user/supervisor-approved research assumptions "
            "(scanning): peak transmit power 46 dBm -> W, Tx/Rx gains 14 dBi -> linear, system "
            "loss 21 dB -> linear, electrical phase delay pi*sin(15 deg) -> rad, reference "
            "scanning area 0.1 km^2 -> m^2, scalar RCS 0.005 m^2 (bounds preserved), Pd = 0.9, "
            "Pf = 1e-3, required detection SNR 10.7 dB -> linear (plus the previously approved "
            "carrier frequency 3.5 GHz, RCS bounds [0.004, 0.007] m^2 and T_sys = 273 K). "
            "RESOLVED as literature-supported candidates (tracking): reference SNR0 = 1 (0 dB, "
            "Schöpe 2021 precedent — synthetic normalization, NOT calibrated); velocity "
            "variance 100 (m/s)^2/axis (extended Lu candidate); initialization methodology = "
            "measurement-derived finite difference (no ground truth). RESOLVED (resource): "
            "non-uniform weight baseline {1, 3, 5} + documented assignment policy "
            "(seeded_random_draw_from_set). RESOLVED (methodology): COCO-based "
            "evaluation-budget protocol (value stays pending). Unit conversions are "
            "PROGRAMMATIC (never hard-coded rounded decimals); the electrical phase delay is "
            "stored SEPARATELY from the angular beam spacing. STILL UNSUPPLIED (never "
            "invented): scanning.beam_angular_spacing (deg), scanning.beam_duration_s "
            "(tau_beam); optimization.evaluation_budget pending the protocol. Detector "
            "consistency verified: Albersheim N=1 nonfluctuating gives 10.723 dB vs approved "
            "10.7 dB (+0.023 dB). NO physical-model activation; parameter resolution does NOT "
            "establish physical-model validity (instruction §8)."
        ),
        notes=[
            "References verified IN the workspace (direct PDF inspection): Lu ICC 2024, "
            "Karimi ICC 2023 (14 dBi Section IV-A), Karimi ICC 2025 (14 dBi), Benzaghta "
            "GLOBECOM 2023 (46 dBm Table I). Identity-verified via the web (PDFs NOT in the "
            "workspace — recorded limitation): extended Lu arXiv:2606.05526, Schöpe 2021, "
            "Shnidman 2002, Hansen COCO arXiv:1603.08776.",
            "The M8A-R1-P proposed-research profile and the paper-reference configurations "
            "are preserved unchanged; the M8BParameterProfile (new module) applies the M8B "
            "resolutions.",
        ]))

    # ---- FINAL user simulation environment specification (2026-11-26) -------
    # Source of record: the user's final simulation environment specification
    # (docs/FINAL_SIMULATION_ENVIRONMENT.md). NOT attributed to any reference
    # paper. Unresolved fields keep value=None and cite their ISS id; the
    # environment stays INACTIVE until every blocking issue is approved.
    _REF_FINAL = (
        "docs/FINAL_SIMULATION_ENVIRONMENT.md — the user's final simulation "
        f"environment specification ({SPEC_DATE}); NOT a paper-reported value"
    )
    _final_spec_note = [
        f"spec {SPEC_ID}; single authoritative code source: "
        "radar_bo/config/final_environment_config.py",
    ]
    reg.register(_entry(
        "environment.final.corridor_count", CORRIDOR_COUNT, "count", "user_final_environment_spec",
        reference=_REF_FINAL, rationale="User-specified environment requirement (corridors, §4.1).",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.corridor_width_m", CORRIDOR_WIDTH_M, "m", "user_final_environment_spec",
        reference=_REF_FINAL, rationale="User-specified environment requirement (§4.1).",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.corridor_length_m", CORRIDOR_LENGTH_M, "m", "user_final_environment_spec",
        reference=_REF_FINAL, rationale="User-specified environment requirement (§4.1).",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.corridor_permitted_heights_m",
        [float(v) for v in PERMITTED_CORRIDOR_HEIGHTS_M], "m", "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="Permitted height SET (§4.1); per-corridor ASSIGNMENT is unresolved (ISS-003).",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.corridor_height_assignments_m", None, "m", "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="UNRESOLVED (ISS-003): the specification gives the permitted set but no per-corridor assignment; never defaulted.",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.corridor_definitions_verbatim",
        str([{"id": rid, "x_interval": list(x), "y_interval": list(y)}
             for rid, x, y in RAW_CORRIDOR_DEFINITIONS]),
        None, "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale=(
            "VERBATIM corridor definitions exactly as supplied (endpoint order preserved). "
            "Some pairs are reversed as written (ISS-001) and the interval semantics are "
            "ambiguous (ISS-002); the validator rejects them without reordering."
        ),
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.radar_horizontal_position_m",
        [float(v) for v in RADAR_HORIZONTAL_POSITION_M], "m", "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="User-specified radar horizontal coordinate (§4.2); recorded as research requirement REQ-ENV-01 only — no allocation behaviour change.",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.uav_permitted_counts_per_corridor",
        [int(v) for v in PERMITTED_UAV_COUNTS_PER_CORRIDOR], "count", "user_final_environment_spec",
        reference=_REF_FINAL, rationale="User-specified permitted UAV counts per corridor (§4.1).",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.population_uniform_within_experiment", None, None,
        "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="UNRESOLVED (ISS-004): uniform vs per-corridor counts within an experiment is not stated; never defaulted.",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.uav_permitted_velocity_components_mps",
        [float(v) for v in PERMITTED_VELOCITY_COMPONENTS_MPS], "m/s", "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="User-specified permitted initial velocity components, zero explicitly included (§4.3).",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.uav_initial_position_rule", "Anywhere inside the associated corridor.",
        None, "user_final_environment_spec",
        reference=_REF_FINAL, rationale="User-specified feasible region for initial positions (§4.3).",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.uav_initial_position_distribution", None, None,
        "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="UNRESOLVED (ISS-006): sampling distribution over the corridor interior is not specified; never defaulted.",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.uav_initial_velocity_distribution", None, None,
        "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="UNRESOLVED (ISS-007): sampling distribution over the permitted velocity values is not specified; never defaulted.",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.uav_height_rule", "Same as the associated corridor.", None,
        "user_final_environment_spec",
        reference=_REF_FINAL, rationale="User-specified UAV height rule (§4.3).",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.orientation_rule_horizontal", "vy0 = 0", "m/s",
        "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="User-specified orientation condition for horizontal corridors (§4.3).",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.orientation_rule_vertical", "vx0 = 0", "m/s",
        "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="User-specified orientation condition for vertical corridors (§4.3).",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.travel_direction", None, None, "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="UNRESOLVED (ISS-010): along-track travel direction is not specified; never defaulted.",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.boundary_behaviour", None, None, "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="UNRESOLVED (ISS-008): boundary behaviour is not specified; never defaulted.",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.stationary_uav_semantics", None, None, "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="UNRESOLVED (ISS-005): zero initial velocity is permitted, but whole-mission stationary semantics are unspecified (non-blocking).",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.simulation_duration_s", None, "s", "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="UNRESOLVED (ISS-009): simulation duration is not specified; never defaulted.",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.scenario_seed", None, None, "user_final_environment_spec",
        reference=_REF_FINAL,
        rationale="UNRESOLVED (ISS-011): scenario seed is not specified; historical-environment seeds are never inherited silently.",
        notes=list(_final_spec_note)))
    reg.register(_entry(
        "environment.final.activation_state", "inactive", None, "implementation_convention",
        reference="migration task: environment replacement and configuration migration",
        rationale=(
            "The final environment configuration is INACTIVE: the activation gate "
            "(assert_environment_activation_allowed) refuses 'active' while any blocking "
            "specification issue remains pending or any required field is unresolved."
        ),
        notes=list(_final_spec_note)))
    return reg

def _main(argv: list[str]) -> int:
    out = Path(argv[1]) if len(argv) > 1 else Path("provenance_register.json")
    reg = build_default_provenance()
    reg.save_json(out)
    unresolved = reg.unresolved_names()
    print(f"Wrote {len(reg.entries)} provenance entries to {out}")
    print(f"Unresolved ({len(unresolved)}): {unresolved}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(_main(sys.argv))

