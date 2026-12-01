"""Configuration layer (README section 4).

Nested Pydantic v2 models + the parameter provenance register. This package
must never import the optimizer, radar or simulation layers.

Typical use::

    from radar_bo.config import SimulationConfig, build_default_provenance

    cfg = SimulationConfig()
    cfg.save_json("results/run/config.json")
    provenance = build_default_provenance(cfg)
    provenance.require_resolved("tracking.revisit_interval")  # fails clearly if None
"""

from radar_bo.config.base import StrictModel, UnresolvedParameterError, ensure_resolved
from radar_bo.config.environment_config import EnvironmentConfig
from radar_bo.config.final_environment_config import (
    EnvironmentActivationBlocked,
    FinalSimulationEnvironmentConfig,
    SPEC_ISSUES,
    SpecIssue,
    assert_environment_activation_allowed,
    blocking_issues,
)
from radar_bo.config.initialization_config import InitializationConfig, OrientationRule
from radar_bo.config.population_config import PopulationConfig
from radar_bo.config.spatial_config import (
    RawRegionDefinition,
    RectangularRegion,
    SpatialEnvironmentConfig,
)
from radar_bo.config.experiment_config import ExperimentConfig
from radar_bo.config.optimization_config import OptimizationConfig
from radar_bo.config.provenance import (
    ProvenanceEntry,
    ProvenanceRegister,
    ProvenanceSource,
    ProvenanceValue,
    build_default_provenance,
)
from radar_bo.config.resource_config import ResourceConfig, TimeBudgetSemantics
from radar_bo.config.scanning_config import (
    RESOLVABLE_FIELDS,
    SPEED_OF_LIGHT_M_S,
    ScanningConfig,
)
from radar_bo.config.proposed_research_profile import ProposedResearchProfile
from radar_bo.config.simulation_config import SimulationConfig
from radar_bo.config.tracking_config import (
    CovarianceUpdateMethod,
    InitializationPolicy,
    ManeuverabilityInterpretation,
    TrackingConfig,
)

__all__ = [
    "StrictModel",
    "UnresolvedParameterError",
    "ensure_resolved",
    "TrackingConfig",
    "InitializationPolicy",
    "CovarianceUpdateMethod",
    "ManeuverabilityInterpretation",
    "ScanningConfig",
    "RESOLVABLE_FIELDS",
    "SPEED_OF_LIGHT_M_S",
    "ProposedResearchProfile",
    "ResourceConfig",
    "TimeBudgetSemantics",
    "EnvironmentConfig",
    "OptimizationConfig",
    "ExperimentConfig",
    "SimulationConfig",
    "SpatialEnvironmentConfig",
    "RectangularRegion",
    "RawRegionDefinition",
    "PopulationConfig",
    "InitializationConfig",
    "OrientationRule",
    "FinalSimulationEnvironmentConfig",
    "SpecIssue",
    "SPEC_ISSUES",
    "EnvironmentActivationBlocked",
    "assert_environment_activation_allowed",
    "blocking_issues",
    "ProvenanceEntry",
    "ProvenanceRegister",
    "ProvenanceSource",
    "ProvenanceValue",
    "build_default_provenance",
]
