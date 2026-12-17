"""The simulation: advances everything by fixed time steps."""
import random
from collections import namedtuple

from gridlock.sim import geometry as g
from gridlock.sim.car import COMFORT_DECEL, Car, desired_gap, idm_accel
from gridlock.sim.signal import GREEN, SignalController
from gridlock.sim.spawner import Spawner
from gridlock.sim.stats import Stats

DT = 1 / 60              # s, fixed time step
CRUISE_SPEED = 12.0      # m/s (about 43 km/h), the average desired speed
SPEED_SPREAD = 0.15      # each driver's desired speed is within +/-15% of the average
ARRIVALS_PER_HOUR = 500  # per approach; 20 s / 20 s greens carry this with room to spare
RUSH_HOUR = {"NB": 900, "SB": 900, "EB": 300, "WB": 300}  # cars per hour, --rush-hour
COLOUR_COUNT = 8         # cars get a palette index in range(COLOUR_COUNT)
ENTRY_GAP_FACTOR = 2.0   # a waiting car enters once the gap is this many times its desired gap

Arrival = namedtuple("Arrival", "time desired_speed")  # a car waiting off screen to enter


class Sim:
    """Random arrivals on all four approaches, IDM car following within each lane, and a
    two-phase fixed-time signal. `lights=False` runs with no signal (everything green)."""

    def __init__(self, seed=1, rate_per_hour=ARRIVALS_PER_HOUR, cruise_speed=CRUISE_SPEED,
                 lights=True, timings=None):
        self.rng = random.Random(seed)
        self.signal = SignalController(timings) if lights else None
        self.cruise_speed = cruise_speed
        names = [ap.name for ap in g.APPROACHES]
        self.spawner = Spawner(self.rng, names, rate_per_hour)
        self.lanes = {n: [] for n in names}    # cars in each lane, front first
        self.waiting = {n: [] for n in names}  # Arrivals queued off screen, oldest first
        self.stats = Stats(names)
        self.timing_changes = []  # (sim time a new timing took effect, {field: (old, new)})
        self.steps = 0
        self.spawned = 0
        self.exited = 0

    @property
    def time(self):
        return self.steps * DT

    @property
    def cars(self):
        return [c for lane in self.lanes.values() for c in lane]

    def step(self):
        self.steps += 1
        if self.signal:
            old = self.signal.timings
            self.signal.step(DT)
            if self.signal.timings is not old:
                new = self.signal.timings
                diff = {f: (getattr(old, f), getattr(new, f)) for f in vars(new)
                        if getattr(old, f) != getattr(new, f)}
                self.timing_changes.append((self.time, diff))
        for name in self.spawner.due(self.time):
            desired = self.cruise_speed * self.rng.uniform(1 - SPEED_SPREAD, 1 + SPEED_SPREAD)
            self.waiting[name].append(Arrival(self.time, desired))
        for name in self.lanes:
            if self.waiting[name]:
                self._try_enter(name)
        for name, lane in self.lanes.items():
            light = self.light(name)
            for i, car in enumerate(lane):
                car.plan(lane[i - 1] if i else None, light)
        for name, lane in self.lanes.items():
            for car in lane:
                if car.is_queued():
                    car.wait += DT
                before = car.t
                car.move(DT)
                if before <= g.STOP_T < car.t:
                    self.stats.record(name, self.time, car.wait, car.arrived)
            while lane and lane[0].has_exited():
                lane.pop(0)
                self.exited += 1
        self.stats.maybe_sample(self.time)

    def queue_length(self, name):
        """(cars queued on screen before the stop line, cars waiting off screen to enter)."""
        return sum(1 for c in self.lanes[name] if c.is_queued()), len(self.waiting[name])

    def light(self, name):
        """Current light colour for an approach."""
        return self.signal.state(name) if self.signal else GREEN

    def advance_to(self, seconds):
        """Step until sim time reaches `seconds` (whole steps only)."""
        while self.steps < round(seconds / DT):
            self.step()

    def add_car(self, name, t, speed, desired_speed=None, colour=0):
        """Place a car directly (behind any already in that lane). Used by tests and demos."""
        car = Car(g.APPROACH_BY_NAME[name], t, speed,
                  desired_speed=desired_speed or speed or self.cruise_speed, colour=colour,
                  arrived=self.time)
        self.lanes[name].append(car)
        return car

    def _try_enter(self, name):
        """Let the first waiting car onto the road if the lane entrance has room.

        A car arrives from further up the road at its own desired speed if it could then slow
        down behind the car ahead with no more than comfortable braking. Otherwise it enters
        at the speed of the car ahead once there is a generous gap, or keeps waiting."""
        lane = self.lanes[name]
        arrival = self.waiting[name][0]
        desired = speed = arrival.desired_speed
        last = lane[-1] if lane else None
        if last is not None:
            gap = last.rear_t - g.ENTRY_T
            if idm_accel(desired, desired, gap, desired - last.speed) < -COMFORT_DECEL:
                speed = min(desired, last.speed)
                if gap < ENTRY_GAP_FACTOR * desired_gap(speed, 0.0):
                    return
        self.waiting[name].pop(0)
        colour = self.rng.randrange(COLOUR_COUNT)
        if last is not None and colour == last.colour:  # neighbours never share a colour
            colour = (colour + 1 + self.rng.randrange(COLOUR_COUNT - 1)) % COLOUR_COUNT
        lane.append(Car(g.APPROACH_BY_NAME[name], g.ENTRY_T, speed, desired_speed=desired,
                        colour=colour, wait=self.time - arrival.time, arrived=arrival.time))
        self.spawned += 1
