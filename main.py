"""Gridlock: traffic intersection sim. © 2026 Tiny Moosh Games Inc.

    python main.py                          open the window (D toggles the debug view)
    python main.py --check                  start up headless, draw one frame, exit 0
    python main.py --frames DIR [--seconds N] [--fps F] [--seed S] [--debug]
                                            render frames offscreen to DIR/frame_00000.png ...
    --change T:SETTING=VALUE                change a setting at sim time T (any mode, repeatable)
        e.g. --change 30:green_ns=35 --change 60:rate_EB=900
        settings: green_ns green_ew yellow all_red rate_NB rate_SB rate_EB rate_WB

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


def run_check(seed, schedule):
    import pygame
    from gridlock.render.frame import Renderer, WIDTH, HEIGHT
    from gridlock.sim.world import Sim
    pygame.init()
    sim = Sim(seed=seed)
    schedule.run_until(sim, 3.0)
    surf = pygame.Surface((WIDTH, HEIGHT))
    renderer = Renderer()
    renderer.draw(surf, sim)
    renderer.draw(surf, sim, debug=True, interactive=True)
    pygame.quit()
    print("check ok")
    return 0


def run_frames(out_dir, seconds, fps, seed, debug, schedule):
    import pygame
    from gridlock.render.frame import Renderer, WIDTH, HEIGHT
    from gridlock.sim.world import Sim
    pygame.init()
    os.makedirs(out_dir, exist_ok=True)
    surf = pygame.Surface((WIDTH, HEIGHT))
    renderer = Renderer()
    sim = Sim(seed=seed)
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


def run_window(seed, debug, schedule, max_frames=None, before_frame=None):
    """The interactive window. Returns the App.

    Tests run this headless (dummy video driver) and use `before_frame(app, frame)` to post
    real pygame events into the queue, which the loop then handles like user input."""
    import pygame
    from gridlock.app import App
    from gridlock.render.frame import WIDTH, HEIGHT
    from gridlock.sim.world import Sim
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Gridlock")
    surf = pygame.Surface((WIDTH, HEIGHT))
    app = App(Sim(seed=seed), schedule, debug)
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
    args = p.parse_args(argv)
    schedule = Schedule(args.change)

    if args.check:
        headless()
        return run_check(args.seed, schedule)
    if args.frames:
        headless()
        return run_frames(args.frames, args.seconds, args.fps, args.seed, args.debug, schedule)
    run_window(args.seed, args.debug, schedule)
    return 0


if __name__ == "__main__":
    sys.exit(main())
