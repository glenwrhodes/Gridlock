import unittest

from gridlock import controls
from gridlock.controls import Schedule, parse_change
from gridlock.sim.signal import GREEN
from gridlock.sim.world import DT, Sim


def green_spells(sim, schedule, seconds, approach="NB"):
    """[(start, length)] of each green on an approach over a run."""
    spells, start = [], None
    while sim.time < seconds - 1e-9:
        green = sim.light(approach) == GREEN  # the light from sim.time until the next step
        if green and start is None:
            start = sim.time
        elif not green and start is not None:
            spells.append((round(start, 2), round(sim.time - start, 2)))
            start = None
        schedule.run_until(sim, sim.time + DT)
    return spells


class TimingChangeTest(unittest.TestCase):
    def test_scripted_change_lengthens_the_next_ns_green(self):
        sim = Sim(rate_per_hour=0)
        spells = green_spells(sim, Schedule([parse_change("30:green_ns=35")]), 160)
        # 0-20 under the old timing; the change waits for the next phase (EW yellow at 45.5),
        # so the next NS green (from 51) runs the full 35 s, and the cycle is now 66 s.
        self.assertEqual(spells, [(0.0, 20.0), (51.0, 35.0), (117.0, 35.0)])

    def test_change_mid_green_does_not_cut_the_current_green(self):
        sim = Sim(rate_per_hour=0)
        sim.advance_to(5.0)
        controls.set_value(sim, "green_ns", 8)
        self.assertEqual(controls.get(sim, "green_ns"), (20, 8))
        sim.advance_to(19.9)
        self.assertEqual(sim.light("NB"), GREEN)       # still the old 20 s green
        sim.advance_to(20.1)
        self.assertEqual(controls.get(sim, "green_ns"), (8, None))  # applied at the change

    def test_setting_back_to_the_active_value_cancels_the_pending_change(self):
        sim = Sim(rate_per_hour=0)
        controls.set_value(sim, "yellow", 5)
        controls.set_value(sim, "yellow", 3.5)
        self.assertIsNone(sim.signal.pending)

    def test_values_are_clamped_and_snapped(self):
        sim = Sim(rate_per_hour=0)
        self.assertEqual(controls.set_value(sim, "green_ew", 500), 90)
        self.assertEqual(controls.set_value(sim, "yellow", 3.2), 3.0)
        self.assertEqual(controls.set_value(sim, "rate_NB", -10), 0)

    def test_adjust_steps_from_the_pending_value(self):
        sim = Sim(rate_per_hour=0)
        controls.adjust(sim, "green_ns", +3)
        controls.adjust(sim, "green_ns", +2)
        self.assertEqual(controls.get(sim, "green_ns"), (20, 25))


class RateChangeTest(unittest.TestCase):
    def test_rate_change_applies_at_once(self):
        sim = Sim(seed=3)
        controls.set_value(sim, "rate_EB", 0)
        sim.advance_to(300)
        self.assertEqual(len(sim.lanes["EB"]) + len(sim.waiting["EB"]), 0)
        self.assertGreater(len(sim.cars), 0)

    def test_raised_rate_brings_more_cars(self):
        counts = {}
        for rate in (300, 1200):
            sim = Sim(seed=4)
            controls.set_value(sim, "rate_WB", rate)
            sim.advance_to(600)
            counts[rate] = sim.spawned
        self.assertGreater(counts[1200], counts[300])


class ParseTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_change("30:green_ns=35"), (30.0, "green_ns", 35.0))
        self.assertEqual(parse_change("12.5:rate_EB=900"), (12.5, "rate_EB", 900.0))

    def test_parse_errors(self):
        for bad in ("30green_ns=35", "x:green_ns=35", "30:nope=3", "30:green_ns", "-1:yellow=3"):
            with self.assertRaises(ValueError):
                parse_change(bad)

    def test_schedule_applies_off_step_times_without_hanging(self):
        sim = Sim(rate_per_hour=0)
        s = Schedule([(30.004, "green_ew", 40.0)])
        s.run_until(sim, 31.0)
        self.assertEqual(len(s.applied), 1)
        self.assertEqual(controls.get(sim, "green_ew")[1], 40)


if __name__ == "__main__":
    unittest.main()
