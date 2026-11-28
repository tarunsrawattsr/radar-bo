"""M8BParameterProfile: user/supervisor-approved parameter resolutions for M8B
(2026-11-26 instruction "M8B — Final Parameter Resolution and Configuration
Instructions"), SEPARATE from the M8A-R1-P proposed-research profile (which is
PRESERVED unchanged) and from the paper-reference configurations.

Separation contract:

* ``ScanningConfig()`` / ``TrackingConfig()`` / ``ResourceConfig()`` with no
  arguments remain the ORIGINAL paper-reference profiles (unresolved paper
  parameters stay ``None``).
* ``ProposedResearchProfile`` (M8A-R1-P) is preserved unchanged: it carries the
  2026-11-26 M8A-R1-P user approvals (frequency, RCS bounds, temperature).
* THIS module carries the M8B-approved resolutions: every value below was
  explicitly selected by the 2026-11-26 M8B instruction as a user- and/or
  supervisor-approved research assumption, or is a literature-supported
  candidate explicitly designated as such (reference SNR, initial covariance,
  weight set). NOTHING here activates physical radar calculations: applying the
  profile produces validated CONFIGURATION objects; experiments that need
  still-unresolved quantities (angular beam spacing, beam duration, evaluation
  budget) keep failing clearly with ``UnresolvedParameterError``.

Unit-conversion discipline (instruction §1): the SELECTED parameters are stored
in their approval units (dBm, dBi, dB, km^2, degrees, dB) and the IMPLEMENTATION
values are computed PROGRAMMATICALLY at access time (10**(x/10) conversions,
pi*sin(radians(deg)), km^2->m^2, c/f) — never hard-coded rounded decimals.

Literature context vs approval provenance (instruction §5): 46 dBm matches the
Benzaghta GLOBECOM 2023 cellular BS transmit-power bound (Table I) and 14 dBi
matches the maximum BS antenna gain reported by Karimi-Bidhendi et al. (ICC 2023
Section IV-A and ICC 2025); these are COMMUNICATIONS-equipment values adopted as
SUPERVISOR-DIRECTED research assumptions for the radar — NOT independently
validated radar hardware specifications. The approval remains the active
provenance.
"""

from __future__ import annotations

import math
from typing import Final

from pydantic import ConfigDict, Field, field_validator, model_validator

from radar_bo.config.base import StrictModel
from radar_bo.config.resource_config import ResourceConfig
from radar_bo.config.scanning_config import (
    BOLTZMANN_CONSTANT_J_PER_K,
    SPEED_OF_LIGHT_M_S,
    ScanningConfig,
)
from radar_bo.config.tracking_config import TrackingConfig

#: Approval provenance for user/supervisor-selected research assumptions (M8B
#: instruction, 2026-11-26). Values selected by that instruction are research
#: assumptions, not paper-reported values and not derived quantities.
_M8B_APPROVAL_NOTE: Final[str] = (
    "USER/SUPERVISOR-APPROVED research assumption (M8B Final Parameter Resolution "
    "instruction, 2026-11-26). Explicitly selected as a research assumption; not "
    "reported in Lu et al. (ICC 2024, Table I symbols only) and not derived from "
    "any source paper. This record is the active research provenance."
)

#: Provenance for supervisor-directed assumptions with communications-literature
#: context (instruction §5, Reference 4): values that MATCH reported
#: communications-equipment figures but are adopted as research assumptions.
_M8B_SUPERVISOR_NOTE: Final[str] = (
    "SUPERVISOR-DIRECTED research assumption (M8B instruction, 2026-11-26), "
    "user-approved via the same instruction. Literature context: the VALUE "
    "matches communications-equipment figures (Benzaghta GLOBECOM 2023 Table I "
    "peak/limit BS power 46 dBm; Karimi-Bidhendi ICC 2023 Section IV-A and ICC "
    "2025 maximum BS antenna gain 14 dBi — both verified in the workspace PDFs), "
    "but it is adopted as a radar research assumption, NOT as an independently "
    "validated radar hardware specification, and no paper substitution occurred."
)

#: Provenance for literature-supported CANDIDATES (explicitly non-physical /
#: non-calibrated or non-transferred): reference SNR, initial covariance.
_M8B_CANDIDATE_NOTE: Final[str] = (
    "LITERATURE-SUPPORTED CANDIDATE (M8B instruction, 2026-11-26): used only as "
    "explicitly designated by the instruction — NOT a calibrated physical value "
    "for this radar, and the published empirical value is NOT assumed to "
    "transfer to our scenario. Consistency evaluations are recorded in the "
    "provenance register; physical justification remains open."
)

