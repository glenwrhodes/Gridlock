"""A single car travelling along one approach lane."""
from dataclasses import dataclass

from gridlock.sim import geometry as g

CAR_LENGTH = 4.5  # m
CAR_WIDTH = 1.8   # m


@dataclass
class Car:
    approach: g.Approach
    t: float              # front bumper position along the approach, m (see Approach.point)
    speed: float          # m/s
    desired_speed: float = 12.0  # m/s, the speed this driver cruises at on an open road
    colour: int = 0       # palette index, used only for drawing
    length: float = CAR_LENGTH
    width: float = CAR_WIDTH

    @property
    def rear_t(self):
        return self.t - self.length

    def centre(self):
        """World position of the car's centre."""
        return self.approach.point(self.t - self.length / 2, g.LANE_WIDTH / 2)

    def has_exited(self):
        return self.rear_t > g.EXIT_T
