import unittest

from gridlock.render.charts import change_tag, nice_ceiling, time_ticks


class ChartHelpersTest(unittest.TestCase):
    def test_nice_ceiling(self):
        self.assertEqual(nice_ceiling(22, 10), 25)
        self.assertEqual(nice_ceiling(71, 10), 80)
        self.assertEqual(nice_ceiling(3, 10), 10)
        self.assertEqual(nice_ceiling(100, 10), 100)

    def test_time_ticks(self):
        self.assertEqual(time_ticks(300), 60)
        self.assertEqual(time_ticks(660), 120)
        self.assertEqual(time_ticks(3600), 600)

    def test_change_tag(self):
        self.assertEqual(change_tag({"green_ns": (20, 35)}), "N-S 35s")
        self.assertEqual(change_tag({"green_ns": (35, 20), "green_ew": (20, 35)}),
                         "N-S 20s, E-W 35s")


if __name__ == "__main__":
    unittest.main()
