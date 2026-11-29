"""M8D corridor integration entry point: python -m radar_bo.applications.corridor.

See radar_bo.applications.corridor.simulation for the stage implementations
and the full argument reference. The same stages are importable and
independently testable (run_scenario_stage / run_estimation_stage /
run_optimization_stage / main).
"""

from radar_bo.applications.corridor.simulation import main

if __name__ == "__main__":
    raise SystemExit(main())
