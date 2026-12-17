"""The simulation: advances everything by fixed time steps."""
from gridlock.sim import geometry as g
from gridlock.sim.car import Car

DT = 1 / 60          # s, fixed time step
CRUISE_SPEED = 12.0  # m/s (about 43 km/h)


class Sim:
    """Step 2: one eastbound car at a time, constant speed, no lights."""

    def __init__(self, speed=CRUISE_SPEED):
        self.speed = speed
        self.steps = 0
        self.cars = []
        self.spawned = 0
        self.exited = 0
        self._spawn()

    @property
    def time(self):
        return self.steps * DT

    def step(self):
        for car in self.cars:
            car.t += car.speed * DT
        before = len(self.cars)
        self.cars = [c for c in self.cars if not c.has_exited()]
        self.exited += before - len(self.cars)
        if not self.cars:
            self._spawn()
        self.steps += 1

    def advance_to(self, seconds):
        """Step until sim time reaches `seconds` (whole steps only)."""
        while self.steps < round(seconds / DT):
            self.step()

    def _spawn(self):
        self.cars.append(Car(g.APPROACH_BY_NAME["EB"], g.ENTRY_T, self.speed,
                             colour=self.spawned))
        self.spawned += 1
