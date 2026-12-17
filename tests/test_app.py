"""Drive the real window loop headless by posting mouse and key events into pygame's queue."""
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

import main  # noqa: E402
from gridlock import controls  # noqa: E402
from gridlock.controls import Schedule  # noqa: E402
from gridlock.render.frame import HEIGHT, WIDTH  # noqa: E402
from gridlock.render.panel import ACCENT  # noqa: E402


def row(app, key):
    for c, rect, minus, plus in app.renderer.controls.rows:
        if c.key == key:
            return rect, minus, plus
    raise KeyError(key)


def click(pos):
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos, button=1))


def key(k, mod=0):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode="", scancode=0))
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=k, mod=mod, unicode="", scancode=0))


def run(script, max_frames=60):
    """Run the window loop headless; script[frame](app) posts that frame's events."""
    def before_frame(app, frame):
        if frame in script:
            script[frame](app)
    return main.run_window(seed=1, debug=False, schedule=Schedule(), max_frames=max_frames,
                           before_frame=before_frame)


class WindowInputTest(unittest.TestCase):
    def test_mouse_and_keys_change_settings(self):
        def clicks(app):
            for _ in range(3):
                click(row(app, "green_ns")[2].center)     # + three times

        def keys(app):
            key(pygame.K_DOWN)                            # select east-west green
            key(pygame.K_RIGHT, pygame.KMOD_LSHIFT)       # +5 with shift

        def wheel(app):
            pos = row(app, "rate_EB")[0].center
            pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0),
                                                 buttons=(0, 0, 0)))
            pygame.event.post(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-2, flipped=False))

        app = run({0: clicks, 1: keys, 2: wheel, 3: lambda a: key(pygame.K_d),
                   4: lambda a: pygame.event.post(pygame.event.Event(pygame.QUIT))})
        self.assertFalse(app.running)                    # QUIT ended the loop
        self.assertEqual(controls.get(app.sim, "green_ns"), (20, 23))
        self.assertEqual(controls.get(app.sim, "green_ew"), (20, 25))
        self.assertEqual(controls.get(app.sim, "rate_EB"), (400, None))  # 500 - 2 notches
        self.assertTrue(app.debug)                       # D toggled the debug view

    def test_minus_stops_at_the_bottom_of_the_range(self):
        def clicks(app):
            for _ in range(8):
                click(row(app, "all_red")[1].center)
        app = run({0: clicks, 1: lambda a: key(pygame.K_ESCAPE)})
        self.assertFalse(app.running)
        self.assertEqual(controls.get(app.sim, "all_red"), (2, 0))

    def test_clicks_outside_the_controls_do_nothing(self):
        app = run({0: lambda a: (click((360, 360)), click((900, 40))),
                   1: lambda a: key(pygame.K_ESCAPE)})
        self.assertIsNone(app.sim.signal.pending)

    def test_panel_shows_the_pending_value(self):
        shots = {}

        def grab(app):  # what the window showed after the click was handled
            shots["screen"] = pygame.display.get_surface().copy()
            shots["rect"] = row(app, "green_ns")[0]
            key(pygame.K_ESCAPE)

        run({0: lambda a: click(row(a, "green_ns")[2].center), 1: grab})
        surf, rect = shots["screen"], shots["rect"]
        self.assertEqual(surf.get_size(), (WIDTH, HEIGHT))
        colours = {tuple(surf.get_at((x, y)))[:3] for x in range(rect.left, rect.right)
                   for y in range(rect.top, rect.bottom)}
        self.assertIn(ACCENT, colours)                   # "next: 21 s" drawn in the accent


if __name__ == "__main__":
    unittest.main()
