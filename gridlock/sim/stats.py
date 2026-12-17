"""Throughput and wait-time measurements. Pure Python.

A car is counted when its front bumper crosses the stop line. Its wait is the time it spent
held up before that: queued on screen (below QUEUE_SPEED short of the stop line, the same rule
as the queue counts) plus any time spent waiting off screen to enter.

Rates and wait figures cover a rolling window (the last WINDOW seconds) so they react to
changes; totals count everything since the start.
"""
from collections import deque

WINDOW = 120.0  # s
MIN_ELAPSED = 10.0  # s; no rate is shown until this much time has passed


class Stats:
    def __init__(self, names, window=WINDOW):
        self.names = list(names)
        self.window = window
        self.recent = {n: deque() for n in self.names}  # (crossing time, wait) inside window
        self.total = {n: 0 for n in self.names}
        self.total_wait = {n: 0.0 for n in self.names}

    def record(self, name, time, wait):
        self.recent[name].append((time, wait))
        self.total[name] += 1
        self.total_wait[name] += wait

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
