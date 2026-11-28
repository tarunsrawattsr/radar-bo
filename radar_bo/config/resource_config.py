"""ResourceConfig: dwell-time action set, time budget and trade-off parameters.

Paper sources (Lu et al., ICC 2024):

* dwell-time action set tau in {0.1, 0.2, ..., 1.0} s (paper action space);
* normalized time-budget threshold Theta_max = 1 (Eq. (22));
* tracking/scanning trade-off coefficient beta = 1e6 (Eq. (23));
* discount factor gamma = 0.9 (Eq. (22), discounted cumulative CMDP budget).

Recorded deviations and distinctions (README non-negotiables):

* ``time_budget_semantics='hard_per_slot'`` is a PROPOSED constraint that is
  STRICTER than the paper's discounted cumulative budget: it bounds the
  per-slot dwell sum directly instead of the discounted cumulative sum. The
  paper semantics remain the default.
* Peak pulse power and average transmitted power are DISTINCT quantities.
  Every power field is named explicitly and values must never be silently
  interchanged; none of them has a paper default.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator, model_validator

from radar_bo.config.base import StrictModel

TimeBudgetSemantics = Literal[
    # Paper Eq. (22): discounted cumulative dwell budget, sum_m gamma^m * (sum_i tau_i / T0 - Theta_max) <= 0.
    "discounted_cumulative",
    # PROPOSED, stronger alternative: per-slot constraint sum_i tau_i / T0 <= Theta_max every slot.
    "hard_per_slot",
]


class ResourceConfig(StrictModel):
    """Dwell-time resources, budget semantics and the tracking/scanning trade-off."""

    # ---- Paper-reported values ----------------------------------------------
    dwell_time_action_set: list[float] = Field(
        default_factory=lambda: [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
        description="Paper dwell-time action set: tau in {0.1, ..., 1.0} s in 0.1 s steps.",
    )
    normalized_time_budget_threshold: float = Field(
        default=1.0, gt=0.0, description="Theta_max = 1 (paper Eq. (22)); budget is normalized by T0."
    )
    tracking_scanning_tradeoff: float = Field(
        default=1.0e6,
        gt=0.0,
        description=(
            "beta = 1e6 (paper Eq. (23)). Preserved for reproduction only: it "
            "calibrates the scanning reward to the tracking cost units and must be "
            "recalibrated if the metric definitions change."
        ),
    )
    discount_factor: float = Field(
        default=0.9, gt=0.0, le=1.0, description="gamma = 0.9 (paper Eq. (22) discounted cumulative budget)."
    )
    time_budget_semantics: TimeBudgetSemantics = Field(
        default="discounted_cumulative",
        description=(
            "Paper default: discounted cumulative budget (Eq. (22)). "
            "'hard_per_slot' is a proposed, STRICTER deviation and must be "
            "labelled as such in any experiment output."
        ),
    )

    # ---- Proposed power settings (no paper default; never invent) -----------
    # NOTE: peak pulse power and average transmitted power are distinct
    # quantities. These fields are intentionally explicit; do not merge them.
    min_transmit_power: float | None = Field(
        default=None, gt=0.0, description="PROPOSED lower bound of the transmit-power search space, W (average power unless stated otherwise)."
    )
    max_transmit_power: float | None = Field(
        default=None, gt=0.0, description="PROPOSED upper bound of the transmit-power search space, W (average power unless stated otherwise)."
    )
    reference_transmit_power: float | None = Field(
        default=None,
        gt=0.0,
        description=(
            "PROPOSED reference power for SNR normalization (analogous to tau0/r0 in "
            "Eq. (5)). Authoritative for shared use; TrackingConfig carries the same "
            "field only for the README-defined interface and SimulationConfig "
            "cross-validates equality."
        ),
    )
    scanning_transmit_power: float | None = Field(
        default=None, gt=0.0, description="PROPOSED transmit power dedicated to scanning beams, W."
    )
    energy_budget: float | None = Field(
        default=None, gt=0.0, description="PROPOSED total energy budget, J; no paper default."
    )

    task_utility_weights: list[float] | None = Field(
        default=None,
        description=(
            "PROPOSED per-task weights w_n of the Eq. (23) weighted tracking aggregate "
            "(M4). None means UNIFORM weights (a proposed software default, not a paper "
            "value); when supplied, weights must be finite, non-negative and match the "
            "task count (validated where the objective evaluator is composed). M8B "
            "parameter resolution (2026-11-26): UNIFORM weights are RETIRED as the "
            "primary proposed configuration — the approved non-uniform baseline is the "
            "``task_utility_weight_set`` applied through the documented assignment "
            "policy; a concrete per-task list is built at scenario composition and "
            "recorded per run."
        ),
    )
    # ---- M8B parameter resolution: approved non-uniform weight baseline -------
    task_utility_weight_set: list[float] | None = Field(
        default=None,
        description=(
            "M8B parameter resolution (2026-11-26): the approved literature-supported "
            "synthetic baseline weight set — the original Lu et al. ICC 2024 TRAINING "
            "weights {1, 3, 5} (Section VI, PDF-verified). Individual target priorities "
            "have NO invented operational priority semantics; identical weights must be "
            "used under identical scenario conditions in any comparison. None = not "
            "supplied (paper-reference configuration)."
        ),
    )
    task_utility_assignment_policy: Literal[
        # Reproduces the paper's training methodology: weights are selected from
        # the approved set per target with a FIXED scenario seed, recorded in run
        # metadata so comparisons use identical weights under identical conditions.
        "seeded_random_draw_from_set",
        # Deterministic transparent alternative: w_n = set[(n-1) mod len(set)].
        "cycled_from_set",
        # A scenario definition supplies the explicit per-task vector (recorded).
        "scenario_explicit",
    ] | None = Field(
        default=None,
        description=(
            "M8B parameter resolution: the documented policy that builds per-task "
            "weights from ``task_utility_weight_set``. 'seeded_random_draw_from_set' "
            "reproduces the paper's own training methodology (weights 'selected from "
            "the set {1, 3, 5}') with a fixed, recorded scenario seed for "
            "reproducibility. Requires the set to be supplied. No operational "
            "target-priority rule is invented."
        ),
    )

    # ---- Validators ----------------------------------------------------------
    @field_validator("task_utility_weight_set")
    @classmethod
    def _validate_weight_set(cls, v: list[float] | None) -> list[float] | None:
        if v is None:
            return v
        if not v:
            raise ValueError("task_utility_weight_set must be non-empty when supplied.")
        if any(w < 0.0 for w in v):
            raise ValueError(f"task_utility_weight_set entries must be non-negative; got {v!r}.")
        return v

    @model_validator(mode="after")
    def _weight_policy_requires_set(self) -> "ResourceConfig":
        if self.task_utility_assignment_policy is not None and self.task_utility_weight_set is None:
            raise ValueError(
                "task_utility_assignment_policy requires task_utility_weight_set to be supplied."
            )
        return self

    @field_validator("dwell_time_action_set")
    @classmethod
    def _validate_action_set(cls, v: list[float]) -> list[float]:
        if not v:
            raise ValueError("dwell_time_action_set must be non-empty.")
        if any(t <= 0.0 for t in v):
            raise ValueError(f"All dwell times must be positive; got {v}.")
        if any(b <= a for a, b in zip(v, v[1:])):
            raise ValueError(f"dwell_time_action_set must be strictly increasing; got {v}.")
        diffs = [b - a for a, b in zip(v, v[1:])]
        if len(diffs) > 1 and (max(diffs) - min(diffs)) > 1e-9:
            raise ValueError(
                "dwell_time_action_set must be a uniform grid (paper: 0.1 s steps). "
                "A non-uniform grid needs documented justification."
            )
        return v

    @model_validator(mode="after")
    def _validate_power_bounds(self) -> "ResourceConfig":
        if self.min_transmit_power is not None and self.max_transmit_power is not None:
            if self.min_transmit_power >= self.max_transmit_power:
                raise ValueError(
                    f"min_transmit_power ({self.min_transmit_power} W) must be strictly below "
                    f"max_transmit_power ({self.max_transmit_power} W)."
                )
        return self
