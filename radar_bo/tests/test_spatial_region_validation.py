"""Generic rectangular-region / spatial-configuration validation tests.

Abstract fixtures only — no research application (no corridors, UAVs, radars)
is referenced here, per the migration requirement that the generic validators
be testable independently of the research application.
"""

from __future__ import annotations

import math

import pytest
from pydantic import ValidationError

from radar_bo.config.spatial_config import (
    RawRegionDefinition,
    RectangularRegion,
    SpatialEnvironmentConfig,
)


# ---------------------------------------------------------------------------
# Abstract fixtures (generic axis-aligned rectangles in an abstract plane)
# ---------------------------------------------------------------------------

@pytest.fixture
def unit_region() -> RectangularRegion:
    return RectangularRegion(region_id="box_a", x_interval=(0.0, 10.0), y_interval=(-3.0, 7.0))


class TestRectangularRegionValid:
    def test_valid_region_properties(self, unit_region):
        assert unit_region.width == 10.0
        assert unit_region.height == 10.0
        assert unit_region.corners == ((0.0, -3.0), (0.0, 7.0), (10.0, -3.0), (10.0, 7.0))

    def test_serialization_roundtrip(self, unit_region):
        dumped = unit_region.model_dump()
        again = RectangularRegion.model_validate(dumped)
        assert again == unit_region

    def test_negative_bounds_are_legal_when_ordered(self):
        region = RectangularRegion(region_id="box_b", x_interval=(-5.0, -1.0), y_interval=(-2.0, 2.0))
        assert region.width == 4.0 and region.height == 4.0


class TestRectangularRegionRejects:
    def test_missing_required_fields(self):
        with pytest.raises(ValidationError) as exc:
            RectangularRegion(region_id="box_c")  # type: ignore[call-arg]
        msg = str(exc.value)
        assert "x_interval" in msg and "y_interval" in msg

    def test_missing_explicit_null_coordinate(self):
        with pytest.raises(ValidationError):
            RectangularRegion(region_id="box_d", x_interval=None, y_interval=(0.0, 1.0))  # type: ignore[arg-type]

    def test_incorrect_dimensionality_too_few_values(self):
        with pytest.raises(ValidationError):
            RectangularRegion(region_id="box_e", x_interval=(0.0,), y_interval=(0.0, 1.0))  # type: ignore[arg-type]

    def test_incorrect_dimensionality_too_many_values(self):
        with pytest.raises(ValidationError):
            RectangularRegion(region_id="box_f", x_interval=(0.0, 1.0, 2.0), y_interval=(0.0, 1.0))  # type: ignore[arg-type]

    def test_reversed_x_interval_is_rejected_without_reordering(self):
        with pytest.raises(ValidationError, match="REVERSED x interval"):
            RectangularRegion(region_id="box_g", x_interval=(10.0, 0.0), y_interval=(0.0, 1.0))

    def test_reversed_y_interval_is_rejected_without_reordering(self):
        with pytest.raises(ValidationError, match="REVERSED y interval"):
            RectangularRegion(region_id="box_h", x_interval=(0.0, 1.0), y_interval=(7.0, -3.0))

    def test_degenerate_interval_is_rejected(self):
        with pytest.raises(ValidationError, match="DEGENERATE"):
            RectangularRegion(region_id="box_i", x_interval=(2.0, 2.0), y_interval=(0.0, 1.0))

    @pytest.mark.parametrize("bad", [(0.0, math.inf), (math.nan, 1.0), (-math.inf, 1.0)])
    def test_non_finite_coordinates_are_rejected(self, bad):
        with pytest.raises(ValidationError, match="non-finite"):
            RectangularRegion(region_id="box_j", x_interval=bad, y_interval=(0.0, 1.0))

    def test_inconsistent_declared_dimension_is_rejected(self):
        with pytest.raises(ValidationError, match="inconsistent"):
            RectangularRegion(
                region_id="box_k", dimension=3, x_interval=(0.0, 1.0), y_interval=(0.0, 1.0)
            )

    def test_empty_region_id_is_rejected(self):
        with pytest.raises(ValidationError):
            RectangularRegion(region_id="", x_interval=(0.0, 1.0), y_interval=(0.0, 1.0))


