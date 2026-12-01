"""M8A-R1-P: user-approved parameter resolution and reference integration.

Covers (task section 11):

* the four user-approved values are represented exactly, with positive/finite
  and ordered-interval validation;
* the wavelength is DERIVED from the approved carrier frequency (never an
  independently editable input) and is internally consistent with c/f;
* JSON serialization/deserialization round-trips;
* explicit provenance (``user_approved`` / ``derived_quantity`` source
  categories) and SEPARATION of the original paper-reference profile from the
  proposed-research profile;
* the operational single-value RCS is NOT adopted from the descriptive
  midpoint, and no RCS distribution is assumed;
* physical radar calculations are NOT activated (unresolved-parameter errors
  still fire for the values that were not approved);
* communications-domain parameters live under ``comm_scenario.*`` with an
  explicit non-applicability note, conflicting literature values are preserved
  (never silently selected), and the unavailable document is recorded as such
  with the four available documents pinned by SHA-256.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import pytest
from pydantic import ValidationError

from radar_bo.config import (
    ProposedResearchProfile,
    ProvenanceRegister,
    SPEED_OF_LIGHT_M_S,
    ScanningConfig,
    build_default_provenance,
)
from radar_bo.config.base import UnresolvedParameterError

_REPO = Path(__file__).resolve().parents[2]

_AVAILABLE_PDFS = {
    "Analysis_of_UAV_Corridors_in_Cellular_Networks.pdf":
        "ad8fe8b1df94b2702cc9d1a8236df99fb0a4076c0d98b64020ca88691eabdfc2",
    "Designing_Cellular_Networks_for_UAV_Corridors_via_Bayesian_Optimization.pdf":
        "12d157f3828f2d4a85394a3ae3a8da219e76fa2f0787e4cabcacb7c306283843",
    "Capacity_and_Coverage_Optimization_of_Cellular_Network_Deployments_for_UAV_Corridors.pdf":
        "93feb159308b4f3532e7caba512a36bdeb0fa5916debba1ec2390ebf3e7d0edd",
    "Learning-Based_Cognitive_Radar_Resource_Management_for_Scanning_and_Multi-Target_Tracking.pdf":
        "53115bd8ba64791bfacd29cc85c7db3935548278b3bc115c7d3b8f369df4cfcd",
    # M8A-R1-P acceptance round: previously unavailable, now present and verified
    "final_updated_paper.pdf":
        "2999d6c9546ad2c234cc69776cb7329bedbfd7183fd67cb5410cb5a48dbcb1f9",
}

_EXPECTED_WAVELENGTH_M = SPEED_OF_LIGHT_M_S / 3.5e9  # 0.085654988 m


@pytest.fixture(scope="module")
def register() -> ProvenanceRegister:
    return build_default_provenance()


class TestApprovedValues:
    def test_exact_approved_defaults(self):
        p = ProposedResearchProfile()
        assert p.carrier_frequency_hz == 3.5e9
        assert p.radar_cross_section_min_m2 == 0.004
        assert p.radar_cross_section_max_m2 == 0.007
        assert p.system_temperature_k == 273.0

    def test_frequency_positive_finite(self):
        for bad in (0.0, -1.0, float("inf"), float("nan")):
            with pytest.raises(ValueError, match="carrier_frequency_hz"):
                ProposedResearchProfile(carrier_frequency_hz=bad)

    def test_temperature_positive_finite(self):
        for bad in (0.0, -273.0, float("inf"), float("nan")):
            with pytest.raises(ValueError, match="system_temperature_k"):
                ProposedResearchProfile(system_temperature_k=bad)

    def test_rcs_bounds_ordered_positive_finite(self):
        with pytest.raises(ValueError, match="strictly ordered|must be"):
            ProposedResearchProfile(radar_cross_section_min_m2=0.007, radar_cross_section_max_m2=0.004)
        with pytest.raises(ValueError):
            ProposedResearchProfile(radar_cross_section_min_m2=0.005, radar_cross_section_max_m2=0.005)
        with pytest.raises(ValueError):
            ProposedResearchProfile(radar_cross_section_min_m2=-0.004)
        with pytest.raises(ValueError):
            ProposedResearchProfile(radar_cross_section_max_m2=float("inf"))
        with pytest.raises(ValueError):
            ScanningConfig(radar_cross_section_bounds_m2=(0.007, 0.004))
        with pytest.raises(ValueError):
            ScanningConfig(radar_cross_section_bounds_m2=(0.0, 0.007))

    def test_exact_constants(self):
        p = ProposedResearchProfile()
        assert p.speed_of_light_m_s == 299792458.0  # SI 2019 exact
        assert p.boltzmann_constant_j_per_k == 1.380649e-23  # SI 2019 exact


class TestDerivedWavelength:
    def test_derived_value_is_exact_c_over_f(self):
        assert ProposedResearchProfile().derived_wavelength_m == pytest.approx(
            _EXPECTED_WAVELENGTH_M, rel=1e-15
        )

    def test_profile_has_no_independently_editable_wavelength_field(self):
        # the derived quantity is a read-only property, not a model field
        assert "derived_wavelength_m" not in ProposedResearchProfile.model_fields

    def test_stored_wavelength_must_be_consistent_with_derivation(self):
        good = ScanningConfig(carrier_frequency_hz=3.5e9, wavelength=_EXPECTED_WAVELENGTH_M)
        assert good.derived_wavelength_m == pytest.approx(_EXPECTED_WAVELENGTH_M, rel=1e-15)
        with pytest.raises(ValueError, match="derived from carrier_frequency_hz"):
            ScanningConfig(carrier_frequency_hz=3.5e9, wavelength=0.1)
        with pytest.raises(ValueError, match="derived from carrier_frequency_hz"):
            ScanningConfig(carrier_frequency_hz=3.5e9, wavelength=299792458.0 / 2.0e9)

    def test_wavelength_none_when_frequency_unresolved(self):
        s = ScanningConfig()
        assert s.derived_wavelength_m is None
        assert s.carrier_frequency_hz is None

    def test_assignment_revalidation_keeps_consistency(self):
        s = ProposedResearchProfile().to_scanning_config()
        with pytest.raises(ValueError):
            s.wavelength = 0.03  # inconsistent with the approved 3.5 GHz


class TestJsonRoundTrip:
    def test_profile_json_round_trip(self):
        p = ProposedResearchProfile()
        restored = ProposedResearchProfile.model_validate_json(p.model_dump_json())
        assert restored == p
        d = json.loads(p.model_dump_json())
        assert d["carrier_frequency_hz"] == 3.5e9
        assert d["radar_cross_section_min_m2"] == 0.004
        assert d["radar_cross_section_max_m2"] == 0.007
        assert d["system_temperature_k"] == 273.0
        assert "USER-APPROVED" in d["carrier_frequency_provenance"]

    def test_scanning_config_json_round_trip(self):
        s = ProposedResearchProfile().to_scanning_config()
        restored = ScanningConfig.model_validate_json(s.model_dump_json())
        assert restored == s
        assert restored.radar_cross_section_bounds_m2 == (0.004, 0.007)
        assert restored.carrier_frequency_hz == 3.5e9
        assert restored.system_temperature == 273.0


class TestProfileSeparation:
    def test_paper_reference_profile_stays_unresolved(self):
        s = ScanningConfig()
        for name in ("peak_transmit_power", "transmit_antenna_gain", "receive_antenna_gain",
                     "wavelength", "carrier_frequency_hz", "radar_cross_section",
                     "radar_cross_section_bounds_m2", "loss_factor", "system_temperature",
                     "reference_area", "detection_probability", "false_alarm_probability",
                     "required_detection_snr"):
            assert getattr(s, name) is None, f"paper-reference profile must leave {name} unresolved"

    def test_to_scanning_config_applies_only_approved_values(self):
        s = ProposedResearchProfile().to_scanning_config()
        assert s.carrier_frequency_hz == 3.5e9
        assert s.radar_cross_section_bounds_m2 == (0.004, 0.007)
        assert s.system_temperature == 273.0
        # everything else stays unresolved
        assert s.radar_cross_section is None
        assert s.wavelength is None  # derived, not stored
        assert s.peak_transmit_power is None
        assert s.detection_probability is None

    def test_midpoint_is_descriptive_only_never_operational(self):
        p = ProposedResearchProfile()
        assert p.descriptive_rcs_midpoint_m2 == pytest.approx(0.0055)
        s = p.to_scanning_config()
        # the midpoint is NOT adopted as the operational RCS
        assert s.radar_cross_section is not p.descriptive_rcs_midpoint_m2
        assert s.radar_cross_section is None

    def test_no_rcs_distribution_assumed(self):
        # the profile exposes bounds only; there is no distribution field
        assert not any("distribution" in f for f in ProposedResearchProfile.model_fields)
        p = ProposedResearchProfile()
        assert p.radar_cross_section_min_m2 == 0.004 and p.radar_cross_section_max_m2 == 0.007

    def test_physical_radar_calculations_stay_inactive(self):
        s = ProposedResearchProfile().to_scanning_config()
        with pytest.raises(UnresolvedParameterError) as excinfo:
            s.ensure_resolved(["radar_cross_section", "peak_transmit_power",
                               "transmit_antenna_gain", "receive_antenna_gain",
                               "reference_area", "detection_probability",
                               "false_alarm_probability", "required_detection_snr"])
        msg = str(excinfo.value)
        assert "scanning.radar_cross_section" in msg
        assert "scanning.peak_transmit_power" in msg

    def test_approved_fields_resolve_through_ensure_resolved(self):
        s = ProposedResearchProfile().to_scanning_config()
        s.ensure_resolved(["carrier_frequency_hz", "radar_cross_section_bounds_m2",
                           "system_temperature"])  # no raise


class TestProvenanceRegister:
    def test_entry_counts_and_unresolved(self, register):
        # M8B parameter resolution (2026-11-26): 113 entries; the M8A-R1-P-era
        # unresolved hardware/detector/initialization/weights parameters were
        # RESOLVED as approved research assumptions or literature-supported
        # candidates; 5 entries remain value-None (2 genuinely unsupplied
        # scanning quantities, 2 resolved-by-policy/methodology by-design Nones,
        # 1 pending the pre-registered budget protocol).
        # Environment configuration migration (2026-11-26): ADDITIVELY extended
        # by 22 `environment.final.*` entries (user final environment spec;
        # 9 of them value-None unresolved) -> 135 entries, 14 unresolved.
        # The five M8B-era unresolved entries below are UNCHANGED (historical).
        assert len(register.entries) == 135
        unresolved = register.unresolved_names()
        assert len(unresolved) == 14
        assert {
            "scanning.beam_angular_spacing", "scanning.beam_duration_s",
            "tracking.measurement_driven_initial_velocity",
            "resource.task_utility_weights", "optimization.evaluation_budget",
        } <= set(unresolved)
        assert set(unresolved) - {
            "scanning.beam_angular_spacing", "scanning.beam_duration_s",
            "tracking.measurement_driven_initial_velocity",
            "resource.task_utility_weights", "optimization.evaluation_budget",
        } == {
            "environment.final.corridor_height_assignments_m",
            "environment.final.population_uniform_within_experiment",
            "environment.final.uav_initial_position_distribution",
            "environment.final.uav_initial_velocity_distribution",
            "environment.final.travel_direction",
            "environment.final.boundary_behaviour",
            "environment.final.stationary_uav_semantics",
            "environment.final.simulation_duration_s",
            "environment.final.scenario_seed",
        }
        # M8A-R1-P history: the RCS entry was partially resolved then; M8B
        # resolved the operational scalar (bounds preserved alongside).
        rcs = register.get("scanning.radar_cross_section")
        assert rcs.value == 0.005 and "RESOLVED (M8B)" in (rcs.rationale or "")
        # the genuinely unsupplied quantities stay None — never invented
        for name in ("scanning.beam_angular_spacing", "scanning.beam_duration_s",
                     "tracking.measurement_driven_initial_velocity",
                     "resource.task_utility_weights", "optimization.evaluation_budget"):
            assert register.get(name).value is None

    def test_approved_provenance_is_explicit_and_user_approved(self, register):
        for name, expected in (
            ("scanning.carrier_frequency_hz", 3.5e9),
            ("scanning.radar_cross_section_bounds_m2", [0.004, 0.007]),
            ("scanning.system_temperature", 273.0),
        ):
            e = register.get(name)
            assert e.value == expected
            assert e.source == "user_approved"
            assert "USER-APPROVED" in (e.rationale or "")
            assert ("no paper source" in (e.reference or "") or "not reported in" in (e.rationale or "").lower() or "symbol only" in (e.reference or "").lower())

    def test_wavelength_derived_not_paper_reported(self, register):
        e = register.get("scanning.wavelength")
        assert e.source == "derived_quantity"
        assert e.value == pytest.approx(_EXPECTED_WAVELENGTH_M, rel=1e-12)
        assert "c/f" in (e.rationale or "")

    def test_standard_constants_recorded(self, register):
        assert register.get("scanning.speed_of_light_m_s").value == 299792458.0
        assert register.get("scanning.speed_of_light_m_s").source == "standard_constant"
        assert register.get("scanning.boltzmann_constant").value == 1.380649e-23

    def test_comm_scenario_entries_are_domain_separated(self, register):
        comm = [e.name for e in register.entries if e.name.startswith("comm_scenario")]
        assert len(comm) >= 16
        for name in comm:
            e = register.get(name)
            joined = " ".join([json.dumps(e.value, default=str), e.rationale or "", *(e.notes or [])])
            assert "NOT applicable to the radar model" in joined, f"{name} lacks the domain note"

    def test_alternative_system_configurations_preserved(self, register):
        """Equipment-specification differences across papers are documented as
        ALTERNATIVE SYSTEM CONFIGURATIONS (not scientific contradictions);
        all alternatives preserved, none selected (review §7)."""
        benz = register.get("comm_scenario.bs_max_power_dbm")
        k23 = register.get("comm_scenario_k23.bs_tx_power_and_gain")
        k25 = register.get("comm_scenario_k25.bs_tx_power_and_gain")
        assert benz.value == 46.0
        assert k23.value["bs_tx_power_dbm"] == 43.0
        assert k25.value["bs_tx_power_dbm"] == 43.0
        assert "ALTERNATIVE SYSTEM CONFIGURATION" in " ".join(benz.notes or [])
        assert "not a scientific contradiction" in " ".join(benz.notes or [])
        gain_b = register.get("comm_scenario.bs_antenna_max_gain_dbi")
        assert gain_b.value == 8.0
        assert k23.value["antenna_max_gain_dbi"] == 14.0
        assert "ALTERNATIVE SYSTEM CONFIGURATION" in " ".join(gain_b.notes or [])

    def test_cellular_values_never_enter_radar_fields(self, register):
        """No comm_scenario value is wired into any radar scanning entry."""
        comm_values = {
            json.dumps(e.value, sort_keys=True, default=str)
            for e in register.entries if e.name.startswith("comm_scenario")
        }
        radar = [register.get(f"scanning.{n}") for n in (
            "carrier_frequency_hz", "radar_cross_section_bounds_m2", "system_temperature")]
        for e in radar:
            assert json.dumps(e.value, sort_keys=True, default=str) not in comm_values
        # the radar frequency (3.5 GHz) differs from the cellular carrier (2 GHz)
        assert register.get("scanning.carrier_frequency_hz").value == 3.5e9
        assert register.get("comm_scenario.cellular_carrier_ghz").value == 2.0

    def test_all_requested_documents_now_available(self, register):
        """M8A-R1-P acceptance round: final_updated_paper.pdf is NOW present and
        directly verified — the previous unavailability limitation is CLOSED
        (the historical statement is preserved in the register, clearly labeled)."""
        e = register.get("experiment.m8a_r1p_reference_integration")
        assert e.value["available_pdfs"] == 5.0
        assert e.value["unavailable_pdfs"] == 0.0
        blob = " ".join([e.rationale or "", *(e.notes or [])])
        assert "final_updated_paper.pdf" in blob
        assert "NOW present and directly verified" in blob
        assert "HISTORICAL NOTE" in blob  # preserved, labeled
        assert "Coexistence-Aware Antenna Tilt and Resource Allocation" in blob
        assert "ANTS 2026" in blob
        # the verified 3.5 GHz cellular carrier is recorded in its own entry
        rawat = register.get("comm_scenario_rawat2026.cellular_scenario")
        assert rawat.source == "paper_rawat_2026"
        assert rawat.value["carrier_ghz_fr1"] == 3.5
        assert rawat.value["channel_bandwidth_mhz"] == 100.0
        assert rawat.value["corridor_1_altitude_m"] == 150.0
        assert rawat.value["corridor_2_uavs"] == 10.0
        joined = " ".join([json.dumps(rawat.value, default=str), rawat.rationale or "", *(rawat.notes or [])])
        assert "NOT applicable to the radar model" in joined
        # the approved frequency entry records the supporting evidence
        freq = register.get("scanning.carrier_frequency_hz")
        assert freq.source == "user_approved"  # approval remains active provenance
        assert "NOW available" in (freq.rationale or "")
        assert "supporting evidence" in (freq.rationale or "")

    def test_available_documents_pinned_by_sha256(self, register):
        e = register.get("experiment.m8a_r1p_reference_integration")
        blob = " ".join([e.rationale or "", *(e.notes or [])])
        for fname, digest in _AVAILABLE_PDFS.items():
            path = _REPO / fname
            assert path.exists(), f"{fname} must be in the workspace"
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            assert actual == digest, f"{fname} content changed since registration"
            assert digest in blob

    def test_register_json_snapshot_matches_code(self):
        """provenance_register.json is the generated snapshot of the code register."""
        snapshot = json.loads((_REPO / "provenance_register.json").read_text(encoding="utf-8"))
        assert ProvenanceRegister.model_validate(snapshot) == build_default_provenance()


class TestCorridorScenarioEvidence:
    """Extracted values match the papers' printed tables (verified fulltexts)."""

    def test_karimi2023_table_i_values(self, register):
        e = register.get("comm_scenario_k23.pathloss_model")
        assert e.value["a_q_uav_los_db"] == 34.02
        assert e.value["a_q_gue_db"] == 38.42
        assert e.value["b_q_uav"] == 22.0
        assert e.value["b_q_gue"] == 30.0
        g = register.get("comm_scenario_k23.case_study_geometry")
        assert g.value["corridor_heights_m_1"] == 150.0
        assert g.value["ground_extent_m"] == 750.0
        assert "2665" in (e.reference or "") and "2665" in (g.reference or "")

    def test_karimi2025_table_i_values(self, register):
        e = register.get("comm_scenario_k25.case_study_geometry")
        assert e.value["corridor_height_low_m"] == 105.0
        assert e.value["corridor_height_high_m"] == 120.0
        assert e.value["corridor_height_alt_low_m"] == 135.0
        assert e.value["corridor_height_alt_high_m"] == 150.0
        assert "4393" in (e.reference or "")

    def test_benzaghta_table_i_values(self, register):
        assert register.get("comm_scenario.cellular_carrier_ghz").value == 2.0
        assert register.get("comm_scenario.cellular_bandwidth_mhz").value == 10.0
        d = register.get("comm_scenario.deployment_geometry").value
        assert d["isd_m"] == 500.0 and d["bs_height_m"] == 25.0 and d["n_bss"] == 57.0
        u = register.get("comm_scenario.user_distribution").value
        assert u["uav_per_corridor"] == 50.0 and u["n_corridors"] == 4.0
        ch = register.get("comm_scenario.channel_and_association").value
        assert ch["thermal_noise_density_dbm_per_hz"] == -174.0
        assert ch["noise_figure_db"] == 9.0
        a = register.get("comm_scenario.bo_action_ranges").value
        assert a["tilt_min_deg"] == -90.0 and a["tilt_max_deg"] == 90.0
        assert a["power_min_dbm"] == 6.0 and a["power_max_dbm"] == 46.0


