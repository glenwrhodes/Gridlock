import random
import unittest

from gridlock.sim.spawner import Spawner


class SpawnerTest(unittest.TestCase):
    def test_long_run_rate_matches(self):
        sp = Spawner(random.Random(1), ["A", "B"], rate_per_hour=600)
        arrivals = sp.due(10 * 3600)  # ten hours
        for name in ("A", "B"):
            n = arrivals.count(name)
            self.assertAlmostEqual(n / 10, 600, delta=40)  # ~600/h, a few % noise

    def test_nothing_due_before_first_arrival(self):
        sp = Spawner(random.Random(2), ["A"], rate_per_hour=600)
        first = sp.next_time["A"]
        self.assertEqual(sp.due(first - 1e-9), [])
        self.assertEqual(sp.due(first), ["A"])

    def test_seeded_arrivals_repeat(self):
        a = Spawner(random.Random(9), ["A", "B", "C"], 900).due(600)
        b = Spawner(random.Random(9), ["A", "B", "C"], 900).due(600)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
