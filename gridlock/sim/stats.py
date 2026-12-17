"""Throughput and wait-time measurements. Pure Python.

A car is counted when its front bumper crosses the stop line. Its wait is the time it spent
held up before that: queued on screen (below QUEUE_SPEED short of the stop line, the same rule
as the queue counts) plus any time spent waiting off screen to enter.

Rates and wait figures cover a rolling window (the last WINDOW seconds) so they react to
changes; totals count everything since the start. Every SAMPLE_EVERY seconds the north-south
and east-west figures are added to `history` for the charts.
"""
from collections import deque

WINDOW = 120.0       # s
MIN_ELAPSED = 10.0   # s; no rate is shown until this much time has passed
SAMPLE_EVERY = 5.0   # s between chart samples
GROUPS = {"N-S": ["NB", "SB"], "E-W": ["EB", "WB"]}


class Stats:
    def __init__(self, names, window=WINDOW):
        self.names = list(names)
        self.window = window
        self.recent = {n: deque() for n in self.names}  # (crossing time, wait) inside window
        self.total = {n: 0 for n in self.names}
        self.total_wait = {n: 0.0 for n in self.names}
        self.log = []  # (approach, arrival time, wait) for every car that crossed
        # history[group] = list of (time, cars per minute or None, average wait or None)
        self.history = {g: [] for g in GROUPS}
        self._next_sample = SAMPLE_EVERY

    def record(self, name, time, wait, arrived=None):
        self.recent[name].append((time, wait))
        self.log.append((name, arrived, wait))
        self.total[name] += 1
        self.total_wait[name] += wait

    def maybe_sample(self, now):
        """Add a chart sample if one is due."""
        while now + 1e-9 >= self._next_sample:
            t = self._next_sample
            for group, names in GROUPS.items():
                self.history[group].append(
                    (t, self.per_minute(names, now), self.avg_wait(names, now)))
            self._next_sample += SAMPLE_EVERY

    def _trim(self, now):
        cutoff = now - self.window
        for q in self.recent.values():
            while q and q[0][0] <= cutoff:
                q.popleft()

    def _samples(self, names, now):
        self._trim(now)
        return [w for n in names for _, w in self.recent[n]]

    def per_minute(self, names, now):
        """Cars per minute over the window (or since the start, early on). None if too early."""
        elapsed = min(now, self.window)
        if elapsed < MIN_ELAPSED:
            return None
        return len(self._samples(names, now)) * 60.0 / elapsed

    def avg_wait(self, names, now):
        waits = self._samples(names, now)
        return sum(waits) / len(waits) if waits else None

    def max_wait(self, names, now):
        waits = self._samples(names, now)
        return max(waits) if waits else None

    def count(self, names):
        return sum(self.total[n] for n in names)
