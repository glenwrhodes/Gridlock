import unittest

from gridlock.sim import geometry as g
from gridlock.sim.car import STOP_LINE
from gridlock.sim.signal import GREEN, RED, Timings
from gridlock.sim.world import DT, Arrival, Sim


def footprint(car):
    """Axis-aligned box (x0, y0, x1, y1) covered by a car."""
    x, y = car.centre()
    dx, dy = car.approach.heading
    hl, hw = car.length / 2, car.width / 2
    ex, ey = (hl, hw) if dy == 0 else (hw, hl)
    return (x - ex, y - ey, x + ex, y + ey)


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class LightsTest(unittest.TestCase):
    def test_car_stops_at_red_with_brake_lights_on(self):
        sim = Sim(rate_per_hour=0)  # starts NS green, so EB is red
        car = sim.add_car("EB", t=-60.0, speed=12.0)
        sim.advance_to(12.0)
        self.assertEqual(sim.light("EB"), RED)
        self.assertEqual(car.speed, 0.0)
        self.assertTrue(g.STOP_T - 1.0 < car.t <= g.STOP_T)
        self.assertTrue(car.braking)

    def test_queue_pulls_away_on_green(self):
        sim = Sim(rate_per_hour=0, timings=Timings(green_ns=10))
        cars = [sim.add_car("EB", t=-30.0 - 15 * i, speed=10.0) for i in range(4)]
        sim.advance_to(14.0)  # NS green 10 s + yellow 3.5 s: EB still red
        self.assertTrue(all(c.speed == 0.0 and c.t < g.STOP_T for c in cars))
        sim.advance_to(16.0)  # all-red ends at 15.5 s
        self.assertEqual(sim.light("EB"), GREEN)
        sim.advance_to(30.0)
        self.assertTrue(all(c.t > g.BOX_HALF + c.length for c in cars))  # all through

    def test_yellow_close_car_goes_far_car_stops(self):
        sim = Sim(rate_per_hour=0, timings=Timings(green_ns=1.0))
        close = sim.add_car("NB", t=g.STOP_T - 17.0, speed=12.0)  # ~5 m from the line at yellow
        far = sim.add_car("SB", t=g.STOP_T - 72.0, speed=12.0)    # ~60 m from the line
        sim.advance_to(1.0 + 2 * DT)
        self.assertTrue(close.committed)
        self.assertFalse(far.committed)
        sim.advance_to(12.0)
        self.assertGreater(close.t, g.BOX_HALF + close.length)  # cleared the crossing
        self.assertEqual(far.speed, 0.0)
        self.assertLessEqual(far.t, g.STOP_T)

    def test_queue_at_red_chains_back_from_the_stop_line(self):
        sim = Sim(rate_per_hour=0)  # EB is red for the first 25.5 s
        cars = [sim.add_car("EB", t=-30.0 - 12 * i, speed=10.0) for i in range(4)]
        sim.advance_to(20.0)
        self.assertEqual(cars[0].reacting_to, STOP_LINE)
        for ahead, behind in zip(cars, cars[1:]):
            self.assertIs(behind.reacting_to, ahead)
        self.assertEqual(sim.queue_length("EB"), (4, 0))

    def test_queue_length_counts_cars_waiting_off_screen(self):
        sim = Sim(rate_per_hour=0)
        sim.add_car("EB", t=g.ENTRY_T + 3.0, speed=0.0, desired_speed=0.001)  # blocks the entrance
        sim.waiting["EB"].extend([Arrival(0.0, 12.0), Arrival(0.0, 11.0)])
        sim.step()
        self.assertEqual(sim.queue_length("EB"), (1, 2))

    def test_open_road_and_distant_leader_mean_no_reaction(self):
        sim = Sim(rate_per_hour=0, lights=False)
        lead = sim.add_car("NB", t=0.0, speed=12.0)
        far = sim.add_car("NB", t=-80.0, speed=12.0)
        sim.step()
        self.assertIsNone(lead.reacting_to)
        self.assertIsNone(far.reacting_to)

    def test_no_crashes_and_no_red_running(self):
        sim = Sim(seed=21, rate_per_hour=600)
        last_t = {}  # id -> (car, previous t); holding the car keeps its id from being reused
        for _ in range(round(10 * 60 / DT)):  # ten minutes, about 12 light cycles
            sim.step()
            ns = [footprint(c) for n in ("NB", "SB") for c in sim.lanes[n]]
            ew = [footprint(c) for n in ("EB", "WB") for c in sim.lanes[n]]
            for a in ns:
                for b in ew:
                    self.assertFalse(overlap(a, b), f"crash at {sim.time:.2f}s")
            for name, lane in sim.lanes.items():
                for car in lane:
                    before = last_t.get(id(car), (None, None))[1]
                    if before is not None and before <= g.STOP_T < car.t:
                        self.assertTrue(sim.light(name) == GREEN or car.committed,
                                        f"{name} ran the red at {sim.time:.2f}s")
                    last_t[id(car)] = (car, car.t)
        self.assertGreater(sim.exited, 300)


if __name__ == "__main__":
    unittest.main()
