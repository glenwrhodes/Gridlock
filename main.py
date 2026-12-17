"""Gridlock: traffic intersection sim. © 2026 Tiny Moosh Games Inc.

    python main.py                          open the window
    python main.py --check                  start up headless, draw one frame, exit 0
    python main.py --frames DIR [--seconds N] [--fps F]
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


def run_check():
    import pygame
    from gridlock.render.frame import Renderer, WIDTH, HEIGHT
    from gridlock.sim.world import Sim
    pygame.init()
    sim = Sim()
    sim.advance_to(3.0)
    surf = pygame.Surface((WIDTH, HEIGHT))
    Renderer().draw(surf, sim)
    pygame.quit()
    print("check ok")
    return 0


def run_frames(out_dir, seconds, fps):
    import pygame
    from gridlock.render.frame import Renderer, WIDTH, HEIGHT
    from gridlock.sim.world import Sim
    pygame.init()
    os.makedirs(out_dir, exist_ok=True)
    surf = pygame.Surface((WIDTH, HEIGHT))
    renderer = Renderer()
    sim = Sim()
    count = max(1, round(seconds * fps))
    for i in range(count):
        sim.advance_to(i / fps)
        renderer.draw(surf, sim)
        pygame.image.save(surf, os.path.join(out_dir, f"frame_{i:05d}.png"))
    pygame.quit()
    print(f"wrote {count} frames to {out_dir}")
    return 0


def run_window():
    import pygame
    from gridlock.render.frame import Renderer, WIDTH, HEIGHT
    from gridlock.sim.world import Sim
    pygame.init()
    sim = Sim()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Gridlock")
    surf = pygame.Surface((WIDTH, HEIGHT))
    renderer = Renderer()
    clock = pygame.time.Clock()
    elapsed = 0.0
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                running = False
        elapsed += min(clock.get_time() / 1000, 0.25)
        sim.advance_to(elapsed)
        renderer.draw(surf, sim)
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
    args = p.parse_args(argv)

    if args.check:
        headless()
        return run_check()
    if args.frames:
        headless()
        return run_frames(args.frames, args.seconds, args.fps)
    return run_window()


if __name__ == "__main__":
    sys.exit(main())
