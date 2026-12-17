"""Composes one full frame: intersection view on the left, side panel on the right."""
import pygame

from gridlock.render.charts import draw_time_chart
from gridlock.render.debug import draw_debug, draw_legend
from gridlock.render.panel import GROUP_COLOUR, ControlPanel
from gridlock.render.scene import View, draw_cars, draw_intersection, draw_signals

WIDTH, HEIGHT = 1280, 720
PANEL_BG = (24, 27, 33)
TEXT = (225, 228, 232)
DIM = (130, 136, 146)
COPYRIGHT = "© 2026 Tiny Moosh Games Inc."


class Renderer:
    def __init__(self):
        pygame.font.init()
        self.view = View((0, 0, HEIGHT, HEIGHT))
        self.panel = pygame.Rect(HEIGHT, 0, WIDTH - HEIGHT, HEIGHT)
        self.font_title = pygame.font.Font(None, 64)
        self.font_body = pygame.font.Font(None, 26)
        self.font_small = pygame.font.Font(None, 22)
        self.controls = ControlPanel(self.panel, self.font_body, self.font_small, top=76)
        self._road = None  # the static road layer, drawn once

    def draw(self, surf, sim, debug=False, interactive=False):
        """`interactive` shows keyboard focus, hover and input hints (the window only)."""
        if self._road is None:
            self._road = pygame.Surface(self.view.rect.size)
            draw_intersection(self._road, View(self._road.get_rect()))
        surf.blit(self._road, self.view.rect)
        draw_cars(surf, self.view, sim.cars)
        draw_signals(surf, self.view, sim.light)
        if debug:
            draw_debug(surf, self.view, sim, self.font_small)
            draw_legend(surf, self.view.rect.x + 24, self.view.rect.y + 20, self.font_small)
        self._draw_panel(surf, sim, interactive)

    def _draw_panel(self, surf, sim, interactive):
        surf.fill(PANEL_BG, self.panel)
        x = self.panel.x + 32
        title = self.font_title.render("GRIDLOCK", True, TEXT)
        surf.blit(title, (x, 20))
        surf.blit(self.font_body.render("Traffic intersection sim", True, DIM),
                  (x + title.get_width() + 18, 40))
        self.controls.draw(surf, sim, interactive)
        y = self.controls.draw_stats(surf, sim, self.controls.bottom + 2)
        self._draw_charts(surf, sim, y + 34)
        label = self.font_small.render(COPYRIGHT, True, DIM)
        surf.blit(label, (self.panel.right - label.get_width() - 16,
                          self.panel.bottom - label.get_height() - 12))


    def _draw_charts(self, surf, sim, top):
        hist = sim.stats.history
        left, right = self.panel.x + 62, self.panel.right - 72
        h = 100
        charts = [("Throughput, cars per minute", 1), ("Average wait, seconds", 2)]
        for i, (title, idx) in enumerate(charts):
            rect = pygame.Rect(left, top + i * (h + 48), right - left, h)
            series = [(g, GROUP_COLOUR[g], [(s[0], s[idx]) for s in hist[g]])
                      for g in ("N-S", "E-W")]
            draw_time_chart(surf, rect, title, series, sim.time, sim.timing_changes,
                            self.font_small, show_key=(i == 0))