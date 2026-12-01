"""Final simulation environment — authoritative configuration layer.

Single authoritative SOURCE for every value of the user's final simulation
environment specification (docs/FINAL_SIMULATION_ENVIRONMENT.md, received
2026-11-26). This module contains the specification values exactly once in
code; documentation quotes them as the prose record, and the provenance
register references this module for the machine-readable record.

Scope (configuration migration only):
* captures the user's corridor/radar/UAV requirements verbatim;
* keeps every ambiguous or unspecified field explicitly ``None``;
* refuses activation while blocking specification issues are pending
  (§5 of the specification document — never an invented default);
* provides ``environment_fingerprint()`` so configuration changes are
  reflected in fingerprints.

This environment is INACTIVE: nothing in the simulator, optimizer or
allocation stack consumes it yet, and this module must not be wired into
application experiments until the activation gate opens.
"""

from __future__ import annotations

import hashlib
import json
from typing import Literal

from pydantic import Field, model_validator

from radar_bo.config.base import StrictModel
from radar_bo.config.initialization_config import InitializationConfig, OrientationRule
from radar_bo.config.population_config import PopulationConfig
from radar_bo.config.spatial_config import (
    RawRegionDefinition,
    SpatialEnvironmentConfig,
)

# ---------------------------------------------------------------------------
# Specification identity (provenance: the user's final specification)
# ---------------------------------------------------------------------------

SPEC_SOURCE: str = "user_final_simulation_environment_specification"
SPEC_DATE: str = "2026-11-26"
SPEC_ID: str = "final_user_environment_v1"

# ---------------------------------------------------------------------------
# Specification values — defined ONCE here (single authoritative source)
# ---------------------------------------------------------------------------

CORRIDOR_COUNT: int = 4
CORRIDOR_WIDTH_M: float = 40.0
CORRIDOR_LENGTH_M: float = 800.0
PERMITTED_CORRIDOR_HEIGHTS_M: tuple[float, ...] = (120.0, 150.0)
PERMITTED_UAV_COUNTS_PER_CORRIDOR: tuple[int, ...] = (4, 6, 10)
PERMITTED_VELOCITY_COMPONENTS_MPS: tuple[float, ...] = (0.0, 1.0, 2.0, 3.0)
RADAR_HORIZONTAL_POSITION_M: tuple[float, float] = (0.0, 0.0)

# Corridor definitions VERBATIM as supplied (order of endpoints preserved —
# see ISS-001/ISS-002: reversed pairs are retained exactly, never corrected).
RAW_CORRIDOR_DEFINITIONS: tuple[tuple[str, tuple[float, float], tuple[float, float]], ...] = (
    ("corridor_1", (-400.0, 400.0), (400.0, 440.0)),
    ("corridor_2", (-400.0, -440.0), (400.0, -400.0)),
    ("corridor_3", (400.0, 440.0), (400.0, -400.0)),
    ("corridor_4", (400.0, -400.0), (-400.0, -440.0)),
)

ORIENTATION_RULES: tuple[OrientationRule, ...] = (
    OrientationRule(orientation="horizontal", fixed_component="vy", fixed_value_mps=0.0),
    OrientationRule(orientation="vertical", fixed_component="vx", fixed_value_mps=0.0),
)

INITIAL_POSITION_RULE: str = "Anywhere inside the associated corridor."
UAV_HEIGHT_RULE: str = "Same as the associated corridor."


def _raw_regions() -> list[RawRegionDefinition]:
    return [
        RawRegionDefinition(region_id=rid, x_interval=x, y_interval=y)
        for rid, x, y in RAW_CORRIDOR_DEFINITIONS
    ]


def _default_spatial() -> SpatialEnvironmentConfig:
    return SpatialEnvironmentConfig(
        radar_horizontal_position_m=RADAR_HORIZONTAL_POSITION_M,
        raw_regions=_raw_regions(),
        regions=[],  # validated geometry only after ISS-001/ISS-002 approval
    )


