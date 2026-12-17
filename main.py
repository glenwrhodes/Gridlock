"""Gridlock: traffic intersection sim. © 2026 Tiny Moosh Games Inc.

    python main.py                          open the window (D toggles the debug view)
    python main.py --check                  start up headless, draw one frame, exit 0
    python main.py --frames DIR [--seconds N] [--fps F] [--seed S] [--debug]
                                            render frames offscreen to DIR/frame_00000.png ...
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


def run_check(seed):
    import pygame
    from gridlock.render.frame import Renderer, WIDTH, HEIGHT
    from gridlock.sim.world import Sim
    pygame.init()
    sim = Sim(seed=seed)
    sim.advance_to(3.0)
    surf = pygame.Surface((WIDTH, HEIGHT))
    renderer = Renderer()
    renderer.draw(surf, sim)
    renderer.draw(surf, sim, debug=True)
    pygame.quit()
    print("check ok")
    return 0


def run_frames(out_dir, seconds, fps, seed, debug=False):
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
        sim.advance_to(i / fps)
        renderer.draw(surf, sim, debug)
        pygame.image.save(surf, os.path.join(out_dir, f"frame_{i:05d}.png"))
    pygame.quit()
    print(f"wrote {count} frames to {out_dir}")
    return 0


def run_window(seed):
    import pygame
    from gridlock.render.frame import Renderer, WIDTH, HEIGHT
    from gridlock.sim.world import Sim
    pygame.init()
    sim = Sim(seed=seed)
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Gridlock")
    surf = pygame.Surface((WIDTH, HEIGHT))
    renderer = Renderer()
    clock = pygame.time.Clock()
    elapsed = 0.0
    debug = False
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_d:
                debug = not debug
        elapsed += min(clock.get_time() / 1000, 0.25)
        sim.advance_to(elapsed)
        renderer.draw(surf, sim, debug)
        screen.blit(surf, (0, 0))
        pygame.display.flip()
        clock.tick(FPS)
    pygame.quit()
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Gridlock traffic intersection sim")
    p.add_argument("--check", action="store_true", help="start headless, draw a frame, exit")
    p.add_argument("--frames", metavar="DIR", help="save rendered frames as PNGs to DIR")
    p.add_argument("--seconds", type=float, default=8.0, help="length of a --frames run")
    p.add_argument("--fps", type=int, default=FPS, help="frames per second for --frames")
    p.add_argument("--seed", type=int, default=1, help="random seed; the same seed repeats a run")
    p.add_argument("--debug", action="store_true",
                   help="draw the debug overlay in --frames output (press D in the window)")
    args = p.parse_args(argv)

    if args.check:
        headless()
        return run_check(args.seed)
    if args.frames:
        headless()
        return run_frames(args.frames, args.seconds, args.fps, args.seed, args.debug)
    return run_window(args.seed)


if __name__ == "__main__":
    sys.exit(main())
