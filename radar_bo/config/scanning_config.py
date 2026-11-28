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

M8B parameter resolution (2026-11-26, user/supervisor instruction) layered on top,
STILL configuration-layer only (no physics activated):

* the hardware/detector parameters are RESOLVED as explicitly selected research
  assumptions — peak transmit power 46 dBm, equal transmit/receive gains 14 dBi,
  system loss 21 dB, reference scanning area 0.1 km^2 (horizontal geographical
  area), scalar RCS 0.005 m^2 (inside the approved bounds), Pd = 0.9, Pf = 1e-3,
  required detection SNR 10.7 dB — with ALL unit conversions performed
  programmatically in ``radar_bo/config/m8b_parameter_profile.py`` (never
  hard-coded rounded values);
* the ELECTRICAL phase delay pi*sin(15 deg) is stored in
  ``electrical_phase_delay_rad``, SEPARATE from the (still unsupplied) angular
  ``beam_angular_spacing`` — see the field descriptions;
* ``beam_angular_spacing`` and ``beam_duration_s`` remain ``None``: genuinely
  unsupplied model parameters (never invented).

See ``radar_bo/config/proposed_research_profile.py`` for the separated
M8A-R1-P proposed-research profile that carries the earlier approved values, and
``radar_bo/config/m8b_parameter_profile.py`` for the M8B resolved-parameter
profile; the provenance register records the provenance of every field.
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
    "electrical_phase_delay_rad": "rad (ELECTRICAL steering phase pi*sin(theta); DISTINCT from beam_angular_spacing)",
    "beam_duration_s": "s (tau_beam in Eqs. (16), (19), (20): duration of each scanning beam)",
    "reference_area": "m^2 (paper symbol S0 in Eq. (21))",
    "detection_probability": "probability in (0, 1) (paper symbol Pd)",
    "false_alarm_probability": "probability in (0, 1) (paper symbol Pf)",
    "required_detection_snr": "linear SNR (Shnidman-equation requirement in Eq. (21))",
}

#: Field names that an experiment may require from ScanningConfig.
RESOLVABLE_FIELDS: Final[tuple[str, ...]] = tuple(_UNITS)

