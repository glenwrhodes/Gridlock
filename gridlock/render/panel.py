"""Side panel: status line, two columns of controls (mouse and keyboard), measured table."""
import pygame

from gridlock import controls
from gridlock.sim.signal import EW, GREEN, NS, RED, YELLOW
from gridlock.sim.stats import GROUPS

TEXT = (225, 228, 232)
DIM = (130, 136, 146)
ACCENT = (255, 196, 70)      # values waiting for the next phase
ROW_SELECTED = (40, 46, 58)
ROW_HOVER = (32, 37, 46)
BUTTON = (52, 58, 70)
BUTTON_EDGE = (88, 96, 112)
LAMP = {GREEN: (70, 235, 120), YELLOW: (255, 200, 40), RED: (255, 64, 50)}
AXIS_NAME = {NS: "North-south", EW: "East-west"}
# Series colours for the north-south / east-west groups (dataviz dark slots 1 and 2,
# validated against PANEL_BG #181b21).
GROUP_COLOUR = {"N-S": (0x33, 0x8C, 0xED), "E-W": (0xE7, 0x66, 0x24)}

ROW_H = 26
ROW_GAP = 2
COL_GAP = 16


class ControlPanel:
    def __init__(self, rect, font, font_small, top):
        self.rect = pygame.Rect(rect)
        self.font, self.font_small = font, font_small
        self.selected = 0     # keyboard focus (index into self.rows)
        self.hover = None     # row under the mouse
        self.rows = []        # (control, row rect, minus rect, plus rect)
        self.headers = []     # (text, x, y)
        x0, x1 = self.rect.x + 32, self.rect.right - 32
        col_w = (x1 - x0 - COL_GAP) // 2
        self.status_y = top
        y0 = top + 30
        for col, group in enumerate((controls.TIMING, controls.ARRIVALS)):
            cx = x0 + col * (col_w + COL_GAP)
            self.headers.append((group.upper(), cx, y0))
            y = y0 + 20
            for c in (c for c in controls.CONTROLS if c.group == group):
                row = pygame.Rect(cx - 6, y, col_w + 12, ROW_H)
                plus = pygame.Rect(row.right - 30, y + 2, 26, ROW_H - 4)
                minus = pygame.Rect(plus.x - 30, y + 2, 26, ROW_H - 4)
                self.rows.append((c, row, minus, plus))
                y += ROW_H + ROW_GAP
        self.hint_y = y + 2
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
        for text, hx, hy in self.headers:
            surf.blit(self.font_small.render(text, True, DIM), (hx, hy))
        for i, (c, row, minus, plus) in enumerate(self.rows):
            if interactive and i == self.selected:
                pygame.draw.rect(surf, ROW_SELECTED, row, border_radius=5)
            elif interactive and i == self.hover:
                pygame.draw.rect(surf, ROW_HOVER, row, border_radius=5)
            label = self.font.render(c.label, True, TEXT)
            surf.blit(label, (row.x + 6, row.centery - label.get_height() // 2))
            active, pending = controls.get(sim, c.key)
            if pending is None:
                img = self.font.render(c.format(active), True, TEXT)
            else:
                img = self.font.render(f"{active:g} » " + c.format(pending), True, ACCENT)
            surf.blit(img, (minus.x - 10 - img.get_width(), row.centery - img.get_height() // 2))
            for rect, sign in ((minus, "-"), (plus, "+")):
                pygame.draw.rect(surf, BUTTON, rect, border_radius=4)
                pygame.draw.rect(surf, BUTTON_EDGE, rect, 1, border_radius=4)
                img = self.font.render(sign, True, TEXT)
                surf.blit(img, img.get_rect(center=rect.center))
        if sim.signal.pending is not None:
            note = "Changed timings (in amber) start at the next phase change"
            surf.blit(self.font_small.render(note, True, ACCENT), (x, self.hint_y))
        elif interactive:
            hint = "Click - / +, scroll, or arrow keys (Shift: x5).  D: debug view"
            surf.blit(self.font_small.render(hint, True, DIM), (x, self.hint_y))

    def draw_stats(self, surf, sim, y):
        """Compact table: one column per approach, then N-S, E-W and All. Returns next y."""
        st, now = sim.stats, sim.time
        x0, x1 = self.rect.x + 32, self.rect.right - 32
        label_w = 104
        cols = [("NB", ["NB"]), ("SB", ["SB"]), ("EB", ["EB"]), ("WB", ["WB"]),
                ("N-S", GROUPS["N-S"]), ("E-W", GROUPS["E-W"]), ("All", list(st.names))]
        col_w = (x1 - x0 - label_w) / len(cols)
        rights = [round(x0 + label_w + (i + 1) * col_w) for i in range(len(cols))]
        f = self.font_small
        surf.blit(f.render(f"LAST {st.window / 60:g} MIN", True, DIM), (x0, y))
        for (name, _), r in zip(cols, rights):
            img = f.render(name, True, TEXT if name in GROUP_COLOUR or name == "All" else DIM)
            surf.blit(img, (r - img.get_width(), y))
            if name in GROUP_COLOUR:  # swatch ties the column to its chart line
                pygame.draw.line(surf, GROUP_COLOUR[name], (r - img.get_width(), y + 17),
                                 (r, y + 17), 2)
        sep = rights[3] + 6
        y += 22
        metrics = [("cars/min", lambda n: st.per_minute(n, now), "{:.1f}"),
                   ("avg wait s", lambda n: st.avg_wait(n, now), "{:.1f}"),
                   ("longest s", lambda n: st.max_wait(n, now), "{:.0f}"),
                   ("total cars", lambda n: st.count(n), "{:d}")]
        for label, fn, fmt in metrics:
            surf.blit(f.render(label, True, DIM), (x0, y))
            for (_, names), r in zip(cols, rights):
                v = fn(names)
                img = f.render("-" if v is None else fmt.format(v), True, TEXT)
                surf.blit(img, (r - img.get_width(), y))
            y += 19
        pygame.draw.line(surf, BUTTON_EDGE, (sep, y - 19 * 4 - 22), (sep, y - 4))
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