#: Provenance for weight-set selections from the Lu et al. training weights.
_M8B_WEIGHT_NOTE: Final[str] = (
    "USER-APPROVED synthetic baseline (M8B instruction, 2026-11-26): the "
    "non-uniform weight set is the original Lu et al. ICC 2024 TRAINING weight "
    "set {1, 3, 5} (Section VI, PDF-verified in M8A-R1), adopted as the "
    "literature-supported synthetic baseline. The per-target assignment policy "
    "is documented separately (provenance register); individual target "
    "priorities carry NO invented operational priority semantics, and "
    "comparisons must use identical weights under identical scenario conditions."
)


def _db_to_linear(x_db: float) -> float:
    """Programmatic dB -> linear power-ratio conversion (10^(x/10))."""
    out = 10.0 ** (x_db / 10.0)
    if not (math.isfinite(out) and out > 0.0):  # defensive
        raise ValueError(f"dB-to-linear conversion produced a non-finite value for {x_db!r}.")
    return out


def _dbm_to_watt(x_dbm: float) -> float:
    """Programmatic dBm -> W conversion (10^(x/10) mW expressed in W)."""
    return _db_to_linear(x_dbm) / 1000.0


def _electrical_phase_delay_rad(steering_angle_deg: float) -> float:
    """Electrical phase delay pi*sin(theta) [rad] for a half-wavelength-spaced
    uniform array steering to ``theta`` — computed programmatically from the
    approved steering angle (never a hard-coded rounded value)."""
    out = math.pi * math.sin(math.radians(steering_angle_deg))
    if not (math.isfinite(out) and out > 0.0):  # defensive
        raise ValueError(f"phase-delay computation produced a non-finite value for {steering_angle_deg!r} deg.")
    return out


_APPROVED_CARRIER_FREQUENCY_HZ: Final[float] = 3.5e9
_APPROVED_RCS_MIN_M2: Final[float] = 0.004
_APPROVED_RCS_MAX_M2: Final[float] = 0.007
_APPROVED_SYSTEM_TEMPERATURE_K: Final[float] = 273.0
_APPROVED_PEAK_POWER_DBM: Final[float] = 46.0
_APPROVED_GAIN_DBI: Final[float] = 14.0
_APPROVED_LOSS_DB: Final[float] = 21.0
_APPROVED_STEERING_ANGLE_DEG: Final[float] = 15.0
_APPROVED_REFERENCE_AREA_KM2: Final[float] = 0.1
_APPROVED_SCALAR_RCS_M2: Final[float] = 0.005
_APPROVED_PD: Final[float] = 0.9
_APPROVED_PF: Final[float] = 0.001
_APPROVED_SNR_MIN_DB: Final[float] = 10.7
_APPROVED_REFERENCE_SNR_LINEAR: Final[float] = 1.0
_CANDIDATE_VELOCITY_VARIANCE_M2_PER_S2: Final[float] = 100.0
_CANDIDATE_POSITION_VARIANCE_M2: Final[float] = 10000.0
_APPROVED_WEIGHT_SET: Final[list[float]] = [1.0, 3.0, 5.0]


