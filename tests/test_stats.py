import unittest

from gridlock.controls import Schedule, parse_change
from gridlock.sim import geometry as g
from gridlock.sim.stats import Stats
from gridlock.sim.world import DT, Arrival, Sim

NS, EW = ["NB", "SB"], ["EB", "WB"]


class StatsMathTest(unittest.TestCase):
    def test_window_rate_avg_max(self):
        s = Stats(["A", "B"], window=60)
        for t, w in ((5, 10.0), (30, 20.0), (50, 0.0)):
            s.record("A", t, w)
        s.record("B", 55, 40.0)
        self.assertAlmostEqual(s.per_minute(["A"], 60), 3.0)
        self.assertAlmostEqual(s.avg_wait(["A"], 60), 10.0)
        self.assertEqual(s.max_wait(["A", "B"], 60), 40.0)
        # 40 s later the first two A crossings have left the window; totals keep them.
        self.assertAlmostEqual(s.avg_wait(["A"], 100), 0.0)
        self.assertEqual(s.count(["A"]), 3)

    def test_early_rate_uses_elapsed_time_and_waits_for_data(self):
        s = Stats(["A"], window=120)
        self.assertIsNone(s.per_minute(["A"], 5))
        self.assertIsNone(s.avg_wait(["A"], 5))
        s.record("A", 10, 0.0)
        self.assertAlmostEqual(s.per_minute(["A"], 30), 2.0)  # 1 car in 30 s


class SimWaitTest(unittest.TestCase):
    def test_car_through_on_green_is_counted_with_no_wait(self):
        sim = Sim(rate_per_hour=0)  # NS green for the first 20 s
        sim.add_car("NB", t=-40.0, speed=12.0)
        sim.advance_to(8.0)
        self.assertEqual(sim.stats.count(["NB"]), 1)
        self.assertEqual(sim.stats.max_wait(["NB"], sim.time), 0.0)

    def test_wait_at_red_is_the_time_spent_held(self):
        sim = Sim(rate_per_hour=0)  # EB red until 25.5 s
        car = sim.add_car("EB", t=-50.0, speed=12.0)
        held_from = None
        while sim.stats.count(["EB"]) == 0:
            sim.step()
            if held_from is None and car.speed < 2.0:
                held_from = sim.time
        wait = sim.stats.max_wait(["EB"], sim.time)
        self.assertAlmostEqual(wait, car.wait)
        # held from when it slowed below 2 m/s until it pulled away after the 25.5 s green
        self.assertGreater(wait, 25.5 - held_from)
        self.assertLess(wait, 25.5 - held_from + 3.0)

    def test_time_waiting_off_screen_counts(self):
        sim = Sim(rate_per_hour=0, lights=False)
        blocker = sim.add_car("WB", t=g.ENTRY_T + 3.0, speed=0.0, desired_speed=0.001)
        sim.waiting["WB"].append(Arrival(0.0, 12.0))
        sim.advance_to(10.0)
        sim.lanes["WB"].remove(blocker)
        sim.step()
        self.assertGreaterEqual(sim.lanes["WB"][0].wait, 10.0)

    def test_every_crossing_counted_once(self):
        sim = Sim(seed=5)
        crossed = set()
        last = {}  # id -> (car, previous t); holding the car keeps its id from being reused
        for _ in range(round(300 / DT)):
            sim.step()
            for car in sim.cars:
                prev = last.get(id(car))
                if prev is not None and prev[1] <= g.STOP_T < car.t:
                    crossed.add(id(car))
                last[id(car)] = (car, car.t)
        self.assertEqual(sim.stats.count(NS + EW), len(crossed))
        self.assertGreater(len(crossed), 100)


class TimingEffectTest(unittest.TestCase):
    def test_longer_ns_green_cuts_ns_waits_and_raises_ew_waits(self):
        sim = Sim(seed=2, rate_per_hour=600)
        sched = Schedule([parse_change("480:green_ns=35")])
        sched.run_until(sim, 480)
        ns_before, ew_before = sim.stats.avg_wait(NS, 480), sim.stats.avg_wait(EW, 480)
        sched.run_until(sim, 960)
        ns_after, ew_after = sim.stats.avg_wait(NS, 960), sim.stats.avg_wait(EW, 960)
        self.assertLess(ns_after, ns_before * 0.6)
        self.assertGreater(ew_after, ew_before * 2)


class HistoryTest(unittest.TestCase):
    def test_history_samples_every_five_seconds_per_group(self):
        sim = Sim(seed=1)
        sim.advance_to(60)
        for group in ("N-S", "E-W"):
            times = [t for t, _, _ in sim.stats.history[group]]
            self.assertEqual(times, [5.0 * i for i in range(1, 13)])
        t, rate, wait = sim.stats.history["N-S"][0]
        self.assertIsNone(rate)                     # too early for a rate at 5 s
        t, rate, wait = sim.stats.history["N-S"][-1]
        self.assertAlmostEqual(rate, sim.stats.per_minute(["NB", "SB"], 60.0))

    def test_group_figures_add_up(self):
        sim = Sim(seed=3)
        sim.advance_to(300)
        s, now = sim.stats, sim.time
        self.assertAlmostEqual(s.per_minute(["NB", "SB"], now),
                               s.per_minute(["NB"], now) + s.per_minute(["SB"], now))
        self.assertEqual(s.count(["EB", "WB"]), s.count(["EB"]) + s.count(["WB"]))

    def test_timing_changes_logged_when_they_take_effect(self):
        sim = Sim(rate_per_hour=0)
        sched = Schedule([parse_change(c) for c in
                          ("180:green_ns=35", "420:green_ns=20", "420:green_ew=35")])
        sched.run_until(sim, 600)
        self.assertEqual([(round(t, 2), d) for t, d in sim.timing_changes], [
            (198.5, {"green_ns": (20.0, 35.0)}),          # next phase after 180 s
            (437.0, {"green_ns": (35.0, 20.0), "green_ew": (20.0, 35.0)}),
        ])


if __name__ == "__main__":
    unittest.main()
