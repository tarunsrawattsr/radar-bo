"""Regression tests for the overload scheduler and original objective."""
import unittest
import numpy as np
from corridor import Corridor
from radar import Radar, RadarConfig
from scanning import Scanner, ScanningConfig
from ekf import EKF
from objective import Objective, ObjectiveConfig, TrackingScheduler


class SchedulingTests(unittest.TestCase):
    def setUp(self):
        self.radar = Radar(Corridor([(100, 900), (200, 240)]), RadarConfig(), seed=42)
        self.scanner = Scanner(self.radar, ScanningConfig(), seed=42)

    def tracks(self, n):
        return {i: EKF(self.radar, [300 + i, 220, 10, 0], np.eye(4) * (1+i))
                for i in range(n)}

    def predict(self, tracks):
        for track in tracks.values():
            track.predict()

    def close(self, scheduler, objective, tracks):
        a = objective.minimum_energy_allocation()
        for uid, tau, p in zip(objective.track_ids, a.tracking_dwells, a.tracking_powers):
            track = tracks[uid]
            # Ideal observation at predicted state for this unit test only.
            track.update(self.radar.h(track.state), tau, p)
        for uid in objective.deferred_track_ids:
            tracks[uid].skip_update()
        scheduler.complete(objective)

    def test_capacity_and_rotation(self):
        config = ObjectiveConfig(energy_max=1, scan_time_min=.5)
        scheduler = TrackingScheduler()
        tracks = self.tracks(30)
        self.assertEqual(scheduler.capacity(self.scanner, config), 20)
        self.predict(tracks)
        objective = scheduler.plan(self.scanner, tracks, config)
        self.assertEqual(len(objective.track_ids), 20)
        self.assertEqual(len(objective.deferred_track_ids), 10)
        self.assertEqual(objective.dimension, 41)
        deferred = set(objective.deferred_track_ids)
        a = objective.minimum_energy_allocation()
        result = objective.evaluate(a.tracking_dwells, a.tracking_powers, a.scan_power)
        self.assertTrue(result.constraints.feasible)
        self.assertEqual(set(result.tracking_costs), set(tracks))
        for uid in deferred:
            self.assertAlmostEqual(result.tracking_costs[uid], tracks[uid].tracking_cost())
        self.assertAlmostEqual(result.tracking_cost, sum(result.tracking_costs.values()))
        self.assertEqual(scheduler.wait_slots, {})
        self.close(scheduler, objective, tracks)
        self.assertTrue(all(scheduler.wait_slots[uid] == 1 for uid in deferred))
        self.predict(tracks)
        objective2 = scheduler.plan(self.scanner, tracks, config)
        self.assertTrue(deferred.issubset(objective2.track_ids))
        self.close(scheduler, objective2, tracks)

    def test_no_overload_matches_original(self):
        tracks = self.tracks(2)
        self.predict(tracks)
        cfg = ObjectiveConfig(energy_max=1)
        old = Objective(self.scanner, tracks, cfg)
        new = TrackingScheduler().plan(self.scanner, tracks, cfg)
        p = self.radar.config.p0
        self.assertEqual(old.utility([.5,.5],[p,p],p), new.utility([.5,.5],[p,p],p))
        self.assertEqual(new.deferred_track_ids, ())

    def test_zero_capacity_and_impossible_energy(self):
        tracks = self.tracks(2)
        self.predict(tracks)
        scheduler = TrackingScheduler()
        config = ObjectiveConfig(energy_max=1, scan_time_min=2.5)
        obj = scheduler.plan(self.scanner, tracks, config)
        self.assertEqual(obj.dimension, 1)
        self.assertEqual(obj.deferred_track_ids, (0,1))
        self.close(scheduler, obj, tracks)
        with self.assertRaises(ValueError):
            scheduler.capacity(self.scanner, ObjectiveConfig(energy_max=.001))

    def test_pending_and_departed(self):
        tracks = self.tracks(3)
        scheduler = TrackingScheduler()
        config = ObjectiveConfig(energy_max=1, theta_max=.04)
        self.predict(tracks)
        obj = scheduler.plan(self.scanner, tracks, config)
        self.assertEqual(obj.track_ids, (2,))
        with self.assertRaises(RuntimeError):
            scheduler.complete(obj)
        with self.assertRaises(RuntimeError):
            scheduler.plan(self.scanner, tracks, config)
        self.close(scheduler, obj, tracks)
        del tracks[0]
        self.predict(tracks)
        obj = scheduler.plan(self.scanner, tracks, config)
        self.assertEqual(obj.track_ids, (1,))
        self.close(scheduler, obj, tracks)
        self.assertNotIn(0, scheduler.wait_slots)

    def test_high_scan_min_and_frozen_costs(self):
        cfg = ObjectiveConfig(energy_max=.1, scan_time_min=.5, scan_power_min=.1)
        # High scanning minimum can make a small track population infeasible;
        # with enough tracking time at low power it becomes feasible.
        self.assertEqual(TrackingScheduler.capacity(self.scanner, cfg), 20)
        tracks = self.tracks(1)
        self.predict(tracks)
        with self.assertRaises(ValueError):
            TrackingScheduler().plan(self.scanner, tracks, cfg)
        tracks = self.tracks(30)
        self.predict(tracks)
        scheduler = TrackingScheduler()
        obj = scheduler.plan(self.scanner, tracks, cfg)
        a = obj.minimum_energy_allocation()
        res = obj.evaluate(a.tracking_dwells, a.tracking_powers, a.scan_power)
        self.assertTrue(res.constraints.feasible)
        self.close(scheduler, obj, tracks)
        self.predict(tracks)
        self.assertEqual(obj.utility(a.tracking_dwells,a.tracking_powers,a.scan_power), res.utility)

    def test_priority_vs_age_aware(self):
        cfg = ObjectiveConfig(energy_max=1, theta_max=.04)
        weights = {0: 5., 1: 3., 2: 1.}
        for strategy in TrackingScheduler.STRATEGIES:
            with self.subTest(strategy=strategy):
                tracks = self.tracks(3)
                scheduler = TrackingScheduler(strategy=strategy)
                self.predict(tracks)
                obj = scheduler.plan(self.scanner, tracks, cfg, weights)
                # Weight 5 wins in strict priority; weight*prior cost wins
                # for track 1 in the age-aware strategy (all ages initially 0).
                first = 0 if strategy == 'priority_based' else 1
                self.assertEqual(obj.track_ids, (first,))
                a = obj.minimum_energy_allocation()
                result = obj.evaluate(a.tracking_dwells, a.tracking_powers, a.scan_power)
                self.assertTrue(result.constraints.feasible)
                self.assertEqual(set(result.tracking_costs), set(tracks))
                self.assertAlmostEqual(result.tracking_cost, sum(
                    weights[uid] * cost for uid, cost in result.tracking_costs.items()))
                self.close(scheduler, obj, tracks)
                self.predict(tracks)
                obj = scheduler.plan(self.scanner, tracks, cfg, weights)
                if strategy == 'priority_based':
                    self.assertEqual(obj.track_ids, (0,))
                else:
                    self.assertNotIn(first, obj.track_ids)
                self.close(scheduler, obj, tracks)

    def test_strategy_switch_preserves_age(self):
        cfg = ObjectiveConfig(energy_max=1, theta_max=.04)
        tracks = self.tracks(3)
        weights = {0: 5., 1: 3., 2: 1.}
        scheduler = TrackingScheduler('priority_based')
        self.predict(tracks)
        obj = scheduler.plan(self.scanner, tracks, cfg, weights)
        with self.assertRaises(RuntimeError):
            scheduler.set_strategy('age_aware_weighted')
        self.close(scheduler, obj, tracks)
        ages = scheduler.wait_slots
        scheduler.set_strategy('age_aware_weighted')
        self.assertEqual(scheduler.wait_slots, ages)
        self.predict(tracks)
        obj = scheduler.plan(self.scanner, tracks, cfg, weights)
        self.assertEqual(obj.track_ids, (1,))
        self.close(scheduler, obj, tracks)

    def test_priority_ties_and_strategy_validation(self):
        cfg = ObjectiveConfig(energy_max=1, theta_max=.04)
        tracks = self.tracks(3)
        self.predict(tracks)
        scheduler = TrackingScheduler('priority_based')
        obj = scheduler.plan(self.scanner, tracks, cfg)
        self.assertEqual(obj.track_ids, (2,))  # highest prior cost
        self.close(scheduler, obj, tracks)
        tracks = {uid: EKF(self.radar, [300, 220, 10, 0], np.eye(4))
                  for uid in (8, 3, 1)}
        self.predict(tracks)
        obj = scheduler.plan(self.scanner, tracks, cfg)
        self.assertEqual(obj.track_ids, (8,))  # stable input order
        self.close(scheduler, obj, tracks)
        with self.assertRaises(ValueError):
            TrackingScheduler('invalid')
        with self.assertRaises(ValueError):
            scheduler.set_strategy('invalid')
        self.assertEqual(scheduler.strategy, 'priority_based')
        self.assertEqual(TrackingScheduler().strategy, 'age_aware_weighted')

if __name__ == '__main__':
    unittest.main()
