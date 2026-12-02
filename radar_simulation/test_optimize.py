"""Regression tests for optimize.py; run python -m unittest -v test_optimize."""
import unittest
from copy import deepcopy
import numpy as np
from corridor import Corridor
from radar import Radar,RadarConfig
from scanning import Scanner,ScanningConfig
from ekf import EKF
from objective import Objective, ObjectiveConfig, TrackingScheduler, Allocation, InfeasibleAllocationError
from optimize import OptimizerConfig, optimize, expected_improvement

class OptimizerTests(unittest.TestCase):
    def setUp(self):
        self.radar=Radar(Corridor([(100,900),(200,240)]),RadarConfig(),seed=42)
        self.scanner=Scanner(self.radar,ScanningConfig(),seed=42)
        self.c=OptimizerConfig(initial_samples=3,bo_evaluations=6,candidate_pool=40,max_iterations=2,seed=18)
    def tracks(self,n):
        tracks={i:EKF(self.radar,[250+10*i,220,12,0],np.diag([25.,25.,4.,4.])) for i in range(n)}
        for t in tracks.values(): t.predict()
        return tracks
    def validate(self,obj,r):
        self.assertEqual(r.track_ids,obj.track_ids)
        self.assertEqual(r.deferred_track_ids,obj.deferred_track_ids)
        self.assertLessEqual(r.evaluations,1+2*self.c.bo_evaluations*self.c.max_iterations)
        u=[h.result.utility for h in r.history]
        self.assertTrue(np.all(np.diff(u)>=-1e-9))
        for h in r.history:
            a=h.allocation
            self.assertTrue(obj.is_feasible(a.tracking_dwells,a.tracking_powers,a.scan_power))
        for prev,cur in zip(r.history,r.history[1:]):
            if cur.block=='dwell':
                self.assertEqual(prev.allocation.tracking_powers,cur.allocation.tracking_powers)
                self.assertEqual(prev.allocation.scan_power,cur.allocation.scan_power)
            else:
                self.assertEqual(prev.allocation.tracking_dwells,cur.allocation.tracking_dwells)
        self.assertEqual(r.utility,r.history[-1].result.utility)
    def test_two_tracks_and_seed(self):
        tracks=self.tracks(2); obj=Objective(self.scanner,tracks,ObjectiveConfig(energy_max=1.))
        states=[(t.state,t.covariance) for t in tracks.values()]
        radar_rng=deepcopy(self.radar.rng.bit_generator.state)
        scan_rng=deepcopy(self.scanner.measurement_rng.bit_generator.state)
        r=optimize(obj,self.c); self.validate(obj,r)
        other=optimize(obj,self.c)
        self.assertEqual(r.allocation,other.allocation)
        self.assertEqual(r.utility,other.utility)
        self.assertEqual(radar_rng,self.radar.rng.bit_generator.state)
        self.assertEqual(scan_rng,self.scanner.measurement_rng.bit_generator.state)
        for t,(x,p) in zip(tracks.values(),states):
            np.testing.assert_array_equal(t.state,x); np.testing.assert_array_equal(t.covariance,p)
            self.assertTrue(t.awaiting_update)
    def test_zero_tracks(self):
        obj=Objective(self.scanner,{},ObjectiveConfig(energy_max=.02))
        r=optimize(obj,self.c); self.validate(obj,r)
        self.assertEqual(r.allocation.tracking_dwells,())
        self.assertEqual(r.result.constraints.scan_time,2.5)
    def test_overload_both_policies(self):
        for policy in TrackingScheduler.STRATEGIES:
            tracks=self.tracks(5)
            scheduler=TrackingScheduler(strategy=policy)
            obj=scheduler.plan(self.scanner,tracks,ObjectiveConfig(energy_max=.1,theta_max=.12),weights={i:i+1 for i in tracks})
            r=optimize(obj,self.c); self.validate(obj,r)
            self.assertEqual(len(r.track_ids),3)
            self.assertEqual(set(r.result.tracking_costs),set(tracks))
            self.assertEqual(scheduler.wait_slots,{})
            for t in tracks.values(): t.skip_update()
            scheduler.complete(obj)
            self.assertEqual(sum(scheduler.wait_slots.values()),2)
    def test_minimum_energy_only(self):
        obj=Objective(self.scanner,self.tracks(2),ObjectiveConfig(energy_max=self.radar.config.p_min*2.5))
        r=optimize(obj,self.c); self.validate(obj,r)
        self.assertAlmostEqual(r.result.constraints.total_energy,obj.config.energy_max,places=12)
    def test_fixed_bounds(self):
        obj=Objective(self.scanner,self.tracks(2),ObjectiveConfig(energy_max=.2,tau_min=.1,tau_max=.1,scan_power_min=.02,scan_power_max=.02))
        r=optimize(obj,self.c); self.validate(obj,r)
        self.assertEqual(r.allocation.tracking_dwells,(.1,.1))
        self.assertEqual(r.allocation.scan_power,.02)
    def test_warm_start(self):
        obj=Objective(self.scanner,self.tracks(1),ObjectiveConfig(energy_max=.1))
        a=obj.minimum_energy_allocation()
        r=optimize(obj,self.c,initial=a); self.validate(obj,r)
        self.assertEqual(r.history[0].allocation,a)
        with self.assertRaises(InfeasibleAllocationError):
            optimize(obj,self.c,initial=Allocation((.5,),(39.,),39.))
    def test_ei_and_validation(self):
        np.testing.assert_allclose(expected_improvement([2.,0.,0.],[0.,0.,1.],1.,0.),[1.,0.,.0833154705876863])
        with self.assertRaises(ValueError): OptimizerConfig(initial_samples=5,bo_evaluations=4)

if __name__=='__main__': unittest.main()