def _default_population() -> PopulationConfig:
    return PopulationConfig(
        permitted_counts=PERMITTED_UAV_COUNTS_PER_CORRIDOR,
        uniform_count_within_experiment=None,  # ISS-004 unresolved
    )


def _default_initialization() -> InitializationConfig:
    return InitializationConfig(
        permitted_velocity_components_mps=PERMITTED_VELOCITY_COMPONENTS_MPS,
        orientation_rules=ORIENTATION_RULES,
        initial_position_rule=INITIAL_POSITION_RULE,
        height_rule=UAV_HEIGHT_RULE,
        position_distribution=None,   # ISS-006 unresolved
        velocity_distribution=None,   # ISS-007 unresolved
        travel_direction=None,        # ISS-010 unresolved
        boundary_behaviour=None,      # ISS-008 unresolved
        stationary_semantics=None,    # ISS-005 unresolved
    )


# ---------------------------------------------------------------------------
# Specification issue register (machine-readable mirror of the document §5)
# ---------------------------------------------------------------------------

class SpecIssue(StrictModel):
    """One specification ambiguity: original requirement, reason, impact,
    activation impact and approval status. Status changes only by explicit
    user approval (then the document §5 row is updated alongside)."""

    issue_id: str = Field(min_length=1)
    original_requirement: str = Field(description="Verbatim user requirement that carries the ambiguity.")
    ambiguity_reason: str = Field(description="Why the requirement is ambiguous.")
    affected_fields: tuple[str, ...] = Field(min_length=1)
    blocks_activation: bool
    approval_status: Literal["PENDING", "APPROVED", "REJECTED"] = "PENDING"


SPEC_ISSUES: tuple[SpecIssue, ...] = (
    SpecIssue(
        issue_id="ISS-001",
        original_requirement=("Corridor 2: (−400, −440) × (400, −400); Corridor 3: (400, 440) × (400, −400); "
                              "Corridor 4: (400, −400) × (−400, −440)"),
        ambiguity_reason="Some Cartesian-product intervals have reversed endpoints as written.",
        affected_fields=("spatial.raw_regions[*].x_interval", "spatial.raw_regions[*].y_interval"),
        blocks_activation=True,
    ),
    SpecIssue(
        issue_id="ISS-002",
        original_requirement=("each corridor as a Cartesian product (x₁, x₂) × (y₁, y₂) with corners "
                              "{(x₁,y₁),(x₁,y₂),(x₂,y₁),(x₂,y₂)}"),
        ambiguity_reason=("Not stated whether (x₁, x₂) are ordered bounds (x₁ < x₂ required) or an "
                          "unordered corner-pair shorthand."),
        affected_fields=("spatial.raw_regions[*] interval semantics",),
        blocks_activation=True,
    ),
    SpecIssue(
        issue_id="ISS-003",
        original_requirement="Permitted corridor heights: {120, 150} m.",
        ambiguity_reason="Height set given; per-corridor height assignment not given.",
        affected_fields=("corridor_height_assignments_m",),
        blocks_activation=True,
    ),
    SpecIssue(
        issue_id="ISS-004",
        original_requirement="Permitted UAV counts per corridor: {4, 6, 10}.",
        ambiguity_reason="Not stated whether all corridors share one count within an experiment.",
        affected_fields=("population.uniform_count_within_experiment",),
        blocks_activation=True,
    ),
    SpecIssue(
        issue_id="ISS-005",
        original_requirement="vₓ,₀ ∈ {0, 1, 2, 3} m/s; vᵧ,₀ ∈ {0, 1, 2, 3} m/s (zero included).",
        ambiguity_reason="Zero velocity explicitly permitted; whole-mission stationary semantics unspecified.",
        affected_fields=("initialization.stationary_semantics",),
        blocks_activation=False,
    ),
    SpecIssue(
        issue_id="ISS-006",
        original_requirement="Initial position: Anywhere inside the associated corridor.",
        ambiguity_reason="Sampling distribution over the corridor interior not specified.",
        affected_fields=("initialization.position_distribution",),
        blocks_activation=True,
    ),
    SpecIssue(
        issue_id="ISS-007",
        original_requirement="Permitted initial velocity components: {0, 1, 2, 3} m/s per component.",
        ambiguity_reason="Sampling distribution over the permitted velocity values not specified.",
        affected_fields=("initialization.velocity_distribution",),
        blocks_activation=True,
    ),
    SpecIssue(
        issue_id="ISS-008",
        original_requirement="(no boundary statement in the specification)",
        ambiguity_reason="Boundary behaviour at corridor ends/walls not specified.",
        affected_fields=("initialization.boundary_behaviour",),
        blocks_activation=True,
    ),
    SpecIssue(
        issue_id="ISS-009",
        original_requirement="(no duration statement in the specification)",
        ambiguity_reason="Simulation duration not specified.",
        affected_fields=("simulation_duration_s",),
        blocks_activation=True,
    ),
    SpecIssue(
        issue_id="ISS-010",
        original_requirement="(orientation rules fix only the cross-track component to 0)",
        ambiguity_reason="Along-track travel direction per corridor not specified.",
        affected_fields=("initialization.travel_direction",),
        blocks_activation=True,
    ),
    SpecIssue(
        issue_id="ISS-011",
        original_requirement="(no random-seed statement in the specification)",
        ambiguity_reason="Scenario seed not specified; historical seeds must not be silently inherited.",
        affected_fields=("scenario_seed",),
        blocks_activation=True,
    ),
)