# ---------------------------------------------------------------------------
# M8A-R1-P FINAL TARGETED CORRECTIONS (independent review of 02c002c)
# ---------------------------------------------------------------------------

from radar_bo.config.scanning_config import BOLTZMANN_CONSTANT_J_PER_K


class TestEffectiveWavelengthResolution:
    """Review §2: one authoritative effective-wavelength accessor; the
    parameter-resolution interface recognizes a wavelength derived from a
    valid configured frequency; legacy reference configurations keep working;
    contradictory inputs are rejected."""

    def test_proposed_profile_resolves_wavelength_successfully(self):
        sc = ProposedResearchProfile().to_scanning_config()
        assert sc.wavelength is None  # derived, not stored
        sc.ensure_resolved(["wavelength"])  # must NOT raise
        assert sc.effective_wavelength_m == pytest.approx(_EXPECTED_WAVELENGTH_M, rel=1e-12)

    def test_original_reference_profile_does_not_resolve_wavelength(self):
        sc = ScanningConfig()
        with pytest.raises(UnresolvedParameterError) as excinfo:
            sc.ensure_resolved(["wavelength"])
        assert "scanning.wavelength" in str(excinfo.value)
        assert sc.effective_wavelength_m is None

    def test_legacy_stored_wavelength_resolves_without_frequency(self):
        sc = ScanningConfig(wavelength=0.03)
        sc.ensure_resolved(["wavelength"])  # legacy value is the effective one
        assert sc.effective_wavelength_m == pytest.approx(0.03)

    def test_derived_takes_precedence_over_legacy_field(self):
        sc = ProposedResearchProfile().to_scanning_config()
        assert sc.wavelength is None
        assert sc.effective_wavelength_m == sc.derived_wavelength_m
        # a consistent stored mirror is accepted and identical to the derived value
        sc2 = ScanningConfig(carrier_frequency_hz=3.5e9, wavelength=_EXPECTED_WAVELENGTH_M)
        assert sc2.effective_wavelength_m == pytest.approx(_EXPECTED_WAVELENGTH_M, rel=1e-15)
        assert sc2.effective_wavelength_m == pytest.approx(sc2.derived_wavelength_m, rel=1e-15)

    def test_stored_and_derived_cannot_silently_disagree(self):
        with pytest.raises(ValueError, match="derived from carrier_frequency_hz"):
            ScanningConfig(carrier_frequency_hz=3.5e9, wavelength=0.03)

    def test_failed_assignment_leaves_configuration_unchanged(self):
        sc = ProposedResearchProfile().to_scanning_config()
        before = sc.model_dump()
        with pytest.raises(ValueError):
            sc.wavelength = 0.03  # contradicts the derived c/f
        assert sc.model_dump() == before  # pydantic keeps the previous value

    def test_deserialization_rejects_contradictory_inputs(self):
        payload = json.loads(ProposedResearchProfile().to_scanning_config().model_dump_json())
        payload["wavelength"] = 0.03
        with pytest.raises(ValueError, match="derived from carrier_frequency_hz"):
            ScanningConfig.model_validate(payload)


