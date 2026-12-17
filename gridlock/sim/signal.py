"""Fixed-time two-phase traffic signal: north-south, then east-west."""
from dataclasses import dataclass, replace

GREEN, YELLOW, RED = "green", "yellow", "red"
NS, EW = "NS", "EW"
AXIS_OF = {"NB": NS, "SB": NS, "EB": EW, "WB": EW}


@dataclass
class Timings:
    green_ns: float = 20.0  # s
    green_ew: float = 20.0  # s
    yellow: float = 3.5     # s
    all_red: float = 2.0    # s, both directions red so the crossing can clear

    @property
    def cycle(self):
        return self.green_ns + self.green_ew + 2 * (self.yellow + self.all_red)


class SignalController:
    """Cycles NS green -> NS yellow -> all red -> EW green -> EW yellow -> all red."""

    def __init__(self, timings=None):
        self.timings = timings or Timings()
        self.pending = None  # new Timings waiting for the next phase change
        self.phase = 0
        self.elapsed = 0.0  # seconds into the current phase

    def set_timing(self, field, value):
        """Change one timing. The phase running now keeps its length; the new value is used
        from the next phase change on."""
        base = self.pending or self.timings
        new = replace(base, **{field: value})
        self.pending = None if new == self.timings else new

    def phases(self):
        t = self.timings
        return [(NS, GREEN, t.green_ns), (NS, YELLOW, t.yellow), (None, RED, t.all_red),
                (EW, GREEN, t.green_ew), (EW, YELLOW, t.yellow), (None, RED, t.all_red)]

    def step(self, dt):
        self.elapsed += dt
        while True:
            duration = self.phases()[self.phase][2]
            if self.elapsed < duration - 1e-9:
                break
            self.elapsed -= duration
            self.phase = (self.phase + 1) % 6
            if self.pending is not None:
                self.timings, self.pending = self.pending, None

    def axis_state(self, axis):
        active, colour, _ = self.phases()[self.phase]
        return colour if active == axis else RED

    def state(self, approach_name):
        """'green', 'yellow' or 'red' for the given approach."""
        return self.axis_state(AXIS_OF[approach_name])

    def remaining(self):
        """Seconds left in the current phase."""
        return self.phases()[self.phase][2] - self.elapsed
