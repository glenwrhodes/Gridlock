"""Adjustable settings (signal timings, arrival rates) and scheduled changes. No pygame.

The side panel, the keyboard and `--change` all go through `set_value`, so they behave the same:
timings wait for the next signal phase, arrival rates apply at once.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Control:
    key: str
    label: str
    group: str
    lo: float
    hi: float
    step: float
    unit: str

    def clamp(self, value):
        value = min(self.hi, max(self.lo, value))
        return round(round(value / self.step) * self.step, 6)

    def format(self, value):
        text = f"{value:g}"
        return f"{text} s" if self.unit == "s" else f"{text}/h"


TIMING, ARRIVALS = "Signal timing", "Arrivals (cars per hour)"
CONTROLS = [
    Control("green_ns", "North-south green", TIMING, 5, 90, 1, "s"),
    Control("green_ew", "East-west green", TIMING, 5, 90, 1, "s"),
    Control("yellow", "Yellow", TIMING, 2, 6, 0.5, "s"),
    Control("all_red", "All red", TIMING, 0, 5, 0.5, "s"),
    Control("rate_NB", "Northbound", ARRIVALS, 0, 1500, 50, "/h"),
    Control("rate_SB", "Southbound", ARRIVALS, 0, 1500, 50, "/h"),
    Control("rate_EB", "Eastbound", ARRIVALS, 0, 1500, 50, "/h"),
    Control("rate_WB", "Westbound", ARRIVALS, 0, 1500, 50, "/h"),
]
BY_KEY = {c.key: c for c in CONTROLS}


def get(sim, key):
    """(value in effect now, value waiting for the next phase or None)."""
    if key.startswith("rate_"):
        return sim.spawner.rates[key[5:]], None
    active = getattr(sim.signal.timings, key)
    pending = sim.signal.pending
    if pending is not None and getattr(pending, key) != active:
        return active, getattr(pending, key)
    return active, None


def set_value(sim, key, value):
    """Set a control (clamped to its range and step). Returns the value actually used."""
    control = BY_KEY[key]
    value = control.clamp(value)
    if key.startswith("rate_"):
        sim.spawner.set_rate(key[5:], value, sim.time)
    else:
        sim.signal.set_timing(key, value)
    return value


def adjust(sim, key, steps):
    """Nudge a control by a whole number of its steps, starting from its latest value."""
    active, pending = get(sim, key)
    current = active if pending is None else pending
    return set_value(sim, key, current + steps * BY_KEY[key].step)


def parse_change(text):
    """'30:green_ns=35' -> (30.0, 'green_ns', 35.0). Raises ValueError if malformed."""
    try:
        when, rest = text.split(":", 1)
        key, value = rest.split("=", 1)
        when, value, key = float(when), float(value), key.strip()
    except ValueError:
        raise ValueError(f"bad change {text!r}: use TIME:SETTING=VALUE, e.g. 30:green_ns=35")
    if key not in BY_KEY:
        raise ValueError(f"unknown setting {key!r}; choose from {', '.join(BY_KEY)}")
    if when < 0:
        raise ValueError(f"bad change {text!r}: time must not be negative")
    return when, key, value


class Schedule:
    """Changes to apply at given sim times, e.g. for a scripted recording."""

    def __init__(self, changes=()):
        self.pending = sorted(changes, key=lambda c: c[0])
        self.applied = []  # (time applied, key, value used)

    def next_time(self):
        return self.pending[0][0] if self.pending else None

    def apply_due(self, sim):
        while self.pending and self.pending[0][0] <= sim.time + 1e-9:
            when, key, value = self.pending.pop(0)
            self.applied.append((sim.time, key, set_value(sim, key, value)))

    def run_until(self, sim, seconds):
        """Advance the sim to `seconds`, applying each change at its exact step."""
        self.apply_due(sim)
        while self.pending and self.pending[0][0] <= seconds:
            when, key, value = self.pending.pop(0)
            sim.advance_to(when)
            self.applied.append((sim.time, key, set_value(sim, key, value)))
        sim.advance_to(seconds)
