"""Side panel controls: signal timings and arrival rates, driven by mouse and keyboard."""
import pygame

from gridlock import controls
from gridlock.sim.signal import EW, GREEN, NS, RED, YELLOW

TEXT = (225, 228, 232)
DIM = (130, 136, 146)
ACCENT = (255, 196, 70)      # values waiting for the next phase
ROW_SELECTED = (40, 46, 58)
ROW_HOVER = (32, 37, 46)
BUTTON = (52, 58, 70)
BUTTON_EDGE = (88, 96, 112)
LAMP = {GREEN: (70, 235, 120), YELLOW: (255, 200, 40), RED: (255, 64, 50)}
AXIS_NAME = {NS: "North-south", EW: "East-west"}

ROW_H = 28
ROW_GAP = 2


class ControlPanel:
    def __init__(self, rect, font, font_small, top):
        self.rect = pygame.Rect(rect)
        self.font, self.font_small = font, font_small
        self.selected = 0     # keyboard focus (index into controls.CONTROLS)
        self.hover = None     # row under the mouse
        self.rows = []        # (control, row rect, minus rect, plus rect)
        self.headers = []     # (text, y)
        x0, x1 = self.rect.x + 32, self.rect.right - 32
        self.status_y = top
        y = top + 36
        for group in (controls.TIMING, controls.ARRIVALS):
            self.headers.append((group.upper(), y))
            y += 24
            for c in (c for c in controls.CONTROLS if c.group == group):
                row = pygame.Rect(x0 - 8, y, x1 - x0 + 16, ROW_H)
                plus = pygame.Rect(row.right - 34, y + 2, 28, ROW_H - 4)
                minus = pygame.Rect(plus.x - 34, y + 2, 28, ROW_H - 4)
                self.rows.append((c, row, minus, plus))
                y += ROW_H + ROW_GAP
            y += 12
        self.hint_y = y
        self.bottom = y + 22

    # ---- input -------------------------------------------------------------------------
    def _row_at(self, pos):
        for i, (_, row, _, _) in enumerate(self.rows):
            if row.collidepoint(pos):
                return i
        return None

    def handle_event(self, event, sim):
        """Apply a pygame event to the sim's settings. Returns True if the panel used it."""
        if event.type == pygame.MOUSEMOTION:
            self.hover = self._row_at(event.pos)
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            i = self._row_at(event.pos)
            if i is None:
                return False
            self.selected = i
            c, _, minus, plus = self.rows[i]
            if minus.collidepoint(event.pos):
                controls.adjust(sim, c.key, -1)
            elif plus.collidepoint(event.pos):
                controls.adjust(sim, c.key, +1)
            return True
        if event.type == pygame.MOUSEWHEEL and self.hover is not None and event.y:
            controls.adjust(sim, self.rows[self.hover][0].key, event.y)
            return True
        if event.type == pygame.KEYDOWN:
            big = 5 if event.mod & pygame.KMOD_SHIFT else 1
            if event.key == pygame.K_UP:
                self.selected = (self.selected - 1) % len(self.rows)
            elif event.key == pygame.K_DOWN:
                self.selected = (self.selected + 1) % len(self.rows)
            elif event.key in (pygame.K_LEFT, pygame.K_MINUS, pygame.K_KP_MINUS):
                controls.adjust(sim, self.rows[self.selected][0].key, -big)
            elif event.key in (pygame.K_RIGHT, pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                controls.adjust(sim, self.rows[self.selected][0].key, +big)
            else:
                return False
            return True
        return False

    # ---- drawing -----------------------------------------------------------------------
    def draw(self, surf, sim, interactive=True):
        x = self.rect.x + 32
        self._draw_status(surf, sim, x, self.status_y)
        for text, y in self.headers:
            surf.blit(self.font_small.render(text, True, DIM), (x, y))
        for i, (c, row, minus, plus) in enumerate(self.rows):
            if interactive and i == self.selected:
                pygame.draw.rect(surf, ROW_SELECTED, row, border_radius=5)
            elif interactive and i == self.hover:
                pygame.draw.rect(surf, ROW_HOVER, row, border_radius=5)
            label = self.font.render(c.label, True, TEXT)
            surf.blit(label, (x, row.centery - label.get_height() // 2))
            active, pending = controls.get(sim, c.key)
            parts = [(c.format(active), TEXT if pending is None else DIM)]
            if pending is not None:
                parts.append(("next: " + c.format(pending), ACCENT))
            vx = minus.x - 12
            for text, colour in reversed(parts):
                img = self.font.render(text, True, colour)
                vx -= img.get_width()
                surf.blit(img, (vx, row.centery - img.get_height() // 2))
                vx -= 8
            for rect, sign in ((minus, "-"), (plus, "+")):
                pygame.draw.rect(surf, BUTTON, rect, border_radius=4)
                pygame.draw.rect(surf, BUTTON_EDGE, rect, 1, border_radius=4)
                img = self.font.render(sign, True, TEXT)
                surf.blit(img, img.get_rect(center=rect.center))
        if sim.signal.pending is not None:
            note = "Changed timings start at the next phase change"
            surf.blit(self.font_small.render(note, True, ACCENT), (x, self.hint_y))
        elif interactive:
            hint = "Click - / +, scroll, or Up/Down and Left/Right (Shift: x5)"
            surf.blit(self.font_small.render(hint, True, DIM), (x, self.hint_y))

    def draw_stats(self, surf, sim, y):
        """Throughput and waits per direction, over the stats window. Returns the next free y."""
        st = sim.stats
        now = sim.time
        x = self.rect.x + 32
        right = self.rect.right - 32
        cols = [right - 250, right - 160, right - 70, right]  # right edges of the 4 columns
        title = f"MEASURED  (last {st.window / 60:g} min)"
        surf.blit(self.font_small.render(title, True, DIM), (x, y))
        y += 22
        for text, cx in zip(("cars/min", "avg wait", "longest", "total"), cols):
            img = self.font_small.render(text, True, DIM)
            surf.blit(img, (cx - img.get_width(), y))
        y += 20
        rows = [(n, [n]) for n in ("NB", "SB", "EB", "WB")] + [("All", list(st.names))]
        for label, names in rows:
            if label == "All":
                pygame.draw.line(surf, BUTTON_EDGE, (x, y + 1), (right, y + 1))
                y += 4
            rate = st.per_minute(names, now)
            avg, longest = st.avg_wait(names, now), st.max_wait(names, now)
            cells = ["-" if rate is None else f"{rate:.1f}",
                     "-" if avg is None else f"{avg:.1f} s",
                     "-" if longest is None else f"{longest:.0f} s",
                     str(st.count(names))]
            surf.blit(self.font.render(label, True, TEXT), (x, y))
            for text, cx in zip(cells, cols):
                img = self.font.render(text, True, TEXT)
                surf.blit(img, (cx - img.get_width(), y))
            y += 23
        return y

    def _draw_status(self, surf, sim, x, y):
        sig = sim.signal
        axis, colour, _ = sig.phases()[sig.phase]
        name = AXIS_NAME[axis] if axis else "All"
        pygame.draw.circle(surf, LAMP[colour], (x + 7, y + 10), 7)
        text = f"{name} {colour}  ·  {sig.remaining():4.1f} s left"
        surf.blit(self.font.render(text, True, TEXT), (x + 22, y))
        cyc = self.font_small.render(f"cycle {sig.timings.cycle:g} s   t = {sim.time:5.1f} s",
                                     True, DIM)
        surf.blit(cyc, (self.rect.right - 32 - cyc.get_width(), y + 3))
