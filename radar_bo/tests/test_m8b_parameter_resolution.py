"""M8B parameter-resolution verification tests (2026-11-26 instruction).

Covers the instruction's mandatory scientific-verification items at the
configuration layer:

* programmatic unit conversions (never hard-coded rounded decimals);
* the phase-delay / beam-spacing distinction (stored separately; misuse guard);
* detector-model statistical compatibility (Albersheim vs the approved triple);
* initialization-consistency mathematics and the published-candidate handling;
* the non-uniform weight baseline + documented assignment policy;
* the evaluation-budget protocol (value stays pending; never arbitrary);
* register counts, snapshot consistency and paper-reference preservation;
* NO physical-model activation (unresolved quantities keep failing clearly).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from radar_bo.config.m8b_parameter_profile import (
    M8BParameterProfile,
    _db_to_linear,
    _dbm_to_watt,
    _electrical_phase_delay_rad,
)
from radar_bo.config.provenance import build_default_provenance
from radar_bo.config.resource_config import ResourceConfig
from radar_bo.config.scanning_config import ScanningConfig
from radar_bo.config.tracking_config import TrackingConfig

from radar_bo.config.base import UnresolvedParameterError


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def _albersheim_db(pd: float, pfa: float, n: float = 1.0) -> float:
    """Albersheim's equation (MATLAB-documented form): required SNR [dB] for a
    LINEAR detector and a NONFLUCTUATING target in iid Gaussian noise with N
    noncoherently integrated samples. Reference: Mathworks 'albersheim'
    documentation (A = ln(0.62/Pfa); B = ln(Pd/(1-Pd)))."""
    a = math.log(0.62 / pfa)
    b = math.log(pd / (1.0 - pd))
    return -5.0 * math.log10(n) + (6.2 + 4.54 / math.sqrt(n + 0.44)) * math.log10(
        a + 0.12 * a * b + 1.7 * b
    )


@pytest.fixture(scope="module")
def profile() -> M8BParameterProfile:
    return M8BParameterProfile()


@pytest.fixture(scope="module")
def register():
    return build_default_provenance()


# --------------------------------------------------------------------------
# 1. Programmatic unit conversions (instruction §1)
# --------------------------------------------------------------------------
class TestProgrammaticConversions:
    def test_power_dbm_to_watt(self, profile):
        assert profile.peak_transmit_power_w == 10 ** (46 / 10) / 1000
        assert profile.peak_transmit_power_w == pytest.approx(39.81071705534969, rel=1e-12)

    def test_gains_dbi_to_linear(self, profile):
        assert profile.transmit_antenna_gain_linear == 10 ** (14 / 10)
        assert profile.receive_antenna_gain_linear == 10 ** (14 / 10)
        assert profile.transmit_antenna_gain_linear == pytest.approx(25.118864315095795, rel=1e-12)

    def test_loss_db_to_linear(self, profile):
        assert profile.system_loss_linear == 10 ** (21 / 10)
        assert profile.system_loss_linear == pytest.approx(125.89254117941675, rel=1e-12)
        assert profile.system_loss_linear >= 1.0

    def test_snr_min_db_to_linear(self, profile):
        assert profile.required_detection_snr_linear == 10 ** (10.7 / 10)
        assert profile.required_detection_snr_linear == pytest.approx(11.748975549395292, rel=1e-12)

    def test_phase_delay_programmatic(self, profile):
        expected = math.pi * math.sin(math.radians(15.0))
        assert profile.electrical_phase_delay_rad == expected
        assert profile.electrical_phase_delay_rad == pytest.approx(0.8131040107032045, rel=1e-9)
        assert _electrical_phase_delay_rad(15.0) == expected

    def test_reference_area_km2_to_m2(self, profile):
        assert profile.reference_area_m2 == 100000.0  # 0.1 km^2, programmatic

    def test_wavelength_derived(self, profile):
        assert profile.derived_wavelength_m == 299792458.0 / 3.5e9

    def test_conversion_helpers_reject_nonfinite(self):
        with pytest.raises(ValueError):
            _db_to_linear(float("inf"))
        with pytest.raises(ValueError):
            _dbm_to_watt(float("nan"))
        with pytest.raises(ValueError):
            _electrical_phase_delay_rad(float("inf"))

    def test_power_is_not_gain(self, profile):
        """46 dBm is the PEAK TRANSMISSION POWER parameter, not an antenna gain
        (instruction §1): distinct fields, distinct values."""
        assert profile.peak_transmit_power_dbm == 46.0
        assert profile.transmit_antenna_gain_dbi == 14.0
        assert profile.peak_transmit_power_w != profile.transmit_antenna_gain_linear


# --------------------------------------------------------------------------
# 2. Phase delay vs beam spacing (instruction §1, §6 item 4)
# --------------------------------------------------------------------------
class TestPhaseDelayBeamSpacingDistinction:
    def test_stored_separately(self, profile):
        s = profile.to_scanning_config()
        assert s.electrical_phase_delay_rad == pytest.approx(math.pi * math.sin(math.radians(15.0)), rel=1e-12)
        # the ANGULAR beam spacing stays unresolved — the phase-delay value is
        # NEVER inserted into the degrees-denominated field
        assert s.beam_angular_spacing is None
        assert s.beam_duration_s is None

    def test_misuse_guard_rejects_phase_delay_as_beam_spacing(self):
        phi = math.pi * math.sin(math.radians(15.0))
        with pytest.raises(ValueError, match="misuse rejected"):
            ScanningConfig(
                electrical_phase_delay_rad=phi,
                beam_angular_spacing=phi,  # the electrical value in the degrees field
            )

    def test_antenna_model_consistency_half_wavelength_spacing(self):
        """pi*sin(theta) is the progressive phase of a half-wavelength-spaced
        uniform array steering to theta: arcsin(phi/pi) recovers 15 deg."""
        phi = math.pi * math.sin(math.radians(15.0))
        assert math.degrees(math.asin(phi / math.pi)) == pytest.approx(15.0, rel=1e-9)

    def test_eq16_requires_angular_quantity(self):
        """Eq. (16) tau_s = (360 deg / phi) * tau_beam is dimensionally an
        ANGULAR formula — the electrical phase (rad) must not feed it; the
        angular spacing stays None so Eq. (16) stays blocked."""
        register = build_default_provenance()
        e = register.get("scanning.beam_angular_spacing")
        assert e.value is None
        assert "RESOLVED INTERPRETATION" in (e.rationale or "")
        assert "ELECTRICAL" in (e.rationale or "")

    def test_ensure_resolved_still_blocks_eq16_chain(self, profile):
        s = profile.to_scanning_config()
        with pytest.raises(UnresolvedParameterError):
            s.ensure_resolved(["beam_angular_spacing"])
        with pytest.raises(UnresolvedParameterError):
            s.ensure_resolved(["beam_duration_s"])
        # the resolved parameters DO resolve
        s.ensure_resolved([
            "peak_transmit_power", "transmit_antenna_gain", "receive_antenna_gain",
            "wavelength", "radar_cross_section", "loss_factor", "system_temperature",
            "reference_area", "detection_probability", "false_alarm_probability",
            "required_detection_snr", "electrical_phase_delay_rad",
        ])


# --------------------------------------------------------------------------
# 3. Detector-model statistical compatibility (instruction §1, §6 item 6)
# --------------------------------------------------------------------------
class TestDetectorConsistency:
    def test_albersheim_matches_approved_snr_min_n1(self):
        """(Pd=0.9, Pf=1e-3) requires 10.723 dB for N=1 noncoherent detection of
        a NONFLUCTUATING target — the approved 10.7 dB is compatible."""
        snr_db = _albersheim_db(0.9, 1e-3, 1)
        assert snr_db == pytest.approx(10.723, abs=0.01)
        assert abs(snr_db - 10.7) < 0.05  # inside the approximation's accuracy

    def test_nonfluctuating_assumption_is_paper_grounded(self, register):
        """Table I of Lu et al. describes sigma as the NONFLUCTUATING RCS — the
        nonfluctuating (Swerling-0-type) assumption used by the consistency
        check is paper-grounded."""
        rcs = register.get("scanning.radar_cross_section")
        assert "NONFLUCTUATING" in (rcs.reference or "") + (rcs.rationale or "")

    def test_integration_count_recorded_as_n1_interpretation(self, register):
        """The paper specifies no integration setting; the approved value
        corresponds to N=1 (for N>1 the requirement drops)."""
        e = register.get("scanning.required_detection_snr")
        assert "N=1" in (e.rationale or "")
        # N>1 monotonicity: more integration lowers the required per-sample SNR
        assert _albersheim_db(0.9, 1e-3, 2) < _albersheim_db(0.9, 1e-3, 1)
        assert _albersheim_db(0.9, 1e-3, 4) < _albersheim_db(0.9, 1e-3, 2)

    def test_detector_triple_resolved(self, register):
        assert register.get("scanning.detection_probability").value == 0.9
        assert register.get("scanning.false_alarm_probability").value == 0.001
        assert register.get("scanning.required_detection_snr").value == pytest.approx(11.748975549395292, rel=1e-12)


# --------------------------------------------------------------------------
# 4. Tracking: reference SNR, initialization, candidate covariance (§2)
# --------------------------------------------------------------------------
class TestTrackingResolution:
    def test_reference_snr_synthetic_normalization(self, profile, register):
        assert profile.reference_snr == 1.0
        e = register.get("tracking.reference_snr")
        assert e.value == 1.0 and e.source == "paper_schope_2021"
        assert "NOT a calibrated physical reference SNR" in (e.rationale or "").replace(
            "not a calibrated physical", "NOT a calibrated physical"
        ) or "calibrated physical reference SNR" in (e.rationale or "")

    def test_state_ordering_verified(self):
        """The published candidate P0 assumes [x, y, vx, vy] — the repository's
        planar CV state ordering must match (instruction §2)."""
        t = TrackingConfig()
        assert t.state_dimension == 4
        assert "[x, y, vx, vy]" in (type(t).model_fields["state_dimension"].description or "")
        from radar_bo.environment.target_state import STATE_DIMENSION
        assert STATE_DIMENSION == 4

    def test_candidate_covariance_recorded_not_auto_adopted(self, profile, register):
        """P0 = diag(10000, 10000, 100, 100) recorded as a CANDIDATE; the
        paper-reference TrackingConfig keeps P0 = I_4 and the paper-default
        initialization policy; the position block stays observation-derived."""
        e = register.get("tracking.measurement_driven_initial_covariance_candidate")
        assert e.value == {"position_variance_m2_per_axis": 10000.0, "velocity_variance_m2s_per_axis": 100.0}
        assert e.source == "paper_lu_extended_2026"
        assert "NOT auto-adopted" in (e.reference or "") or "not auto-adopted" in (e.rationale or "")
        t = profile.to_tracking_config()
        assert t.initial_covariance == [[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 1.0, 0], [0, 0, 0, 1.0]]
        assert t.initialization_policy == "paper_zero_identity"  # default preserved

    def test_velocity_variance_resolved_position_not(self, profile):
        t = profile.to_tracking_config()
        assert t.measurement_driven_initial_velocity_variance == 100.0
        assert t.measurement_driven_initial_velocity is None  # superseded by methodology

    def test_initialization_methodology_recorded(self, register):
        e = register.get("tracking.initialization_methodology")
        assert e.value == "measurement_derived_finite_difference"
        assert e.source == "user_approved"
        assert "ground truth" in (e.rationale or "")

    def test_initialization_consistency_mathematics(self, register):
        """Finite-difference velocity variance identity: Var[(p2-p1)/Dt] =
        2*sigma_p^2/Dt^2. The published pair (1e4 m^2, 100 (m/s)^2) is
        consistent as an EMPIRICAL choice only for Dt = sqrt(200) s — recorded
        as NOT an identity, so the transfer is not assumed (instruction §2)."""
        dt = math.sqrt(2 * 10000.0 / 100.0)
        assert dt == pytest.approx(14.142135623730951, rel=1e-9)
        e = register.get("tracking.measurement_driven_initial_covariance_candidate")
        assert "14.14" in (e.rationale or "")
        assert "NOT assumed" in (e.rationale or "")

    def test_inverse_snr_and_maneuverability_interpretations_preserved(self, register):
        sem = register.get("tracking.measurement_variance_semantics")
        assert "inverse" in (sem.value or "").lower() or "sigma" in (sem.value or "")
        man = register.get("tracking.maneuverability_noise")
        assert man.value == 25.0  # table_variance interpretation preserved


# --------------------------------------------------------------------------
# 5. Resource: non-uniform weights, beta, budget semantics (§3)
# --------------------------------------------------------------------------
class TestResourceResolution:
    def test_weight_set_and_policy(self, profile):
        r = profile.to_resource_config()
        assert r.task_utility_weight_set == [1.0, 3.0, 5.0]
        assert r.task_utility_assignment_policy == "seeded_random_draw_from_set"
        assert r.task_utility_weights is None  # built at scenario composition

    def test_uniform_retired_as_primary(self, register):
        e = register.get("resource.task_utility_weights")
        assert "RETIRED as the primary proposed configuration" in (e.rationale or "")

    def test_policy_requires_set(self):
        with pytest.raises(ValueError):
            ResourceConfig(task_utility_assignment_policy="cycled_from_set")

    def test_paper_reference_resource_unchanged(self):
        r = ResourceConfig()
        assert r.tracking_scanning_tradeoff == 1.0e6  # beta: ICC reproduction only
        assert r.time_budget_semantics == "discounted_cumulative"  # paper default preserved
        assert r.task_utility_weight_set is None and r.task_utility_assignment_policy is None

    def test_weight_set_source_is_paper_training_weights(self, register):
        e = register.get("resource.task_utility_weight_set")
        assert e.value == [1.0, 3.0, 5.0]
        assert e.source == "paper_lu_2024"
        assert "Section VI" in (e.reference or "")


# --------------------------------------------------------------------------
# 6. BO: budget protocol, settings unchanged (§4)
# --------------------------------------------------------------------------
class TestBOResolution:
    def test_evaluation_budget_pending_with_protocol(self, register):
        assert register.get("optimization.evaluation_budget").value is None
        proto = register.get("experiment.evaluation_budget_protocol")
        assert proto.source == "paper_hansen_coco_2016"
        assert "COCO" in (proto.reference or "")
        assert "BEFORE any comparative experiment" in (proto.rationale or "") or \
            "before comparative experiments" in (proto.rationale or "")

    def test_no_arbitrary_budget(self, register):
        e = register.get("optimization.evaluation_budget")
        assert "NOT arbitrarily finalized" in (e.rationale or "")
        assert "100 evaluations" in (e.rationale or "")

    def test_bo_settings_unchanged(self, register):
        assert register.get("optimization.num_acquisition_candidates").value == 500.0
        assert register.get("optimization.kernel").value == "matern_5_2"
        assert register.get("optimization.kernel").source == "paper_benzaghta_2023"


# --------------------------------------------------------------------------
# 7. RCS handling and approvals (§1, §5)
# --------------------------------------------------------------------------
class TestRCSAndApprovals:
    def test_scalar_inside_preserved_bounds(self, profile):
        assert profile.radar_cross_section_min_m2 == 0.004
        assert profile.radar_cross_section_max_m2 == 0.007
        assert 0.004 <= profile.radar_cross_section_m2 == 0.005 <= 0.007

    def test_scalar_outside_bounds_rejected(self):
        with pytest.raises(ValueError):
            M8BParameterProfile(radar_cross_section_m2=0.008)

    def test_scalar_is_not_the_midpoint_recorded(self, register):
        rcs = register.get("scanning.radar_cross_section")
        assert "NOT the interval midpoint" in (rcs.rationale or "")
        assert rcs.value == 0.005

    def test_no_rcs_distribution_fields(self):
        """No RCS probability distribution is introduced (instruction §1)."""
        fields = set(ScanningConfig.model_fields)
        assert not any("distribution" in f for f in fields)
        profile_fields = set(M8BParameterProfile.model_fields)
        assert not any("distribution" in f for f in profile_fields)

    def test_supervisor_provenance_distinct(self, register):
        gt = register.get("scanning.transmit_antenna_gain")
        assert gt.source == "supervisor_approved"
        assert "NOT an independently validated" in (gt.reference or "") or \
            "NOT an independently validated" in (gt.rationale or "")
        pt = register.get("scanning.peak_transmit_power")
        assert "46 dBm" in (pt.reference or "")
        assert "Power" in (pt.rationale or "") or "POWER" in (pt.rationale or "")

    def test_previously_approved_values_unchanged(self, register):
        assert register.get("scanning.carrier_frequency_hz").value == 3.5e9
        assert register.get("scanning.radar_cross_section_bounds_m2").value == [0.004, 0.007]
        assert register.get("scanning.system_temperature").value == 273.0


# --------------------------------------------------------------------------
# 8. Register integrity and preservation (§7, §8)
# --------------------------------------------------------------------------
class TestRegisterAndPreservation:
    def test_counts(self, register):
        # 113 at M8B resolution; +22 additive environment.final.* entries from
        # the environment configuration migration (2026-11-26) -> 135 total,
        # 5 -> 14 unresolved (the 5 historical unresolved entries unchanged).
        assert len(register.entries) == 135
        assert len(register.unresolved_names()) == 14

    def test_snapshot_matches_code(self, register):
        snap = json.loads(Path("provenance_register.json").read_text(encoding="utf-8"))["entries"]
        assert [e.name for e in register.entries] == [e["name"] for e in snap]
        for e, s in zip(register.entries, snap):
            assert e.value == s["value"], e.name
            assert e.source == s["source"], e.name

    def test_new_sources_in_register(self, register):
        sources = {e.source for e in register.entries}
        assert {"paper_lu_extended_2026", "paper_schope_2021", "paper_hansen_coco_2016",
                "supervisor_approved"} <= sources
        # Shnidman (2002) is the detector-model reference cited INSIDE the
        # required_detection_snr record (the approval source stays user_approved)
        assert "Shnidman" in (register.get("scanning.required_detection_snr").reference or "")

    def test_paper_reference_profiles_preserved(self):
        """The paper-reference configurations and the M8A-R1-P approved
        profile stay unchanged (freeze respected)."""
        s = ScanningConfig()
        for name in ("peak_transmit_power", "transmit_antenna_gain", "receive_antenna_gain",
                     "radar_cross_section", "loss_factor", "reference_area",
                     "detection_probability", "false_alarm_probability",
                     "required_detection_snr", "electrical_phase_delay_rad", "beam_duration_s"):
            assert getattr(s, name) is None
        assert s.boltzmann_constant == 1.380649e-23
        from radar_bo.config.proposed_research_profile import ProposedResearchProfile
        p = ProposedResearchProfile()
        assert p.is_user_approved_baseline
        assert p.radar_cross_section_min_m2 == 0.004 and p.radar_cross_section_max_m2 == 0.007

    def test_no_physical_activation(self, profile):
        """Applying the profile produces CONFIGURATION objects only; experiments
        needing unresolved quantities keep failing clearly."""
        s = profile.to_scanning_config()
        with pytest.raises(UnresolvedParameterError):
            s.ensure_resolved(["beam_angular_spacing", "beam_duration_s"])

    def test_m8b_integration_record_counts_consistent(self, register):
        rec = register.get("experiment.m8b_parameter_resolution")
        # The M8B integration record is HISTORICAL evidence: it captured the
        # register size at M8B resolution time and must never be rewritten.
        assert rec.value["register_entries_total"] == 113.0
        # The live register equals that historical count plus exactly the 22
        # additive environment-migration entries.
        assert len(register.entries) == int(rec.value["register_entries_total"]) + 22