class TestExactPhysicalConstants:
    """Review §3: one canonical source per constant; invalid overrides rejected
    at construction AND deserialization; mutation prevented; both models use
    identical values."""

    _BAD_CONSTANTS = (0.0, -299792458.0, 3.0e8, 1.0, float("nan"), float("inf"))

    def test_single_canonical_source(self):
        from radar_bo.config import proposed_research_profile as prp

        assert prp.SPEED_OF_LIGHT_M_S == 299792458.0
        assert prp.BOLTZMANN_CONSTANT_J_PER_K == 1.380649e-23
        assert prp.SPEED_OF_LIGHT_M_S is SPEED_OF_LIGHT_M_S
        assert prp.BOLTZMANN_CONSTANT_J_PER_K is BOLTZMANN_CONSTANT_J_PER_K

    @pytest.mark.parametrize("bad", _BAD_CONSTANTS)
    def test_speed_of_light_override_rejected_at_construction(self, bad):
        with pytest.raises(ValueError, match="SI-exact constant"):
            ProposedResearchProfile(speed_of_light_m_s=bad)

    @pytest.mark.parametrize("bad", _BAD_CONSTANTS)
    def test_boltzmann_override_rejected_at_construction(self, bad):
        with pytest.raises(ValueError, match="SI-exact constant"):
            ProposedResearchProfile(boltzmann_constant_j_per_k=bad)

    @pytest.mark.parametrize("bad", _BAD_CONSTANTS)
    def test_scanning_boltzmann_override_rejected_at_construction(self, bad):
        with pytest.raises(ValueError, match="SI-exact constant"):
            ScanningConfig(boltzmann_constant=bad)

    def test_constant_override_rejected_at_deserialization(self):
        p = ProposedResearchProfile()
        payload = json.loads(p.model_dump_json())
        payload["speed_of_light_m_s"] = 3.0e8
        payload["boltzmann_constant_j_per_k"] = 0.0
        with pytest.raises(ValueError, match="SI-exact constant"):
            ProposedResearchProfile.model_validate(payload)
        spayload = json.loads(ScanningConfig().model_dump_json())
        spayload["boltzmann_constant"] = 1e-23
        with pytest.raises(ValueError, match="SI-exact constant"):
            ScanningConfig.model_validate(spayload)

    def test_post_construction_mutation_prevented(self):
        p = ProposedResearchProfile()
        with pytest.raises(ValidationError):
            p.speed_of_light_m_s = 3.0e8
        with pytest.raises(ValidationError):
            p.boltzmann_constant_j_per_k = 2e-23
        with pytest.raises(ValidationError):
            p.carrier_frequency_hz = 4e9

    def test_both_models_use_identical_constants(self):
        p = ProposedResearchProfile()
        assert p.speed_of_light_m_s == SPEED_OF_LIGHT_M_S == 299792458.0
        assert p.boltzmann_constant_j_per_k == BOLTZMANN_CONSTANT_J_PER_K == 1.380649e-23
        assert ScanningConfig().boltzmann_constant == p.boltzmann_constant_j_per_k


