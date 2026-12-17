"""Headless sweep over green splits to find the one with the lowest average wait. No pygame.

For each split (N-S green, E-W green) with a fixed total green time, the sim runs headless on
several seeds. Each run starts with empty roads, so the first `warmup` seconds are not scored;
the score is the average wait of every car that ARRIVES in the next `measure` seconds. Cars
that crossed the stop line count with their full wait; cars still queued (on screen or off)
when the run ends count with the wait they have had so far, so a split that never clears its
queue cannot look good just because those cars never got through.
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from statistics import mean

from gridlock.sim import geometry as g
from gridlock.sim.signal import Timings
from gridlock.sim.stats import GROUPS
from gridlock.sim.world import RUSH_HOUR, Sim  # noqa: F401  (RUSH_HOUR re-exported)

GROUP_OF = {n: grp for grp, names in GROUPS.items() for n in names}


@dataclass(frozen=True)
class RunResult:
    green_ns: float
    green_ew: float
    seed: int
    avg_all: float
    avg_ns: float
    avg_ew: float
    cars: int            # cars that arrived during the measured period
    still_waiting: int   # of those, how many had not crossed when the run ended


def waits_since(sim, t0):
    """{group: [wait]} for every car that arrived at or after t0, crossed or not."""
    out = {grp: [] for grp in GROUPS}
    stuck = 0
    for name, arrived, wait in sim.stats.log:
        if arrived is not None and arrived >= t0:
            out[GROUP_OF[name]].append(wait)
    for name in sim.lanes:
        for car in sim.lanes[name]:
            if car.t <= g.STOP_T and car.arrived >= t0:
                out[GROUP_OF[name]].append(car.wait)
                stuck += 1
        for arrival in sim.waiting[name]:
            if arrival.time >= t0:
                out[GROUP_OF[name]].append(sim.time - arrival.time)
                stuck += 1
    return out, stuck


def run_one(green_ns, green_ew, seed, warmup, measure, rates):
    sim = Sim(seed=seed, rate_per_hour=rates,
              timings=Timings(green_ns=green_ns, green_ew=green_ew))
    sim.advance_to(warmup + measure)
    waits, stuck = waits_since(sim, warmup)
    every = waits["N-S"] + waits["E-W"]

    def avg(ws):
        return sum(ws) / len(ws) if ws else 0.0
    return RunResult(green_ns, green_ew, seed, avg(every), avg(waits["N-S"]),
                     avg(waits["E-W"]), len(every), stuck)


def _run_job(job):
    return run_one(*job)


@dataclass(frozen=True)
class SplitResult:
    green_ns: float
    green_ew: float
    avg_all: float      # mean over seeds
    lo_all: float       # best seed
    hi_all: float       # worst seed
    avg_ns: float
    avg_ew: float
    runs: tuple


def splits_for(total_green, step=2, min_green=10):
    """[(ns, ew)] with ns + ew == total_green, each at least min_green."""
    out = []
    ns = min_green
    while total_green - ns >= min_green - 1e-9:
        out.append((ns, total_green - ns))
        ns += step
    return out


def sweep(splits, seeds, warmup, measure, rates, workers=None):
    """Run every split on every seed (in parallel). Returns [SplitResult] in split order."""
    jobs = [(ns, ew, seed, warmup, measure, rates) for ns, ew in splits for seed in seeds]
    if workers == 1:
        runs = [_run_job(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            runs = list(pool.map(_run_job, jobs))
    out = []
    for ns, ew in splits:
        mine = [r for r in runs if r.green_ns == ns and r.green_ew == ew]
        out.append(SplitResult(ns, ew,
                               avg_all=mean(r.avg_all for r in mine),
                               lo_all=min(r.avg_all for r in mine),
                               hi_all=max(r.avg_all for r in mine),
                               avg_ns=mean(r.avg_ns for r in mine),
                               avg_ew=mean(r.avg_ew for r in mine),
                               runs=tuple(mine)))
    return out


def duration_text(seconds):
    """600 -> '10 min', 40 -> '40 s'."""
    return f"{seconds / 60:g} min" if seconds % 60 == 0 else f"{seconds:g} s"


def best(results):
    return min(results, key=lambda r: r.avg_all)
