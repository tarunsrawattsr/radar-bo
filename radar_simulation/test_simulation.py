"""End-to-end tests for the civilian UAV corridor simulation."""
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
import numpy as np
from config import (SimulationConfig, TrafficConfig, ScheduledUAVConfig,
                    ObjectiveConfig, OptimizerConfig, SchedulingConfig, EKFConfig)
from simulation import Simulation, run_simulation


def scenario(**kwargs):
    params=dict(duration=10., traffic=TrafficConfig('scheduled',arrival_times=(0.,3.,5.)),
        objective=ObjectiveConfig(energy_max=1.,scan_time_min=.5),
        ekf=EKFConfig(q=.1,initial_velocity=(12.5,0.)),
        optimizer=OptimizerConfig(initial_samples=1,bo_evaluations=3,candidate_pool=24,max_iterations=1,seed=None))
    return SimulationConfig(**(params|kwargs))


class SimulationTests(unittest.TestCase):
    def verify_invariants(self,result):
        c=result.config
        rows={}
        for row in result.uav_records: rows.setdefault(row.slot,[]).append(row)
        for step in result.steps:
            rs=rows.get(step.slot,[])
            self.assertEqual(len(rs),step.active_count)
            self.assertEqual(step.tracked_count+step.undetected_count,step.active_count)
            self.assertAlmostEqual(step.scan_time+step.tracking_time,c.dt)
            self.assertLessEqual(step.total_energy,c.objective.energy_max+1e-10)
            self.assertGreaterEqual(step.scan_time,c.objective.scan_time_min-1e-10)
            self.assertTrue(0<=step.coverage<=1)
            self.assertEqual({r.uav_id for r in rs if r.status=='selected'},set(step.selected_ids))
            self.assertEqual({r.uav_id for r in rs if r.status=='deferred'},set(step.deferred_ids))
            self.assertEqual({r.uav_id for r in rs if r.status=='discovered'},set(step.detected_ids))
            self.assertAlmostEqual(step.tracking_cost,sum(r.weight*r.posterior_cost for r in rs if r.status in ('selected','deferred')))
            self.assertAlmostEqual(step.utility,c.objective.beta*step.coverage-step.tracking_cost)
            self.assertAlmostEqual(step.tracking_energy,sum(r.energy for r in rs))
            for r in rs:
                if r.status=='deferred':
                    self.assertEqual(r.dwell_time,0); self.assertEqual(r.power,0)
                    self.assertEqual(r.prior_cost,r.posterior_cost); self.assertIsNone(r.measurement)
                if r.status=='undetected': self.assertIsNone(r.estimated_state)
                if r.status=='discovered': self.assertIsNone(r.prior_cost); self.assertEqual(r.dwell_time,0)
                if r.covariance is not None: self.assertGreaterEqual(np.linalg.eigvalsh(r.covariance).min(),-1e-8)

    def test_scheduled_timestamps_and_initialization(self):
        sim=Simulation(scenario()); first=sim.step()
        self.assertEqual(first.time,2.5); self.assertEqual(first.arrived_ids,(1,))
        self.assertEqual(first.detected_ids,(1,)); self.assertEqual(first.selected_ids,())
        self.assertEqual(len(sim.result().steps),1)
        result=sim.run(); self.verify_invariants(result)
        self.assertEqual(result.steps[1].selected_ids,(1,))
        self.assertEqual(result.steps[1].detected_ids,(2,3))
        self.assertEqual([r.detection_delay for r in result.lifecycles],[2.5,2.,0.])
        self.assertTrue(sim.finished); self.assertTrue(all(not e.awaiting_update for e in sim.tracks.values()))
        with self.assertRaises(StopIteration): sim.step()

    def test_poisson_and_replay(self):
        c=scenario(traffic=TrafficConfig('poisson',arrival_rate=.6))
        a=run_simulation(c); b=run_simulation(c,seeds=a.seeds)
        self.assertGreater(len(a.lifecycles),0); self.verify_invariants(a)
        self.assertEqual(a.lifecycles,b.lifecycles); self.assertEqual(a.uav_records,b.uav_records)
        for x,y in zip(a.steps,b.steps):
            self.assertEqual(x.allocation,y.allocation); self.assertEqual(x.history,y.history)
        # Optimization RNG settings do not change the environment's trajectories.
        d=run_simulation(replace(c,optimizer=replace(c.optimizer,seed=123)),warm_start=False)
        self.assertEqual([(r.slot,r.uav_id,r.true_state) for r in a.uav_records],[(r.slot,r.uav_id,r.true_state) for r in d.uav_records])

    def test_overload_both_policies(self):
        # Cap to one tracking task, independent of power budget.
        cfg=scenario(traffic=TrafficConfig('scheduled',arrival_times=(0.,0.,0.)),
                     objective=ObjectiveConfig(energy_max=1.,theta_max=.04))
        for policy in ('priority_based','age_aware_weighted'):
            with self.subTest(policy=policy):
                c=replace(cfg,scheduling=SchedulingConfig(strategy=policy,priority_weights=((1,10.),(2,2.))))
                result=run_simulation(c); self.verify_invariants(result)
                self.assertEqual(result.steps[0].detected_ids,(1,2,3))
                self.assertEqual(result.steps[1].selected_ids,(1,))
                self.assertEqual(len(result.steps[1].deferred_ids),2)
                selected=[s.selected_ids[0] for s in result.steps[1:]]
                self.assertEqual(set(selected),{1} if policy=='priority_based' else {1,2,3})

    def test_departures_and_undetected(self):
        c=scenario(traffic=TrafficConfig('scheduled',scheduled_uavs=(
            ScheduledUAVConfig('exit',(890,220,10,0),0.),
            ScheduledUAVConfig('seen',(840,220,10,0),0.),)))
        result=run_simulation(c); self.verify_invariants(result)
        self.assertEqual(result.steps[0].departed_ids,('exit',))
        self.assertEqual(result.steps[2].departed_ids,('seen',))
        self.assertEqual(result.steps[2].selected_ids,())
        self.assertEqual(result.summary()['departed_undetected'],1)
        self.assertEqual(result.summary()['total_departed'],2)

    def test_zero_tracks_and_zero_tracking_capacity(self):
        a=run_simulation(scenario(traffic=TrafficConfig('poisson',arrival_rate=0.)))
        self.verify_invariants(a); self.assertIsNone(a.summary()['position_rmse'])
        self.assertIsNone(a.summary()['detection_fraction'])
        b=run_simulation(scenario(objective=ObjectiveConfig(energy_max=1.,theta_max=0.)))
        self.verify_invariants(b); self.assertTrue(all(not s.selected_ids for s in b.steps))
        self.assertGreater(b.summary()['total_deferred'],0)

    def test_warm_start_and_exports(self):
        result=run_simulation(scenario()); self.verify_invariants(result)
        self.assertFalse(result.steps[0].warm_started)
        self.assertTrue(any(s.warm_started for s in result.steps[1:]))
        cold=run_simulation(scenario(),warm_start=False)
        self.assertTrue(all(not s.warm_started for s in cold.steps))
        errors=[r.position_error for r in result.uav_records if r.position_error is not None]
        self.assertAlmostEqual(result.summary()['position_rmse'],np.sqrt(np.mean(np.square(errors))))
        with tempfile.TemporaryDirectory() as d:
            result.export(d); payload=json.loads((Path(d)/'run.json').read_text())
            self.assertEqual(payload['summary']['total_arrivals'],3)
            for name in ('steps','uav_records','lifecycles'): self.assertTrue((Path(d)/(name+'.csv')).is_file())


if __name__=='__main__': unittest.main()
