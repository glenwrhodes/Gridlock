"""Gridlock: traffic intersection sim. © 2026 Tiny Moosh Games Inc.

    python main.py                          open the window (D toggles the debug view)
    python main.py --check                  start up headless, draw one frame, exit 0
    python main.py --frames DIR [--seconds N] [--fps F] [--seed S] [--debug]
                                            render frames offscreen to DIR/frame_00000.png ...
    --change T:SETTING=VALUE                change a setting at sim time T (any mode, repeatable)
        e.g. --change 30:green_ns=35 --change 60:rate_EB=900
        settings: green_ns green_ew yellow all_red rate_NB rate_SB rate_EB rate_WB
    --rush-hour                             north-south 900 cars/h, east-west 300 (any mode)
    python main.py --sweep OUT.png [--rush-hour] [--seeds 5] [--total-green 80]
                                            find the best green split, save a chart

In the window: click - / + or scroll over a row; Up/Down pick a row, Left/Right change it
(Shift for x5). Timing changes start at the next signal phase; arrival rates apply at once.
"""
import argparse
import os
import sys

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

FPS = 60


def headless():
    """Use SDL's dummy drivers so nothing ever appears on screen."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"


def make_sim(seed, rush=False):
    from gridlock.sim.world import ARRIVALS_PER_HOUR, RUSH_HOUR, Sim
    return Sim(seed=seed, rate_per_hour=RUSH_HOUR if rush else ARRIVALS_PER_HOUR)


def run_check(seed, schedule, rush=False):
    import pygame
    from gridlock.render.frame import Renderer, WIDTH, HEIGHT
    pygame.init()
    sim = make_sim(seed, rush)
    schedule.run_until(sim, 3.0)
    surf = pygame.Surface((WIDTH, HEIGHT))
    renderer = Renderer()
    renderer.draw(surf, sim)
    renderer.draw(surf, sim, debug=True, interactive=True)
    pygame.quit()
    print("check ok")
    return 0


def run_frames(out_dir, seconds, fps, seed, debug, schedule, rush=False):
    import pygame
    from gridlock.render.frame import Renderer, WIDTH, HEIGHT
    pygame.init()
    os.makedirs(out_dir, exist_ok=True)
    surf = pygame.Surface((WIDTH, HEIGHT))
    renderer = Renderer()
    sim = make_sim(seed, rush)
    count = max(1, round(seconds * fps))
    for i in range(count):
        schedule.run_until(sim, i / fps)
        renderer.draw(surf, sim, debug)
        pygame.image.save(surf, os.path.join(out_dir, f"frame_{i:05d}.png"))
    pygame.quit()
    for when, key, value in schedule.applied:
        print(f"  t={when:6.2f}s  {key} = {value:g}")
    print(f"wrote {count} frames to {out_dir}")
    return 0


def run_window(seed, debug, schedule, max_frames=None, before_frame=None, rush=False):
    """The interactive window. Returns the App.

    Tests run this headless (dummy video driver) and use `before_frame(app, frame)` to post
    real pygame events into the queue, which the loop then handles like user input."""
    import pygame
    from gridlock.app import App
    from gridlock.render.frame import WIDTH, HEIGHT
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Gridlock")
    surf = pygame.Surface((WIDTH, HEIGHT))
    app = App(make_sim(seed, rush), schedule, debug)
    clock = pygame.time.Clock()
    elapsed = 0.0
    frames = 0
    while app.running and (max_frames is None or frames < max_frames):
        if before_frame:
            before_frame(app, frames)
        app.process_events()
        elapsed += min(clock.get_time() / 1000, 0.25)
        app.advance(elapsed)
        app.draw(surf)
        screen.blit(surf, (0, 0))
        pygame.display.flip()
        clock.tick(FPS)
        frames += 1
    pygame.quit()
    return app


def run_sweep(png, rush, n_seeds, warmup, measure, total_green, step):
    """Run every green split headless on several seeds, print the table, save a chart."""
    import time
    from gridlock import sweep
    from gridlock.sim.signal import Timings
    from gridlock.sim.world import ARRIVALS_PER_HOUR, RUSH_HOUR
    rates = RUSH_HOUR if rush else ARRIVALS_PER_HOUR
    seeds = tuple(range(1, n_seeds + 1))
    splits = sweep.splits_for(total_green, step=step)
    base = Timings()
    t0 = time.time()
    results = sweep.sweep(splits + [(base.green_ns, base.green_ew)], seeds, warmup, measure,
                          rates)
    baseline = results.pop()  # today's timings, run on the same seeds for comparison
    best = sweep.best(results)
    print(f"{len(splits)} splits x {len(seeds)} seeds: {sweep.duration_text(warmup)} warm-up, "
          f"then cars arriving over {sweep.duration_text(measure)} "
          f"({time.time() - t0:.0f} s).  Average wait (s):")
    print("   N-S  E-W   all cars  (best-worst seed)   N-S cars  E-W cars")
    for r in [baseline] + results:
        mark = "  <- best" if r is best else ("  (today)" if r is baseline else "")
        print(f"  {r.green_ns:4g} {r.green_ew:4g}   {r.avg_all:7.1f}   ({r.lo_all:6.1f}-"
              f"{r.hi_all:6.1f})     {r.avg_ns:7.1f}   {r.avg_ew:7.1f}{mark}")
    if rush:
        label = (f"rush hour (N-S {RUSH_HOUR['NB']}/h, E-W {RUSH_HOUR['EB']}/h "
                 f"per approach)")
    else:
        label = f"{ARRIVALS_PER_HOUR} cars/h on every approach"
    headless()
    from gridlock.render.sweep_chart import draw_sweep_chart
    os.makedirs(os.path.dirname(os.path.abspath(png)), exist_ok=True)
    draw_sweep_chart(png, results, best, baseline, total_green, seeds, warmup, measure, label)
    print(f"best split: N-S {best.green_ns:g} s / E-W {best.green_ew:g} s "
          f"({best.avg_all:.1f} s vs {baseline.avg_all:.1f} s today). Chart: {png}")
    return 0


def main(argv=None):
    from gridlock.controls import Schedule, parse_change

    def change(text):
        try:
            return parse_change(text)
        except ValueError as e:
            raise argparse.ArgumentTypeError(str(e))

    p = argparse.ArgumentParser(description="Gridlock traffic intersection sim")
    p.add_argument("--check", action="store_true", help="start headless, draw a frame, exit")
    p.add_argument("--frames", metavar="DIR", help="save rendered frames as PNGs to DIR")
    p.add_argument("--seconds", type=float, default=8.0, help="length of a --frames run")
    p.add_argument("--fps", type=int, default=FPS, help="frames per second for --frames")
    p.add_argument("--seed", type=int, default=1, help="random seed; the same seed repeats a run")
    p.add_argument("--debug", action="store_true",
                   help="draw the debug overlay (press D in the window to toggle)")
    p.add_argument("--change", type=change, action="append", default=[],
                   metavar="T:SETTING=VALUE",
                   help="change a setting at sim time T, e.g. 30:green_ns=35 (repeatable)")
    p.add_argument("--rush-hour", action="store_true",
                   help="north-south 900 cars/h per approach, east-west 300 (any mode)")
    p.add_argument("--sweep", metavar="PNG",
                   help="find the best green split headless, print a table, save a chart")
    p.add_argument("--seeds", type=int, default=5, help="seeds per split for --sweep")
    p.add_argument("--warmup", type=float, default=600,
                   help="unscored start of each --sweep run (default 10 min)")
    p.add_argument("--measure", type=float, default=1200,
                   help="--sweep scores cars arriving over this long after warm-up (20 min)")
    p.add_argument("--total-green", type=float, default=80,
                   help="N-S + E-W green that --sweep divides up (default 80 s)")
    p.add_argument("--step", type=float, default=2, help="split step in seconds for --sweep")
    args = p.parse_args(argv)
    schedule = Schedule(args.change)

    if args.sweep:
        return guarded(run_sweep, args.sweep, args.rush_hour, args.seeds, args.warmup,
                       args.measure, args.total_green, args.step)
    if args.check:
        headless()
        return guarded(run_check, args.seed, schedule, args.rush_hour)
    if args.frames:
        headless()
        return guarded(run_frames, args.frames, args.seconds, args.fps, args.seed, args.debug,
                       schedule, args.rush_hour)
    run_window(args.seed, args.debug, schedule, rush=args.rush_hour)
    return 0


def guarded(fn, *args):
    """Run a windowless mode. Any error is written to gridlock-error.log (and stderr, when
    there is one) and becomes exit code 1, so the packaged --windowed exe never shows an
    error box that would hang an automated run."""
    try:
        return fn(*args)
    except Exception:
        import traceback
        text = traceback.format_exc()
        with open("gridlock-error.log", "w", encoding="utf-8") as f:
            f.write(text)
        if sys.stderr:
            sys.stderr.write(text)
        return 1


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()  # --sweep's worker processes in the packaged exe
    sys.exit(main())
