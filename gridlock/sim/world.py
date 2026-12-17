"""The simulation: advances everything by fixed time steps."""
import random

from gridlock.sim import geometry as g
from gridlock.sim.car import Car
from gridlock.sim.spawner import Spawner

DT = 1 / 60              # s, fixed time step
CRUISE_SPEED = 12.0      # m/s (about 43 km/h), the average desired speed
SPEED_SPREAD = 0.15      # each driver's desired speed is within +/-15% of the average
ARRIVALS_PER_HOUR = 600  # per approach


class Sim:
    """Step 3: random arrivals on all four approaches. Cars drive at their own constant
    desired speed and ignore each other and the stop lines."""

    def __init__(self, seed=1, rate_per_hour=ARRIVALS_PER_HOUR, cruise_speed=CRUISE_SPEED):
        self.rng = random.Random(seed)
        self.cruise_speed = cruise_speed
        self.spawner = Spawner(self.rng, [ap.name for ap in g.APPROACHES], rate_per_hour)
        self.steps = 0
        self.cars = []
        self.spawned = 0
        self.exited = 0

    @property
    def time(self):
        return self.steps * DT

    def step(self):
        self.steps += 1
        for name in self.spawner.due(self.time):
            self._spawn(name)
        for car in self.cars:
            car.t += car.speed * DT
        before = len(self.cars)
        self.cars = [c for c in self.cars if not c.has_exited()]
        self.exited += before - len(self.cars)

    def advance_to(self, seconds):
        """Step until sim time reaches `seconds` (whole steps only)."""
        while self.steps < round(seconds / DT):
            self.step()

    def _spawn(self, approach_name):
        desired = self.cruise_speed * self.rng.uniform(1 - SPEED_SPREAD, 1 + SPEED_SPREAD)
        self.cars.append(Car(g.APPROACH_BY_NAME[approach_name], g.ENTRY_T, desired,
                             desired_speed=desired, colour=self.rng.randrange(1 << 16)))
        self.spawned += 1
