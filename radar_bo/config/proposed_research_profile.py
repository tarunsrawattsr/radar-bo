"""ProposedResearchProfile: user-approved research parameters, SEPARATE from the
paper-reference configuration (M8A-R1-P, 2026-11-26; final corrections 2026-11-26).

Separation contract (task §7 of the M8A-R1-P instruction; final-review §2–§4):

* ``ScanningConfig()`` with no arguments remains the ORIGINAL paper-reference
  profile: every Lu et al. Table I parameter stays ``None`` (unspecified in
  the paper, never invented).
* This module carries the values EXPLICITLY APPROVED by the user as research
  assumptions (source category ``user_approved`` in the provenance register):

  - radar carrier frequency f = 3.5 GHz (3.5e9 Hz),
  - radar cross-section interval [0.004, 0.007] m^2 (ordered bounds),
  - system noise temperature T_sys = 273 K.

* The wavelength is DERIVED here (and in :meth:`ScanningConfig.effective_wavelength_m`)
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

Final-correction guarantees (review §3 and §4):

* **Exact physical constants.** The speed of light and the Boltzmann constant
  are CANONICAL, defined once in ``scanning_config.py`` and imported here —
  both models therefore use identical values. Any attempt to supply a
  different (incorrect, zero, negative, NaN or infinite) value is REJECTED at
  construction AND during JSON deserialization by explicit validators;
  ``frozen=True`` additionally prevents post-construction mutation (the
  validators are not relied on frozen behavior alone).
* **Approval provenance discipline.** There are three configuration classes:
  (1) the USER-APPROVED baseline (the exact defaults, carrying the approval
  provenance strings); (2) EXPERIMENTAL VARIATIONS (any modified numerical
  value — these must carry the explicit experimental-variation provenance,
  NEVER the user-approval strings; supply the template strings explicitly or
  use :meth:`experimental_variant`); (3) NEWLY APPROVED configurations (a
  future explicit approval becomes a new baseline through a reviewed code
  change of the module constants and approval strings together). The model is
  FROZEN: numerical fields and provenance strings cannot be mutated after
  construction, so a variation can never silently inherit or alter the
  approval record. No experimental variation is activated here.
"""

from __future__ import annotations

import math
from typing import Final

from pydantic import ConfigDict, Field, field_validator, model_validator

from radar_bo.config.base import StrictModel
from radar_bo.config.scanning_config import (
    BOLTZMANN_CONSTANT_J_PER_K,
    SPEED_OF_LIGHT_M_S,
    ScanningConfig,
)

#: Approval provenance, kept machine-readable and human-readable.
#: (M8A-R1-P acceptance round: final_updated_paper.pdf is NOW available in the
#: workspace and was directly verified — its 3.5 GHz FR1 cellular carrier
#: SUPPORTS the approved frequency; see comm_scenario_rawat2026.* and
#: LITERATURE_AND_SOURCE_REGISTER.md §1.6. The user approval remains the
#: ACTIVE research provenance; the paper is supporting evidence, not the
#: source of the approval.)
_APPROVAL_NOTE: Final[str] = (
    "USER-APPROVED research assumption (M8A-R1-P instruction, 2026-11-26). "
    "Not reported in Lu et al. (ICC 2024, Table I symbols only); not derived "
    "from any source. The operating frequency is SUPPORTED by the cellular "
    "scenario in final_updated_paper.pdf (Rawat & Bishoyi, accepted at IEEE "
    "ANTS 2026; 5G NR FR1 carrier at 3.5 GHz, Section IV, verified directly in "
    "the PDF, sha256=2999d6c9546ad2c234cc69776cb7329bedbfd7183fd67cb5410cb5a48dbcb1f9) — "
    "the user approval remains the active research provenance, the paper is "
    "supporting evidence. This baseline is immutable: experimental variations "
    "must use ProposedResearchProfile.experimental_variant and never inherit "
    "this record."
)

#: Provenance template for experimental variations (review §4, class 2): any
#: modified numerical value MUST carry this record — it must never inherit the
#: user-approval classification.
_EXPERIMENTAL_VARIATION_NOTE: Final[str] = (
    "EXPERIMENTAL PARAMETER VARIATION (NOT user-approved): a local modification "
    "of the M8A-R1-P user-approved baseline (2026-11-26) for sensitivity or "
    "configuration studies. Carries NO user approval, must never be presented "
    "as an approved value, and is not activated in any scientific workflow. "
    "Separate review and approval are required before any scientific use."
)

