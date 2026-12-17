import unittest

from gridlock.sim import geometry as g
from gridlock.sim.world import DT, Sim


class OneCarTest(unittest.TestCase):
    def test_starts_with_one_eastbound_car_off_screen(self):
        sim = Sim()
        self.assertEqual(len(sim.cars), 1)
        car = sim.cars[0]
        self.assertEqual(car.approach.name, "EB")
        self.assertLess(car.t, -g.VIEW_SIZE / 2)

    def test_constant_speed(self):
        sim = Sim(speed=10.0)
        start = sim.cars[0].t
        sim.advance_to(1.0)
        self.assertAlmostEqual(sim.cars[0].t - start, 10.0, places=6)

    def test_drives_along_its_lane(self):
        sim = Sim()
        sim.advance_to(1.0)
        x, y = sim.cars[0].centre()
        self.assertAlmostEqual(y, -g.LANE_WIDTH / 2)  # eastbound lane, south half

    def test_car_leaves_and_next_one_appears(self):
        sim = Sim(speed=12.0)
        trip = (g.EXIT_T - g.ENTRY_T + sim.cars[0].length) / 12.0
        sim.advance_to(trip + 2 * DT)
        self.assertEqual(sim.exited, 1)
        self.assertEqual(sim.spawned, 2)
        self.assertEqual(len(sim.cars), 1)
        self.assertLess(sim.cars[0].t, -g.VIEW_SIZE / 2)

    def test_never_more_than_one_car(self):
        sim = Sim()
        for _ in range(60 * 30):
            sim.step()
            self.assertEqual(len(sim.cars), 1)
        self.assertGreaterEqual(sim.exited, 3)


if __name__ == "__main__":
    unittest.main()
