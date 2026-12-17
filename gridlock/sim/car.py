"""A single car travelling along one approach lane, and the car-following model it uses."""
from dataclasses import dataclass, field

from gridlock.sim import geometry as g
from gridlock.sim.signal import GREEN, YELLOW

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


STOP_LINE = "stop line"  # Car.reacting_to value when a red light is the binding obstacle
QUEUE_SPEED = 2.0        # m/s; a car below this, short of the stop line, counts as queued
FOLLOW_EFFECT = 0.15     # m/s^2; a leader slowing a car by more than this counts as followed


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


def can_stop_comfortably(v, distance):
    """True if a car at speed v can stop within `distance` metres braking at COMFORT_DECEL."""
    return v * v / (2 * COMFORT_DECEL) <= distance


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
    committed: bool = False  # decided to go through on yellow, so ignores the light
    wait: float = 0.0        # s held up so far: queued on screen plus time waiting off screen
    arrived: float = 0.0     # sim time the car arrived (joined the off-screen queue)
    # What set this step's acceleration: the Car ahead, STOP_LINE (the red light's virtual
    # stopped car), or None on an open road. Used by the debug view.
    reacting_to: object = field(default=None, compare=False, repr=False)

    @property
    def rear_t(self):
        return self.t - self.length

    def centre(self):
        """World position of the car's centre."""
        return self.approach.point(self.t - self.length / 2, g.LANE_WIDTH / 2)

    def has_exited(self):
        return self.rear_t > g.EXIT_T

    def is_queued(self):
        """Stopped or crawling, and not yet past the stop line."""
        return self.speed < QUEUE_SPEED and self.t <= g.STOP_T

    def obeys_light(self, light):
        """Does this car treat the stop line as a stopped car, given its light colour?

        Past the line: never. Green: no. Yellow: stop only if it can stop comfortably,
        otherwise commit and go through. Red: stop, unless it already committed on yellow."""
        if self.t > g.STOP_T or light == GREEN:
            self.committed = False
            return False
        if light == YELLOW and not self.committed:
            self.committed = not can_stop_comfortably(self.speed, g.STOP_T - self.t)
        return not self.committed

    def plan(self, leader, light=GREEN):
        """Choose this step's acceleration given the car ahead (or None) and its light."""
        v, v0 = self.speed, self.desired_speed
        a = idm_accel(v, v0)
        self.reacting_to = None
        if leader is not None:
            a_free = a
            a = idm_accel(v, v0, gap=leader.rear_t - self.t, dv=v - leader.speed)
            if a_free - a > FOLLOW_EFFECT:  # the car ahead is actually holding this one back
                self.reacting_to = leader
        if self.obeys_light(light):
            a_light = idm_accel(v, v0, gap=g.STOP_OBSTACLE_T - self.t, dv=v)
            if a_light < a:
                a = a_light
                self.reacting_to = STOP_LINE
        self.accel = a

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
