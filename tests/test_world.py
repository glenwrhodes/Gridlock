import unittest

from gridlock.sim import geometry as g
from gridlock.sim.world import CRUISE_SPEED, SPEED_SPREAD, Sim


def snapshot(sim):
    return [(c.approach.name, round(c.t, 9), round(c.speed, 9)) for c in sim.cars]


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
            seen.update(c.approach.name for c in sim.cars)
        self.assertEqual(seen, {"NB", "SB", "EB", "WB"})

    def test_desired_speeds_vary_within_spread(self):
        sim = Sim(seed=4)
        speeds = set()
        for _ in range(60 * 120):
            sim.step()
            speeds.update(c.desired_speed for c in sim.cars)
        self.assertGreater(len(speeds), 20)
        lo, hi = CRUISE_SPEED * (1 - SPEED_SPREAD), CRUISE_SPEED * (1 + SPEED_SPREAD)
        self.assertTrue(all(lo <= s <= hi for s in speeds))

    def test_cars_enter_off_screen_and_keep_their_speed(self):
        sim = Sim(seed=5)
        sim.advance_to(30)
        before = {id(c): (c.t, c.speed) for c in sim.cars}
        sim.advance_to(31)
        for c in sim.cars:
            if id(c) in before:
                t0, v0 = before[id(c)]
                self.assertAlmostEqual(c.t - t0, v0 * 1.0, places=6)
            else:
                self.assertLess(c.rear_t, -g.VIEW_SIZE / 2)

    def test_cars_leave_once_past_the_far_edge(self):
        sim = Sim(seed=6)
        sim.advance_to(120)
        self.assertGreater(sim.exited, 0)
        self.assertEqual(sim.spawned - sim.exited, len(sim.cars))
        self.assertTrue(all(not c.has_exited() for c in sim.cars))


if __name__ == "__main__":
    unittest.main()
