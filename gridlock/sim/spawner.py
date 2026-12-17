"""Random car arrivals on each approach (a Poisson process per lane)."""


class Spawner:
    """Tracks the next arrival time on each approach.

    Gaps between arrivals are exponentially distributed with mean 3600 / rate seconds, where
    rate is that approach's cars per hour. All randomness comes from the `rng` passed in, so a
    seeded rng repeats exactly. `rate_per_hour` is one number for every approach or a dict.
    """

    def __init__(self, rng, approach_names, rate_per_hour):
        self.rng = rng
        if isinstance(rate_per_hour, dict):
            self.rates = dict(rate_per_hour)
        else:
            self.rates = {name: rate_per_hour for name in approach_names}
        self.next_time = {name: self._gap(name) for name in approach_names}

    def _gap(self, name):
        rate = self.rates[name]
        if rate <= 0:
            return float("inf")
        return self.rng.expovariate(rate / 3600.0)

    def set_rate(self, name, rate_per_hour, now):
        """Change one approach's rate from time `now`. Arrivals are memoryless, so the next
        arrival can simply be redrawn at the new rate."""
        self.rates[name] = rate_per_hour
        self.next_time[name] = now + self._gap(name)

    def due(self, now):
        """Approach names with an arrival at or before `now`, in a fixed order.
        One entry per arrival, so a lane can appear twice if two arrivals fall in one step."""
        out = []
        for name in sorted(self.next_time):
            while self.next_time[name] <= now:
                out.append(name)
                self.next_time[name] += self._gap(name)
        return out
