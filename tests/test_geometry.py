import unittest

from gridlock.sim import geometry as g


class GeometryTest(unittest.TestCase):
    def test_lanes_are_on_the_right(self):
        lanes = {ap.name: ap.point(g.STOP_T, g.LANE_WIDTH / 2) for ap in g.APPROACHES}
        self.assertGreater(lanes["NB"][0], 0)   # northbound uses the east half
        self.assertLess(lanes["SB"][0], 0)
        self.assertLess(lanes["EB"][1], 0)      # eastbound uses the south half
        self.assertGreater(lanes["WB"][1], 0)

    def test_stop_lines_are_outside_the_box(self):
        for ap in g.APPROACHES:
            x, y = ap.point(g.STOP_T, 0)
            self.assertAlmostEqual(max(abs(x), abs(y)), g.BOX_HALF + g.STOP_GAP)


if __name__ == "__main__":
    unittest.main()
