import unittest

from gridlock.sim import car as c
from gridlock.sim import geometry as g
from gridlock.sim.world import CRUISE_SPEED, SPEED_SPREAD, Arrival, Sim


def snapshot(sim):
    return [(car.approach.name, round(car.t, 9), round(car.speed, 9)) for car in sim.cars]


class TrafficTest(unittest.TestCase):
    def test_same_seed_repeats_exactly(self):
        a, b = Sim(seed=7), Sim(seed=7)
        a.advance_to(60)
        b.advance_to(60)
        self.assertEqual(snapshot(a), snapshot(b))
        self.assertEqual(a.spawned, b.spawned)

    def test_different_seeds_differ(self):
        a, b = Sim(seed=1), Sim(seed=2)
        a.advance_to(60)
        b.advance_to(60)
        self.assertNotEqual(snapshot(a), snapshot(b))

    def test_all_four_approaches_get_traffic(self):
        sim = Sim(seed=3)
        seen = set()
        for _ in range(60 * 60):
            sim.step()
            seen.update(n for n, lane in sim.lanes.items() if lane)
        self.assertEqual(seen, {"NB", "SB", "EB", "WB"})

    def test_desired_speeds_vary_within_spread(self):
        sim = Sim(seed=4)
        speeds = set()
        for _ in range(60 * 120):
            sim.step()
            speeds.update(car.desired_speed for car in sim.cars)
        self.assertGreater(len(speeds), 20)
        lo, hi = CRUISE_SPEED * (1 - SPEED_SPREAD), CRUISE_SPEED * (1 + SPEED_SPREAD)
        self.assertTrue(all(lo <= s <= hi for s in speeds))

    def test_cars_leave_once_past_the_far_edge(self):
        sim = Sim(seed=6)
        sim.advance_to(120)
        self.assertGreater(sim.exited, 0)
        self.assertEqual(sim.spawned - sim.exited, len(sim.cars))
        self.assertTrue(all(not car.has_exited() for car in sim.cars))


class FollowingTest(unittest.TestCase):
    def test_heavy_traffic_never_overlaps(self):
        sim = Sim(seed=11, rate_per_hour=1500)
        min_gap = float("inf")
        for _ in range(60 * 600):  # ten minutes
            sim.step()
            for lane in sim.lanes.values():
                for ahead, behind in zip(lane, lane[1:]):
                    min_gap = min(min_gap, ahead.rear_t - behind.t)
                for car in lane:
                    self.assertGreaterEqual(car.speed, 0.0)
                    self.assertGreaterEqual(car.accel, -c.MAX_DECEL)
        self.assertGreater(min_gap, 1.0)

    def test_fast_car_brakes_and_settles_behind_slow_car(self):
        sim = Sim(rate_per_hour=0, lights=False)
        # Start far up the road (off screen) so there is room to settle before the exit.
        slow = sim.add_car("EB", t=-200.0, speed=8.0)
        fast = sim.add_car("EB", t=-240.0, speed=14.0)
        braked = False
        for _ in range(60 * 25):
            sim.step()
            braked |= fast.braking
            self.assertGreater(slow.rear_t - fast.t, c.MIN_GAP)
        self.assertFalse(slow.has_exited())
        self.assertTrue(braked)
        self.assertFalse(fast.braking)  # settled: lights back off
        self.assertAlmostEqual(fast.speed, 8.0, delta=0.3)
        gap = slow.rear_t - fast.t
        self.assertAlmostEqual(gap, c.equilibrium_gap(8.0, 14.0), delta=1.0)

    def test_new_car_waits_until_the_entrance_is_clear(self):
        sim = Sim(rate_per_hour=0, lights=False)
        blocker = sim.add_car("WB", t=g.ENTRY_T + 6.0, speed=0.0, desired_speed=0.001)
        sim.waiting["WB"].append(Arrival(0.0, 12.0))
        for _ in range(60):
            sim.step()
        self.assertEqual(sim.waiting["WB"], [Arrival(0.0, 12.0)])
        self.assertEqual(len(sim.lanes["WB"]), 1)
        sim.lanes["WB"].remove(blocker)
        sim.step()
        self.assertEqual(sim.waiting["WB"], [])
        self.assertEqual(sim.lanes["WB"][0].t, g.ENTRY_T + sim.lanes["WB"][0].speed / 60)

    def test_neighbours_in_a_lane_never_share_a_colour(self):
        sim = Sim(seed=12, rate_per_hour=1500)
        sim.advance_to(300)
        for lane in sim.lanes.values():
            for ahead, behind in zip(lane, lane[1:]):
                self.assertNotEqual(ahead.colour, behind.colour)


if __name__ == "__main__":
    unittest.main()
