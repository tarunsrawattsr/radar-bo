# Parameter Resolution Register (M8A)

_Generated from `provenance_register.json` at commit `f9ae67851037` (113 entries; 5 unresolved). **Extended additively 2026-11-26 (environment configuration migration): the JSON register now holds 135 entries (14 unresolved) — 22 new `environment.final.*` entries from the user's final simulation environment specification; ALL historical rows below are unchanged and remain accurate for their generation commit. This register is the single source of truth for parameter provenance; the JSON register is authoritative and this document is its review companion. No missing value has been replaced by an arbitrary constant; illustrative synthetic values in code are always labeled synthetic._

## Environment-migration status note (configuration migration, 2026-11-26)

The simulation-environment source of authority has changed. Distinguish four
categories everywhere in this document:

1. **Approved user requirements** — the user's FINAL simulation environment
   specification (4 corridors 800 m × 40 m, heights {120, 150} m, radar (0, 0),
   UAV counts {4, 6, 10}, initial velocity components {0, 1, 2, 3} m/s,
   orientation rules): recorded verbatim in `docs/FINAL_SIMULATION_ENVIRONMENT.md`,
   provenance source `user_final_environment_spec`. **Documented only — NOT
   implemented, NOT simulated, NOT validated.**
2. **Proposed interpretations** — the corridor-coordinate interpretation
   candidates (ISS-001/ISS-002) and all other issue-register items: PROPOSALS
   only, `PENDING` approval, never active, never defaults.
3. **Implemented generic functionality** — the configuration layer added by the
   migration: generic rectangular-region validation, population/initialization
   configuration with explicit unresolved fields, activation gate,
   environment fingerprinting, provenance extension. This is generic software,
   not a validated environment.
4. **Unresolved application-specific decisions** — issue register ISS-001…
   ISS-011 (blocking: all but ISS-005) plus all pre-existing DR decisions
   (DR-01…DR-15) that this migration did NOT touch.

Historical environments (M1–M5 synthetic planar; M8D–M10 literature-mapped
corridor scenario) are HISTORICAL records retained for reproducibility; their
results remain attributable to the configurations under which they were
generated. No historical result, figure or configuration was modified.
### New provenance sources and entries (2026-11-26, additive)

* `user_final_environment_spec` — the user's final environment specification
  (NOT paper-attributed): `environment.final.corridor_count` = 4,
  `corridor_width_m` = 40, `corridor_length_m` = 800,
  `corridor_permitted_heights_m` = [120, 150],
  `corridor_definitions_verbatim` (raw endpoint pairs, order preserved),
  `radar_horizontal_position_m` = [0, 0],
  `uav_permitted_counts_per_corridor` = [4, 6, 10],
  `uav_permitted_velocity_components_mps` = [0, 1, 2, 3],
  `uav_initial_position_rule`, `uav_height_rule`,
  `orientation_rule_horizontal` (`vy0 = 0`), `orientation_rule_vertical`
  (`vx0 = 0`), plus `activation_state` conventions.
* **Unresolved (value = null, never defaulted):** `corridor_height_assignments_m`
  (ISS-003), `population_uniform_within_experiment` (ISS-004),
  `uav_initial_position_distribution` (ISS-006),
  `uav_initial_velocity_distribution` (ISS-007),
  `boundary_behaviour` (ISS-008), `simulation_duration_s` (ISS-009),
  `travel_direction` (ISS-010), `scenario_seed` (ISS-011),
  `stationary_uav_semantics` (ISS-005, non-blocking).
* `implementation_convention` — `environment.final.activation_state` =
  `inactive` (activation gate convention).
* The five historical unresolved entries (`scanning.beam_angular_spacing`,
  `scanning.beam_duration_s`, `tracking.measurement_driven_initial_velocity`,
  `resource.task_utility_weights`, `optimization.evaluation_budget`) are
  **unchanged and still unresolved**.

## 1. Classification and STATUS taxonomy (M8A item 5; terminology per the M8B verification audit, 2026-11-26)

The **Status** column distinguishes the KIND of resolution; it never equates a
populated value with scientific-model completeness, and NO entry is PHYSICALLY
VALIDATED (the physical radar model is not activated):

| Status | Meaning |
|---|---|
| POPULATED — APPROVED ASSUMPTION (user / supervisor-directed) | Explicitly approved research assumption (instruction record cited per entry); NOT a paper value and NOT physically validated. |
| POPULATED — PAPER-REPORTED | Value reported in a verified primary source (or the paper-sourced baseline designated by an approval). |
| POPULATED — LITERATURE-SUPPORTED CANDIDATE | Selected from a cited paper whose PDF is NOT in the workspace (bibliographic identity verified only); explicitly not assumed to transfer or to be calibrated. |
| POPULATED — METHODOLOGY RESOLVED (protocol) | A methodology/protocol is resolved; the concrete value it produces is pending. |
| POPULATED — PHYSICAL CONSTANT / DERIVED | SI-exact constant or programmatic derivation from resolved quantities. |
| POPULATED — PROPOSED / EXPERIMENTAL SETTING | Our methodological choice or experiment-design value; requires review/approval for scientific use. |
| UNRESOLVED (None) | No approved/sourced value exists; preserved as None, never invented. |

| Class | Meaning (classification column) |
|---|---|
| Paper-reported parameter | Value printed in a primary reference (table or prose); reproducible from the source. |
| Missing paper parameter | Symbol REQUIRED by a paper equation but never assigned a value in the paper. |
| Universal physical constant | Exact SI-defined constant. |
| Hardware-dependent parameter | Determined by radar/transmitter/receiver hardware specification. |
| Scenario-dependent parameter | Determined by the research scenario definition (targets, geometry, scan plan). |
| Proposed research assumption | Our own methodological/design decision — never attributed to a paper. |
| Experimental setting | Explicit experiment-design value (inherited settings are labeled as such, not proven optimal). |
| Derived quantity | Computed from other independently known quantities (e.g. analytic references). |

## 2. Full inventory (all entries)

Columns: entry (dotted config path), symbol/meaning, unit, source class, current value, status, affected model components, M8A classification.