class EnvironmentActivationBlocked(RuntimeError):
    """Raised when activation is attempted while blocking issues remain."""

    def __init__(self, reasons: list[str]) -> None:
        self.reasons = list(reasons)
        super().__init__(
            "Final environment activation BLOCKED:\n  - " + "\n  - ".join(self.reasons)
        )


def blocking_issues() -> list[SpecIssue]:
    return [i for i in SPEC_ISSUES if i.blocks_activation and i.approval_status != "APPROVED"]


def assert_environment_activation_allowed(config: "FinalSimulationEnvironmentConfig") -> None:
    """Open the activation gate only if EVERY blocking issue is approved and
    no required field is unresolved. Raises :class:`EnvironmentActivationBlocked`."""
    reasons: list[str] = []
    for issue in blocking_issues():
        reasons.append(
            f"{issue.issue_id} ({issue.approval_status}): {issue.ambiguity_reason} "
            f"[affects: {', '.join(issue.affected_fields)}]"
        )
    if not config.spatial.regions:
        reasons.append(
            "No validated regions: raw corridor definitions failed/await ISS-001/ISS-002 approval "
            "(validated_regions_from_raw() must succeed first; geometry is never auto-corrected)."
        )
    for name in InitializationConfig.UNRESOLVED_FIELDS:
        if getattr(config.initialization, name) is None:
            reasons.append(f"initialization.{name} is unresolved (None).")
    if config.population.uniform_count_within_experiment is None:
        reasons.append("population.uniform_count_within_experiment is unresolved (None).")
    if config.corridor_height_assignments_m is None:
        reasons.append("corridor_height_assignments_m is unresolved (None).")
    if config.simulation_duration_s is None:
        reasons.append("simulation_duration_s is unresolved (None).")
    if config.scenario_seed is None:
        reasons.append("scenario_seed is unresolved (None).")
    if reasons:
        raise EnvironmentActivationBlocked(reasons)


# ---------------------------------------------------------------------------
# Master configuration
# ---------------------------------------------------------------------------