class TestApprovalProvenanceDiscipline:
    """Review §4: the approved baseline keeps its approval record; modified
    values never inherit it; experimental variations carry an independent
    provenance record and are not activated."""

    def test_baseline_keeps_approval_provenance(self):
        p = ProposedResearchProfile()
        assert p.is_user_approved_baseline
        for field in ("carrier_frequency_provenance", "rcs_bounds_provenance",
                      "system_temperature_provenance"):
            assert "USER-APPROVED" in getattr(p, field)

    def test_modified_values_cannot_inherit_approval_provenance(self):
        with pytest.raises(ValueError, match="must NOT inherit or claim the user-approved"):
            ProposedResearchProfile(system_temperature_k=290.0)  # default provenance strings
        with pytest.raises(ValueError, match="must NOT inherit or claim the user-approved"):
            ProposedResearchProfile(carrier_frequency_hz=4e9)
        with pytest.raises(ValueError, match="must NOT inherit or claim the user-approved"):
            ProposedResearchProfile(radar_cross_section_min_m2=0.003)

    def test_baseline_provenance_strings_are_immutable_on_baseline(self):
        # an exact baseline with tampered provenance strings is rejected
        with pytest.raises(ValueError, match="approval provenance strings"):
            ProposedResearchProfile(
                carrier_frequency_hz=3.5e9, radar_cross_section_min_m2=0.004,
                radar_cross_section_max_m2=0.007, system_temperature_k=273.0,
                carrier_frequency_provenance="local guess",
            )

    def test_experimental_variant_carries_independent_provenance(self):
        v = ProposedResearchProfile.experimental_variant(system_temperature_k=290.0)
        assert not v.is_user_approved_baseline
        assert v.system_temperature_k == 290.0
        for field in ("carrier_frequency_provenance", "rcs_bounds_provenance",
                      "system_temperature_provenance"):
            assert "EXPERIMENTAL PARAMETER VARIATION" in getattr(v, field)
            assert "NOT user-approved" in getattr(v, field)

    def test_experimental_variant_rejects_unknown_overrides(self):
        with pytest.raises(ValueError, match="unknown experimental-variant overrides"):
            ProposedResearchProfile.experimental_variant(wavelength=0.03)

    def test_variations_not_activated(self):
        # the module exposes no variation instance; the default profile is the baseline
        import radar_bo.config.proposed_research_profile as prp

        assert not hasattr(prp, "EXPERIMENTAL_PROFILE")
        assert ProposedResearchProfile().is_user_approved_baseline


