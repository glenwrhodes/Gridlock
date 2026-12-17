"""A single car travelling along one approach lane, and the car-following model it uses."""
from dataclasses import dataclass

from gridlock.sim import geometry as g

CAR_LENGTH = 4.5  # m
CAR_WIDTH = 1.8   # m

# Intelligent Driver Model (Treiber et al.) parameters.
MAX_ACCEL = 1.5     # a: m/s^2, comfortable acceleration
COMFORT_DECEL = 2.0  # b: m/s^2, comfortable braking
MIN_GAP = 2.0       # s0: m, bumper-to-bumper gap when stopped
HEADWAY = 1.2       # T: s, desired time gap to the car ahead
DELTA = 4           # how sharply acceleration falls off near the desired speed
MAX_DECEL = 9.0     # m/s^2, hard physical braking limit

# Brake lights: on below BRAKE_ON, off again above BRAKE_OFF (hysteresis stops flicker).
BRAKE_ON = -0.6     # m/s^2
BRAKE_OFF = -0.2    # m/s^2
STOPPED = 0.1       # m/s; a stopped car holds its brake lights on


def desired_gap(v, dv):
    """IDM desired bumper-to-bumper gap s* for speed v closing at dv (v - v_leader)."""
    return MIN_GAP + max(0.0, v * HEADWAY + v * dv / (2 * (MAX_ACCEL * COMFORT_DECEL) ** 0.5))


def idm_accel(v, v0, gap=None, dv=0.0):
    """IDM acceleration for a car at speed v with desired speed v0.

    gap: bumper-to-bumper distance to the car ahead in metres, or None for an open road.
    dv:  v - v_leader (positive when closing in).
    Clamped to the physical braking limit.
    """
    a = MAX_ACCEL * (1 - (v / v0) ** DELTA)
    if gap is not None:
        a -= MAX_ACCEL * (desired_gap(v, dv) / max(gap, 0.01)) ** 2
    return max(a, -MAX_DECEL)


def equilibrium_gap(v, v0):
    """Steady following gap at speed v behind a leader also going v."""
    ratio = 1 - (v / v0) ** DELTA
    return desired_gap(v, 0.0) / ratio ** 0.5 if ratio > 0 else float("inf")


@dataclass
class Car:
    approach: g.Approach
    t: float              # front bumper position along the approach, m (see Approach.point)
    speed: float          # m/s
    desired_speed: float = 12.0  # m/s, the speed this driver cruises at on an open road
    colour: int = 0       # palette index, used only for drawing
    length: float = CAR_LENGTH
    width: float = CAR_WIDTH
    accel: float = 0.0    # m/s^2, from the last step
    braking: bool = False

    @property
    def rear_t(self):
        return self.t - self.length

    def centre(self):
        """World position of the car's centre."""
        return self.approach.point(self.t - self.length / 2, g.LANE_WIDTH / 2)

    def has_exited(self):
        return self.rear_t > g.EXIT_T

    def plan(self, leader):
        """Choose this step's acceleration given the car ahead (or None)."""
        if leader is None:
            self.accel = idm_accel(self.speed, self.desired_speed)
        else:
            self.accel = idm_accel(self.speed, self.desired_speed,
                                   gap=leader.rear_t - self.t, dv=self.speed - leader.speed)

    def move(self, dt):
        """Advance by dt with constant acceleration, never rolling backwards."""
        a, v = self.accel, self.speed
        if v + a * dt < 0:          # would stop part-way through the step
            self.t += v * v / (-2 * a)
            self.speed = 0.0
        else:
            self.t += v * dt + 0.5 * a * dt * dt
            self.speed = v + a * dt
        if self.speed < STOPPED or a < BRAKE_ON:
            self.braking = True
        elif a > BRAKE_OFF:
            self.braking = False
