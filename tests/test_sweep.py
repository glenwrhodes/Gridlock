import os
import subprocess
import sys
import tempfile
import unittest

from gridlock import sweep
from gridlock.sim import geometry as g
from gridlock.sim.world import RUSH_HOUR, Arrival, Sim

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class SplitsTest(unittest.TestCase):
    def test_splits_keep_the_total_and_minimum(self):
        self.assertEqual(sweep.splits_for(40, step=10), [(10, 30), (20, 20), (30, 10)])
        for ns, ew in sweep.splits_for(80):
            self.assertEqual(ns + ew, 80)
            self.assertGreaterEqual(min(ns, ew), 10)


class ScoringTest(unittest.TestCase):
    def test_cars_remember_when_they_arrived(self):
        sim = Sim(seed=1)
        sim.advance_to(120)
        for car in sim.cars:
            self.assertLessEqual(car.arrived, sim.time)
        for name, arrived, wait in sim.stats.log:
            self.assertIsNotNone(arrived)

    def test_waits_since_skips_warmup_and_counts_stuck_cars(self):
        sim = Sim(rate_per_hour=0, lights=False)
        early = sim.add_car("EB", t=-30.0, speed=10.0)     # arrived at 0: before t0
        sim.advance_to(10.0)
        late = sim.add_car("NB", t=g.STOP_T - 1.0, speed=0.0, desired_speed=0.001)
        late.wait = 4.0                                     # stuck short of the line
        sim.waiting["WB"].append(Arrival(2.0, 12.0))      # off screen, arrived before t0
        sim.waiting["SB"].append(Arrival(8.0, 12.0))      # off screen, arrived after t0
        waits, stuck = sweep.waits_since(sim, 5.0)
        self.assertEqual(stuck, 2)                          # the NB car and the SB arrival
        self.assertEqual(sorted(waits["N-S"]), [2.0, 4.0])  # SB has waited 10 - 8 s
        self.assertEqual(waits["E-W"], [])                  # EB crossed before t0; WB too early
        self.assertGreater(early.t, g.STOP_T)

    def test_best_split_beats_twenty_twenty_in_rush_hour(self):
        good = sweep.run_one(58, 22, 1, 300, 600, RUSH_HOUR)
        today = sweep.run_one(20, 20, 1, 300, 600, RUSH_HOUR)
        self.assertLess(good.avg_all * 3, today.avg_all)
        self.assertLess(good.still_waiting, today.still_waiting)

    def test_sweep_aggregates_seeds_and_picks_the_lowest(self):
        res = sweep.sweep([(20, 20), (30, 10)], seeds=(1, 2), warmup=60, measure=120,
                          rates=RUSH_HOUR, workers=1)
        self.assertEqual([(r.green_ns, r.green_ew) for r in res], [(20, 20), (30, 10)])
        for r in res:
            self.assertEqual(len(r.runs), 2)
            self.assertLessEqual(r.lo_all, r.avg_all)
            self.assertLessEqual(r.avg_all, r.hi_all)
        self.assertIs(sweep.best(res), min(res, key=lambda r: r.avg_all))


class CliTest(unittest.TestCase):
    def run_main(self, *args):
        return subprocess.run([sys.executable, "main.py", *args], cwd=ROOT,
                              capture_output=True, text=True, timeout=300)

    def test_rush_hour_check(self):
        r = self.run_main("--check", "--rush-hour")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_small_sweep_writes_a_chart(self):
        import pygame
        with tempfile.TemporaryDirectory() as d:
            png = os.path.join(d, "sweep.png")
            r = self.run_main("--sweep", png, "--rush-hour", "--seeds", "2", "--warmup", "30",
                              "--measure", "60", "--total-green", "40", "--step", "10")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("best split: N-S", r.stdout)
            self.assertEqual(pygame.image.load(png).get_size(), (1000, 580))


if __name__ == "__main__":
    unittest.main()
