"""Generic object-initialization configuration (environment layer).

RESEARCH-APPLICATION-INDEPENDENT: permitted initial velocity components,
orientation rules, and the (possibly unresolved) sampling/behaviour questions:
position distribution, velocity distribution, travel direction, boundary
behaviour and stationary-object semantics.

Unresolved fields are explicitly ``None`` and raise
:class:`~radar_bo.config.base.UnresolvedParameterError` via
:meth:`InitializationConfig.require_resolved` when an experiment needs them —
the framework never invents defaults for them.
"""

from __future__ import annotations

import math
from typing import ClassVar

from pydantic import Field, field_validator

from radar_bo.config.base import StrictModel, UnresolvedParameterError


class OrientationRule(StrictModel):
    """One orientation condition: for a given region orientation, a velocity
    component is fixed to a specified value at initialization."""

    orientation: str = Field(min_length=1, description="Region orientation this rule applies to (e.g. 'horizontal').")
    fixed_component: str = Field(
        description="Velocity component fixed by the rule ('vx' or 'vy').",
    )
    fixed_value_mps: float = Field(default=0.0, description="Value the fixed component must take (m/s).")

    @field_validator("fixed_component")
    @classmethod
    def _component_known(cls, value: str) -> str:
        if value not in ("vx", "vy"):
            raise ValueError(f"fixed_component must be 'vx' or 'vy'; got {value!r}.")
        return value


class InitializationConfig(StrictModel):
    """Initial-condition settings for one environment specification."""

    permitted_velocity_components_mps: tuple[float, ...] = Field(
        min_length=1,
        description="Permitted initial velocity component values (m/s), as supplied by the specification.",
    )
    orientation_rules: tuple[OrientationRule, ...] = Field(
        default_factory=tuple,
        description="Orientation conditions fixed by the specification (verbatim rules).",
    )
    initial_position_rule: str | None = Field(
        default=None,
        description="Rule describing WHERE initial positions may lie (verbatim); None = not specified.",
    )
    height_rule: str | None = Field(
        default=None,
        description="Rule describing object height relative to its region; None = not specified.",
    )
    position_distribution: str | None = Field(
        default=None,
        description="Sampling distribution over the permitted initial positions. None = UNRESOLVED.",
    )
    velocity_distribution: str | None = Field(
        default=None,
        description="Sampling distribution over the permitted initial velocities. None = UNRESOLVED.",
    )
    travel_direction: str | None = Field(
        default=None,
        description="Along-track travel direction convention. None = UNRESOLVED.",
    )
    boundary_behaviour: str | None = Field(
        default=None,
        description="Behaviour at region boundaries. None = UNRESOLVED.",
    )
    stationary_semantics: str | None = Field(
        default=None,
        description=(
            "Semantics of a zero initial velocity component (permitted by the value set; "
            "whole-mission meaning unspecified). None = UNRESOLVED."
        ),
    )

    UNRESOLVED_FIELDS: ClassVar[tuple[str, ...]] = (
        "position_distribution",
        "velocity_distribution",
        "travel_direction",
        "boundary_behaviour",
        "stationary_semantics",
    )

    @field_validator("permitted_velocity_components_mps")
    @classmethod
    def _velocities_finite(cls, value: tuple[float, ...]) -> tuple[float, ...]:
        for v in value:
            if not math.isfinite(v):
                raise ValueError(f"permitted_velocity_components_mps must be finite; got {value!r}.")
        return value

    def unresolved_fields(self) -> dict[str, str]:
        """``{field: unit}`` for every initialization field still unresolved."""
        return {
            name: "unspecified"
            for name in self.UNRESOLVED_FIELDS
            if getattr(self, name) is None
        }

    def require_resolved(self) -> None:
        """Raise :class:`UnresolvedParameterError` if any initialization field is None."""
        missing = self.unresolved_fields()
        if missing:
            raise UnresolvedParameterError(
                missing,
                guidance=(
                    "Initialization questions are unresolved in the specification "
                    "(see docs/FINAL_SIMULATION_ENVIRONMENT.md, issue register). "
                    "The framework does not invent defaults for them."
                ),
            )