class TestRcsScalarIntervalConsistency:
    """Review §5: a scalar RCS supplied together with the interval must be
    finite, positive and inside the interval; contradictory combinations are
    rejected; the operational scalar stays unresolved by default."""

    def test_scalar_inside_interval_accepted(self):
        sc = ScanningConfig(radar_cross_section=0.005, radar_cross_section_bounds_m2=(0.004, 0.007))
        assert sc.radar_cross_section == 0.005
        sc.ensure_resolved(["radar_cross_section"])  # consistent configuration resolves it

    def test_scalar_outside_interval_rejected(self):
        for bad in (0.003, 0.008):
            with pytest.raises(ValueError, match="OUTSIDE the declared interval"):
                ScanningConfig(radar_cross_section=bad, radar_cross_section_bounds_m2=(0.004, 0.007))

    def test_non_finite_or_non_positive_scalar_rejected_with_bounds(self):
        for bad in (float("nan"), float("inf"), 0.0, -0.005):
            with pytest.raises(ValueError):
                ScanningConfig(radar_cross_section=bad, radar_cross_section_bounds_m2=(0.004, 0.007))

    def test_boundary_values_inside_closed_interval_accepted(self):
        ScanningConfig(radar_cross_section=0.004, radar_cross_section_bounds_m2=(0.004, 0.007))
        ScanningConfig(radar_cross_section=0.007, radar_cross_section_bounds_m2=(0.004, 0.007))

    def test_default_stays_unresolved_and_midpoint_not_selected(self):
        sc = ProposedResearchProfile().to_scanning_config()
        assert sc.radar_cross_section is None
        with pytest.raises(UnresolvedParameterError):
            sc.ensure_resolved(["radar_cross_section"])
        assert ProposedResearchProfile().descriptive_rcs_midpoint_m2 == pytest.approx(0.0055)

    def test_failed_scalar_assignment_leaves_state_unchanged(self):
        sc = ScanningConfig(radar_cross_section_bounds_m2=(0.004, 0.007))
        before = sc.model_dump()
        with pytest.raises(ValueError):
            sc.radar_cross_section = 0.01
        assert sc.model_dump() == before