class FinalSimulationEnvironmentConfig(StrictModel):
    """Authoritative configuration object for the FINAL user environment.

    Composition follows the required responsibility split:
    spatial  -> ``spatial``  (radar position, raw + validated regions)
    population -> ``population``
    initialization -> ``initialization``
    experiment -> ``simulation_duration_s``, ``scenario_seed`` (both unresolved)
    model -> unchanged, environment-independent model configs
             (TrackingConfig/ScanningConfig/ResourceConfig — preserved)
    optimization -> unchanged, environment-independent optimization configs
             (OptimizationConfig and the BO framework — preserved)
    """

    spec_id: str = Field(default=SPEC_ID, description="Stable identifier of this specification version.")
    spec_source: str = Field(default=SPEC_SOURCE, description="Provenance source of every value in this model.")
    spec_date: str = Field(default=SPEC_DATE, description="Date the final specification was received.")
    activation_state: Literal["inactive", "active"] = Field(
        default="inactive",
        description="Activation gate; 'active' is refused while blocking issues remain.",
    )

    spatial: SpatialEnvironmentConfig = Field(default_factory=_default_spatial)
    population: PopulationConfig = Field(default_factory=_default_population)
    initialization: InitializationConfig = Field(default_factory=_default_initialization)

    corridor_count: int = Field(default=CORRIDOR_COUNT, ge=1, description="Number of corridors.")
    corridor_width_m: float = Field(default=CORRIDOR_WIDTH_M, gt=0.0, description="Corridor width (m).")
    corridor_length_m: float = Field(default=CORRIDOR_LENGTH_M, gt=0.0, description="Corridor length (m).")
    permitted_corridor_heights_m: tuple[float, ...] = Field(
        default=PERMITTED_CORRIDOR_HEIGHTS_M, min_length=1,
        description="Permitted corridor height set (m).",
    )
    corridor_height_assignments_m: tuple[float | None, ...] | None = Field(
        default=None,
        description="Height per corridor (m). None = UNRESOLVED (ISS-003); never defaulted.",
    )
    simulation_duration_s: float | None = Field(
        default=None, gt=0.0,
        description="Simulation duration (s). None = UNRESOLVED (ISS-009); never defaulted.",
    )
    scenario_seed: int | None = Field(
        default=None, ge=0,
        description="Scenario random seed. None = UNRESOLVED (ISS-011); never inherited from historical envs.",
    )

    @model_validator(mode="after")
    def _cross_validate_and_gate(self) -> "FinalSimulationEnvironmentConfig":
        if self.corridor_count != len(self.spatial.raw_regions):
            raise ValueError(
                f"corridor_count={self.corridor_count} does not match the number of raw corridor "
                f"definitions ({len(self.spatial.raw_regions)})."
            )
        if self.corridor_height_assignments_m is not None:
            assigns = self.corridor_height_assignments_m
            if len(assigns) != self.corridor_count:
                raise ValueError(
                    f"corridor_height_assignments_m has {len(assigns)} entries but corridor_count "
                    f"is {self.corridor_count}."
                )
            for idx, h in enumerate(assigns, start=1):
                if h is None:
                    raise ValueError(
                        f"corridor_height_assignments_m[{idx}] is None: partial assignment is not "
                        "allowed — keep the whole tuple None until ISS-003 is approved."
                    )
                if h not in self.permitted_corridor_heights_m:
                    raise ValueError(
                        f"corridor_height_assignments_m[{idx}]={h} is not in the permitted height "
                        f"set {self.permitted_corridor_heights_m}."
                    )
        if self.activation_state == "active":
            assert_environment_activation_allowed(self)
        return self

    def environment_fingerprint(self) -> str:
        """Stable sha256 over this environment's canonical JSON.

        Any environment change (geometry, permitted sets, unresolved->resolved
        fields, activation state) changes the fingerprint, so downstream
        experiment fingerprints/checkpoints can detect environment changes.
        """
        payload = json.dumps(self.model_dump(), sort_keys=True, separators=(",", ":"), default=str)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def blocking_issue_ids(self) -> list[str]:
        return [i.issue_id for i in blocking_issues()]
