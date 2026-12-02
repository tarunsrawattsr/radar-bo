"""Regression tests for central configuration and runtime construction."""
import unittest
from dataclasses import replace
import numpy as np
from config import (SimulationConfig, CorridorConfig, TrafficConfig,
                    ScheduledUAVConfig, EKFConfig, SchedulingConfig,
                    RadarConfig, ObjectiveConfig, OptimizerConfig, dbm_to_watts)


def example(**kwargs):
    base = dict(duration=10., traffic=TrafficConfig('scheduled', arrival_times=(0., 3., 5.)),
                objective=ObjectiveConfig(energy_max=1.),
                optimizer=OptimizerConfig(initial_samples=2, bo_evaluations=3,
                                          candidate_pool=24, max_iterations=1, seed=None))
    return SimulationConfig(**(base | kwargs))


class ConfigTests(unittest.TestCase):
    def test_defaults_and_shared_interval(self):
        c = example()
        r = c.build()
        self.assertEqual(c.n_steps, 4)
        self.assertEqual(r.traffic.dt, c.dt)
        self.assertIs(r.scanner.radar, r.radar)
        self.assertIs(r.radar.corridor, r.traffic.corridor)
        self.assertEqual(r.scanner.beam_count, 11)
        self.assertAlmostEqual(r.scanner.required_snr, 20.519618, places=5)
        self.assertEqual(c.radar.snr0, 3.5)
        self.assertAlmostEqual(c.radar.p_min, dbm_to_watts(6))
        self.assertAlmostEqual(c.radar.p_max, dbm_to_watts(46))
        self.assertAlmostEqual(c.radar.p0, dbm_to_watts(23))
        self.assertEqual(r.scheduler.strategy, 'age_aware_weighted')
        self.assertEqual(c.scanning.beam_spacing_deg, 5.)
        self.assertEqual(c.uca_phase_angle_deg, 30.)

    def test_shared_dt_override(self):
        c = example(radar=RadarConfig(T0=2.))
        r = c.build()
        self.assertEqual(c.n_steps, 5)
        self.assertEqual(r.traffic.dt, 2.)
        self.assertEqual(r.radar.config.T0, 2.)

    def test_invalid_inputs(self):
        for kwargs in [dict(duration=3.), dict(duration=0), dict(seed=-1),
                       dict(objective=ObjectiveConfig(energy_max=.001)),
                       dict(objective=ObjectiveConfig(energy_max=1., scan_time_min=3.)),
                       dict(objective=ObjectiveConfig(energy_max=1., scan_power_max=100.))]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                example(**kwargs)
        with self.assertRaises(ValueError): TrafficConfig('poisson')
        with self.assertRaises(ValueError): TrafficConfig('scheduled', arrival_rate=.1, arrival_times=(0.,))
        with self.assertRaises(ValueError): EKFConfig(velocity_std=0)
        with self.assertRaises(ValueError): SchedulingConfig(strategy='unknown')
        with self.assertRaises(ValueError):
            example(traffic=TrafficConfig('scheduled', scheduled_uavs=(ScheduledUAVConfig('a', (0,0,1,0)),)))

    def test_scheduled_traffic_and_custom_uavs(self):
        c = example(traffic=TrafficConfig('scheduled', scheduled_uavs=(ScheduledUAVConfig('a', (100,220,12,0)),)))
        r = c.build()
        self.assertIn('a', r.traffic.active)
        r.traffic.step()
        np.testing.assert_allclose(r.traffic.active['a'].state, [130,220,12,0])
        np.testing.assert_allclose(c.build().traffic.active['a'].state, [100,220,12,0])
        r = example().build()
        self.assertEqual(r.traffic.total_arrivals, 1)
        r.traffic.step(); r.traffic.step()
        self.assertEqual(r.traffic.total_arrivals, 3)

    def test_poisson_reproducibility_and_isolation(self):
        c = example(traffic=TrafficConfig('poisson', arrival_rate=1.))
        a,b = c.build(), c.build()
        self.assertEqual(a.seeds,b.seeds)
        self.assertEqual(len(set(vars(a.seeds).values())),4)
        for _ in range(4):
            a.radar.measure([300,220,12,0],.5,c.radar.p0)
            a.traffic.step(); b.traffic.step()
        self.assertGreater(a.traffic.total_arrivals,0)
        self.assertEqual(a.traffic.total_arrivals,b.traffic.total_arrivals)
        for uid in a.traffic.active:
            np.testing.assert_array_equal(a.traffic.active[uid].state,b.traffic.active[uid].state)
        self.assertIsNot(a.traffic,b.traffic)

    def test_seed_override_and_replay(self):
        c = example(seed=None)
        a = c.build(); b = c.build(seeds=a.seeds)
        np.testing.assert_array_equal(a.radar.measure([300,220,12,0],.5,c.radar.p0),
                                      b.radar.measure([300,220,12,0],.5,c.radar.p0))
        explicit = replace(c, optimizer=replace(c.optimizer, seed=123)).build()
        self.assertEqual(explicit.seeds.optimizer,123)
        self.assertEqual(explicit.optimizer.config.seed,123)

    def test_end_to_end_both_schedulers(self):
        for strategy in ('priority_based','age_aware_weighted'):
            with self.subTest(strategy=strategy):
                c = example(scheduling=SchedulingConfig(strategy, priority_weights=((1,3.),)),
                            ekf=EKFConfig(q=.01, initial_velocity=(12.,0.), velocity_std=2.))
                r = c.build()
                ds = r.scanner.scan(r.traffic.active, set(), c.dt, c.radar.p0)
                self.assertEqual(len(ds),1)
                tracks = {d.uav_id:r.scanner.initialize_track(d, **c.ekf.track_kwargs()) for d in ds}
                r.traffic.step()
                for f in tracks.values():
                    f.predict(); self.assertEqual(f.q,.01); self.assertEqual(f.dt,c.dt)
                obj = r.scheduler.plan(r.scanner, tracks, c.objective, c.scheduling.weights_for(tracks))
                res = r.optimizer.optimize(obj)
                self.assertTrue(res.result.constraints.feasible)
                a = res.allocation
                for uid,t,p in zip(obj.track_ids,a.tracking_dwells,a.tracking_powers):
                    tracks[uid].update(r.radar.measure(r.traffic.active[uid].state,t,p),t,p)
                for uid in obj.deferred_track_ids: tracks[uid].skip_update()
                r.scheduler.complete(obj)
                self.assertEqual(r.scheduler.wait_slots,{1:0})


if __name__ == '__main__':
    unittest.main()