class TestSpatialEnvironmentContainer:
    def _container(self, **overrides) -> SpatialEnvironmentConfig:
        base = dict(
            radar_horizontal_position_m=(1.0, 2.0),
            raw_regions=[RawRegionDefinition(region_id="r1", x_interval=(0.0, 1.0), y_interval=(0.0, 1.0))],
        )
        base.update(overrides)
        return SpatialEnvironmentConfig(**base)

    def test_valid_container(self):
        cfg = self._container()
        assert cfg.spatial_dimension == 2 and len(cfg.regions) == 0

    def test_duplicate_raw_region_identifiers_rejected(self):
        with pytest.raises(ValidationError, match="Duplicate region identifier"):
            self._container(raw_regions=[
                RawRegionDefinition(region_id="dup", x_interval=(0.0, 1.0), y_interval=(0.0, 1.0)),
                RawRegionDefinition(region_id="dup", x_interval=(2.0, 3.0), y_interval=(2.0, 3.0)),
            ])

    def test_duplicate_validated_region_identifiers_rejected(self):
        region = RectangularRegion(region_id="dup", x_interval=(0.0, 1.0), y_interval=(0.0, 1.0))
        with pytest.raises(ValidationError, match="Duplicate region identifier"):
            self._container(regions=[region, region.model_copy()])

    def test_missing_radar_position_rejected(self):
        with pytest.raises(ValidationError) as exc:
            SpatialEnvironmentConfig(raw_regions=[])  # type: ignore[call-arg]
        assert "radar_horizontal_position_m" in str(exc.value)

    def test_dimension_mismatch_between_region_and_container_rejected(self):
        region = RectangularRegion(region_id="r9", x_interval=(0.0, 1.0), y_interval=(0.0, 1.0))
        with pytest.raises(ValidationError, match="Inconsistent declared dimensions"):
            self._container(spatial_dimension=3, regions=[region])

    def test_non_finite_radar_position_rejected(self):
        with pytest.raises(ValidationError, match="non-finite"):
            self._container(radar_horizontal_position_m=(math.nan, 0.0))


class TestRawToValidatedConversion:
    """The conversion reports every failing region and NEVER alters geometry."""

    def test_all_valid_raw_definitions_convert(self):
        cfg = SpatialEnvironmentConfig(
            radar_horizontal_position_m=(0.0, 0.0),
            raw_regions=[
                RawRegionDefinition(region_id="a", x_interval=(0.0, 4.0), y_interval=(0.0, 1.0)),
                RawRegionDefinition(region_id="b", x_interval=(-2.0, -1.0), y_interval=(5.0, 9.0)),
            ],
        )
        regions = cfg.validated_regions_from_raw()
        assert [r.region_id for r in regions] == ["a", "b"]

    def test_mixed_valid_and_reversed_reports_all_failures_and_keeps_raw_order(self):
        cfg = SpatialEnvironmentConfig(
            radar_horizontal_position_m=(0.0, 0.0),
            raw_regions=[
                RawRegionDefinition(region_id="good", x_interval=(0.0, 4.0), y_interval=(0.0, 1.0)),
                RawRegionDefinition(region_id="rev_x", x_interval=(4.0, 0.0), y_interval=(0.0, 1.0)),
                RawRegionDefinition(region_id="rev_y", x_interval=(0.0, 1.0), y_interval=(9.0, 5.0)),
            ],
        )
        with pytest.raises(ValueError) as exc:
            cfg.validated_regions_from_raw()
        msg = str(exc.value)
        assert "rev_x" in msg and "rev_y" in msg and "REVERSED" in msg
        assert "NOT modified" in msg
        # raw definitions remain untouched (verbatim retention layer)
        assert cfg.raw_regions[1].x_interval == (4.0, 0.0)

    def test_empty_raw_list_raises_clear_error(self):
        cfg = SpatialEnvironmentConfig(radar_horizontal_position_m=(0.0, 0.0), raw_regions=[])
        with pytest.raises(ValueError, match="No raw region definitions"):
            cfg.validated_regions_from_raw()