| Entry | Symbol / meaning | Unit | Source | Current value | Status | Affected components | M8A classification |
|---|---|---|---|---|---|---|---|
| `tracking.reference_range_variance` | sigma^2_{r,0}: reference range-measurement variance [m^2] | m^2 | paper_lu_2024 | `100.0` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | measurement-noise model (Eqs. (5)/(6)/(8)) | Paper-reported parameter |
| `tracking.reference_angle_variance` | sigma^2_{theta,0}: reference azimuth-measurement variance [rad^2] | rad^2 | paper_lu_2024 | `0.0004` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | measurement-noise model (Eqs. (5)/(6)/(8)) | Paper-reported parameter |
| `tracking.maneuverability_noise` | sigma_w: acceleration-noise quantity of Table II (multiplier semantics per M3 decision) | (m/s^2)^2 | paper_lu_2024 | `25.0` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | process-noise covariance (Eq. (3)) | Paper-reported parameter |
| `tracking.reference_distance` | r_0: reference range [m] | m | paper_lu_2024 | `3000.0` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | SNR model (Eq. (5)) | Paper-reported parameter |
| `tracking.reference_dwell_time` | tau_0: reference dwell time [s] | s | paper_lu_2024 | `1.0` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | SNR model (Eq. (5)) | Paper-reported parameter |
| `tracking.revisit_interval` | T0: revisit interval [s] | s | paper_lu_2024 | `2.5` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | motion model (Eqs. (2)-(3)), budget normalization (Eq. (22)) | Paper-reported parameter |
| `tracking.reference_snr` | SNR0 = 1 (0 dB) — SYNTHETIC NORMALIZATION value, never a calibrated physical reference SNR | linear SNR | paper_schope_2021 | `1.0` | POPULATED — LITERATURE-SUPPORTED CANDIDATE (synthetic normalization) | SNR model (Eq. (5)) | RESOLVED (M8B): literature-supported synthetic normalization candidate (Schöpe 2021 precedent) |
| `resource.dwell_time_action_set` | discrete dwell-time action set [s] (Table II) | s | paper_lu_2024 | `[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | allocation representation, constraints, BO decision variables | Paper-reported parameter |
| `resource.normalized_time_budget_threshold` | Theta_max = 1 (normalized by T0) | dimensionless | paper_lu_2024 | `1.0` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | budget constraints (Eq. (22)) | Paper-reported parameter |
| `resource.tracking_scanning_tradeoff` | beta = 1e6 trade-off coefficient | (m^2 * weight) per unit Gamma | paper_lu_2024 | `1000000.0` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | combined utility (Eq. (23)) | Paper-reported parameter |
| `resource.discount_factor` | gamma discount factor | dimensionless | paper_lu_2024 | `0.9` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | discounted cumulative budget (Eq. (22)) | Paper-reported parameter |
| `scanning.beam_angular_spacing` | angular spacing between beams [deg]; the approved pi*sin(15 deg) is an ELECTRICAL phase (rad) stored separately — never inserted here | deg | paper_lu_2024 | `None` | UNRESOLVED (None) | scanning time Eq. (16) — blocked | UNSUPPLIED model parameter (interpretation RESOLVED, M8B) |
| `scanning.beam_duration_s` | tau_beam: duration of each scanning beam [s] — Table I symbol only; UNSUPPLIED | s | paper_lu_2024 | `None` | UNRESOLVED (None) | scanning time Eq. (16); integration factor Pt*tau_beam in Eqs. (19)-(20) | Missing paper parameter |
| `scanning.radar_cross_section` | sigma_RCS = 0.005 m^2 operational scalar (approved), INSIDE the preserved bounds [0.004, 0.007]; NOT the midpoint (0.0055); no distribution | m^2 | user_approved | `0.005` | POPULATED — APPROVED ASSUMPTION (user) | radar range equation (Eqs. (16)-(20), NOT implemented) | USER-APPROVED research assumption (M8B) |
| `scanning.peak_transmit_power` | P_t = 46 dBm -> W (programmatic); PEAK power, distinct from gain; Benzaghta 46 dBm as literature context only | W (peak pulse power) | user_approved | `39.81071705534969` | POPULATED — APPROVED ASSUMPTION (user) | radar range equation (Eqs. (16)-(20), NOT implemented) | USER/SUPERVISOR-APPROVED research assumption (M8B) |
| `scanning.transmit_antenna_gain` | G_t = 14 dBi -> linear (programmatic); Karimi ICC-2023/2025 14 dBi as literature context; NOT validated radar hardware | linear (dimensionless) | supervisor_approved | `25.118864315095795` | POPULATED — APPROVED ASSUMPTION (supervisor-directed) | radar range equation (Eqs. (16)-(20), NOT implemented) | SUPERVISOR-DIRECTED research assumption (M8B) |
| `scanning.receive_antenna_gain` | G_r = 14 dBi -> linear (programmatic); equal Tx/Rx (monostatic) as supervisor-directed assumption | linear (dimensionless) | supervisor_approved | `25.118864315095795` | POPULATED — APPROVED ASSUMPTION (supervisor-directed) | radar range equation (Eqs. (16)-(20), NOT implemented) | SUPERVISOR-DIRECTED research assumption (M8B) |
| `scanning.loss_factor` | L = 21 dB -> linear 125.8925412 (programmatic) | linear, >= 1 | user_approved | `125.89254117941675` | POPULATED — APPROVED ASSUMPTION (user) | radar range equation (Eqs. (16)-(20), NOT implemented) | USER/SUPERVISOR-APPROVED research assumption (M8B) |
| `scanning.electrical_phase_delay_rad` | phi = pi*sin(15 deg) = 0.8131040107 rad ELECTRICAL steering phase (programmatic); stored separately from beam_angular_spacing | rad | user_approved | `0.8131040107032045` | POPULATED — APPROVED ASSUMPTION (user) | UCA beam steering (Section III-A); DISTINCT from Eq. (16) angular spacing | USER/SUPERVISOR-APPROVED research assumption (M8B) |
| `scanning.reference_area` | S_0 = 0.1 km^2 -> 100000 m^2 (programmatic); HORIZONTAL GEOGRAPHICAL area, not solid angle | m^2 | user_approved | `100000.0` | POPULATED — APPROVED ASSUMPTION (user) | scanning metric normalization (Eq. (21)) | USER/SUPERVISOR-APPROVED research assumption (M8B) |
| `scanning.detection_probability` | P_d = 0.9; compatibility with Pf/SNR_min verified via Albersheim | probability | user_approved | `0.9` | POPULATED — APPROVED ASSUMPTION (user) | detector model (NOT implemented) | USER-APPROVED research assumption (M8B) |
| `scanning.false_alarm_probability` | P_f = 1e-3 (the extended-version CANDIDATE now approved); compatibility verified | probability | user_approved | `0.001` | POPULATED — APPROVED ASSUMPTION (user) | detector model (NOT implemented) | USER-APPROVED research assumption (M8B) |
| `scanning.required_detection_snr` | SNR_min = 10.7 dB -> 11.7489755 linear (programmatic); Albersheim N=1 nonfluctuating gives 10.723 dB (+0.023) — COMPATIBLE | linear SNR | user_approved | `11.748975549395292` | POPULATED — APPROVED ASSUMPTION (user) | detector model (NOT implemented) | USER-APPROVED research assumption (M8B) |
| `scanning.carrier_frequency_hz` | f = 3.5 GHz radar carrier frequency; wavelength is derived from it | Hz | user_approved | `3500000000.0` | POPULATED — APPROVED ASSUMPTION (user) | radar range equation (Eqs. (16)-(20), NOT implemented) | USER-APPROVED research assumption (M8A-R1-P) |
| `scanning.radar_cross_section_bounds_m2` | approved ordered RCS interval [0.004, 0.007] m^2; midpoint descriptive only, no distribution assumed | m^2 | user_approved | `[0.004, 0.007]` | POPULATED — APPROVED ASSUMPTION (user) | radar range equation (Eqs. (16)-(20), NOT implemented) | USER-APPROVED research assumption (M8A-R1-P) |
| `scanning.system_temperature` | T_sys = 273 K system noise temperature (user-approved; paper symbol only) | K | user_approved | `273.0` | POPULATED — APPROVED ASSUMPTION (user) | radar range equation (Eqs. (16)-(20), NOT implemented) | USER-APPROVED research assumption (M8A-R1-P) |
| `scanning.wavelength` | lambda = c/f DERIVED from the user-approved carrier frequency (SI-exact c); not an independently editable input | m | derived_quantity | `0.085654988` | POPULATED — DERIVED QUANTITY | radar range equation (Eqs. (16)-(20), NOT implemented) | Derived quantity (M8A-R1-P) |
| `scanning.boltzmann_constant` | k_B = 1.380649e-23 J/K (SI 2019 exact) | J/K | standard_constant | `1.380649e-23` | POPULATED — PHYSICAL CONSTANT (SI exact) | noise power (Eqs. (16)-(20) chain, NOT implemented) | Universal physical constant |
| `scanning.speed_of_light_m_s` | (see entry rationale) | m/s | standard_constant | `299792458.0` | POPULATED — PHYSICAL CONSTANT (SI exact) | (see entry rationale) | Proposed research assumption |
| `tracking.initialization_policy` | zero-vector initialization (diagnostic) vs measurement-driven (operational synthetic) | — | paper_lu_2024 | `paper_zero_identity` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | estimator initialization | Paper-reported parameter |
| `tracking.measurement_driven_initial_velocity` | velocity prior mean SUPERSEDED by the approved measurement-derived finite-difference methodology (no prior mean needed) | (m/s, m/s) | proposed_assumption | `None` | UNRESOLVED (None) | estimator initialization | RESOLVED-BY-METHODOLOGY (M8B) — value None by design |
| `tracking.measurement_driven_initial_velocity_variance` | velocity variance 100 (m/s)^2 per axis — extended-Lu published candidate; transfer NOT assumed | (m/s)^2 | paper_lu_extended_2026 | `100.0` | POPULATED — LITERATURE-SUPPORTED CANDIDATE | estimator initialization | LITERATURE-SUPPORTED CANDIDATE (M8B) |
| `tracking.covariance_update_method` | 'paper_equation_13' literal vs 'joseph' form (numerical-stability alternative; equivalence tested) | — | proposed_assumption | `paper_equation_13` | POPULATED — PROPOSED (methodological choice) | EKF update (Eq. (13)) | Proposed research assumption |
| `tracking.initialization_methodology` | measurement_derived_finite_difference — velocity from valid observations, no ground-truth access (extended Lu, arXiv:2606.05526) | — | user_approved | `measurement_derived_finite_difference` | POPULATED — APPROVED ASSUMPTION (user) | estimator initialization | USER-APPROVED methodology (M8B) |
| `tracking.measurement_driven_initial_covariance_candidate` | published candidate P0 = diag(10000, 10000, 100, 100), state ordering [x, y, vx, vy] verified; position block stays observation-derived | mixed | paper_lu_extended_2026 | `{"position_variance_m2_per_axis": 10000.0, "velocity_variance_m2s_per_axis": 100.0}` | POPULATED — LITERATURE-SUPPORTED CANDIDATE | estimator initialization | LITERATURE-SUPPORTED CANDIDATE (M8B) — evaluated, NOT auto-adopted |
| `tracking.measurement_variance_semantics` | 'inverse_snr' (paper) vs alternatives; inverse-SNR is operational | — | paper_lu_2024 | `sigma^2_{r|theta,t} = sigma^2_{r|theta,0} / SNR_t (reference variance divided by linear SNR)` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | measurement-noise model (Eqs. (5)/(6)/(8)) | Proposed research assumption |
| `optimization.kernel` | Matern-5/2 (Benzaghta et al.) | — | paper_benzaghta_2023 | `matern_5_2` | POPULATED — PAPER-REPORTED | BO surrogate | Paper-reported parameter |
| `optimization.acquisition_xi` | xi = 0.01 (Benzaghta); no effect with installed LogEI API — preserved in register only | dimensionless | paper_benzaghta_2023 | `0.01` | POPULATED — PAPER-REPORTED | BO acquisition (provenance only) | Paper-reported parameter |
| `optimization.num_acquisition_candidates` | Nc = 500 (Benzaghta) | count | paper_benzaghta_2023 | `500` | POPULATED — PAPER-REPORTED | BO candidate pools | Paper-reported parameter |
| `optimization.search_mode` | joint/alternating/coordinate configurations of ONE engine | — | proposed_assumption | `joint` | POPULATED — PROPOSED (methodological choice) | BO search architecture | Proposed research assumption |
| `comm_scenario.cellular_carrier_ghz` | 2 GHz cellular carrier of the Benzaghta corridor scenario | GHz | paper_benzaghta_2023 | `2.0` | POPULATED — PAPER-REPORTED | NOT part of the radar model | Communications-domain parameter (context only) |
| `comm_scenario.cellular_bandwidth_mhz` | 10 MHz cellular bandwidth | MHz | paper_benzaghta_2023 | `10.0` | POPULATED — PAPER-REPORTED | NOT part of the radar model | Communications-domain parameter (context only) |
| `comm_scenario.bs_max_power_dbm` | cellular BS power 46 dBm (Benzaghta) vs 43 dBm (Karimi-2023/2025) — alternative system configurations, all preserved | dBm | paper_benzaghta_2023 | `46.0` | POPULATED — PAPER-REPORTED | NOT part of the radar model | Communications-domain parameter (context only; alternative configurations preserved) |
| `comm_scenario.bs_antenna_max_gain_dbi` | cellular BS gain 8 dBi (Benzaghta) vs 14 dBi (Karimi-2023/2025) — alternative system configurations, all preserved | dBi | paper_benzaghta_2023 | `8.0` | POPULATED — PAPER-REPORTED | NOT part of the radar model | Communications-domain parameter (context only; alternative configurations preserved) |
| `comm_scenario.bs_hpbw_deg` | cellular HPBW 10 deg vertical / 65 deg horizontal (consistent across papers) | deg | paper_benzaghta_2023 | `{"vertical": 10.0, "horizontal": 65.0}` | POPULATED — PAPER-REPORTED | NOT part of the radar model | Communications-domain parameter (context only) |
| `comm_scenario.deployment_geometry` | hex ISD 500 m, BS height 25 m, 3 sectors/site, 19 sites / 57 BSs | mixed | paper_benzaghta_2023 | `{"isd_m": 500.0, "bs_height_m": 25.0, "sectors_per_site": 3.0, "n_sites": 19.0, "n_bss": 57.0}` | POPULATED — PAPER-REPORTED | may inform future scenario selection | Communications-domain parameter (context only) |
| `comm_scenario.user_distribution` | 15 GUEs/sector at 1.5 m; 50 UAVs/corridor; 4 corridors at 150/120/120/150 m | mixed | paper_benzaghta_2023 | `{"gue_per_sector": 15.0, "gue_height_m": 1.5, "uav_per_corridor": 50.0, "n_corridors": 4.0, "corridor_heights_m_1": 150.0, "corridor_heights_m_2": 120.0, "corridor_heights_m_3": 120.0, "corridor_heights_m_4": 150.0}` | POPULATED — PAPER-REPORTED | may inform future scenario selection | Communications-domain parameter (context only) |
| `comm_scenario.channel_and_association` | RSS association; omni 0 dBi; UMa; Rayleigh/LoS; -174 dBm/Hz + 9 dB NF | mixed | paper_benzaghta_2023 | `{"thermal_noise_density_dbm_per_hz": -174.0, "noise_figure_db": 9.0, "ue_antenna_gain_dbi": 0.0}` | POPULATED — PAPER-REPORTED | NOT part of the radar model | Communications-domain parameter (context only) |
| `comm_scenario.bo_action_ranges` | Benzaghta BO ranges: tilts [-90, 90] deg, powers [6, 46] dBm; theta_0 = 0 deg, p_0 = 46 dBm | mixed | paper_benzaghta_2023 | `{"tilt_min_deg": -90.0, "tilt_max_deg": 90.0, "power_min_dbm": 6.0, "power_max_dbm": 46.0, "initial_tilt_deg": 0.0, "initial_power_dbm": 46.0}` | POPULATED — PAPER-REPORTED | NOT part of the radar model | Communications-domain parameter (context only) |
| `comm_scenario_k23.bs_tx_power_and_gain` | Karimi-2023: 43 dBm, 14 dBi | mixed | paper_karimi_2023 | `{"bs_tx_power_dbm": 43.0, "antenna_max_gain_dbi": 14.0}` | POPULATED — PAPER-REPORTED (communications domain) | NOT part of the radar model | Communications-domain parameter (context only; alternative configurations preserved) |
| `comm_scenario_k23.pathloss_model` | 3GPP UMa pathloss at 2 GHz: a_q 34.02/38.42 dB, exponents 2.2/3.0 | mixed | paper_karimi_2023 | `{"a_q_uav_los_db": 34.02, "a_q_gue_db": 38.42, "b_q_uav": 22.0, "b_q_gue": 30.0}` | POPULATED — PAPER-REPORTED (communications domain) | NOT part of the radar model | Communications-domain parameter (context only) |
| `comm_scenario_k23.case_study_geometry` | ICC 2023 case-study corridor strips and ground area | mixed | paper_karimi_2023 | `{"corridor_heights_m_1": 150.0, "corridor_heights_m_2": 120.0, "corridor_heights_m_3": 120.0, "corridor_heights_m_4": 150.0, "ground_extent_m": 750.0, "ground_height_m": 1.5}` | POPULATED — PAPER-REPORTED (communications domain) | may inform future scenario selection | Communications-domain parameter (context only) |
| `comm_scenario_k25.bs_tx_power_and_gain` | Karimi-2025: 43 dBm, 14 dBi | mixed | paper_karimi_2025 | `{"bs_tx_power_dbm": 43.0, "antenna_max_gain_dbi": 14.0}` | POPULATED — PAPER-REPORTED (communications domain) | NOT part of the radar model | Communications-domain parameter (context only; consistent with K23, alternative to Benzaghta) |
| `comm_scenario_k25.gue_density_mixture` | GUE Gaussian mixture (Capacity2025 Table I): 4 components, pi=0.35/0.25/0.25/0.15, means [-375,-225]/[150,375]/[375,-375]/[-300,300] m, isotropic Sigma 5/4.2/3.2/3.8 e4 m^2 — verified from a 450-dpi render | mixed | paper_karimi_2025 | `{"mixture_components": 4.0, "pi_1": 0.35, "mu_1_x_m": -375.0, "mu_1_y_m": -225.0, "Sigma_1_m2": 50000.0, "pi_2": 0.25, "mu_2_x_m": 150.0, "mu_2_y_m": 375.0, "Sigma_2_m2": 42000.0, "pi_3": 0.25, "mu_3_x_m": 375.0, "mu_3_y_m": -375.0, "Sigma_3_m2": 32000.0, "pi_4": 0.15, "mu_4_x_m": -300.0, "mu_4_y_m": 300.0, "Sigma_4_m2": 38000.0, "mixing_ratio_r_1": 0.5, "mixing_ratio_r_2": 1.0}` | POPULATED — PAPER-REPORTED (communications domain) | NOT part of the radar model | Communications-domain parameter (context only; visually verified) |
| `comm_scenario_k25.case_study_geometry` | ICC 2025 3D corridors (105-120 / 135-150 m heights) and Gaussian-mixture GUE density | mixed | paper_karimi_2025 | `{"corridor_height_low_m": 105.0, "corridor_height_high_m": 120.0, "corridor_height_alt_low_m": 135.0, "corridor_height_alt_high_m": 150.0, "ground_extent_m": 750.0, "ground_height_m": 1.5, "mixing_ratio_r_1": 0.5, "mixing_ratio_r_2": 1.0}` | POPULATED — PAPER-REPORTED (communications domain) | may inform future scenario selection | Communications-domain parameter (context only) |
| `comm_scenario_rawat2026.cellular_scenario` | Rawat & Bishoyi ANTS 2026 scenario: 3.5 GHz FR1 carrier, 100 MHz BW, 30 kHz SCS; 19 sites ISD 500 m; 14 dBi, 10/65 deg HPBW, 43 dBm; 50 GUEs/BS; 2 corridors 150/120 m with 5/10 UAVs | mixed | paper_rawat_2026 | `{"carrier_ghz_fr1": 3.5, "channel_bandwidth_mhz": 100.0, "subcarrier_spacing_khz": 30.0, "n_sites": 19.0, "sectors_per_bs": 3.0, "sector_azimuths_deg_1": 0.0, "sector_azimuths_deg_2": 120.0, "sector_azimuths_deg_3": 240.0, "isd_m": 500.0, "bs_antenna_max_gain_dbi": 14.0, "antenna_hpbw_vertical_deg": 10.0, "antenna_hpbw_horizontal_deg": 65.0, "bs_tx_power_dbm": 43.0, "gue_per_bs": 50.0, "n_corridors": 2.0, "corridor_1_altitude_m": 150.0, "corridor_2_altitude_m": 120.0, "corridor_1_uavs": 5.0, "corridor_2_uavs": 10.0}` | POPULATED — PAPER-REPORTED (communications domain) | NOT part of the radar model | Communications-domain parameter (context only; repository owner's paper) |
| `comm_scenario_rawat2026.resource_allocation_settings` | PRB budget 275/BS; D_cell 50 ms (M/G/1); R_min 10 Mbps; water-filling / weighted Talmud rule | mixed | paper_rawat_2026 | `{"prb_budget_per_bs": 275.0, "gue_delay_bound_ms": 50.0, "min_uav_rate_mbps": 10.0, "step_size_eta": 0.02, "barrier_coefficient": 10.0}` | POPULATED — PAPER-REPORTED (communications domain) | NOT part of the radar model | Communications-domain parameter (context only; repository owner's paper) |
| `experiment.m8a_r1p_reference_integration` | ALL FIVE requested PDFs available and pinned by SHA-256 (final_updated_paper.pdf verified at commit 4603d31; previously unavailable — historical note preserved) | count | proposed_assumption | `{"available_pdfs": 5.0, "unavailable_pdfs": 0.0, "comm_scenario_entries": 16.0}` | POPULATED — PROPOSED (methodological choice) | reference-document integrity | Experimental setting (M8A-R1-P; acceptance round updated) |
| `scanning.area_ratio_metric` | Gamma = S_max / S_0, uncapped | — | paper_lu_2024 | `Gamma = S_max / S_0 (uncapped)` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | scanning metric (Eq. (21)) | Paper-reported parameter |
| `resource.remaining_scanning_time_convention` | tau_s = T0 * max(0, 1 - sum(tau)/T0) | s | paper_lu_2024 | `tau_s = T0 * max(0, 1 - sum(tau)/T0)` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | time accounting (Eq. (24)) | Paper-reported parameter |
| `objective.eq23_aggregation` | U_t = -sum_n w_n c^n_t + beta * Gamma | — | paper_lu_2024 | `U = -sum_n w_n c^n_t + beta * Gamma(tau_s)` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | combined utility (Eq. (23)) | Paper-reported parameter |
| `resource.task_utility_weight_set` | non-uniform baseline weight set {1, 3, 5} (Lu et al. ICC 2024 training weights, Section VI) | dimensionless | paper_lu_2024 | `[1.0, 3.0, 5.0]` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | combined utility (Eq. (23)) | Paper-reported set, USER-APPROVED as baseline (M8B) |
| `resource.task_utility_assignment_policy` | seeded_random_draw_from_set (paper's own training methodology, fixed recorded seed); OUR formalization — an agent-generated choice is not itself a user approval; alternatives switchable, never silent | — | proposed_assumption | `seeded_random_draw_from_set` | POPULATED — PROPOSED (methodological choice) | weight assignment at scenario composition | PROPOSED methodology (fulfils the M8B documented-policy requirement; pending explicit user confirmation) |
| `resource.task_utility_weights` | per-task weights built from the approved SET + POLICY at scenario composition; uniform RETIRED as primary proposed configuration | dimensionless | proposed_assumption | `None` | UNRESOLVED (None) | combined utility (Eq. (23)) | RESOLVED AS POLICY (M8B) — value None by design (scenario composition) |
| `scanning.synthetic_linear_scanning_model` | synthetic linear S_det(tau) — clearly labeled synthetic; NOT validated detection physics | m^2/s, m^2 | experimental_setting | `{"area_rate_m2_per_s": 2000.0, "reference_area_m2": 4000.0}` | POPULATED — EXPERIMENTAL SETTING | scanning abstraction (synthetic provider) | Experimental setting |
| `objective.randomness_policy` | deterministic candidate evaluation; no hidden RNG | — | proposed_assumption | `common_random_numbers` | POPULATED — PROPOSED (methodological choice) | objective evaluator determinism | Proposed research assumption |
| `allocation.discrete_membership_policy` | dwell indices must map into the discrete action set | — | proposed_assumption | `exact_match_no_snapping` | POPULATED — PROPOSED (methodological choice) | allocation validation | Proposed research assumption |
| `objective.snapshot_truth_exclusion` | estimator/optimizer never see ground-truth state | — | proposed_assumption | `frozen_snapshot_is_estimator_facing` | POPULATED — PROPOSED (methodological choice) | truth-inaccessibility guarantee | Proposed research assumption |
| `objective.tracking_provider_m4_scope` | snapshot diagnostic provider vs synthetic linear provider (separated interfaces) | — | proposed_assumption | `snapshot_diagnostic_eq14 (allocation-independent)` | POPULATED — PROPOSED (methodological choice) | tracking-cost providers | Proposed research assumption |
| `bo.problem_interface.scope` | application-free OptimizationProblem (M5) | — | proposed_assumption | `application_free` | POPULATED — PROPOSED (methodological choice) | generic BO problem interface | Proposed research assumption |
| `bo.benchmarks.a_b_c.origin` | self-defined A/B/C benchmarks | — | proposed_assumption | `synthetic_self_defined_for_verification` | POPULATED — PROPOSED (methodological choice) | M5 synthetic benchmarks | Proposed research assumption |
| `bo.benchmark_a.reference` | analytic exact f* = 10 at (3.5, 7.2) | dimensionless | proposed_assumption | `{"f_star": 10.0, "u_star": 3.5, "v_star": 7.2}` | POPULATED — PROPOSED (methodological choice) | M5 references | Derived quantity |
| `bo.benchmark_b.reference` | enumeration exact f* = 11 (analytic clamped inner optimum) | dimensionless | proposed_assumption | `{"f_star": 11.0, "d_star": 2.0, "x_star": 2.0}` | POPULATED — PROPOSED (methodological choice) | M5 references | Derived quantity |
| `bo.benchmark_c.reference` | numerical approximate f* = 4.5295 (DE + grid; no BO) | — | proposed_assumption | `numerical_approximate (computed by the reference solver at run time)` | POPULATED — PROPOSED (methodological choice) | M5 references | Derived quantity |
| `bo.duplicate_tolerance` | 1e-9 absolute tolerance | dimensionless | proposed_assumption | `1e-09` | POPULATED — PROPOSED (methodological choice) | dataset/candidate dedup | Proposed research assumption |
| `bo.feasibility_tolerance` | 1e-9 absolute tolerance | dimensionless | proposed_assumption | `1e-09` | POPULATED — PROPOSED (methodological choice) | feasibility checks | Proposed research assumption |
| `bo.consecutive_failure_cap` | 3 consecutive objective/GP failures | count | proposed_assumption | `3.0` | POPULATED — PROPOSED (methodological choice) | loop stopping | Proposed research assumption |
| `bo.initial_design_sampling` | seeded uniform feasible sampler; M8A adds validated explicit designs | — | experimental_setting | `seeded_uniform_feasible_random` | POPULATED — EXPERIMENTAL SETTING | BO initial design | Experimental setting |
| `bo.refit_policy` | fresh refit per successful observation (experimental) | — | experimental_setting | `fresh_refit_per_observation` | POPULATED — EXPERIMENTAL SETTING | BO GP fitting | Experimental setting |
| `bo.selection_policy` | argmax LogEI over feasible pool; ties deterministic | — | proposed_assumption | `argmax_finite_log_ei_first_index_tiebreak` | POPULATED — PROPOSED (methodological choice) | BO candidate selection | Proposed research assumption |
| `bo.failures_policy` | failed attempts consume budget; never enter the success dataset | — | proposed_assumption | `consume_budget_log_separately` | POPULATED — PROPOSED (methodological choice) | budget accounting | Proposed research assumption |
| `bo.incumbent_policy` | best OBSERVED value only; never GP-predicted | — | proposed_assumption | `best_observed_never_predicted` | POPULATED — PROPOSED (methodological choice) | incumbent definition | Proposed research assumption |
| `experiment.m5_synthetic_validation_budget` | budget 100, initial design 30, pool 500, seeds 0-9 | count | experimental_setting | `{"evaluation_budget": 100.0, "initial_design": 30.0}` | POPULATED — EXPERIMENTAL SETTING | M5 experiment | Experimental setting |
| `bo.blocks.representation` | index-based VariableBlock (application-free) | — | proposed_assumption | `variable_blocks_index_based` | POPULATED — PROPOSED (methodological choice) | M6 block architecture | Proposed research assumption |
| `bo.scheduling.strategy` | deterministic cyclic; visit tickets | — | proposed_assumption | `deterministic_cyclic` | POPULATED — PROPOSED (methodological choice) | M6 scheduler | Proposed research assumption |
| `bo.current_config_vs_incumbent` | current configuration (search center) distinct from global incumbent | — | proposed_assumption | `two_distinct_objects` | POPULATED — PROPOSED (methodological choice) | M6 engine semantics | Proposed research assumption |
| `bo.acceptance_policy` | improvement-only current-configuration acceptance | — | proposed_assumption | `improvement_only_current_config` | POPULATED — PROPOSED (methodological choice) | M6 acceptance | Proposed research assumption |
| `bo.evaluations_per_block_visit` | 1 evaluation per block visit (default) | count | experimental_setting | `1.0` | POPULATED — EXPERIMENTAL SETTING | M6 engine | Experimental setting |
| `bo.full_gp_dimension_vs_block_dimension` | ONE shared full-dimension GP for all blocks | — | proposed_assumption | `gp_trains_full_d` | POPULATED — PROPOSED (methodological choice) | M6 surrogate | Proposed research assumption |
| `bo.benchmark_stagnation_lp.reference` | analytic LP optimum f* = 9.6 at (1.6, 0, 1.6, 0) | dimensionless | proposed_assumption | `{"f_star": 9.6, "a_star": 1.6, "b_star": 0.0}` | POPULATED — PROPOSED (methodological choice) | M6 references | Derived quantity |
| `bo.highdim_benchmarks.origin` | self-defined separable/coupled/constrained-mixed/stagnation families | — | proposed_assumption | `synthetic_self_defined_4_8_16` | POPULATED — PROPOSED (methodological choice) | M6 benchmarks 4/8/16-D | Proposed research assumption |
| `experiment.m6_block_architecture_budget` | budget 100 total, initial 30, pool 500, seeds 0-9 | count | experimental_setting | `{"evaluation_budget": 100.0, "initial_design": 30.0}` | POPULATED — EXPERIMENTAL SETTING | M6 experiment | Experimental setting |
| `optimization.num_initial_observations` | 30 (inherited M5/M6; not proven optimal) | count | experimental_setting | `30` | POPULATED — EXPERIMENTAL SETTING | BO initial design size | Experimental setting |
| `optimization.evaluation_budget` | pending the pre-registered COCO-based benchmarking protocol; NOT arbitrarily fixed (never 100 without justification) | count | experimental_setting | `None` | UNRESOLVED (None) | BO budget | UNRESOLVED by design — PROTOCOL RESOLVED (M8B) |
| `experiment.evaluation_budget_protocol` | dimension-dependent preliminary benchmarking; budget fixed BEFORE comparative experiments; equivalent budgets across algorithms | — | paper_hansen_coco_2016 | `dimension-dependent preliminary benchmarking per the COCO experimental procedure: (1) for each benchmark family and dimension, run preliminary benchmarking across candidate budgets; (2) fix the budget where the quality-vs-budget progression stabilizes for the family, BEFORE any comparative experiment; (3) pre-register the fixed budget and the justification in the experiment archive; (4) use EQUIVALENT evaluation budgets for all compared algorithms on the same problem; (5) report budgets explicitly with every result.` | POPULATED — METHODOLOGY RESOLVED (protocol) | evaluation-budget selection | USER-APPROVED methodology (M8B; Hansen et al. COCO) |
| `environment.num_targets` | number of synthetic targets | count | experimental_setting | `1` | POPULATED — EXPERIMENTAL SETTING | synthetic scenario | Experimental setting |
| `environment.random_seed` | scenario RNG seed | — | experimental_setting | `0` | POPULATED — EXPERIMENTAL SETTING | reproducibility | Experimental setting |
| `experiment.repetitions` | seeds 0-9 replicates | count | experimental_setting | `5` | POPULATED — EXPERIMENTAL SETTING | experiment design | Experimental setting |
| `resource.time_budget_semantics` | 'discounted_cumulative' (paper) vs 'hard_per_slot' (proposed, stricter) — NOT equivalent | — | proposed_assumption | `discounted_cumulative` | POPULATED — PROPOSED (methodological choice) | budget semantics | Proposed research assumption |
| `experiment.m7_runner_architecture` | atomic per-run records, statuses, resume compatibility | policy | proposed_assumption | `{"checkpoint_per_run_files": 1.0, "atomic_write": 1.0, "resume_compatibility_checks": 7.0}` | POPULATED — PROPOSED (methodological choice) | M7 experiment runner | Proposed research assumption |
| `experiment.m7_shared_initialization_policy` | same seed + stored-record verification; M8A adds validated explicit shared designs | policy | proposed_assumption | `{"policy": 1.0}` | POPULATED — PROPOSED (methodological choice) | comparison fairness | Proposed research assumption |
| `experiment.m7_statistical_conventions` | paired stats, bootstrap (B=10000, seed 2026), Wilcoxon+Holm, tie tol 1e-9 | setting | proposed_assumption | `{"bootstrap_replications": 10000.0, "bootstrap_seed": 2026.0, "paired_tie_tolerance": 1e-09, "confidence_level": 0.95}` | POPULATED — PROPOSED (methodological choice) | statistical analysis | Proposed research assumption |
| `experiment.m7_threshold_definitions` | gap-closure fractions frozen before comparative experiments | fraction | proposed_assumption | `{"gap_closure_fractions": 0.9}` | POPULATED — PROPOSED (methodological choice) | threshold metrics | Proposed research assumption |
| `experiment.m7_runtime_accounting` | disjoint stage timers + explicit unattributed overhead (M8A: historical nested convention documented) | policy | proposed_assumption | `{"stage_timers": 5.0, "unattributed_reported": 1.0}` | POPULATED — PROPOSED (methodological choice) | runtime decomposition | Proposed research assumption |
| `experiment.m7_candidate_profiling_baseline` | M6 algorithm preserved as versioned baseline | policy | proposed_assumption | `{"algorithm_baseline": 1.0}` | POPULATED — PROPOSED (methodological choice) | candidate generation | Proposed research assumption |
| `experiment.m7_validation_matrix` | 2 benchmarks x 5 methods x 3 seeds, budget 40 | count | experimental_setting | `{"benchmarks": 2.0, "seeds": 3.0, "evaluation_budget": 40.0, "initial_design": 10.0}` | POPULATED — EXPERIMENTAL SETTING | M7 validation | Experimental setting |
| `experiment.m7_milestone_reconciliation` | 8-milestone roadmap vs 9-milestone instruction stream | count | proposed_assumption | `{"instruction_stream_milestones": 9.0, "original_roadmap_milestones": 8.0}` | POPULATED — PROPOSED (methodological choice) | documentation | Proposed research assumption |
| `experiment.m8a_run_count_reconciliation` | 220 archived full-matrix records (the '230' figure was a narrative arithmetic error, corrected) | count | proposed_assumption | `{"archived_full_matrix_records": 220.0, "pilot_records": 32.0}` | POPULATED — PROPOSED (methodological choice) | M8A documentation | Derived quantity |
| `experiment.m8a_r1_source_verification` | both source PDFs re-extracted and verified line-by-line (equations, tables, references, DOIs) | count | proposed_assumption | `{"pdfs_reextracted": 2.0, "icc_pages": 6.0, "globecom_pages": 6.0}` | POPULATED — PROPOSED (methodological choice) | M8A-R1 Phase A | Documentation |
| `paper_lu_2024.training_weight_set` | training weights drawn from {1, 3, 5}; recorded fact, NOT adopted as our default | dimensionless | paper_lu_2024 | `[1.0, 3.0, 5.0]` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | CDRL training (not reproduced here) | Paper-reported parameter |
| `paper_lu_2024.testing_weight_rule` | time-varying test weights via Eqs. (31)-(32) from ESTIMATED distances/velocities, cap 10 | definition | paper_lu_2024 | `Eq. (31): w_n = min{10, 4 + 10000/d0} if d0 <= 10000 else 1, with d0 = min(d_n_r, d_n_a) (estimated distances to radar and to asset); Eq. (32): w_n = min{10, w_n + 5} if A_n < 0 else w_n, with A_n = x_n . xdot_n (position dot velocity; A_n < 0 = target approaching the radar). Weights are TIME-VARYING during tests, computed from ESTIMATED positions/velocities, capped at 10.` | POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE | CDRL testing (not reproduced here) | Paper-reported parameter |
| `experiment.m8a_shared_initial_design_interface` | validated immutable initial_design_configs + framework explicit_shared mode (backward compatible) | policy | proposed_assumption | `{"engine_parameter": 1.0, "framework_mode": 1.0}` | POPULATED — PROPOSED (methodological choice) | engine + framework | Proposed research assumption |
| `experiment.m8b_parameter_resolution` | (see entry rationale) | counts | proposed_assumption | `{"register_entries_total": 113.0, "scanning_resolved": 11.0, "tracking_resolved": 2.0, "resource_resolved": 2.0, "references_workspace_verified": 4.0, "references_identity_verified_web": 4.0, "detector_consistency_delta_db": 0.0231}` | POPULATED — PROPOSED (methodological choice) | (see entry rationale) | Proposed research assumption |

## 3. Unresolved parameters — resolution-path analysis (M8A item 6)

### `scanning.beam_angular_spacing`

- **Meaning/unit:** angular spacing between beams [deg]; the approved pi*sin(15 deg) is an ELECTRICAL phase (rad) stored separately — never inserted here [deg]
- **Paper reference:** Z. Lu et al., IEEE ICC 2024, DOI 10.1109/ICC51166.2024.10622225; Eqs. (16)-(21), Table I (symbols only, no values)
- **Universal value exists:** see below
- **Hardware dependent:** see below
- **Paper provides sufficient information:** No (see below)
- **Derivable from known quantities:** No
- **Additional reference / calibration required:** see below
- **Sensitivity analysis appropriate:** Yes — after resolution
- **Needed for:** Eq. (16) scanning-time chain (with tau_beam) — still blocked.

### `scanning.beam_duration_s`

- **Meaning/unit:** tau_beam: duration of each scanning beam [s] — Table I symbol only; UNSUPPLIED [s]
- **Paper reference:** Z. Lu et al., IEEE ICC 2024, DOI 10.1109/ICC51166.2024.10622225; Eqs. (16)-(21), Table I (symbols only, no values)
- **Universal value exists:** No.
- **Hardware dependent:** Yes — waveform/pulse design.
- **Paper provides sufficient information:** No — Table I symbol only.
- **Derivable from known quantities:** No.
- **Additional reference / calibration required:** Yes — radar waveform/timing design or scenario definition.
- **Sensitivity analysis appropriate:** Yes — tau_beam scales the echo SNR linearly (Eq. (19)).
- **Needed for:** Eq. (16) scanning time and the Eqs. (17)/(19)/(20) echo-power chain — still blocked.

### `tracking.measurement_driven_initial_velocity`

- **Meaning/unit:** velocity prior mean SUPERSEDED by the approved measurement-derived finite-difference methodology (no prior mean needed) [(m/s, m/s)]
- **Paper reference:** M3 review instruction 9 (no paper value); superseded by the M8B methodology resolution
- **Universal value exists:** No.
- **Hardware dependent:** No — scenario dependent.
- **Paper provides sufficient information:** No — the paper's zero-vector initialization is retained as the diagnostic configuration only (M3 decision); no operational prior is given.
- **Derivable from known quantities:** RESOLVED (M8B): the finite-difference estimator over valid observations IS the approved methodology (tracking.initialization_methodology) — no prior mean is needed and this field stays None BY DESIGN.
- **Additional reference / calibration required:** No external reference required.
- **Sensitivity analysis appropriate:** Yes — initialization bias affects transient tracking cost; a small initialization-sensitivity study remains advisable before any paper-style experiment.
- **Needed for:** Nothing further — superseded by the approved methodology (not a gap).

### `resource.task_utility_weights`

- **Meaning/unit:** per-task weights built from the approved SET + POLICY at scenario composition; uniform RETIRED as primary proposed configuration [dimensionless]
- **Paper reference:** Z. Lu et al., IEEE ICC 2024, DOI 10.1109/ICC51166.2024.10622225; Eq. (23) weights w_n
- **Universal value exists:** No.
- **Hardware dependent:** No — research-preference/scenario dependent.
- **Paper provides sufficient information:** RESOLVED (M8B): the paper's TRAINING weight set {1, 3, 5} (Section VI) is the approved baseline (resource.task_utility_weight_set); the per-task LIST stays None by design — it is built at scenario composition from the approved set + assignment policy.
- **Derivable from known quantities:** No (per-task values are scenario-composition products).
- **Additional reference / calibration required:** No — the assignment policy is documented (resource.task_utility_assignment_policy: seeded_random_draw_from_set, paper's own training methodology with a fixed recorded seed).
- **Sensitivity analysis appropriate:** Yes — weights change the relative importance of tasks in the utility; a weight-sensitivity design remains advisable.
- **Needed for:** Concrete per-task lists at scenario composition; identical weights under identical comparison conditions (recorded per run).

### `optimization.evaluation_budget`

- **Meaning/unit:** pending the pre-registered COCO-based benchmarking protocol; NOT arbitrarily fixed (never 100 without justification) [count]
- **Paper reference:** none
- **Universal value exists:** No — experiment-design choice.
- **Hardware dependent:** Only via compute budget (wall-clock), not physically.
- **Paper provides sufficient information:** N/A — Benzaghta's settings were adopted for the synthetic studies (100/30/500, recorded as benchmark-specific); no application budget exists yet.
- **Derivable from known quantities:** No — but the SELECTION PROTOCOL is now resolved (M8B): experiment.evaluation_budget_protocol, following the COCO experimental procedure (Hansen et al., arXiv:1603.08776) — dimension-dependent preliminary benchmarking, budget fixed BEFORE comparative experiments, equivalent budgets across algorithms.
- **Additional reference / calibration required:** No — set explicitly per experiment by design (UnresolvedParameterError if absent); the final value comes from the pre-registered protocol in an authorized experiment milestone.
- **Sensitivity analysis appropriate:** Yes — the M7 sensitivity infrastructure supports budget scenarios; a budget-sensitivity study is planned before any application claim.
- **Needed for:** EVERY EXPERIMENT (explicit by design; NOT arbitrarily fixed at 100).

## 4. Baseline reproduction vs future extensions (M8A item 5)

**Required for baseline reproduction of Lu et al.:** the Table II parameters (all RESOLVED paper-reported) plus `tracking.reference_snr` (MISSING paper parameter — the only gap in the tracking chain) and, if the paper's per-task weights exist, `resource.task_utility_weights` (re-verification from the source PDF required). The physical scanning chain (Eqs. (16)-(20)) is NOT required for the tracking/utility baseline because it is not implemented; `scanning.reference_area` is required only when a physical Eq. (21) normalization is activated.

**Required only for future extensions:** the unresolved `scanning.*` parameters of the unimplemented radar-range/detector chain (M8A-R1-P update: lambda is now DERIVED from the user-approved 3.5 GHz carrier and T_sys is USER-APPROVED at 273 K, sigma_RCS is PARTIALLY resolved by the approved [0.004, 0.007] m^2 interval) — remaining: 4 hardware symbols of ICC Table I (P_t, G_t, G_r, L), the beam angular spacing phi (Eq. (16)), the reference area S_0 (Eq. (21)), the detection triple P_d / P_f / SNR_min (Sec. III-B, Shnidman), and the operational single-value RCS within the approved interval — plus any proposed corridor-specific scanning metric parameters (none defined yet). The universal constants (k_B, c) are resolved and the per-target ranges R_t/R_r are problem inputs, not configuration parameters (M8A-R1 count correction).

## 5. Extended-version cross-reference (added 2026-11-26)

The authors of [Lu2024] have an extended journal version on arXiv (arXiv 2606.05526, 'Constrained Deep Reinforcement Learning for Cognitive Radar Resource Management', submitted 2026-06-04; fetched 2026-11-26). It confirms the ICC paper's model equations (motion (2)-(3), measurement (5)-(8), EKF (9)-(13), utility structure) and adds track-initiation content. It differs from the ICC paper in ways that matter for parameter provenance:

| Quantity | ICC 2024 (reproduced here) | Extended arXiv version |
|---|---|---|
| sigma^2_{r,0} | 100 m^2 | 16 m^2 |
| sigma^2_{theta,0} | 4e-4 rad^2 | 1e-6 rad^2 |
| sigma^2_w (maneuverability) | 25 (m/s^2)^2 | 16 m^2/s^4 |
| beta | 1e6 | 3e4 |
| Theta_max | 1 | 0.9 |
| Scanning metric | Gamma = S_det/S_0 (Eq. (21)); U = -Sum w c + beta*Gamma | N_miss (undetected-target count); U = -Sum w c - beta*N_miss (Eq. (19)) |
| Scanning physics | Eqs. (16)-(20) symbols, no values | Eq. (18) radar range equation, same symbols, no values; Shnidman SNR->P_d lookup |
| EKF initialization | zero vector | measurement-driven, empirical P_0 = diag([1e4, 1e4, 1e2, 1e2]) (Eq. (14)) |
| SNR0 | absent | absent (Table III omits it) |
| Solver | DQN (discrete actions) | DDPG (continuous actions) |
| Dwell actions | discrete {0.1, ..., 1.0} s (ICC Section V, Subsection A, item 2) 'Action', PDF p. 4) | continuous tau in [0, T_0] |
| Dual-variable step size alpha | 15000 (Table II) | 5000 (Table III) |
| Benchmarks | Equal Allocation + Random Allocation (Fig. 5) | EA + DA + OA |
| Training weights | drawn from {1, 3, 5} (Sec. VI) | (case-based, Sec. VII) |
| Testing weights | time-varying rules Eqs. (31)-(32), cap 10 | case II position/direction weights |
| Noise Eq. (6) | sigma^2 = sigma^2_0 / SNR (stacked fraction, DIVISION — M8A-R1 final pass: the earlier 'printed as multiplication' claim was a text-extraction artifact; visual 300-dpi inspection) | sigma^2 = sigma^2_0 / SNR (division) — NO discrepancy |

Benzaghta version note (M8A-R1, verified against the GLOBECOM PDF): the GLOBECOM paper optimizes antenna TILTS + TRANSMIT POWERS with a mean-SINR-mix objective (lambda) on STOCHASTIC system-level simulations (noisy f-tilde; GP with sigma^2*I noise), while the extended journal version optimizes tilts + HPBW on deterministic extraction. Matern-5/2, xi = 0.01, N_c = 500 (10 batches x 50), BoTorch and max-a-posteriori hyperparameter fitting are verified in the GLOBECOM paper itself; block-wise BS-by-BS 2-D subproblems are the paper's own structure (one BS at a time, others fixed at their previous values).

Implications: (a) 'paper-reported' parameter values are VERSION-DEPENDENT — this repository reproduces the ICC 2024 values and does not switch; (b) SNR0 remains missing in both versions, so `tracking.reference_snr` stays unresolved; (c) the extended version's P_f = 1e-3 and P_0 diag values are recorded as CANDIDATE values in the resolution paths above, requiring separate review and approval before any adoption; (d) the extended version's N_miss metric is a DIFFERENT scanning metric from the ICC Gamma — our Eq. (21)/(23) reproduction is ICC-faithful, and the difference is documented, not silently reconciled.

## 6. Parameters requiring USER APPROVAL before resolution (M8A deliverable)

Resolving any of these requires an explicit human decision (value + source + approval recorded in the register). None is resolved by this milestone:

0. RESOLVED BY USER APPROVAL (M8A-R1-P, 2026-11-26): `scanning.carrier_frequency_hz` = 3.5 GHz, `scanning.radar_cross_section_bounds_m2` = [0.004, 0.007] m^2, `scanning.system_temperature` = 273 K; `scanning.wavelength` resolved by DERIVATION (c/f). The operational single-value RCS remains open (partially resolved) — an explicit value/distribution decision still requires approval.
1. `tracking.reference_snr` — supply SNR0 (paper re-verification or an explicitly synthetic scenario value).
2. `resource.task_utility_weights` — confirm whether the paper reports per-task values; otherwise approve the uniform default as the labeled research assumption.
3. `tracking.measurement_driven_initial_velocity` + `..._variance` — approve per-scenario synthetic values (or the proposed first-two-observations estimator) for operational synthetic runs.
4. The remaining unresolved `scanning.*` parameters (4 Table-I hardware symbols P_t/G_t/G_r/L + beam spacing + S_0 + P_d/P_f/SNR_min + the operational RCS value/distribution) — required only if the physical Eqs. (16)-(20) chain is ever approved for implementation (currently out of scope).
5. `optimization.evaluation_budget` — set per experiment (by design unresolved in the register).

## 7. Policy reminders (unchanged by M8A)

- Missing paper values stay `None` in the register; code paths that need them raise `UnresolvedParameterError`.
- Illustrative/synthetic values in code are always labeled synthetic and never enter the register as paper values.
- Unvalidated physical configurations are not activated.
- Any proposed numerical selection requires separate review and approval (M8A item 6).