class M8BParameterProfile(StrictModel):
    """M8B-approved parameter resolutions (2026-11-26), configuration layer only.

    Selected (approval-domain) values are stored in their approval units;
    implementation values are DERIVED programmatically via the properties below
    and applied to configuration models through ``to_*_config``. The model is
    FROZEN and validates the exact SI constants and the ordered RCS bounds at
    construction and deserialization.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    # ---- Radar / scanning (approval units) -----------------------------------
    carrier_frequency_hz: float = Field(
        default=_APPROVED_CARRIER_FREQUENCY_HZ,
        description="Radar carrier frequency f [Hz]; user-approved 3.5 GHz (M8A-R1-P, reconfirmed M8B).",
    )
    peak_transmit_power_dbm: float = Field(
        default=_APPROVED_PEAK_POWER_DBM,
        description=(
            "PEAK transmit power [dBm]; user/supervisor-approved 46 dBm — a POWER parameter, "
            "distinct from antenna gain (instruction §1). Implementation value derived "
            "programmatically as 10**(dBm/10)/1000 W."
        ),
    )
    transmit_antenna_gain_dbi: float = Field(
        default=_APPROVED_GAIN_DBI,
        description=(
            "Transmit antenna gain [dBi]; supervisor-directed 14 dBi (implementation value "
            "10**(dBi/10), linear). Equal Tx/Rx gains are research assumptions, not validated "
            "radar hardware."
        ),
    )
    receive_antenna_gain_dbi: float = Field(
        default=_APPROVED_GAIN_DBI,
        description="Receive antenna gain [dBi]; supervisor-directed 14 dBi (monostatic: equal to Tx).",
    )
    system_loss_db: float = Field(
        default=_APPROVED_LOSS_DB,
        description="System loss factor [dB]; approved 21 dB (implementation value 10**(dB/10), linear >= 1).",
    )
    phase_delay_steering_angle_deg: float = Field(
        default=_APPROVED_STEERING_ANGLE_DEG,
        description=(
            "Steering angle of the approved electrical phase delay [deg]; approved phase delay "
            "= pi*sin(15 deg), computed programmatically (0.8131040107 rad at full double "
            "precision). Stored as the ANGLE; the rad value is derived, never hard-coded."
        ),
    )
    reference_area_km2: float = Field(
        default=_APPROVED_REFERENCE_AREA_KM2,
        description=(
            "Reference scanning area S0 [km^2]; approved 0.1 km^2 = 100000 m^2 (programmatic "
            "km^2->m^2). HORIZONTAL GEOGRAPHICAL AREA (Eq. (21): Gamma = S_max/S_0 with "
            "S_max = pi*R^2), NOT a search solid angle."
        ),
    )
    radar_cross_section_m2: float = Field(
        default=_APPROVED_SCALAR_RCS_M2,
        description=(
            "OPERATIONAL scalar RCS sigma [m^2]; user-approved 0.005 m^2 (M8B), INSIDE the "
            "approved ordered bounds [0.004, 0.007] m^2 which are preserved alongside. NOTE "
            "(recorded honestly): the selected scalar is NOT the interval midpoint (0.0055); "
            "no RCS distribution is assumed."
        ),
    )
    radar_cross_section_min_m2: float = Field(default=_APPROVED_RCS_MIN_M2)
    radar_cross_section_max_m2: float = Field(default=_APPROVED_RCS_MAX_M2)
    detection_probability: float = Field(
        default=_APPROVED_PD, description="Detection probability Pd; approved 0.9.",
    )
    false_alarm_probability: float = Field(
        default=_APPROVED_PF, description="False-alarm probability Pf; approved 1e-3.",
    )
    required_detection_snr_db: float = Field(
        default=_APPROVED_SNR_MIN_DB,
        description=(
            "Minimum detection SNR [dB]; approved 10.7 dB (implementation value 10**(dB/10) "
            "linear = 11.7489755494). Statistical compatibility with (Pd, Pf) verified via "
            "Albersheim's equation (10.723 dB for N=1, nonfluctuating target — see register)."
        ),
    )
    system_temperature_k: float = Field(default=_APPROVED_SYSTEM_TEMPERATURE_K)

    # ---- Tracking (M8B resolutions) -------------------------------------------
    reference_snr: float = Field(
        default=_APPROVED_REFERENCE_SNR_LINEAR,
        description=(
            "Reference SNR0 of Eq. (5), LINEAR; resolved as a literature-supported SYNTHETIC "
            "NORMALIZATION value 1 (0 dB) with the Schöpe et al. (2021) precedent cited by the "
            "instruction — NOT a calibrated physical reference SNR for this radar."
        ),
    )
    candidate_velocity_variance_m2_per_s2: float = Field(
        default=_CANDIDATE_VELOCITY_VARIANCE_M2_PER_S2,
        description=(
            "Published candidate initial VELOCITY variance per axis [(m/s)^2] (extended Lu et "
            "al. candidate covariance diag(10000, 10000, 100, 100)); literature-supported "
            "candidate, consistency-evaluated, not assumed to transfer."
        ),
    )
    candidate_position_variance_m2: float = Field(
        default=_CANDIDATE_POSITION_VARIANCE_M2,
        description=(
            "Published candidate initial POSITION variance per axis [m^2] (extended Lu et al. "
            "candidate covariance diag(10000, 10000, 100, 100)); CANDIDATE ONLY — the "
            "operational measurement-driven policy derives position uncertainty from the first "
            "observation's covariance; the published empirical covariance is not auto-adopted."
        ),
    )

    # ---- Resource (M8B resolutions) --------------------------------------------
    task_utility_weight_set: list[float] = Field(
        default=_APPROVED_WEIGHT_SET,
        description=(
            "Approved non-uniform synthetic baseline weight set {1, 3, 5} (Lu et al. ICC 2024 "
            "training weights). Per-task lists are built from this set under the documented "
            "assignment policy at scenario composition; uniform weights are retired as the "
            "primary proposed configuration."
        ),
    )

    # ---- Exact physical constants (canonical: scanning_config) -----------------
    speed_of_light_m_s: float = Field(default=SPEED_OF_LIGHT_M_S)
    boltzmann_constant_j_per_k: float = Field(default=BOLTZMANN_CONSTANT_J_PER_K)

    # ---- Provenance records (serialized with the profile) ----------------------
    scanning_approval_provenance: str = Field(default=_M8B_APPROVAL_NOTE)
    hardware_supervisor_provenance: str = Field(default=_M8B_SUPERVISOR_NOTE)
    reference_snr_provenance: str = Field(default=_M8B_CANDIDATE_NOTE)
    initial_covariance_provenance: str = Field(default=_M8B_CANDIDATE_NOTE)
    weight_set_provenance: str = Field(default=_M8B_WEIGHT_NOTE)

    # ---- Validation -------------------------------------------------------------
    @field_validator(
        "carrier_frequency_hz", "peak_transmit_power_dbm", "transmit_antenna_gain_dbi",
        "receive_antenna_gain_dbi", "system_loss_db", "phase_delay_steering_angle_deg",
        "reference_area_km2", "radar_cross_section_m2", "radar_cross_section_min_m2",
        "radar_cross_section_max_m2", "system_temperature_k", "reference_snr",
        "candidate_velocity_variance_m2_per_s2", "candidate_position_variance_m2",
    )
    @classmethod
    def _positive_finite(cls, v: float, info) -> float:
        if not (math.isfinite(v) and v > 0.0):
            raise ValueError(f"{info.field_name} must be positive and finite; got {v!r}.")
        return v

    @field_validator("detection_probability", "false_alarm_probability")
    @classmethod
    def _strict_probability(cls, v: float, info) -> float:
        if not (0.0 < v < 1.0):
            raise ValueError(f"{info.field_name} must lie strictly in (0, 1); got {v!r}.")
        return v

    @field_validator("system_loss_db")
    @classmethod
    def _loss_nonnegative_db(cls, v: float) -> float:
        # 0 dB = no loss (linear 1.0, the validator floor of ScanningConfig).
        if not (math.isfinite(v) and v >= 0.0):
            raise ValueError(f"system_loss_db must be finite and >= 0 dB; got {v!r}.")
        return v

    @field_validator("speed_of_light_m_s")
    @classmethod
    def _exact_speed_of_light(cls, v: float) -> float:
        if not (math.isfinite(v) and v == SPEED_OF_LIGHT_M_S):
            raise ValueError(
                f"speed_of_light_m_s must be the SI-exact constant {SPEED_OF_LIGHT_M_S!r} m/s; "
                "physical constants are canonical (scanning_config.py) and cannot be overridden."
            )
        return v

    @field_validator("boltzmann_constant_j_per_k")
    @classmethod
    def _exact_boltzmann_constant(cls, v: float) -> float:
        if not (math.isfinite(v) and v == BOLTZMANN_CONSTANT_J_PER_K):
            raise ValueError(
                f"boltzmann_constant_j_per_k must be the SI-exact constant "
                f"{BOLTZMANN_CONSTANT_J_PER_K!r} J/K; physical constants are canonical and "
                "cannot be overridden."
            )
        return v

    @field_validator("task_utility_weight_set")
    @classmethod
    def _weight_set_valid(cls, v: list[float]) -> list[float]:
        if not v:
            raise ValueError("task_utility_weight_set must be non-empty.")
        if any(not (math.isfinite(w) and w >= 0.0) for w in v):
            raise ValueError(f"task_utility_weight_set entries must be finite and non-negative; got {v!r}.")
        return v

    @model_validator(mode="after")
    def _rcs_consistency(self) -> "M8BParameterProfile":
        if not (self.radar_cross_section_min_m2 < self.radar_cross_section_max_m2):
            raise ValueError("RCS bounds must be strictly ordered (min < max).")
        if not (self.radar_cross_section_min_m2 <= self.radar_cross_section_m2 <= self.radar_cross_section_max_m2):
            raise ValueError(
                f"scalar RCS {self.radar_cross_section_m2!r} m^2 lies outside the approved bounds "
                f"[{self.radar_cross_section_min_m2!r}, {self.radar_cross_section_max_m2!r}] m^2."
            )
        return self

    # ---- Programmatic implementation values ------------------------------------
    @property
    def derived_wavelength_m(self) -> float:
        """lambda = c/f from the approved frequency and the SI-exact c."""
        derived = self.speed_of_light_m_s / self.carrier_frequency_hz
        if not (math.isfinite(derived) and derived > 0.0):  # defensive
            raise ValueError("derived wavelength is not a positive finite number.")
        return derived

    @property
    def peak_transmit_power_w(self) -> float:
        """PEAK transmit power in W, PROGRAMMATIC conversion of 46 dBm."""
        return _dbm_to_watt(self.peak_transmit_power_dbm)

    @property
    def transmit_antenna_gain_linear(self) -> float:
        """Transmit antenna gain (linear), programmatic conversion of 14 dBi."""
        return _db_to_linear(self.transmit_antenna_gain_dbi)

    @property
    def receive_antenna_gain_linear(self) -> float:
        """Receive antenna gain (linear), programmatic conversion of 14 dBi."""
        return _db_to_linear(self.receive_antenna_gain_dbi)

    @property
    def system_loss_linear(self) -> float:
        """System loss factor (linear >= 1), programmatic conversion of 21 dB."""
        return _db_to_linear(self.system_loss_db)

    @property
    def electrical_phase_delay_rad(self) -> float:
        """Electrical phase delay pi*sin(theta) [rad], programmatic from the approved angle."""
        return _electrical_phase_delay_rad(self.phase_delay_steering_angle_deg)

    @property
    def reference_area_m2(self) -> float:
        """Reference scanning area S0 in m^2, programmatic km^2 -> m^2."""
        out = self.reference_area_km2 * 1.0e6
        if not (math.isfinite(out) and out > 0.0):  # defensive
            raise ValueError("km^2-to-m^2 conversion produced a non-finite value.")
        return out

    @property
    def required_detection_snr_linear(self) -> float:
        """Minimum detection SNR (linear), programmatic conversion of 10.7 dB."""
        return _db_to_linear(self.required_detection_snr_db)

    # ---- Configuration appliers (validated configuration objects; NO physics) --
    def to_scanning_config(self) -> ScanningConfig:
        """ScanningConfig with ALL M8B-resolved scanning parameters applied.

        Deliberately NOT set: ``beam_angular_spacing`` (angular beam spacing in
        degrees — genuinely unsupplied; the electrical phase delay must never be
        inserted here) and ``beam_duration_s`` (unsupplied). The wavelength is
        derived via ``effective_wavelength_m``, not stored. Applying this profile
        does NOT activate any physical radar calculation: experiments requiring
        the still-unresolved quantities keep failing with
        ``UnresolvedParameterError``.
        """
        return ScanningConfig(
            carrier_frequency_hz=self.carrier_frequency_hz,
            radar_cross_section_bounds_m2=(self.radar_cross_section_min_m2, self.radar_cross_section_max_m2),
            radar_cross_section=self.radar_cross_section_m2,
            system_temperature=self.system_temperature_k,
            peak_transmit_power=self.peak_transmit_power_w,
            transmit_antenna_gain=self.transmit_antenna_gain_linear,
            receive_antenna_gain=self.receive_antenna_gain_linear,
            loss_factor=self.system_loss_linear,
            electrical_phase_delay_rad=self.electrical_phase_delay_rad,
            reference_area=self.reference_area_m2,
            detection_probability=self.detection_probability,
            false_alarm_probability=self.false_alarm_probability,
            required_detection_snr=self.required_detection_snr_linear,
        )

    def to_tracking_config(self) -> TrackingConfig:
        """TrackingConfig with the M8B-resolved tracking parameters applied.

        Applied: ``reference_snr`` (synthetic normalization value 1 — labeled,
        never presented as calibrated) and
        ``measurement_driven_initial_velocity_variance`` (published candidate
        100 (m/s)^2 per axis). NOT set: the velocity prior MEAN (superseded by
        the approved measurement-derived finite-difference methodology), the
        initialization policy (the paper-reference default is preserved;
        methodology wiring is part of M8B proper), and the initial covariance
        (the published candidate diag(10000, 10000, 100, 100) is recorded as a
        candidate in the provenance register, not auto-adopted).
        """
        return TrackingConfig(
            reference_snr=self.reference_snr,
            measurement_driven_initial_velocity_variance=self.candidate_velocity_variance_m2_per_s2,
        )

    def to_resource_config(self) -> ResourceConfig:
        """ResourceConfig with the M8B-resolved resource parameters applied.

        Applied: the approved non-uniform weight SET and its documented
        assignment policy. NOT set: ``task_utility_weights`` (the concrete
        per-task list is built at scenario composition from the set + policy,
        with identical weights under identical comparison conditions) and every
        power/energy field (proposal-domain, unresolved). Budget semantics and
        beta stay at the paper-reference defaults (ICC reproduction only).
        """
        return ResourceConfig(
            task_utility_weight_set=list(self.task_utility_weight_set),
            task_utility_assignment_policy="seeded_random_draw_from_set",
        )
