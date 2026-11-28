"""Generate docs/PARAMETER_RESOLUTION_REGISTER.md from the live provenance register (M8A items 5-6).

Every one of the 79 register entries is inventoried with symbol/meaning, unit,
source, value, resolution status, affected components and an M8A classification.
The 17 unresolved entries receive the full resolution-path analysis (item 6).
The register JSON is never modified; this is a documentation generator.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

# Per-entry M8A classification (item 5 categories) and affected components.
CLASSIFICATION: dict[str, tuple[str, str, str]] = {
    # name -> (classification, affected components, notes/meaning-symbol)
    "tracking.reference_range_variance": ("Paper-reported parameter", "measurement-noise model (Eqs. (5)/(6)/(8))",
        "sigma^2_{r,0}: reference range-measurement variance [m^2]"),
    "tracking.reference_angle_variance": ("Paper-reported parameter", "measurement-noise model (Eqs. (5)/(6)/(8))",
        "sigma^2_{theta,0}: reference azimuth-measurement variance [rad^2]"),
    "tracking.maneuverability_noise": ("Paper-reported parameter", "process-noise covariance (Eq. (3))",
        "sigma_w: acceleration-noise quantity of Table II (multiplier semantics per M3 decision)"),
    "tracking.reference_distance": ("Paper-reported parameter", "SNR model (Eq. (5))",
        "r_0: reference range [m]"),
    "tracking.reference_dwell_time": ("Paper-reported parameter", "SNR model (Eq. (5))",
        "tau_0: reference dwell time [s]"),
    "tracking.revisit_interval": ("Paper-reported parameter", "motion model (Eqs. (2)-(3)), budget normalization (Eq. (22))",
        "T0: revisit interval [s]"),
    "tracking.reference_snr": ("RESOLVED (M8B): literature-supported synthetic normalization candidate (Schöpe 2021 precedent)",
        "SNR model (Eq. (5))",
        "SNR0 = 1 (0 dB) — SYNTHETIC NORMALIZATION value, never a calibrated physical reference SNR"),
    "resource.dwell_time_action_set": ("Paper-reported parameter", "allocation representation, constraints, BO decision variables",
        "discrete dwell-time action set [s] (Table II)"),
    "resource.normalized_time_budget_threshold": ("Paper-reported parameter", "budget constraints (Eq. (22))",
        "Theta_max = 1 (normalized by T0)"),
    "resource.tracking_scanning_tradeoff": ("Paper-reported parameter", "combined utility (Eq. (23))",
        "beta = 1e6 trade-off coefficient"),
    "resource.discount_factor": ("Paper-reported parameter", "discounted cumulative budget (Eq. (22))",
        "gamma discount factor"),
    "scanning.peak_transmit_power": ("USER/SUPERVISOR-APPROVED research assumption (M8B)", "radar range equation (Eqs. (16)-(20), NOT implemented)",
        "P_t = 46 dBm -> W (programmatic); PEAK power, distinct from gain; Benzaghta 46 dBm as literature context only"),
    "scanning.transmit_antenna_gain": ("SUPERVISOR-DIRECTED research assumption (M8B)", "radar range equation (Eqs. (16)-(20), NOT implemented)",
        "G_t = 14 dBi -> linear (programmatic); Karimi ICC-2023/2025 14 dBi as literature context; NOT validated radar hardware"),
    "scanning.receive_antenna_gain": ("SUPERVISOR-DIRECTED research assumption (M8B)", "radar range equation (Eqs. (16)-(20), NOT implemented)",
        "G_r = 14 dBi -> linear (programmatic); equal Tx/Rx (monostatic) as supervisor-directed assumption"),
    "scanning.wavelength": ("Derived quantity (M8A-R1-P)", "radar range equation (Eqs. (16)-(20), NOT implemented)",
        "lambda = c/f DERIVED from the user-approved carrier frequency (SI-exact c); not an independently editable input"),
    "scanning.carrier_frequency_hz": ("USER-APPROVED research assumption (M8A-R1-P)", "radar range equation (Eqs. (16)-(20), NOT implemented)",
        "f = 3.5 GHz radar carrier frequency; wavelength is derived from it"),
    "scanning.radar_cross_section_bounds_m2": ("USER-APPROVED research assumption (M8A-R1-P)", "radar range equation (Eqs. (16)-(20), NOT implemented)",
        "approved ordered RCS interval [0.004, 0.007] m^2; midpoint descriptive only, no distribution assumed"),
    "scanning.radar_cross_section": ("USER-APPROVED research assumption (M8B)", "radar range equation (Eqs. (16)-(20), NOT implemented)",
        "sigma_RCS = 0.005 m^2 operational scalar (approved), INSIDE the preserved bounds [0.004, 0.007]; NOT the midpoint (0.0055); no distribution"),
    "scanning.electrical_phase_delay_rad": ("USER/SUPERVISOR-APPROVED research assumption (M8B)", "UCA beam steering (Section III-A); DISTINCT from Eq. (16) angular spacing",
        "phi = pi*sin(15 deg) = 0.8131040107 rad ELECTRICAL steering phase (programmatic); stored separately from beam_angular_spacing"),
    "scanning.loss_factor": ("USER/SUPERVISOR-APPROVED research assumption (M8B)", "radar range equation (Eqs. (16)-(20), NOT implemented)",
        "L = 21 dB -> linear 125.8925412 (programmatic)"),
    "scanning.beam_duration_s": ("Missing paper parameter", "scanning time Eq. (16); integration factor Pt*tau_beam in Eqs. (19)-(20)",
        "tau_beam: duration of each scanning beam [s] — Table I symbol only; UNSUPPLIED"),
    "scanning.system_temperature": ("USER-APPROVED research assumption (M8A-R1-P)", "radar range equation (Eqs. (16)-(20), NOT implemented)",
        "T_sys = 273 K system noise temperature (user-approved; paper symbol only)"),
    "scanning.beam_angular_spacing": ("UNSUPPLIED model parameter (interpretation RESOLVED, M8B)", "scanning time Eq. (16) — blocked",
        "angular spacing between beams [deg]; the approved pi*sin(15 deg) is an ELECTRICAL phase (rad) stored separately — never inserted here"),
    "scanning.reference_area": ("USER/SUPERVISOR-APPROVED research assumption (M8B)", "scanning metric normalization (Eq. (21))",
        "S_0 = 0.1 km^2 -> 100000 m^2 (programmatic); HORIZONTAL GEOGRAPHICAL area, not solid angle"),
    "scanning.detection_probability": ("USER-APPROVED research assumption (M8B)", "detector model (NOT implemented)",
        "P_d = 0.9; compatibility with Pf/SNR_min verified via Albersheim"),
    "scanning.false_alarm_probability": ("USER-APPROVED research assumption (M8B)", "detector model (NOT implemented)",
        "P_f = 1e-3 (the extended-version CANDIDATE now approved); compatibility verified"),
    "scanning.required_detection_snr": ("USER-APPROVED research assumption (M8B)", "detector model (NOT implemented)",
        "SNR_min = 10.7 dB -> 11.7489755 linear (programmatic); Albersheim N=1 nonfluctuating gives 10.723 dB (+0.023) — COMPATIBLE"),
    "scanning.boltzmann_constant": ("Universal physical constant", "noise power (Eqs. (16)-(20) chain, NOT implemented)",
        "k_B = 1.380649e-23 J/K (SI 2019 exact)"),
    "tracking.initialization_policy": ("Paper-reported parameter", "estimator initialization",
        "zero-vector initialization (diagnostic) vs measurement-driven (operational synthetic)"),
    "tracking.measurement_driven_initial_velocity": ("RESOLVED-BY-METHODOLOGY (M8B) — value None by design", "estimator initialization",
        "velocity prior mean SUPERSEDED by the approved measurement-derived finite-difference methodology (no prior mean needed)"),
    "tracking.measurement_driven_initial_velocity_variance": ("LITERATURE-SUPPORTED CANDIDATE (M8B)", "estimator initialization",
        "velocity variance 100 (m/s)^2 per axis — extended-Lu published candidate; transfer NOT assumed"),
    "tracking.initialization_methodology": ("USER-APPROVED methodology (M8B)", "estimator initialization",
        "measurement_derived_finite_difference — velocity from valid observations, no ground-truth access (extended Lu, arXiv:2606.05526)"),
    "tracking.measurement_driven_initial_covariance_candidate": ("LITERATURE-SUPPORTED CANDIDATE (M8B) — evaluated, NOT auto-adopted", "estimator initialization",
        "published candidate P0 = diag(10000, 10000, 100, 100), state ordering [x, y, vx, vy] verified; position block stays observation-derived"),
    "tracking.covariance_update_method": ("Proposed research assumption", "EKF update (Eq. (13))",
        "'paper_equation_13' literal vs 'joseph' form (numerical-stability alternative; equivalence tested)"),
    "tracking.measurement_variance_semantics": ("Proposed research assumption", "measurement-noise model (Eqs. (5)/(6)/(8))",
        "'inverse_snr' (paper) vs alternatives; inverse-SNR is operational"),
    "optimization.kernel": ("Paper-reported parameter", "BO surrogate",
        "Matern-5/2 (Benzaghta et al.)"),
    "optimization.acquisition_xi": ("Paper-reported parameter", "BO acquisition (provenance only)",
        "xi = 0.01 (Benzaghta); no effect with installed LogEI API — preserved in register only"),
    "optimization.num_acquisition_candidates": ("Paper-reported parameter", "BO candidate pools",
        "Nc = 500 (Benzaghta)"),
    "optimization.search_mode": ("Proposed research assumption", "BO search architecture",
        "joint/alternating/coordinate configurations of ONE engine"),
    "scanning.area_ratio_metric": ("Paper-reported parameter", "scanning metric (Eq. (21))",
        "Gamma = S_max / S_0, uncapped"),
    "resource.remaining_scanning_time_convention": ("Paper-reported parameter", "time accounting (Eq. (24))",
        "tau_s = T0 * max(0, 1 - sum(tau)/T0)"),
    "objective.eq23_aggregation": ("Paper-reported parameter", "combined utility (Eq. (23))",
        "U_t = -sum_n w_n c^n_t + beta * Gamma"),
    "resource.task_utility_weights": ("RESOLVED AS POLICY (M8B) — value None by design (scenario composition)", "combined utility (Eq. (23))",
        "per-task weights built from the approved SET + POLICY at scenario composition; uniform RETIRED as primary proposed configuration"),
    "resource.task_utility_weight_set": ("Paper-reported set, USER-APPROVED as baseline (M8B)", "combined utility (Eq. (23))",
        "non-uniform baseline weight set {1, 3, 5} (Lu et al. ICC 2024 training weights, Section VI)"),
    "resource.task_utility_assignment_policy": ("PROPOSED methodology (fulfils the M8B documented-policy requirement; pending explicit user confirmation)", "weight assignment at scenario composition",
        "seeded_random_draw_from_set (paper's own training methodology, fixed recorded seed); OUR formalization — an agent-generated choice is not itself a user approval; alternatives switchable, never silent"),
    "scanning.synthetic_linear_scanning_model": ("Experimental setting", "scanning abstraction (synthetic provider)",
        "synthetic linear S_det(tau) — clearly labeled synthetic; NOT validated detection physics"),
    "objective.randomness_policy": ("Proposed research assumption", "objective evaluator determinism",
        "deterministic candidate evaluation; no hidden RNG"),
    "allocation.discrete_membership_policy": ("Proposed research assumption", "allocation validation",
        "dwell indices must map into the discrete action set"),
    "objective.snapshot_truth_exclusion": ("Proposed research assumption", "truth-inaccessibility guarantee",
        "estimator/optimizer never see ground-truth state"),
    "objective.tracking_provider_m4_scope": ("Proposed research assumption", "tracking-cost providers",
        "snapshot diagnostic provider vs synthetic linear provider (separated interfaces)"),
    "bo.problem_interface.scope": ("Proposed research assumption", "generic BO problem interface",
        "application-free OptimizationProblem (M5)"),
    "bo.benchmarks.a_b_c.origin": ("Proposed research assumption", "M5 synthetic benchmarks",
        "self-defined A/B/C benchmarks"),
    "bo.benchmark_a.reference": ("Derived quantity", "M5 references",
        "analytic exact f* = 10 at (3.5, 7.2)"),
    "bo.benchmark_b.reference": ("Derived quantity", "M5 references",
        "enumeration exact f* = 11 (analytic clamped inner optimum)"),
    "bo.benchmark_c.reference": ("Derived quantity", "M5 references",
        "numerical approximate f* = 4.5295 (DE + grid; no BO)"),
    "bo.duplicate_tolerance": ("Proposed research assumption", "dataset/candidate dedup",
        "1e-9 absolute tolerance"),
    "bo.feasibility_tolerance": ("Proposed research assumption", "feasibility checks",
        "1e-9 absolute tolerance"),
    "bo.consecutive_failure_cap": ("Proposed research assumption", "loop stopping",
        "3 consecutive objective/GP failures"),
    "bo.initial_design_sampling": ("Experimental setting", "BO initial design",
        "seeded uniform feasible sampler; M8A adds validated explicit designs"),
    "bo.refit_policy": ("Experimental setting", "BO GP fitting",
        "fresh refit per successful observation (experimental)"),
    "bo.selection_policy": ("Proposed research assumption", "BO candidate selection",
        "argmax LogEI over feasible pool; ties deterministic"),
    "bo.failures_policy": ("Proposed research assumption", "budget accounting",
        "failed attempts consume budget; never enter the success dataset"),
    "bo.incumbent_policy": ("Proposed research assumption", "incumbent definition",
        "best OBSERVED value only; never GP-predicted"),
    "experiment.m5_synthetic_validation_budget": ("Experimental setting", "M5 experiment",
        "budget 100, initial design 30, pool 500, seeds 0-9"),
    "bo.blocks.representation": ("Proposed research assumption", "M6 block architecture",
        "index-based VariableBlock (application-free)"),
    "bo.scheduling.strategy": ("Proposed research assumption", "M6 scheduler",
        "deterministic cyclic; visit tickets"),
    "bo.current_config_vs_incumbent": ("Proposed research assumption", "M6 engine semantics",
        "current configuration (search center) distinct from global incumbent"),
    "bo.acceptance_policy": ("Proposed research assumption", "M6 acceptance",
        "improvement-only current-configuration acceptance"),
    "bo.evaluations_per_block_visit": ("Experimental setting", "M6 engine",
        "1 evaluation per block visit (default)"),
    "bo.full_gp_dimension_vs_block_dimension": ("Proposed research assumption", "M6 surrogate",
        "ONE shared full-dimension GP for all blocks"),
    "bo.benchmark_stagnation_lp.reference": ("Derived quantity", "M6 references",
        "analytic LP optimum f* = 9.6 at (1.6, 0, 1.6, 0)"),
    "bo.highdim_benchmarks.origin": ("Proposed research assumption", "M6 benchmarks 4/8/16-D",
        "self-defined separable/coupled/constrained-mixed/stagnation families"),
    "experiment.m6_block_architecture_budget": ("Experimental setting", "M6 experiment",
        "budget 100 total, initial 30, pool 500, seeds 0-9"),
    "optimization.num_initial_observations": ("Experimental setting", "BO initial design size",
        "30 (inherited M5/M6; not proven optimal)"),
    "optimization.evaluation_budget": ("UNRESOLVED by design — PROTOCOL RESOLVED (M8B)", "BO budget",
        "pending the pre-registered COCO-based benchmarking protocol; NOT arbitrarily fixed (never 100 without justification)"),
    "experiment.evaluation_budget_protocol": ("USER-APPROVED methodology (M8B; Hansen et al. COCO)", "evaluation-budget selection",
        "dimension-dependent preliminary benchmarking; budget fixed BEFORE comparative experiments; equivalent budgets across algorithms"),
    "environment.num_targets": ("Experimental setting", "synthetic scenario",
        "number of synthetic targets"),
    "environment.random_seed": ("Experimental setting", "reproducibility",
        "scenario RNG seed"),
    "experiment.repetitions": ("Experimental setting", "experiment design",
        "seeds 0-9 replicates"),
    "resource.time_budget_semantics": ("Proposed research assumption", "budget semantics",
        "'discounted_cumulative' (paper) vs 'hard_per_slot' (proposed, stricter) — NOT equivalent"),
    "experiment.m7_runner_architecture": ("Proposed research assumption", "M7 experiment runner",
        "atomic per-run records, statuses, resume compatibility"),
    "experiment.m7_shared_initialization_policy": ("Proposed research assumption", "comparison fairness",
        "same seed + stored-record verification; M8A adds validated explicit shared designs"),
    "experiment.m7_statistical_conventions": ("Proposed research assumption", "statistical analysis",
        "paired stats, bootstrap (B=10000, seed 2026), Wilcoxon+Holm, tie tol 1e-9"),
    "experiment.m7_threshold_definitions": ("Proposed research assumption", "threshold metrics",
        "gap-closure fractions frozen before comparative experiments"),
    "experiment.m7_runtime_accounting": ("Proposed research assumption", "runtime decomposition",
        "disjoint stage timers + explicit unattributed overhead (M8A: historical nested convention documented)"),
    "experiment.m7_candidate_profiling_baseline": ("Proposed research assumption", "candidate generation",
        "M6 algorithm preserved as versioned baseline"),
    "experiment.m7_validation_matrix": ("Experimental setting", "M7 validation",
        "2 benchmarks x 5 methods x 3 seeds, budget 40"),
    "experiment.m7_milestone_reconciliation": ("Proposed research assumption", "documentation",
        "8-milestone roadmap vs 9-milestone instruction stream"),
    "experiment.m8a_run_count_reconciliation": ("Derived quantity", "M8A documentation",
        "220 archived full-matrix records (the '230' figure was a narrative arithmetic error, corrected)"),
    "experiment.m8a_shared_initial_design_interface": ("Proposed research assumption", "engine + framework",
        "validated immutable initial_design_configs + framework explicit_shared mode (backward compatible)"),
    "comm_scenario.cellular_carrier_ghz": ("Communications-domain parameter (context only)", "NOT part of the radar model",
        "2 GHz cellular carrier of the Benzaghta corridor scenario"),
    "comm_scenario.cellular_bandwidth_mhz": ("Communications-domain parameter (context only)", "NOT part of the radar model",
        "10 MHz cellular bandwidth"),
    "comm_scenario.bs_max_power_dbm": ("Communications-domain parameter (context only; alternative configurations preserved)", "NOT part of the radar model",
        "cellular BS power 46 dBm (Benzaghta) vs 43 dBm (Karimi-2023/2025) — alternative system configurations, all preserved"),
    "comm_scenario.bs_antenna_max_gain_dbi": ("Communications-domain parameter (context only; alternative configurations preserved)", "NOT part of the radar model",
        "cellular BS gain 8 dBi (Benzaghta) vs 14 dBi (Karimi-2023/2025) — alternative system configurations, all preserved"),
    "comm_scenario.bs_hpbw_deg": ("Communications-domain parameter (context only)", "NOT part of the radar model",
        "cellular HPBW 10 deg vertical / 65 deg horizontal (consistent across papers)"),
    "comm_scenario.deployment_geometry": ("Communications-domain parameter (context only)", "may inform future scenario selection",
        "hex ISD 500 m, BS height 25 m, 3 sectors/site, 19 sites / 57 BSs"),
    "comm_scenario.user_distribution": ("Communications-domain parameter (context only)", "may inform future scenario selection",
        "15 GUEs/sector at 1.5 m; 50 UAVs/corridor; 4 corridors at 150/120/120/150 m"),
    "comm_scenario.channel_and_association": ("Communications-domain parameter (context only)", "NOT part of the radar model",
        "RSS association; omni 0 dBi; UMa; Rayleigh/LoS; -174 dBm/Hz + 9 dB NF"),
    "comm_scenario.bo_action_ranges": ("Communications-domain parameter (context only)", "NOT part of the radar model",
        "Benzaghta BO ranges: tilts [-90, 90] deg, powers [6, 46] dBm; theta_0 = 0 deg, p_0 = 46 dBm"),
    "comm_scenario_k23.bs_tx_power_and_gain": ("Communications-domain parameter (context only; alternative configurations preserved)", "NOT part of the radar model",
        "Karimi-2023: 43 dBm, 14 dBi"),
    "comm_scenario_k23.pathloss_model": ("Communications-domain parameter (context only)", "NOT part of the radar model",
        "3GPP UMa pathloss at 2 GHz: a_q 34.02/38.42 dB, exponents 2.2/3.0"),
    "comm_scenario_k23.case_study_geometry": ("Communications-domain parameter (context only)", "may inform future scenario selection",
        "ICC 2023 case-study corridor strips and ground area"),
    "comm_scenario_k25.bs_tx_power_and_gain": ("Communications-domain parameter (context only; consistent with K23, alternative to Benzaghta)", "NOT part of the radar model",
        "Karimi-2025: 43 dBm, 14 dBi"),
    "comm_scenario_k25.case_study_geometry": ("Communications-domain parameter (context only)", "may inform future scenario selection",
        "ICC 2025 3D corridors (105-120 / 135-150 m heights) and Gaussian-mixture GUE density"),
    "comm_scenario_k25.gue_density_mixture": ("Communications-domain parameter (context only; visually verified)", "NOT part of the radar model",
        "GUE Gaussian mixture (Capacity2025 Table I): 4 components, pi=0.35/0.25/0.25/0.15, means [-375,-225]/[150,375]/[375,-375]/[-300,300] m, isotropic Sigma 5/4.2/3.2/3.8 e4 m^2 — verified from a 450-dpi render"),
    "comm_scenario_rawat2026.cellular_scenario": ("Communications-domain parameter (context only; repository owner's paper)", "NOT part of the radar model",
        "Rawat & Bishoyi ANTS 2026 scenario: 3.5 GHz FR1 carrier, 100 MHz BW, 30 kHz SCS; 19 sites ISD 500 m; 14 dBi, 10/65 deg HPBW, 43 dBm; 50 GUEs/BS; 2 corridors 150/120 m with 5/10 UAVs"),
    "comm_scenario_rawat2026.resource_allocation_settings": ("Communications-domain parameter (context only; repository owner's paper)", "NOT part of the radar model",
        "PRB budget 275/BS; D_cell 50 ms (M/G/1); R_min 10 Mbps; water-filling / weighted Talmud rule"),
    "experiment.m8a_r1p_reference_integration": ("Experimental setting (M8A-R1-P; acceptance round updated)", "reference-document integrity",
        "ALL FIVE requested PDFs available and pinned by SHA-256 (final_updated_paper.pdf verified at commit 4603d31; previously unavailable — historical note preserved)"),
    "experiment.m8a_r1_source_verification": ("Documentation", "M8A-R1 Phase A",
        "both source PDFs re-extracted and verified line-by-line (equations, tables, references, DOIs)"),
    "paper_lu_2024.training_weight_set": ("Paper-reported parameter", "CDRL training (not reproduced here)",
        "training weights drawn from {1, 3, 5}; recorded fact, NOT adopted as our default"),
    "paper_lu_2024.testing_weight_rule": ("Paper-reported parameter", "CDRL testing (not reproduced here)",
        "time-varying test weights via Eqs. (31)-(32) from ESTIMATED distances/velocities, cap 10"),
}


# Item-6 resolution-path analysis for the remaining value-None entries (M8B round: the
# hardware/detector/initialization/weights parameters were resolved as approved research
# assumptions or literature-supported candidates; see the CLASSIFICATION rows).
RESOLUTION_PATH: dict[str, dict] = {
    "tracking.reference_snr": {
        "question": "SNR0 (reference linear SNR), Eq. (5)",
        "universal_value": "No — platform/radar/waveform specific.",
        "hardware_dependent": "Yes (emitter and receiver chain).",
        "paper_sufficient": "No — the paper uses SNR0 but reports no value (verified during M2/M3 extraction for the ICC paper; re-verified 2026-11-26 against the authors' extended journal version arXiv 2606.05526, whose Table III also omits SNR0).",
        "derivable": "Not from other paper quantities; SNR0 anchors the absolute noise scale.",
        "additional_reference": "Yes — either the paper's own experimental setup section (re-verify from source PDF) or a calibrated scenario definition.",
        "sensitivity": "Yes — SNR0 linearly scales all measurement variances (inverse-SNR), directly affecting tracking cost magnitude; a log-spaced sweep is appropriate once resolved.",
        "needed_for": "BASELINE REPRODUCTION of the paper's tracking-noise scale (the operational synthetic path can substitute an explicitly synthetic SNR0, clearly labeled).",
    },
    "scanning.peak_transmit_power": {
        "question": "P_t (peak transmit power), Eqs. (16)-(20)",
        "universal_value": "No.",
        "hardware_dependent": "Yes — transmitter specification.",
        "paper_sufficient": "No — Table I lists the symbol without a value (verified during M2 extraction).",
        "derivable": "No.",
        "additional_reference": "Yes — radar hardware datasheet or scenario specification.",
        "sensitivity": "Yes — enters the radar range equation linearly (in power terms); however the ENTIRE physical chain Eqs. (16)-(20) is NOT implemented, so sensitivity analysis is deferred until activation is approved.",
        "needed_for": "FUTURE EXTENSION ONLY (physical scanning model).",
    },
    "scanning.transmit_antenna_gain": {"question": "G_t — hardware-dependent; not in paper (Table I symbol only); not derivable; datasheet required; deferred with the unimplemented Eqs. (16)-(20) chain.", "needed_for": "FUTURE EXTENSION ONLY."},
    "scanning.receive_antenna_gain": {"question": "G_r — hardware-dependent; not in paper; datasheet required; deferred with Eqs. (16)-(20).", "needed_for": "FUTURE EXTENSION ONLY."},
    "scanning.wavelength": {"question": "lambda — hardware/frequency-plan dependent; not in paper; derivable from carrier frequency if a frequency plan is specified; deferred with Eqs. (16)-(20).", "needed_for": "FUTURE EXTENSION ONLY."},
    "scanning.radar_cross_section": {"question": "sigma_RCS — scenario/target dependent (aspect, frequency); not in paper; not derivable; target-definition document required; deferred with Eqs. (16)-(20).", "needed_for": "FUTURE EXTENSION ONLY."},
    "scanning.loss_factor": {"question": "L — hardware dependent (>= 1); not in paper; link-budget analysis required; deferred with Eqs. (16)-(20).", "needed_for": "FUTURE EXTENSION ONLY."},
    "scanning.system_temperature": {"question": "T_sys — hardware dependent; not in paper; receiver specification required; deferred with Eqs. (16)-(20).", "needed_for": "FUTURE EXTENSION ONLY."},
    "scanning.beam_angular_spacing": {"question": "ANGULAR beam spacing in degrees (Eq. (16) divides 360 deg by it) — scan-plan/scenario dependent; not in paper. M8B RESOLVED DISTINCTION: the approved pi*sin(15 deg) value is an ELECTRICAL steering phase (rad), stored separately in scanning.electrical_phase_delay_rad; the angular spacing itself is UNSUPPLIED and stays None (never invented).", "needed_for": "Eq. (16) scanning-time chain (with tau_beam) — still blocked."},
    "scanning.beam_duration_s": {"question": "tau_beam — the time duration of each scanning beam (Eq. (16)); also the integration factor Pt*tau_beam in Eqs. (19)-(20). Table I lists the symbol without a value.", "universal_value": "No.", "hardware_dependent": "Yes — waveform/pulse design.", "paper_sufficient": "No — Table I symbol only.", "derivable": "No.", "additional_reference": "Yes — radar waveform/timing design or scenario definition.", "sensitivity": "Yes — tau_beam scales the echo SNR linearly (Eq. (19)).", "needed_for": "Eq. (16) scanning time and the Eqs. (17)/(19)/(20) echo-power chain — still blocked."},
    "scanning.reference_area": {"question": "S_0 (Eq. (21) normalization) — scenario definition dependent; not in paper (symbol reported, value absent); NOT derivable without a scenario; scenario definition required. Sensitivity: YES and cheap — Gamma is linear in S_det for fixed S_0, so S_0 rescales the scanning term; a normalization study is part of the M8A objective-scaling plan.", "needed_for": "PHYSICAL SCANNING METRIC (the synthetic provider does not use S_0)."},
    "scanning.detection_probability": {"question": "P_d — detector design parameter; no value in EITHER paper version; the authors' extended journal version (arXiv 2606.05526, Sec. III-B) obtains P_d from SNR via Shnidman's equation (Shnidman 2002, IEEE TAES 38(3)) using a precomputed SNR->P_d lookup table (0.01-0.99, step 0.01). Adoption of that detection chain would be a NEW implementation decision requiring separate review; detector model remains NOT implemented.", "needed_for": "FUTURE EXTENSION ONLY."},
    "scanning.false_alarm_probability": {"question": "P_fa — detector design parameter; no value in the ICC paper. CANDIDATE VALUE from the authors' extended journal version (arXiv 2606.05526, Sec. III-D): P_f = 1e-3 (used in ITS simulations; false-alarm measurements assumed uniformly distributed over the area of interest). NOT adopted here; any adoption requires separate review + approval. Detector model remains NOT implemented.", "needed_for": "FUTURE EXTENSION ONLY."},
    "scanning.required_detection_snr": {"question": "SNR_min — detector/waveform dependent; not in paper; detection-curve reference required; deferred (detector model NOT implemented).", "needed_for": "FUTURE EXTENSION ONLY."},
    "tracking.measurement_driven_initial_velocity": {
        "question": "velocity prior mean for measurement-driven initialization",
        "universal_value": "No.",
        "hardware_dependent": "No — scenario dependent.",
        "paper_sufficient": "No — the paper's zero-vector initialization is retained as the diagnostic configuration only (M3 decision); no operational prior is given.",
        "derivable": "RESOLVED (M8B): the finite-difference estimator over valid observations IS the approved methodology (tracking.initialization_methodology) — no prior mean is needed and this field stays None BY DESIGN.",
        "additional_reference": "No external reference required.",
        "sensitivity": "Yes — initialization bias affects transient tracking cost; a small initialization-sensitivity study remains advisable before any paper-style experiment.",
        "needed_for": "Nothing further — superseded by the approved methodology (not a gap).",
    },
    "tracking.measurement_driven_initial_velocity_variance": {
        "question": "velocity prior variance per axis (measurement-driven initialization)",
        "universal_value": "No.",
        "hardware_dependent": "No — scenario/estimator-tuning dependent.",
        "paper_sufficient": "No value in the ICC paper (zero-vector init only, retained as diagnostic). CANDIDATE VALUE from the authors' extended journal version (arXiv 2606.05526, Eq. (14)): P_0 = diag([10000, 10000, 100, 100]) — position variance 1e4 m^2, velocity variance 1e2 m^2/s^2 per axis, described by the authors as 'initialized empirically'. NOT adopted; adoption requires separate review + approval.",
        "derivable": "Partially — could be tied to the first-observation covariance ratio (proposed; requires approval).",
        "additional_reference": "No; per-scenario with sensitivity study.",
        "sensitivity": "Yes — controls estimator transient; include with the initialization study.",
        "needed_for": "OPERATIONAL SYNTHETIC ESTIMATION.",
    },
    "resource.task_utility_weights": {
        "question": "w_n per-task weights of the Eq. (23) tracking aggregate",
        "universal_value": "No.",
        "hardware_dependent": "No — research-preference/scenario dependent.",
        "paper_sufficient": "RESOLVED (M8B): the paper's TRAINING weight set {1, 3, 5} (Section VI) is the approved baseline (resource.task_utility_weight_set); the per-task LIST stays None by design — it is built at scenario composition from the approved set + assignment policy.",
        "derivable": "No (per-task values are scenario-composition products).",
        "additional_reference": "No — the assignment policy is documented (resource.task_utility_assignment_policy: seeded_random_draw_from_set, paper's own training methodology with a fixed recorded seed).",
        "sensitivity": "Yes — weights change the relative importance of tasks in the utility; a weight-sensitivity design remains advisable.",
        "needed_for": "Concrete per-task lists at scenario composition; identical weights under identical comparison conditions (recorded per run).",
    },
    "optimization.evaluation_budget": {
        "question": "total attempted objective evaluations per BO run",
        "universal_value": "No — experiment-design choice.",
        "hardware_dependent": "Only via compute budget (wall-clock), not physically.",
        "paper_sufficient": "N/A — Benzaghta's settings were adopted for the synthetic studies (100/30/500, recorded as benchmark-specific); no application budget exists yet.",
        "derivable": "No — but the SELECTION PROTOCOL is now resolved (M8B): experiment.evaluation_budget_protocol, following the COCO experimental procedure (Hansen et al., arXiv:1603.08776) — dimension-dependent preliminary benchmarking, budget fixed BEFORE comparative experiments, equivalent budgets across algorithms.",
        "additional_reference": "No — set explicitly per experiment by design (UnresolvedParameterError if absent); the final value comes from the pre-registered protocol in an authorized experiment milestone.",
        "sensitivity": "Yes — the M7 sensitivity infrastructure supports budget scenarios; a budget-sensitivity study is planned before any application claim.",
        "needed_for": "EVERY EXPERIMENT (explicit by design; NOT arbitrarily fixed at 100).",
    },
}


#: Terminology (M8B verification audit): the STATUS column distinguishes the
#: kind of resolution instead of a bare RESOLVED/UNRESOLVED flag.
_STATUS_BY_SOURCE = {
    "user_approved": "POPULATED — APPROVED ASSUMPTION (user)",
    "supervisor_approved": "POPULATED — APPROVED ASSUMPTION (supervisor-directed)",
    "paper_lu_2024": "POPULATED — PAPER-REPORTED / PAPER-SOURCED BASELINE",
    "paper_benzaghta_2023": "POPULATED — PAPER-REPORTED",
    "paper_karimi_2023": "POPULATED — PAPER-REPORTED (communications domain)",
    "paper_karimi_2025": "POPULATED — PAPER-REPORTED (communications domain)",
    "paper_rawat_2026": "POPULATED — PAPER-REPORTED (communications domain)",
    "paper_lu_extended_2026": "POPULATED — LITERATURE-SUPPORTED CANDIDATE",
    "paper_schope_2021": "POPULATED — LITERATURE-SUPPORTED CANDIDATE (synthetic normalization)",
    "paper_hansen_coco_2016": "POPULATED — METHODOLOGY RESOLVED (protocol)",
    "standard_constant": "POPULATED — PHYSICAL CONSTANT (SI exact)",
    "derived_quantity": "POPULATED — DERIVED QUANTITY",
    "proposed_assumption": "POPULATED — PROPOSED (methodological choice)",
    "experimental_setting": "POPULATED — EXPERIMENTAL SETTING",
}


def render() -> str:
    reg = json.loads(Path("provenance_register.json").read_text(encoding="utf-8"))
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()[:12]
    lines: list[str] = []
    lines.append("# Parameter Resolution Register (M8A)")
    lines.append("")
    lines.append(f"_Generated from `provenance_register.json` at commit `{commit}` "
                 f"({len(reg['entries'])} entries; {sum(1 for e in reg['entries'] if e['value'] is None)} unresolved). "
                 "This register is the single source of truth for parameter provenance; the JSON "
                 "register is authoritative and this document is its review companion. "
                 "No missing value has been replaced by an arbitrary constant; illustrative "
                 "synthetic values in code are always labeled synthetic._")
    lines.append("")
    lines.append("## 1. Classification and STATUS taxonomy (M8A item 5; terminology per the M8B verification audit, 2026-11-26)")
    lines.append("")
    lines.append("The **Status** column distinguishes the KIND of resolution; it never equates a")
    lines.append("populated value with scientific-model completeness, and NO entry is PHYSICALLY")
    lines.append("VALIDATED (the physical radar model is not activated):")
    lines.append("")
    lines.append("| Status | Meaning |")
    lines.append("|---|---|")
    lines.append("| POPULATED — APPROVED ASSUMPTION (user / supervisor-directed) | Explicitly approved research assumption (instruction record cited per entry); NOT a paper value and NOT physically validated. |")
    lines.append("| POPULATED — PAPER-REPORTED | Value reported in a verified primary source (or the paper-sourced baseline designated by an approval). |")
    lines.append("| POPULATED — LITERATURE-SUPPORTED CANDIDATE | Selected from a cited paper whose PDF is NOT in the workspace (bibliographic identity verified only); explicitly not assumed to transfer or to be calibrated. |")
    lines.append("| POPULATED — METHODOLOGY RESOLVED (protocol) | A methodology/protocol is resolved; the concrete value it produces is pending. |")
    lines.append("| POPULATED — PHYSICAL CONSTANT / DERIVED | SI-exact constant or programmatic derivation from resolved quantities. |")
    lines.append("| POPULATED — PROPOSED / EXPERIMENTAL SETTING | Our methodological choice or experiment-design value; requires review/approval for scientific use. |")
    lines.append("| UNRESOLVED (None) | No approved/sourced value exists; preserved as None, never invented. |")
    lines.append("")
    lines.append("| Class | Meaning (classification column) |")
    lines.append("|---|---|")
    lines.append("| Paper-reported parameter | Value printed in a primary reference (table or prose); reproducible from the source. |")
    lines.append("| Missing paper parameter | Symbol REQUIRED by a paper equation but never assigned a value in the paper. |")
    lines.append("| Universal physical constant | Exact SI-defined constant. |")
    lines.append("| Hardware-dependent parameter | Determined by radar/transmitter/receiver hardware specification. |")
    lines.append("| Scenario-dependent parameter | Determined by the research scenario definition (targets, geometry, scan plan). |")
    lines.append("| Proposed research assumption | Our own methodological/design decision — never attributed to a paper. |")
    lines.append("| Experimental setting | Explicit experiment-design value (inherited settings are labeled as such, not proven optimal). |")
    lines.append("| Derived quantity | Computed from other independently known quantities (e.g. analytic references). |")
    lines.append("")
    lines.append("## 2. Full inventory (all entries)")
    lines.append("")
    lines.append("Columns: entry (dotted config path), symbol/meaning, unit, source class, "
                 "current value, status, affected model components, M8A classification.")
    lines.append("")
    lines.append("| Entry | Symbol / meaning | Unit | Source | Current value | Status | Affected components | M8A classification |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for e in reg["entries"]:
        name = e["name"]
        classification, components, meaning = CLASSIFICATION.get(
            name, ("Proposed research assumption", "(see entry rationale)", "(see entry rationale)"))
        value = e["value"]
        if isinstance(value, dict):
            value_str = "`" + json.dumps(value) + "`"
        elif isinstance(value, list):
            value_str = "`" + json.dumps(value) + "`"
        else:
            value_str = "`" + str(value) + "`"
        # Terminology (M8B verification audit, 2026-11-26): distinguish the KIND
        # of resolution — populated-with-value is NOT equated with scientific
        # completeness, and no entry is PHYSICALLY VALIDATED (the physical model
        # is not activated).
        if value is None:
            status = "UNRESOLVED (None)"
        else:
            status = _STATUS_BY_SOURCE.get(e.get("source"), "POPULATED (see source column)")
        unit = e.get("unit") or "—"
        source = e["source"]
        meaning_esc = meaning.replace("|", "/")
        comp_esc = components.replace("|", "/")
        lines.append(f"| `{name}` | {meaning_esc} | {unit} | {source} | {value_str} | {status} | {comp_esc} | {classification} |")
    lines.append("")
    lines.append("## 3. Unresolved parameters — resolution-path analysis (M8A item 6)")
    lines.append("")
    unresolved = [e for e in reg["entries"] if e["value"] is None]
    for e in unresolved:
        name = e["name"]
        path = RESOLUTION_PATH.get(name, {})
        lines.append(f"### `{name}`")
        lines.append("")
        lines.append(f"- **Meaning/unit:** {CLASSIFICATION[name][2]} [{e.get('unit') or 'dimensionless'}]")
        lines.append(f"- **Paper reference:** {e.get('reference') or 'none'}")
        lines.append(f"- **Universal value exists:** {path.get('universal_value', 'see below')}")
        lines.append(f"- **Hardware dependent:** {path.get('hardware_dependent', 'see below')}")
        lines.append(f"- **Paper provides sufficient information:** {path.get('paper_sufficient', 'No (see below)')}")
        lines.append(f"- **Derivable from known quantities:** {path.get('derivable', 'No')}")
        lines.append(f"- **Additional reference / calibration required:** {path.get('additional_reference', 'see below')}")
        lines.append(f"- **Sensitivity analysis appropriate:** {path.get('sensitivity', 'Yes — after resolution')}")
        lines.append(f"- **Needed for:** {path.get('needed_for', 'see below')}")
        lines.append("")
    lines.append("## 4. Baseline reproduction vs future extensions (M8A item 5)")
    lines.append("")
    lines.append("**Required for baseline reproduction of Lu et al.:** the Table II parameters "
                 "(all RESOLVED paper-reported) plus `tracking.reference_snr` (MISSING paper "
                 "parameter — the only gap in the tracking chain) and, if the paper's per-task "
                 "weights exist, `resource.task_utility_weights` (re-verification from the source "
                 "PDF required). The physical scanning chain (Eqs. (16)-(20)) is NOT required for "
                 "the tracking/utility baseline because it is not implemented; `scanning.reference_area` "
                 "is required only when a physical Eq. (21) normalization is activated.")
    lines.append("")
    lines.append("**Required only for future extensions:** the unresolved `scanning.*` "
                 "parameters of the unimplemented radar-range/detector chain (M8A-R1-P update: "
                 "lambda is now DERIVED from the user-approved 3.5 GHz carrier and T_sys is "
                 "USER-APPROVED at 273 K, sigma_RCS is PARTIALLY resolved by the approved "
                 "[0.004, 0.007] m^2 interval) — remaining: 4 hardware symbols of ICC Table I "
                 "(P_t, G_t, G_r, L), the beam angular spacing phi (Eq. (16)), the reference area "
                 "S_0 (Eq. (21)), the detection triple P_d / P_f / SNR_min (Sec. III-B, Shnidman), "
                 "and the operational single-value RCS within the approved interval — plus any "
                 "proposed corridor-specific scanning metric parameters (none defined yet). The "
                 "universal constants (k_B, c) are resolved and the per-target ranges R_t/R_r are "
                 "problem inputs, not configuration parameters (M8A-R1 count correction).")
    lines.append("")
    lines.append("## 5. Extended-version cross-reference (added 2026-11-26)")
    lines.append("")
    lines.append("The authors of [Lu2024] have an extended journal version on arXiv "
                 "(arXiv 2606.05526, 'Constrained Deep Reinforcement Learning for Cognitive Radar "
                 "Resource Management', submitted 2026-06-04; fetched 2026-11-26). It confirms the "
                 "ICC paper's model equations (motion (2)-(3), measurement (5)-(8), EKF (9)-(13), "
                 "utility structure) and adds track-initiation content. It differs from the ICC "
                 "paper in ways that matter for parameter provenance:")
    lines.append("")
    lines.append("| Quantity | ICC 2024 (reproduced here) | Extended arXiv version |")
    lines.append("|---|---|---|")
    lines.append("| sigma^2_{r,0} | 100 m^2 | 16 m^2 |")
    lines.append("| sigma^2_{theta,0} | 4e-4 rad^2 | 1e-6 rad^2 |")
    lines.append("| sigma^2_w (maneuverability) | 25 (m/s^2)^2 | 16 m^2/s^4 |")
    lines.append("| beta | 1e6 | 3e4 |")
    lines.append("| Theta_max | 1 | 0.9 |")
    lines.append("| Scanning metric | Gamma = S_det/S_0 (Eq. (21)); U = -Sum w c + beta*Gamma | N_miss (undetected-target count); U = -Sum w c - beta*N_miss (Eq. (19)) |")
    lines.append("| Scanning physics | Eqs. (16)-(20) symbols, no values | Eq. (18) radar range equation, same symbols, no values; Shnidman SNR->P_d lookup |")
    lines.append("| EKF initialization | zero vector | measurement-driven, empirical P_0 = diag([1e4, 1e4, 1e2, 1e2]) (Eq. (14)) |")
    lines.append("| SNR0 | absent | absent (Table III omits it) |")
    lines.append("| Solver | DQN (discrete actions) | DDPG (continuous actions) |")
    lines.append("| Dwell actions | discrete {0.1, ..., 1.0} s (ICC Section V, Subsection A, item 2) 'Action', PDF p. 4) | continuous tau in [0, T_0] |")
    lines.append("| Dual-variable step size alpha | 15000 (Table II) | 5000 (Table III) |")
    lines.append("| Benchmarks | Equal Allocation + Random Allocation (Fig. 5) | EA + DA + OA |")
    lines.append("| Training weights | drawn from {1, 3, 5} (Sec. VI) | (case-based, Sec. VII) |")
    lines.append("| Testing weights | time-varying rules Eqs. (31)-(32), cap 10 | case II position/direction weights |")
    lines.append("| Noise Eq. (6) | sigma^2 = sigma^2_0 / SNR (stacked fraction, DIVISION — M8A-R1 final pass: the earlier 'printed as multiplication' claim was a text-extraction artifact; visual 300-dpi inspection) | sigma^2 = sigma^2_0 / SNR (division) — NO discrepancy |")
    lines.append("")
    lines.append("Benzaghta version note (M8A-R1, verified against the GLOBECOM PDF): the "
                 "GLOBECOM paper optimizes antenna TILTS + TRANSMIT POWERS with a mean-SINR-mix "
                 "objective (lambda) on STOCHASTIC system-level simulations (noisy f-tilde; GP "
                 "with sigma^2*I noise), while the extended journal version optimizes tilts + "
                 "HPBW on deterministic extraction. Matern-5/2, xi = 0.01, N_c = 500 (10 batches "
                 "x 50), BoTorch and max-a-posteriori hyperparameter fitting are verified in the "
                 "GLOBECOM paper itself; block-wise BS-by-BS 2-D subproblems are the paper's own "
                 "structure (one BS at a time, others fixed at their previous values).")
    lines.append("")
    lines.append("Implications: (a) 'paper-reported' parameter values are VERSION-DEPENDENT — "
                 "this repository reproduces the ICC 2024 values and does not switch; (b) SNR0 "
                 "remains missing in both versions, so `tracking.reference_snr` stays unresolved; "
                 "(c) the extended version's P_f = 1e-3 and P_0 diag values are recorded as "
                 "CANDIDATE values in the resolution paths above, requiring separate review and "
                 "approval before any adoption; (d) the extended version's N_miss metric is a "
                 "DIFFERENT scanning metric from the ICC Gamma — our Eq. (21)/(23) reproduction is "
                 "ICC-faithful, and the difference is documented, not silently reconciled.")
    lines.append("")
    lines.append("## 6. Parameters requiring USER APPROVAL before resolution (M8A deliverable)")
    lines.append("")
    lines.append("Resolving any of these requires an explicit human decision (value + source + "
                 "approval recorded in the register). None is resolved by this milestone:")
    lines.append("")
    lines.append("0. RESOLVED BY USER APPROVAL (M8A-R1-P, 2026-11-26): `scanning.carrier_frequency_hz` = 3.5 GHz, "
                 "`scanning.radar_cross_section_bounds_m2` = [0.004, 0.007] m^2, `scanning.system_temperature` = 273 K; "
                 "`scanning.wavelength` resolved by DERIVATION (c/f). The operational single-value RCS remains open "
                 "(partially resolved) — an explicit value/distribution decision still requires approval.")
    lines.append("1. `tracking.reference_snr` — supply SNR0 (paper re-verification or an explicitly synthetic scenario value).")
    lines.append("2. `resource.task_utility_weights` — confirm whether the paper reports per-task values; otherwise approve the uniform default as the labeled research assumption.")
    lines.append("3. `tracking.measurement_driven_initial_velocity` + `..._variance` — approve per-scenario synthetic values (or the proposed first-two-observations estimator) for operational synthetic runs.")
    lines.append("4. The remaining unresolved `scanning.*` parameters (4 Table-I hardware symbols P_t/G_t/G_r/L + beam spacing + S_0 + P_d/P_f/SNR_min + the operational RCS value/distribution) — required only if the physical Eqs. (16)-(20) chain is ever approved for implementation (currently out of scope).")
    lines.append("5. `optimization.evaluation_budget` — set per experiment (by design unresolved in the register).")
    lines.append("")
    lines.append("## 7. Policy reminders (unchanged by M8A)")
    lines.append("")
    lines.append("- Missing paper values stay `None` in the register; code paths that need them raise `UnresolvedParameterError`.")
    lines.append("- Illustrative/synthetic values in code are always labeled synthetic and never enter the register as paper values.")
    lines.append("- Unvalidated physical configurations are not activated.")
    lines.append("- Any proposed numerical selection requires separate review and approval (M8A item 6).")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    out = Path("docs/PARAMETER_RESOLUTION_REGISTER.md")
    out.parent.mkdir(exist_ok=True)
    out.write_text(render(), encoding="utf-8")
    print(f"written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
