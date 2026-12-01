"""Generic rectangular-region spatial configuration (environment layer).

This module is RESEARCH-APPLICATION-INDEPENDENT: it knows nothing about
corridors, UAVs, radars or the final environment specification. It provides:

* :class:`RectangularRegion` — a validated axis-aligned rectangular region in
  a declared dimension. Validation DETECTS and REPORTS problems and never
  modifies supplied geometry (no reordering, no clamping, no silent fixes).
* :class:`RawRegionDefinition` — a verbatim, order-preserving capture of a
  user-supplied region definition (endpoint pairs exactly as written). It is
  a RETENTION layer only: it performs no order validation so that original
  specifications are never rewritten; validated geometry must go through
  :class:`RectangularRegion`.
* :class:`SpatialEnvironmentConfig` — spatial environment container (dimension,
  radar reference point, raw definitions, validated regions).

Validation coverage (generic spatial layer, per migration spec section 8):
missing coordinate values, non-finite values, incorrect dimensionality,
reversed or degenerate intervals, inconsistent declared dimensions, duplicate
region identifiers and missing required fields — all reported as clear errors.
"""

from __future__ import annotations

import math

from pydantic import Field, model_validator

from radar_bo.config.base import StrictModel


class RawRegionDefinition(StrictModel):
    """Verbatim user-supplied region definition — endpoint pairs AS WRITTEN.

    Order of the two endpoints is intentionally NOT enforced here: this layer
    exists to retain the original specification unchanged (including reversed
    pairs). Any downstream use must convert to :class:`RectangularRegion`,
    which validates strictly and refuses reversed or degenerate intervals.
    """

    region_id: str = Field(min_length=1, description="Identifier exactly as supplied by the user.")
    x_interval: tuple[float, float] = Field(description="First endpoint pair, verbatim (order preserved).")
    y_interval: tuple[float, float] = Field(description="Second endpoint pair, verbatim (order preserved).")


class RectangularRegion(StrictModel):
    """Validated axis-aligned rectangle: x_interval and y_interval with lo < hi.

    Supplied geometry is NEVER modified. Reversed (lo > hi) or degenerate
    (lo == hi) intervals raise a clear ValueError naming the region and axis.
    """

    region_id: str = Field(min_length=1, description="Unique region identifier.")
    dimension: int = Field(default=2, ge=1, description="Declared spatial dimension of this region.")
    x_interval: tuple[float, float] = Field(description="Ordered bounds (x_min, x_max), metres.")
    y_interval: tuple[float, float] = Field(description="Ordered bounds (y_min, y_max), metres.")

    @model_validator(mode="after")
    def _validate_geometry(self) -> "RectangularRegion":
        # Dimensionality: this generic type only describes 2-D rectangles.
        if self.dimension != 2:
            raise ValueError(
                f"Region {self.region_id!r}: declared dimension {self.dimension} is inconsistent "
                "with the 2-D rectangular-region type (expected dimension=2)."
            )
        for axis, (lo, hi) in (("x", self.x_interval), ("y", self.y_interval)):
            if not (math.isfinite(lo) and math.isfinite(hi)):
                raise ValueError(
                    f"Region {self.region_id!r}: non-finite {axis} coordinate in interval "
                    f"{(lo, hi)!r}; supplied geometry is not modified."
                )
            if lo > hi:
                raise ValueError(
                    f"Region {self.region_id!r}: REVERSED {axis} interval {(lo, hi)!r} "
                    f"(first endpoint {lo} > second endpoint {hi}). Interval bounds must be "
                    "ordered lo < hi. The supplied geometry is not reordered automatically; "
                    "resolve the specification ambiguity first."
                )
            if lo == hi:
                raise ValueError(
                    f"Region {self.region_id!r}: DEGENERATE {axis} interval {(lo, hi)!r} "
                    f"(zero extent; {axis}_min == {axis}_max == {lo}). A rectangular region "
                    "must have positive extent on every axis."
                )
        return self

    @property
    def width(self) -> float:
        """Extent along x (m)."""
        return self.x_interval[1] - self.x_interval[0]

    @property
    def height(self) -> float:
        """Extent along y (m)."""
        return self.y_interval[1] - self.y_interval[0]

    @property
    def corners(self) -> tuple[tuple[float, float], ...]:
        """Corner coordinates {(x1,y1), (x1,y2), (x2,y1), (x2,y2)} in fixed order."""
        x1, x2 = self.x_interval
        y1, y2 = self.y_interval
        return ((x1, y1), (x1, y2), (x2, y1), (x2, y2))


class SpatialEnvironmentConfig(StrictModel):
    """Spatial environment: dimension, radar reference point, regions.

    ``raw_regions`` retains user-supplied definitions verbatim;
    ``regions`` holds VALIDATED geometry (possibly empty while specification
    ambiguities remain unresolved). Both lists reject duplicate identifiers.
    """

    spatial_dimension: int = Field(default=2, ge=1, description="Declared spatial dimension of the environment.")
    radar_horizontal_position_m: tuple[float, float] = Field(
        description="Radar horizontal reference position (x, y), metres."
    )
    raw_regions: list[RawRegionDefinition] = Field(
        default_factory=list, description="Verbatim user-supplied region definitions (order preserved)."
    )
    regions: list[RectangularRegion] = Field(
        default_factory=list, description="Validated rectangular regions (empty until approved)."
    )

    @model_validator(mode="after")
    def _validate_container(self) -> "SpatialEnvironmentConfig":
        for axis, value in (("x", self.radar_horizontal_position_m[0]), ("y", self.radar_horizontal_position_m[1])):
            if not (math.isfinite(value)):
                raise ValueError(
                    f"radar_horizontal_position_m: non-finite {axis} coordinate {value!r}; "
                    "supplied geometry is not modified."
                )
        for label, ids in (
            ("raw_regions", [r.region_id for r in self.raw_regions]),
            ("regions", [r.region_id for r in self.regions]),
        ):
            dupes = sorted({i for i in ids if ids.count(i) > 1})
            if dupes:
                raise ValueError(f"Duplicate region identifier(s) in {label}: {dupes}.")
        for region in self.regions:
            if region.dimension != self.spatial_dimension:
                raise ValueError(
                    f"Inconsistent declared dimensions: region {region.region_id!r} declares "
                    f"dimension {region.dimension} but the environment declares "
                    f"spatial_dimension {self.spatial_dimension}."
                )
        return self

    def validated_regions_from_raw(self) -> list[RectangularRegion]:
        """Convert raw definitions to validated regions WITHOUT altering geometry.

        Raises ``ValueError`` listing EVERY region whose verbatim endpoints are
        reversed, degenerate or non-finite. No endpoint is reordered: fixing
        the geometry requires an approved specification interpretation.
        """
        if not self.raw_regions:
            raise ValueError("No raw region definitions present to validate.")
        built: list[RectangularRegion] = []
        errors: list[str] = []
        for raw in self.raw_regions:
            try:
                built.append(RectangularRegion(
                    region_id=raw.region_id,
                    dimension=self.spatial_dimension,
                    x_interval=raw.x_interval,
                    y_interval=raw.y_interval,
                ))
            except ValueError as exc:  # collect ALL failures for one clear report
                errors.append(str(exc))
        if errors:
            raise ValueError(
                "Raw region definitions failed validation (geometry NOT modified):\n  - "
                + "\n  - ".join(errors)
            )
        return built
