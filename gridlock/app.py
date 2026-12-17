"""The interactive app: owns the sim and renderer and turns pygame events into actions."""
import pygame

from gridlock.controls import Schedule
from gridlock.render.frame import Renderer


class App:
    def __init__(self, sim, schedule=None, debug=False):
        self.sim = sim
        self.schedule = schedule or Schedule()
        self.debug = debug
        self.renderer = Renderer()
        self.running = True

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_d:
            self.debug = not self.debug
        else:
            self.renderer.controls.handle_event(event, self.sim)

    def process_events(self):
        """Read and handle everything waiting in pygame's event queue."""
        for event in pygame.event.get():
            self.handle(event)

    def advance(self, seconds):
        """Run the sim to `seconds`, applying any scheduled changes on the way."""
        self.schedule.run_until(self.sim, seconds)

    def draw(self, surf):
        self.renderer.draw(surf, self.sim, self.debug, interactive=True)
