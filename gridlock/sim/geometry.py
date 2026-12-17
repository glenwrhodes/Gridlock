"""Intersection geometry in metres. Origin at the centre of the crossing, x east, y north.

Right-hand traffic, one lane each way, straight through only.
"""
from dataclasses import dataclass

LANE_WIDTH = 3.5                 # m
ROAD_WIDTH = 2 * LANE_WIDTH      # one lane each way
BOX_HALF = ROAD_WIDTH / 2        # the crossing box spans [-BOX_HALF, BOX_HALF] on both axes
STOP_GAP = 2.0                   # stop line sits this far back from the box edge
STOP_T = -(BOX_HALF + STOP_GAP)  # stop line position along an approach (see Approach.point)
# A red light acts like a stopped car whose rear is here. Cars keep a 2 m gap (IDM s0) to it,
# so their front bumpers come to rest about half a metre short of the stop line.
STOP_OBSTACLE_T = STOP_T + 1.5
VIEW_SIZE = 120.0                # metres of world shown across the intersection view
EDGE_MARGIN = 2.0                # cars appear/disappear this far beyond the view edge
ENTRY_T = -(VIEW_SIZE / 2 + EDGE_MARGIN)  # front bumper position of a newly spawned car
EXIT_T = VIEW_SIZE / 2 + EDGE_MARGIN      # a car leaves once its rear bumper passes this


@dataclass(frozen=True)
class Approach:
    """One incoming lane. `heading` is the unit travel direction."""
    name: str
    heading: tuple

    @property
    def right(self):
        """Unit vector to the driver's right."""
        dx, dy = self.heading
        return (dy, -dx)

    def point(self, t, lateral):
        """World point `t` metres along the travel direction (negative = before the centre)
        and `lateral` metres to the right of the road centre line."""
        dx, dy = self.heading
        rx, ry = self.right
        return (dx * t + rx * lateral, dy * t + ry * lateral)


APPROACHES = (
    Approach("NB", (0, 1)),   # from the south, heading north
    Approach("SB", (0, -1)),  # from the north, heading south
    Approach("EB", (1, 0)),   # from the west, heading east
    Approach("WB", (-1, 0)),  # from the east, heading west
)
APPROACH_BY_NAME = {ap.name: ap for ap in APPROACHES}
