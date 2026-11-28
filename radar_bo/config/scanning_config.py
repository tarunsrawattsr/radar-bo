"""ScanningConfig: UCA scanning radar interface (Lu et al., Eqs. (16)-(21), Table I).

Every scanning parameter below is UNSPECIFIED in the paper: Table I lists
symbols only, with no numeric values. Each is therefore preserved as ``None``
with a provenance record (README non-negotiable: never invent missing paper
parameters). Values may be supplied later, individually, when an experiment
requires them and a justification exists; partially populated configurations
are valid.

The paper assumes full 360-degree azimuth coverage and a monostatic radar.
Boltzmann's constant is a standard physical constant (SI 2019 exact
definition), not a fitted parameter, so it is populated.

M8A-R1-P (2026-11-26), user-approved research assumptions layered onto this
paper-reference configuration WITHOUT activating any physical radar
calculation:

* ``carrier_frequency_hz`` = 3.5 GHz (user-approved); the wavelength is
  DERIVED from it (``derived_wavelength_m`` = c/f, SI-exact c), never an
  independently editable input;
* ``radar_cross_section_bounds_m2`` = (0.004, 0.007) (user-approved ordered
  interval); the OPERATIONAL single-value RCS stays unresolved — the midpoint
  is descriptive only, and no RCS distribution is assumed;
* ``system_temperature`` = 273 K (user-approved).

See ``radar_bo/config/proposed_research_profile.py`` for the separated
proposed-research profile that carries these approved values, and the
provenance register for their ``user_approved`` provenance records.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from typing import Final

from pydantic import Field, field_validator, model_validator

from radar_bo.config.base import StrictModel, UnresolvedParameterError

#: Human-readable units for every resolvable (possibly-None) scanning field.
#: Used to produce clear, unit-aware "unresolved parameter" errors.
_UNITS: Final[dict[str, str]] = {
    "peak_transmit_power": "W (peak pulse power, not average power)",
    "transmit_antenna_gain": "linear gain (dimensionless, not dBi)",
    "receive_antenna_gain": "linear gain (dimensionless, not dBi)",
    "wavelength": "m",
    "carrier_frequency_hz": "Hz (carrier frequency; wavelength is DERIVED from it)",
    "radar_cross_section": "m^2 (target RCS, paper symbol sigma)",
    "radar_cross_section_bounds_m2": "m^2 (approved ordered (min, max) RCS interval)",
    "loss_factor": "linear loss (>= 1, not dB)",
    "system_temperature": "K (paper symbol Ts)",
    "beam_angular_spacing": "deg (phi in Eq. (16): tau_s = (360 deg / phi) * tau_beam)",
    "reference_area": "m^2 (paper symbol S0 in Eq. (21))",
    "detection_probability": "probability in (0, 1) (paper symbol Pd)",
    "false_alarm_probability": "probability in (0, 1) (paper symbol Pf)",
    "required_detection_snr": "linear SNR (Shnidman-equation requirement in Eq. (21))",
}

#: Field names that an experiment may require from ScanningConfig.
RESOLVABLE_FIELDS: Final[tuple[str, ...]] = tuple(_UNITS)

_POSITIVE_FIELDS: Final[tuple[str, ...]] = (
    "peak_transmit_power",
    "transmit_antenna_gain",
    "receive_antenna_gain",
    "wavelength",
    "carrier_frequency_hz",
    "radar_cross_section",
    "system_temperature",
    "reference_area",
    "required_detection_snr",
)

_PROBABILITY_FIELDS: Final[tuple[str, ...]] = ("detection_probability", "false_alarm_probability")

#: SI 2019 exact definition of the speed of light in vacuum (m/s). Like the
#: Boltzmann constant below, this is a standard physical constant, not a fitted
#: value; it is used ONLY to derive the wavelength from the carrier frequency.
SPEED_OF_LIGHT_M_S: Final[float] = 299792458.0


class ScanningConfig(StrictModel):
    """Partially populated scanning configuration; unresolved fields stay ``None``."""

    # ---- Unspecified in the paper (Table I symbols without values) ----------
    peak_transmit_power: float | None = Field(
        default=None, description="Peak transmit power; distinct from average transmitted power."
    )
    transmit_antenna_gain: float | None = Field(default=None, description="Transmit antenna gain, linear.")
    receive_antenna_gain: float | None = Field(default=None, description="Receive antenna gain, linear (monostatic).")
    wavelength: float | None = Field(
        default=None,
        description=(
            "Carrier wavelength [m]. M8A-R1-P: when ``carrier_frequency_hz`` is supplied, the "
            "wavelength is DERIVED from it (``derived_wavelength_m`` = c/f) rather than stored "
            "as an independently editable input; an independently supplied wavelength must be "
            "consistent with the derived one."
        ),
    )
    carrier_frequency_hz: float | None = Field(
        default=None,
        description=(
            "Radar carrier frequency f [Hz]. M8A-R1-P: USER-APPROVED research assumption "
            "(3.5 GHz, 2026-11-26); positive and finite when supplied. The paper reports no "
            "carrier frequency (Table I symbols only). Wavelength is derived from this value, "
            "never stored independently."
        ),
    )
    radar_cross_section: float | None = Field(
        default=None,
        description=(
            "Target radar cross section (paper symbol sigma) [m^2]. M8A-R1-P: the OPERATIONAL "
            "point value stays UNRESOLVED — the user approved only the ordered RCS interval "
            "``radar_cross_section_bounds_m2``; the interval midpoint is recorded for "
            "descriptive purposes only and is NOT adopted as the operational value, and no "
            "RCS distribution (uniform/Gaussian/other) is assumed without approval."
        ),
    )
    radar_cross_section_bounds_m2: tuple[float, float] | None = Field(
        default=None,
        description=(
            "USER-APPROVED ordered RCS interval (sigma_min, sigma_max) [m^2] (M8A-R1-P, "
            "2026-11-26): (0.004, 0.007). Strictly ordered, positive, finite; defines the "
            "support of the RCS interval without selecting an operational value or a "
            "distribution."
        ),
    )
    loss_factor: float | None = Field(default=None, description="System loss factor, linear, >= 1.")
    system_temperature: float | None = Field(
        default=None,
        description=(
            "System noise temperature Ts [K]. M8A-R1-P: USER-APPROVED research assumption "
            "(273 K, 2026-11-26); positive and finite when supplied."
        ),
    )
    beam_angular_spacing: float | None = Field(
        default=None,
        description=(
            "phi in Eq. (16). The paper calls it the 'phase delay between adjacent "
            "radar beams'; it is treated here as the angular spacing in degrees "
            "(so the number of beams is 360/phi). Flagged in the provenance "
            "register as an interpretational assumption."
        ),
    )
    reference_area: float | None = Field(default=None, description="S0 in Eq. (21), nonzero reference area.")
    detection_probability: float | None = Field(default=None, description="Pd, strict (0, 1).")
    false_alarm_probability: float | None = Field(default=None, description="Pf, strict (0, 1).")
    required_detection_snr: float | None = Field(
        default=None,
        description=(
            "Required detection SNR (linear) per the Shnidman equation referenced "
            "in Eq. (21). The paper does not give the Shnidman implementation "
            "settings (number of pulses, integration mode, etc.), so this stays "
            "unresolved until independently justified."
        ),
    )

    # ---- Standard physical constant (SI 2019 exact, not a fitted value) -----
    boltzmann_constant: float = Field(
        default=1.380649e-23,
        frozen=True,
        description="Boltzmann constant k in J/K; standard constant (SI 2019 exact definition).",
    )

    # ---- Validators ----------------------------------------------------------
    @field_validator(*_POSITIVE_FIELDS)
    @classmethod
    def _positive_when_supplied(cls, v: float | None, info) -> float | None:
        if v is not None and v <= 0.0:
            raise ValueError(f"{info.field_name} must be positive when supplied; got {v}.")
        return v

    @field_validator("loss_factor")
    @classmethod
    def _loss_at_least_one(cls, v: float | None) -> float | None:
        if v is not None and v < 1.0:
            raise ValueError(f"loss_factor must be >= 1 (linear); got {v}.")
        return v

    @field_validator(*_PROBABILITY_FIELDS)
    @classmethod
    def _strict_probability(cls, v: float | None, info) -> float | None:
        if v is not None and not (0.0 < v < 1.0):
            raise ValueError(f"{info.field_name} must lie strictly in (0, 1); got {v}.")
        return v

    @field_validator("beam_angular_spacing")
    @classmethod
    def _spacing_within_circle(cls, v: float | None) -> float | None:
        if v is not None and not (0.0 < v <= 360.0):
            raise ValueError(f"beam_angular_spacing must lie in (0, 360] degrees; got {v}.")
        return v

    @field_validator("radar_cross_section_bounds_m2")
    @classmethod
    def _ordered_rcs_bounds(
        cls, v: tuple[float, float] | None
    ) -> tuple[float, float] | None:
        if v is None:
            return v
        lo, hi = v
        for x in (lo, hi):
            if not (math.isfinite(x) and x > 0.0):
                raise ValueError(f"radar_cross_section_bounds_m2 entries must be positive finite; got {v}.")
        if not (lo < hi):
            raise ValueError(
                f"radar_cross_section_bounds_m2 must be strictly ordered (min < max); got {v}."
            )
        return v

    @field_validator("carrier_frequency_hz")
    @classmethod
    def _frequency_finite_positive(cls, v: float | None) -> float | None:
        if v is not None and not (math.isfinite(v) and v > 0.0):
            raise ValueError(f"carrier_frequency_hz must be positive and finite; got {v}.")
        return v

    @field_validator("system_temperature")
    @classmethod
    def _temperature_finite_positive(cls, v: float | None) -> float | None:
        if v is not None and not (math.isfinite(v) and v > 0.0):
            raise ValueError(f"system_temperature must be positive and finite; got {v}.")
        return v

    @model_validator(mode="after")
    def _wavelength_consistent_with_frequency(self) -> "ScanningConfig":
        """M8A-R1-P: the wavelength must be DERIVED from the carrier frequency.

        When both are supplied, an independently stored wavelength is accepted
        only if it agrees with the derived c/f value (relative tolerance 1e-6);
        a contradicting wavelength is rejected instead of silently coexisting.
        """
        if self.carrier_frequency_hz is not None and self.wavelength is not None:
            derived = SPEED_OF_LIGHT_M_S / self.carrier_frequency_hz
            if abs(self.wavelength - derived) > 1e-6 * derived:
                raise ValueError(
                    "wavelength must be derived from carrier_frequency_hz "
                    f"(c/f = {derived!r} m); independently supplied wavelength "
                    f"{self.wavelength!r} m is inconsistent."
                )
        return self

    # ---- Derived quantities (not independently editable inputs) --------------
    @property
    def derived_wavelength_m(self) -> float | None:
        """Wavelength derived from the approved carrier frequency: lambda = c/f.

        ``None`` when no carrier frequency is configured. This is the
        operational wavelength accessor — the stored ``wavelength`` field is
        only a consistency-checked mirror, never an independent input.
        """
        if self.carrier_frequency_hz is None:
            return None
        return SPEED_OF_LIGHT_M_S / self.carrier_frequency_hz

    # ---- Resolution helpers ---------------------------------------------------
    def ensure_resolved(self, names: Iterable[str]) -> None:
        """Fail clearly if any requested scanning parameter is still ``None``.

        Experiments that need scanning physics must call this with the exact
        fields they use, so missing paper parameters surface as a single,
        unit-aware error instead of silent fabricated values.
        """
        missing: dict[str, str] = {}
        for name in names:
            if name not in _UNITS:
                raise AttributeError(f"Unknown ScanningConfig field: {name!r}. Resolvable fields: {RESOLVABLE_FIELDS}.")
            if getattr(self, name) is None:
                missing[f"scanning.{name}"] = _UNITS[name]
        if missing:
            raise UnresolvedParameterError(
                missing,
                guidance=(
                    "These scanning parameters are unspecified in Lu et al. (Table I lists "
                    "symbols only). Supply justified values in ScanningConfig, or extend the "
                    "provenance register with a documented proposed assumption."
                ),
            )
