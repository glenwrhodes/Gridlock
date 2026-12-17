"""Random car arrivals on each approach (a Poisson process per lane)."""


class Spawner:
    """Tracks the next arrival time on each approach.

    Gaps between arrivals are exponentially distributed with mean 3600 / rate_per_hour
    seconds. All randomness comes from the `rng` passed in, so a seeded rng repeats exactly.
    """

    def __init__(self, rng, approach_names, rate_per_hour):
        self.rng = rng
        self.rate_per_hour = rate_per_hour
        self.next_time = {name: self._gap() for name in approach_names}

    def _gap(self):
        if self.rate_per_hour <= 0:
            return float("inf")
        return self.rng.expovariate(self.rate_per_hour / 3600.0)

    def due(self, now):
        """Approach names with an arrival at or before `now`, in a fixed order.
        One entry per arrival, so a lane can appear twice if two arrivals fall in one step."""
        out = []
        for name in sorted(self.next_time):
            while self.next_time[name] <= now:
                out.append(name)
                self.next_time[name] += self._gap()
        return out