class TestNumericalValidationHardening:
    """Review §6: every physical numerical field rejects NaN and +inf; loss
    factor finiteness; derived-value finiteness; failed cross-field assignment
    leaves a valid configuration."""

    _PHYSICAL_FIELDS = (
        "peak_transmit_power", "transmit_antenna_gain", "receive_antenna_gain",
        "wavelength", "carrier_frequency_hz", "radar_cross_section",
        "system_temperature", "reference_area", "required_detection_snr",
    )

    @pytest.mark.parametrize("field", _PHYSICAL_FIELDS)
    @pytest.mark.parametrize("bad", (float("nan"), float("inf")))
    def test_non_finite_rejected_for_every_physical_field(self, field, bad):
        with pytest.raises(ValueError):
            ScanningConfig(**{field: bad})

    @pytest.mark.parametrize("bad", (float("nan"), float("inf"), 0.5))
    def test_loss_factor_rejects_non_finite_and_subunity(self, bad):
        with pytest.raises(ValueError, match="loss_factor"):
            ScanningConfig(loss_factor=bad)

    def test_probability_fields_reject_non_finite(self):
        for bad in (float("nan"), float("inf")):
            with pytest.raises(ValueError):
                ScanningConfig(detection_probability=bad)
            with pytest.raises(ValueError):
                ScanningConfig(false_alarm_probability=bad)

    def test_derived_wavelength_finiteness_guarded(self):
        # the frequency validator already guarantees finite positive input;
        # the derived accessor stays defensive and always returns a finite value
        sc = ScanningConfig(carrier_frequency_hz=3.5e9)
        assert math.isfinite(sc.derived_wavelength_m)
        assert sc.derived_wavelength_m > 0

    def test_deserialization_rejects_non_finite(self):
        payload = json.loads(ScanningConfig().model_dump_json())
        payload["peak_transmit_power"] = float("inf")
        with pytest.raises(ValueError):
            ScanningConfig.model_validate(payload)

    def test_failed_frequency_assignment_leaves_state_unchanged(self):
        sc = ProposedResearchProfile().to_scanning_config()
        before = sc.model_dump()
        with pytest.raises(ValueError):
            sc.carrier_frequency_hz = float("nan")
        assert sc.model_dump() == before

    def test_valid_legacy_configuration_unchanged(self):
        # backward compatibility with valid legacy reference configurations
        sc = ScanningConfig(wavelength=0.03, radar_cross_section=1.0)
        assert sc.effective_wavelength_m == pytest.approx(0.03)
        assert sc.radar_cross_section == 1.0