_POSITIVE_FIELDS: Final[tuple[str, ...]] = (
    "peak_transmit_power",
    "electrical_phase_delay_rad",
    "beam_duration_s",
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
#: THIS MODULE IS THE CANONICAL SOURCE of both constants: the proposed-research
#: profile imports them, so both models use identical values, and both models
#: VALIDATE against them (an override attempt is rejected at construction AND
#: during deserialization — frozen-field behavior alone is not relied upon).
SPEED_OF_LIGHT_M_S: Final[float] = 299792458.0
BOLTZMANN_CONSTANT_J_PER_K: Final[float] = 1.380649e-23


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
            "Carrier wavelength [m]. M8A-R1-P final corrections: the AUTHORITATIVE effective "
            "wavelength is ``effective_wavelength_m`` — DERIVED from ``carrier_frequency_hz`` "
            "(c/f) whenever a frequency is configured; this stored field then serves only as a "
            "consistency-checked mirror (it must match c/f within 1e-6 relative tolerance or "
            "the configuration is rejected) and is never an independently editable input. A "
            "stored wavelength supplied WITHOUT a frequency is accepted as a legacy value for "
            "reference configurations (and is then the effective wavelength). When neither a "
            "frequency nor a wavelength is supplied, the wavelength stays unresolved."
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
            "phi in Eq. (16): tau_s = (360 deg / phi) * tau_beam. INTERPRETATION RESOLVED "
            "(M8B parameter resolution, 2026-11-26): for Eq. (16) to yield a TIME, phi must "
            "be an ANGULAR quantity (degrees), while the paper calls it the 'phase delay "
            "between adjacent radar beams'. The user/supervisor-approved value pi*sin(15 deg) "
            "in radians is an ELECTRICAL steering phase (array-theory progressive phase for a "
            "half-wavelength-spaced array steering to 15 deg) and is stored SEPARATELY in "
            "``electrical_phase_delay_rad`` — it must NEVER be inserted into this "
            "degrees-denominated field (a cross-field guard rejects the exact misuse). The "
            "angular beam spacing itself remains UNSUPPLIED (None): the number of beams "
            "(360/phi) and Eq. (16) stay blocked until it is separately justified."
        ),
    )
    electrical_phase_delay_rad: float | None = Field(
        default=None,
        description=(
            "ELECTRICAL phase delay between adjacent array elements [rad] (M8B parameter "
            "resolution, 2026-11-26): approved as phi = pi*sin(15 deg) and computed "
            "PROGRAMMATICALLY (never a hard-coded rounded value). Array-theory grounding: "
            "the progressive steering phase of a uniformly spaced array is "
            "Delta_psi = (2*pi*d/lambda)*sin(theta); for the standard half-wavelength "
            "spacing d = lambda/2 this reduces to Delta_psi = pi*sin(theta), so the approved "
            "value corresponds to a 15 deg steering direction (arcsin(phi/pi) = 15 deg "
            "exactly) — consistent with the UCA beam steering of Lu et al. Section III-A. "
            "Stored SEPARATELY from ``beam_angular_spacing`` (degrees): the two are DISTINCT "
            "quantities related through the antenna model, not interchangeable."
        ),
    )
    beam_duration_s: float | None = Field(
        default=None,
        description=(
            "tau_beam in Eq. (16): the time duration of each scanning beam [s] (Lu et al. "
            "Table I lists the symbol without a value). Required by the scanning-time "
            "Eq. (16) and as the integration factor Pt*tau_beam in Eqs. (19)-(20). "
            "UNSUPPLIED — preserved as None, never invented."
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
        default=BOLTZMANN_CONSTANT_J_PER_K,
        frozen=True,
        description="Boltzmann constant k in J/K; standard constant (SI 2019 exact definition).",
    )

    # ---- Validated-reconstruction assignment (M8A-R1-P final corrections §6) --
    def __setattr__(self, name: str, value):
        """Assignment as VALIDATED RECONSTRUCTION for ScanningConfig fields.

        Pydantic's ``validate_assignment`` can persist the assigned value even
        when a MODEL validator subsequently rejects the configuration state
        (field-level validators abort before persisting; model-level
        validators run after the internal update). A failed cross-field
        assignment must never leave the configuration in an invalid state, so
        field assignment is performed as: dump the current configuration →
        apply the single change → validate the COMPLETE candidate → atomically
        adopt the validated state. Any validation failure propagates and the
        original configuration is untouched. Frozen models (e.g. the
        proposed-research profile) and non-field attributes delegate to the
        pydantic machinery unchanged.
        """
        if (
            type(self).model_config.get("validate_assignment")
            and name in type(self).model_fields
        ):
            payload = self.model_dump()
            payload[name] = value
            candidate = type(self).model_validate(payload)
            object.__setattr__(self, "__dict__", candidate.__dict__)
            object.__setattr__(
                self, "__pydantic_fields_set__",
                set(candidate.__pydantic_fields_set__) | {name},
            )
            return
        super().__setattr__(name, value)

    # ---- Validators ----------------------------------------------------------
    @field_validator(*_POSITIVE_FIELDS)
    @classmethod
    def _positive_when_supplied(cls, v: float | None, info) -> float | None:
        # M8A-R1-P final corrections (§6): NaN and +inf are NOT positive —
        # every physical parameter must be explicitly finite when supplied.
        if v is not None and not (math.isfinite(v) and v > 0.0):
            raise ValueError(f"{info.field_name} must be a positive finite number; got {v!r}.")
        return v

    @field_validator("loss_factor")
    @classmethod
    def _loss_at_least_one(cls, v: float | None) -> float | None:
        # NaN comparisons are False, so NaN would silently pass a bare "< 1"
        # check — finiteness is enforced explicitly (§6).
        if v is not None and not (math.isfinite(v) and v >= 1.0):
            raise ValueError(f"loss_factor must be a finite number >= 1 (linear); got {v!r}.")
        return v

    @field_validator("boltzmann_constant")
    @classmethod
    def _exact_boltzmann_constant(cls, v: float) -> float:
        # M8A-R1-P final corrections (§3): the frozen field alone does NOT
        # reject an incorrect constructor value — the SI-exact constant is
        # validated explicitly (construction AND deserialization).
        if not (math.isfinite(v) and v == BOLTZMANN_CONSTANT_J_PER_K):
            raise ValueError(
                f"boltzmann_constant must be the SI-exact constant {BOLTZMANN_CONSTANT_J_PER_K!r} J/K; "
                f"got {v!r}. Physical constants are canonical and cannot be overridden."
            )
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
    def _cross_field_consistency(self) -> "ScanningConfig":
        """M8A-R1-P final corrections (§2, §5): cross-dependent fields are
        validated TOGETHER, at construction AND on every assignment
        (validate_assignment re-runs model validators, so a rejected assignment
        leaves the configuration unchanged — pydantic keeps the previous value
        when a validator raises).

        * wavelength vs carrier frequency: when both are supplied, an
          independently stored wavelength is accepted only if it agrees with
          the derived c/f value (relative tolerance 1e-6); a contradicting
          wavelength is REJECTED — derived and stored representations can
          never silently disagree. A wavelength supplied WITHOUT a frequency
          is a legacy reference-configuration value (accepted, no derivation
          to contradict).
        * scalar RCS vs RCS interval: a supplied operational scalar must be
          finite, positive and INSIDE the declared interval; contradictory
          combinations are rejected.
        """
        if self.carrier_frequency_hz is not None and self.wavelength is not None:
            derived = SPEED_OF_LIGHT_M_S / self.carrier_frequency_hz
            if abs(self.wavelength - derived) > 1e-6 * derived:
                raise ValueError(
                    "wavelength must be derived from carrier_frequency_hz "
                    f"(c/f = {derived!r} m); independently supplied wavelength "
                    f"{self.wavelength!r} m is inconsistent."
                )
        if (
            self.beam_angular_spacing is not None
            and self.electrical_phase_delay_rad is not None
            and self.beam_angular_spacing == self.electrical_phase_delay_rad
        ):
            raise ValueError(
                "misuse rejected: the ELECTRICAL phase delay (rad) was stored in "
                "beam_angular_spacing, which denotes the ANGULAR beam spacing in "
                "DEGREES (Eq. (16) requires an angular quantity). Store the electrical "
                "steering phase in electrical_phase_delay_rad; the two are distinct "
                "quantities related through the antenna model, not interchangeable."
            )
        if self.radar_cross_section is not None and self.radar_cross_section_bounds_m2 is not None:
            sigma = self.radar_cross_section
            if not (math.isfinite(sigma) and sigma > 0.0):
                raise ValueError(
                    f"radar_cross_section must be positive and finite when supplied together with "
                    f"radar_cross_section_bounds_m2; got {sigma!r}."
                )
            lo, hi = self.radar_cross_section_bounds_m2
            if not (lo <= sigma <= hi):
                raise ValueError(
                    f"contradictory RCS configuration: scalar radar_cross_section {sigma!r} m^2 lies "
                    f"OUTSIDE the declared interval [{lo!r}, {hi!r}] m^2."
                )
        return self

    # Backwards-compatible validator name (M8A-R1-P first implementation).
    _wavelength_consistent_with_frequency = _cross_field_consistency

    # ---- Derived / effective quantities --------------------------------------
    @property
    def derived_wavelength_m(self) -> float | None:
        """Wavelength DERIVED from a configured carrier frequency: lambda = c/f.

        ``None`` when no carrier frequency is configured. The result is
        guaranteed finite and positive (the frequency is validated finite and
        positive; a defensive finiteness check guards the derived value, §6).
        """
        if self.carrier_frequency_hz is None:
            return None
        derived = SPEED_OF_LIGHT_M_S / self.carrier_frequency_hz
        if not (math.isfinite(derived) and derived > 0.0):  # defensive (§6)
            raise ValueError(
                f"derived wavelength is not a positive finite number for carrier frequency "
                f"{self.carrier_frequency_hz!r} Hz."
            )
        return derived

    @property
    def effective_wavelength_m(self) -> float | None:
        """THE single authoritative effective-wavelength accessor (M8A-R1-P
        final corrections, §2).

        Resolution order:
        1. if a carrier frequency is configured, the wavelength is DERIVED
           (c/f) — the authoritative value;
        2. else, a stored legacy ``wavelength`` (accepted only for reference
           configurations without a frequency) is the effective value;
        3. else ``None`` — the wavelength is genuinely unresolved.

        The parameter-resolution interface (``ensure_resolved``) recognizes
        the wavelength as RESOLVED whenever this accessor returns a value, so
        a configuration with a valid derived frequency resolves the wavelength
        even though the stored attribute is ``None`` (the derived and stored
        representations can never silently disagree — see the cross-field
        consistency validator).
        """
        derived = self.derived_wavelength_m
        if derived is not None:
            return derived
        wl = self.wavelength
        if wl is None:
            return None
        if not (math.isfinite(wl) and wl > 0.0):  # defensive (§6)
            raise ValueError(f"stored wavelength must be a positive finite number; got {wl!r}.")
        return wl

    # ---- Resolution helpers ---------------------------------------------------
    def ensure_resolved(self, names: Iterable[str]) -> None:
        """Fail clearly if any requested scanning parameter is still unresolved.

        Experiments that need scanning physics must call this with the exact
        fields they use, so missing paper parameters surface as a single,
        unit-aware error instead of silent fabricated values.

        M8A-R1-P final corrections (§2): the interface resolves the wavelength
        through the authoritative ``effective_wavelength_m`` accessor — a
        wavelength derived from a valid configured carrier frequency COUNTS as
        resolved, a legacy stored wavelength counts as resolved, and neither
        (no frequency, no stored wavelength) stays unresolved.
        """
        missing: dict[str, str] = {}
        for name in names:
            if name not in _UNITS:
                raise AttributeError(f"Unknown ScanningConfig field: {name!r}. Resolvable fields: {RESOLVABLE_FIELDS}.")
            value = self.effective_wavelength_m if name == "wavelength" else getattr(self, name)
            if value is None:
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
