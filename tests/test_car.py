import unittest

from gridlock.sim import car as c
from gridlock.sim import geometry as g


class IdmTest(unittest.TestCase):
    def test_open_road_from_standstill_uses_max_accel(self):
        self.assertAlmostEqual(c.idm_accel(0.0, 12.0), c.MAX_ACCEL)

    def test_open_road_at_desired_speed_holds_steady(self):
        self.assertAlmostEqual(c.idm_accel(12.0, 12.0), 0.0)

    def test_closing_on_a_stopped_car_brakes(self):
        self.assertLess(c.idm_accel(12.0, 12.0, gap=30.0, dv=12.0), -c.COMFORT_DECEL)

    def test_braking_is_capped(self):
        self.assertEqual(c.idm_accel(15.0, 15.0, gap=0.5, dv=15.0), -c.MAX_DECEL)

    def test_equilibrium_gap_gives_zero_accel(self):
        s = c.equilibrium_gap(8.0, 12.0)
        self.assertAlmostEqual(c.idm_accel(8.0, 12.0, gap=s, dv=0.0), 0.0, places=9)
        self.assertGreater(s, c.MIN_GAP + 8.0 * c.HEADWAY)


class MoveTest(unittest.TestCase):
    def make(self, speed, accel):
        car = c.Car(g.APPROACHES[0], 0.0, speed, desired_speed=12.0)
        car.accel = accel
        return car

    def test_never_rolls_backwards(self):
        car = self.make(0.05, -9.0)
        car.move(1 / 60)
        self.assertEqual(car.speed, 0.0)
        self.assertGreaterEqual(car.t, 0.0)

    def test_brake_lights_follow_deceleration_with_hysteresis(self):
        car = self.make(10.0, -1.0)
        car.move(1 / 60)
        self.assertTrue(car.braking)
        car.accel = -0.4          # between the on and off thresholds: stays lit
        car.move(1 / 60)
        self.assertTrue(car.braking)
        car.accel = 0.0
        car.move(1 / 60)
        self.assertFalse(car.braking)

    def test_stopped_car_shows_brake_lights(self):
        car = self.make(0.0, 0.0)
        car.move(1 / 60)
        self.assertTrue(car.braking)


if __name__ == "__main__":
    unittest.main()