class TestProvenanceClassificationEnforcement:
    """M8A-R1-P acceptance round (§3-§4): the provenance validator POSITIVELY
    requires the designated experimental-variation record for modified
    configurations — the approved baseline is preserved, variations never
    inherit or claim approval, and nothing is activated."""

    _EXP_NOTE_SNIPPET = "EXPERIMENTAL PARAMETER VARIATION"
    _ALL_PROVENANCE_FIELDS = (
        "carrier_frequency_provenance", "rcs_bounds_provenance", "system_temperature_provenance",
    )

    def test_1_approved_baseline_remains_valid(self):
        p = ProposedResearchProfile()
        assert p.is_user_approved_baseline
        assert p.carrier_frequency_hz == 3.5e9
        assert p.radar_cross_section_min_m2 == 0.004
        assert p.radar_cross_section_max_m2 == 0.007
        assert p.system_temperature_k == 273.0
        for f in self._ALL_PROVENANCE_FIELDS:
            assert "USER-APPROVED" in getattr(p, f)

    def test_2_modified_values_with_approval_provenance_rejected(self):
        with pytest.raises(ValueError, match="must NOT inherit or claim the user-approved"):
            ProposedResearchProfile(system_temperature_k=290.0)  # default (= approval) strings

    def test_3_modified_values_with_empty_provenance_rejected(self):
        with pytest.raises(ValueError, match="designated experimental-variation provenance record"):
            ProposedResearchProfile(
                system_temperature_k=290.0,
                carrier_frequency_provenance="", rcs_bounds_provenance="",
                system_temperature_provenance="",
            )

    def test_4_modified_values_with_arbitrary_provenance_rejected(self):
        with pytest.raises(ValueError, match="designated experimental-variation provenance record"):
            ProposedResearchProfile(
                system_temperature_k=290.0,
                carrier_frequency_provenance="my own note",
                rcs_bounds_provenance="sensitivity study",
                system_temperature_provenance="lab variant",
            )

    def test_5_misleading_approval_claims_rejected(self):
        with pytest.raises(ValueError, match="must NOT inherit or claim the user-approved"):
            ProposedResearchProfile(
                system_temperature_k=290.0,
                carrier_frequency_provenance="USER-APPROVED value from an email",
                rcs_bounds_provenance=self._experimental_note(),
                system_temperature_provenance=self._experimental_note(),
            )
        # the full approval note is also caught by the claim scan
        from radar_bo.config.proposed_research_profile import _APPROVAL_NOTE

        with pytest.raises(ValueError, match="must NOT inherit or claim the user-approved"):
            ProposedResearchProfile(
                system_temperature_k=290.0,
                carrier_frequency_provenance=_APPROVAL_NOTE,
                rcs_bounds_provenance=self._experimental_note(),
                system_temperature_provenance=self._experimental_note(),
            )

    def test_6_mixed_provenance_classifications_rejected(self):
        # experimental + approval strings mixed across fields
        with pytest.raises(ValueError, match="must NOT inherit or claim the user-approved"):
            ProposedResearchProfile(
                system_temperature_k=290.0,
                carrier_frequency_provenance=self._experimental_note(),
                rcs_bounds_provenance="USER-APPROVED (mixed classification)",
                system_temperature_provenance=self._experimental_note(),
            )
        # experimental + arbitrary mixed → fails the positive all-fields requirement
        with pytest.raises(ValueError, match="designated experimental-variation provenance record"):
            ProposedResearchProfile(
                system_temperature_k=290.0,
                carrier_frequency_provenance=self._experimental_note(),
                rcs_bounds_provenance=self._experimental_note(),
                system_temperature_provenance="arbitrary",
            )

    def test_7_designated_experimental_provenance_accepted(self):
        note = self._experimental_note()
        p = ProposedResearchProfile(
            system_temperature_k=290.0,
            carrier_frequency_provenance=note,
            rcs_bounds_provenance=note,
            system_temperature_provenance=note,
        )
        assert not p.is_user_approved_baseline
        assert p.system_temperature_k == 290.0
        for f in self._ALL_PROVENANCE_FIELDS:
            assert getattr(p, f) == note
            assert "NOT user-approved" in getattr(p, f)

    def test_8_experimental_variant_constructor_remains_functional(self):
        v = ProposedResearchProfile.experimental_variant(carrier_frequency_hz=3.6e9)
        assert not v.is_user_approved_baseline
        assert v.carrier_frequency_hz == 3.6e9
        for f in self._ALL_PROVENANCE_FIELDS:
            assert "EXPERIMENTAL PARAMETER VARIATION" in getattr(v, f)
            assert "NOT user-approved" in getattr(v, f)
        # the baseline constructor path is untouched
        assert ProposedResearchProfile().is_user_approved_baseline

    def test_9_invalid_provenance_rejected_during_deserialization(self):
        v = ProposedResearchProfile.experimental_variant(system_temperature_k=290.0)
        payload = json.loads(v.model_dump_json())
        for label, val in (("arbitrary", "my note"), ("empty", ""),
                           ("approval claim", "USER-APPROVED (fake)")):
            tampered = dict(payload)
            tampered["system_temperature_provenance"] = val
            with pytest.raises(ValueError):
                ProposedResearchProfile.model_validate(tampered)
        # a valid variant payload deserializes unchanged
        restored = ProposedResearchProfile.model_validate(json.loads(v.model_dump_json()))
        assert restored == v
        # a tampered BASELINE payload (value changed, approval strings kept) is rejected
        base_payload = json.loads(ProposedResearchProfile().model_dump_json())
        base_payload["system_temperature_k"] = 295.0
        with pytest.raises(ValueError, match="must NOT inherit or claim the user-approved"):
            ProposedResearchProfile.model_validate(base_payload)

    def test_10_no_experimental_variation_activated(self):
        import radar_bo.config.proposed_research_profile as prp

        # the module exposes no pre-built variation instance
        assert not any(
            name.isupper() and "VARIANT" in name or name == "EXPERIMENTAL_PROFILE"
            for name in dir(prp)
        )
        # the default profile is the exact approved baseline
        assert ProposedResearchProfile().is_user_approved_baseline

    @staticmethod
    def _experimental_note() -> str:
        from radar_bo.config.proposed_research_profile import _EXPERIMENTAL_VARIATION_NOTE

        return _EXPERIMENTAL_VARIATION_NOTE
