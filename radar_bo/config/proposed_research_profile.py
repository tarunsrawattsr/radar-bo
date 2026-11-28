"""ProposedResearchProfile: user-approved research parameters, SEPARATE from the
paper-reference configuration (M8A-R1-P, 2026-11-26).

Separation contract (task §7):

* ``ScanningConfig()`` with no arguments remains the ORIGINAL paper-reference
  profile: every Lu et al. Table I parameter stays ``None`` (unspecified in
  the paper, never invented).
* This module carries the values EXPLICITLY APPROVED by the user as research
  assumptions (source category ``user_approved`` in the provenance register):

  - radar carrier frequency f = 3.5 GHz (3.5e9 Hz),
  - radar cross-section interval [0.004, 0.007] m^2 (ordered bounds),
  - system noise temperature T_sys = 273 K.

* The wavelength is DERIVED here (and in :meth:`ScanningConfig.derived_wavelength_m`)
  from the approved frequency and the SI-exact speed of light — it is never an
  independently editable parameter.
* The RCS interval midpoint (0.0055 m^2) is exposed for DESCRIPTIVE purposes
  only; it is NOT adopted as the operational RCS, and no RCS distribution
  (uniform, Gaussian or other) is assumed without separate approval.
* :meth:`to_scanning_config` produces a ``ScanningConfig`` with the approved
  values applied; the operational single-value RCS and every other paper
  parameter remain unresolved there, so physical radar calculations that need
  them keep failing clearly (``UnresolvedParameterError``) — nothing is
  activated by this profile.

All models JSON-serialize/deserialize losslessly via ``model_dump`` /
``model_validate_json`` (pydantic), keeping explicit provenance strings for
every approved value.
"""

from __future__ import annotations

import math
from typing import Final

from pydantic import Field, field_validator, model_validator

from radar_bo.config.base import StrictModel
from radar_bo.config.scanning_config import SPEED_OF_LIGHT_M_S, ScanningConfig

#: Approval provenance, kept machine-readable and human-readable.
_APPROVAL_NOTE: Final[str] = (
    "USER-APPROVED research assumption (M8A-R1-P instruction, 2026-11-26). "
    "Not reported in Lu et al. (ICC 2024, Table I symbols only); not derived "
    "from any source. The operating frequency is additionally stated by the "
    "user to be supported by the cellular scenario in final_updated_paper.pdf, "
    "which is NOT available in the workspace (recorded unavailable; supporting "
    "reference NOT directly verified — the approval itself is the basis)."
)

_APPROVED_FREQUENCY_HZ: Final[float] = 3.5e9
_APPROVED_RCS_MIN_M2: Final[float] = 0.004
_APPROVED_RCS_MAX_M2: Final[float] = 0.007
_APPROVED_SYSTEM_TEMPERATURE_K: Final[float] = 273.0


class ProposedResearchProfile(StrictModel):
    """User-approved numerical research parameters (M8A-R1-P).

    Every field carries an explicit provenance note; nothing here is attributed
    to a source paper, and nothing here activates physical radar calculations
    (the operational RCS point value and the remaining hardware/detector
    parameters stay unresolved).
    """

    carrier_frequency_hz: float = Field(
        default=_APPROVED_FREQUENCY_HZ,
        description="Radar carrier frequency f [Hz]; user-approved 3.5 GHz (positive, finite).",
    )
    radar_cross_section_min_m2: float = Field(
        default=_APPROVED_RCS_MIN_M2,
        description="Approved lower RCS bound sigma_min [m^2] (positive, finite).",
    )
    radar_cross_section_max_m2: float = Field(
        default=_APPROVED_RCS_MAX_M2,
        description="Approved upper RCS bound sigma_max [m^2] (positive, finite, > sigma_min).",
    )
    system_temperature_k: float = Field(
        default=_APPROVED_SYSTEM_TEMPERATURE_K,
        description="System noise temperature T_sys [K]; user-approved 273 K (positive, finite).",
    )
    # ---- Explicit provenance (serialized with the profile) -------------------
    carrier_frequency_provenance: str = Field(default=_APPROVAL_NOTE)
    rcs_bounds_provenance: str = Field(default=_APPROVAL_NOTE)
    system_temperature_provenance: str = Field(default=_APPROVAL_NOTE)
    speed_of_light_m_s: float = Field(
        default=SPEED_OF_LIGHT_M_S,
        description="SI 2019 exact speed of light [m/s]; fixed constant used for the wavelength derivation.",
    )
    boltzmann_constant_j_per_k: float = Field(
        default=1.380649e-23,
        description="SI 2019 exact Boltzmann constant [J/K]; fixed constant (recorded, not applied to any active model).",
    )

    # ---- Validation -----------------------------------------------------------
    @field_validator("carrier_frequency_hz", "system_temperature_k",
                     "radar_cross_section_min_m2", "radar_cross_section_max_m2")
    @classmethod
    def _positive_finite(cls, v: float, info) -> float:
        if not (math.isfinite(v) and v > 0.0):
            raise ValueError(f"{info.field_name} must be positive and finite; got {v!r}.")
        return v

    @model_validator(mode="after")
    def _rcs_bounds_ordered(self) -> "ProposedResearchProfile":
        if not (self.radar_cross_section_min_m2 < self.radar_cross_section_max_m2):
            raise ValueError(
                "radar_cross_section bounds must be strictly ordered "
                f"(min < max); got ({self.radar_cross_section_min_m2}, {self.radar_cross_section_max_m2})."
            )
        return self

    @property
    def derived_wavelength_m(self) -> float:
        """Wavelength DERIVED from the approved frequency: lambda = c/f [m].

        Exact SI constants only; not an independently editable parameter.
        """
        return self.speed_of_light_m_s / self.carrier_frequency_hz

    @property
    def descriptive_rcs_midpoint_m2(self) -> float:
        """Midpoint of the approved RCS interval [m^2] — DESCRIPTIVE ONLY.

        MUST NOT be adopted as the operational RCS and MUST NOT be presented
        as a distribution parameter (no uniform/Gaussian/other assumption
        without separate approval).
        """
        return 0.5 * (self.radar_cross_section_min_m2 + self.radar_cross_section_max_m2)

    def to_scanning_config(self) -> ScanningConfig:
        """Produce a ScanningConfig with the approved values applied.

        Applied: ``carrier_frequency_hz``, ``radar_cross_section_bounds_m2``,
        ``system_temperature``. Deliberately NOT applied: an operational
        single-value ``radar_cross_section`` (stays unresolved; the midpoint is
        not adopted), ``wavelength`` (derived, not stored), and every other
        paper parameter (stays unresolved). Physical radar calculations that
        require the unresolved values keep failing with
        ``UnresolvedParameterError``.
        """
        return ScanningConfig(
            carrier_frequency_hz=self.carrier_frequency_hz,
            radar_cross_section_bounds_m2=(self.radar_cross_section_min_m2, self.radar_cross_section_max_m2),
            system_temperature=self.system_temperature_k,
        )
