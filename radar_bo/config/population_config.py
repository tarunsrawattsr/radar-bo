"""Generic object-population configuration (environment layer).

RESEARCH-APPLICATION-INDEPENDENT: describes permitted population sizes and
whether a single count applies uniformly within an experiment. The population
values themselves are supplied by the environment specification that composes
this model — this module contains no research-specific defaults.

Unresolved questions stay explicitly ``None`` (never an invented default).
"""

from __future__ import annotations

from pydantic import Field, field_validator

from radar_bo.config.base import StrictModel


class PopulationConfig(StrictModel):
    """Object population settings for one environment specification."""

    permitted_counts: tuple[int, ...] = Field(
        min_length=1,
        description="Permitted population counts (each >= 1), as supplied by the specification.",
    )
    uniform_count_within_experiment: bool | None = Field(
        default=None,
        description=(
            "Whether every region must use the SAME population count within one experiment. "
            "None = UNRESOLVED (the specification does not state it); must be approved "
            "before activation — never defaulted."
        ),
    )

    @field_validator("permitted_counts")
    @classmethod
    def _counts_positive(cls, value: tuple[int, ...]) -> tuple[int, ...]:
        for count in value:
            if count < 1:
                raise ValueError(f"Permitted population counts must be >= 1; got {value!r}.")
        return value