_APPROVED_FREQUENCY_HZ: Final[float] = 3.5e9
_APPROVED_RCS_MIN_M2: Final[float] = 0.004
_APPROVED_RCS_MAX_M2: Final[float] = 0.007
_APPROVED_SYSTEM_TEMPERATURE_K: Final[float] = 273.0


class ProposedResearchProfile(StrictModel):
    """User-approved numerical research parameters (M8A-R1-P).

    Every field carries an explicit provenance record; nothing here is
    attributed to a source paper, and nothing here activates physical radar
    calculations (the operational RCS point value and the remaining
    hardware/detector parameters stay unresolved). The model is FROZEN:
    construction-time validators enforce the exact physical constants and the
    approval-provenance discipline, and no post-construction mutation is
    possible.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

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
    # ---- Exact physical constants (canonical: scanning_config) ---------------
    speed_of_light_m_s: float = Field(
        default=SPEED_OF_LIGHT_M_S,
        description=(
            "SI 2019 exact speed of light [m/s]; canonical constant defined in "
            "scanning_config.py (identical in both models). Validated exactly — "
            "overrides are rejected at construction and during deserialization."
        ),
    )
    boltzmann_constant_j_per_k: float = Field(
        default=BOLTZMANN_CONSTANT_J_PER_K,
        description=(
            "SI 2019 exact Boltzmann constant [J/K]; canonical constant defined in "
            "scanning_config.py (identical in both models). Validated exactly — "
            "overrides are rejected at construction and during deserialization. "
            "Recorded, not applied to any active model."
        ),
    )

    # ---- Validation -----------------------------------------------------------
    @field_validator("carrier_frequency_hz", "system_temperature_k",
                     "radar_cross_section_min_m2", "radar_cross_section_max_m2")
    @classmethod
    def _positive_finite(cls, v: float, info) -> float:
        if not (math.isfinite(v) and v > 0.0):
            raise ValueError(f"{info.field_name} must be positive and finite; got {v!r}.")
        return v

    @field_validator("speed_of_light_m_s")
    @classmethod
    def _exact_speed_of_light(cls, v: float) -> float:
        """Reject ANY alternative value (incorrect, zero, negative, NaN, inf)."""
        if not (math.isfinite(v) and v == SPEED_OF_LIGHT_M_S):
            raise ValueError(
                f"speed_of_light_m_s must be the SI-exact constant {SPEED_OF_LIGHT_M_S!r} m/s; "
                f"got {v!r}. The physical constants are canonical (single source in "
                "scanning_config.py) and cannot be overridden."
            )
        return v

    @field_validator("boltzmann_constant_j_per_k")
    @classmethod
    def _exact_boltzmann_constant(cls, v: float) -> float:
        """Reject ANY alternative value (incorrect, zero, negative, NaN, inf)."""
        if not (math.isfinite(v) and v == BOLTZMANN_CONSTANT_J_PER_K):
            raise ValueError(
                f"boltzmann_constant_j_per_k must be the SI-exact constant "
                f"{BOLTZMANN_CONSTANT_J_PER_K!r} J/K; got {v!r}. The physical constants are "
                "canonical (single source in scanning_config.py) and cannot be overridden."
            )
        return v

    @model_validator(mode="after")
    def _rcs_bounds_ordered(self) -> "ProposedResearchProfile":
        if not (self.radar_cross_section_min_m2 < self.radar_cross_section_max_m2):
            raise ValueError(
                "radar_cross_section bounds must be strictly ordered "
                f"(min < max); got ({self.radar_cross_section_min_m2}, {self.radar_cross_section_max_m2})."
            )
        return self

    @model_validator(mode="after")
    def _provenance_matches_configuration_class(self) -> "ProposedResearchProfile":
        """Approval-provenance discipline (review §4).

        * EXACT user-approved baseline → the approval provenance strings.
        * ANY modified numerical value → the explicit experimental-variation
          provenance strings MUST be supplied (never the approval strings) —
          a variation never inherits the user-approval classification.
        """
        is_baseline = (
            self.carrier_frequency_hz == _APPROVED_FREQUENCY_HZ
            and self.radar_cross_section_min_m2 == _APPROVED_RCS_MIN_M2
            and self.radar_cross_section_max_m2 == _APPROVED_RCS_MAX_M2
            and self.system_temperature_k == _APPROVED_SYSTEM_TEMPERATURE_K
        )
        if is_baseline:
            if (
                self.carrier_frequency_provenance != _APPROVAL_NOTE
                or self.rcs_bounds_provenance != _APPROVAL_NOTE
                or self.system_temperature_provenance != _APPROVAL_NOTE
            ):
                raise ValueError(
                    "the user-approved baseline must carry the exact approval provenance strings."
                )
        else:
            # M8A-R1-P acceptance round (§3): POSITIVE requirement — a modified
            # configuration must carry the designated experimental-variation
            # record in ALL provenance fields. This single positive check
            # rejects empty strings, arbitrary strings, mixed classifications
            # AND misleading approval claims; the explicit approval-claim scan
            # below gives a precise error for that specific misuse.
            approval_claim = (
                self.carrier_frequency_provenance == _APPROVAL_NOTE
                or self.rcs_bounds_provenance == _APPROVAL_NOTE
                or self.system_temperature_provenance == _APPROVAL_NOTE
                or "USER-APPROVED" in self.carrier_frequency_provenance
                or "USER-APPROVED" in self.rcs_bounds_provenance
                or "USER-APPROVED" in self.system_temperature_provenance
            )
            if approval_claim:
                raise ValueError(
                    "modified parameter values must NOT inherit or claim the user-approved "
                    "classification (approval strings, strings claiming user approval, and "
                    "mixed approved/experimental provenance are rejected): supply the "
                    "designated experimental-variation provenance explicitly "
                    "(or use ProposedResearchProfile.experimental_variant)."
                )
            if not (
                self.carrier_frequency_provenance == _EXPERIMENTAL_VARIATION_NOTE
                and self.rcs_bounds_provenance == _EXPERIMENTAL_VARIATION_NOTE
                and self.system_temperature_provenance == _EXPERIMENTAL_VARIATION_NOTE
            ):
                raise ValueError(
                    "modified parameter values must carry the designated experimental-variation "
                    "provenance record in ALL provenance fields (empty strings, arbitrary "
                    "strings and mixed classifications are rejected): "
                    "ProposedResearchProfile.experimental_variant(...) attaches it automatically."
                )
        return self

    # ---- Construction helpers -------------------------------------------------
    @classmethod
    def experimental_variant(cls, **overrides) -> "ProposedResearchProfile":
        """Build an EXPERIMENTAL VARIATION of the baseline (review §4, class 2).

        Any supplied numerical override replaces the approved value, and the
        independent experimental-variation provenance record is attached
        automatically — the variation never inherits the user-approval
        classification. The result is NOT activated anywhere; scientific use
        requires separate review and approval.
        """
        allowed = {"carrier_frequency_hz", "radar_cross_section_min_m2",
                   "radar_cross_section_max_m2", "system_temperature_k"}
        unknown = set(overrides) - allowed
        if unknown:
            raise ValueError(f"unknown experimental-variant overrides: {sorted(unknown)}.")
        return cls(
            carrier_frequency_provenance=_EXPERIMENTAL_VARIATION_NOTE,
            rcs_bounds_provenance=_EXPERIMENTAL_VARIATION_NOTE,
            system_temperature_provenance=_EXPERIMENTAL_VARIATION_NOTE,
            **overrides,
        )

    @property
    def is_user_approved_baseline(self) -> bool:
        """True iff the instance is the exact immutable user-approved baseline."""
        return (
            self.carrier_frequency_hz == _APPROVED_FREQUENCY_HZ
            and self.radar_cross_section_min_m2 == _APPROVED_RCS_MIN_M2
            and self.radar_cross_section_max_m2 == _APPROVED_RCS_MAX_M2
            and self.system_temperature_k == _APPROVED_SYSTEM_TEMPERATURE_K
        )

    # ---- Derived quantities (not independently editable inputs) --------------
    @property
    def derived_wavelength_m(self) -> float:
        """Wavelength DERIVED from the approved frequency: lambda = c/f [m].

        Exact SI constants only (validated at construction); not an
        independently editable parameter.
        """
        derived = self.speed_of_light_m_s / self.carrier_frequency_hz
        if not (math.isfinite(derived) and derived > 0.0):  # defensive (§6)
            raise ValueError("derived wavelength is not a positive finite number.")
        return derived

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
        not adopted), ``wavelength`` (derived via ``effective_wavelength_m``,
        not stored), and every other paper parameter (stays unresolved).
        Physical radar calculations that require the unresolved values keep
        failing with ``UnresolvedParameterError`` — while the wavelength now
        RESOLVES through the effective accessor (review §2).
        """
        return ScanningConfig(
            carrier_frequency_hz=self.carrier_frequency_hz,
            radar_cross_section_bounds_m2=(self.radar_cross_section_min_m2, self.radar_cross_section_max_m2),
            system_temperature=self.system_temperature_k,
        )
