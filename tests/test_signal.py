import unittest

from gridlock.sim.signal import GREEN, RED, YELLOW, SignalController, Timings

DT = 1 / 60


def run_cycle(ctrl, seconds):
    """Sample (NS state, EW state) every step."""
    out = []
    for _ in range(round(seconds / DT)):
        out.append((ctrl.state("NB"), ctrl.state("EB")))
        ctrl.step(DT)
    return out


def runs(samples):
    """Collapse consecutive equal samples into [(sample, seconds)]."""
    out = []
    for s in samples:
        if out and out[-1][0] == s:
            out[-1][1] += DT
        else:
            out.append([s, DT])
    return [(s, round(d, 2)) for s, d in out]


class SignalTest(unittest.TestCase):
    def test_phase_order_and_durations(self):
        t = Timings(green_ns=10, green_ew=15, yellow=3, all_red=2)
        self.assertEqual(runs(run_cycle(SignalController(t), t.cycle)), [
            ((GREEN, RED), 10), ((YELLOW, RED), 3), ((RED, RED), 2),
            ((RED, GREEN), 15), ((RED, YELLOW), 3), ((RED, RED), 2),
        ])

    def test_cycle_repeats(self):
        ctrl = SignalController()
        cycle = ctrl.timings.cycle
        first = run_cycle(ctrl, cycle)
        second = run_cycle(ctrl, cycle)
        self.assertEqual(first, second)

    def test_crossing_directions_never_both_moving(self):
        for ns, ew in run_cycle(SignalController(), 300):
            self.assertTrue(ns == RED or ew == RED)

    def test_same_axis_approaches_match(self):
        ctrl = SignalController()
        for _ in range(round(120 / DT)):
            self.assertEqual(ctrl.state("NB"), ctrl.state("SB"))
            self.assertEqual(ctrl.state("EB"), ctrl.state("WB"))
            ctrl.step(DT)


if __name__ == "__main__":
    unittest.main()
