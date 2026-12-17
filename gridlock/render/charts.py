"""Small time-series line charts for the side panel (static frames: no hover layer)."""
import math

import pygame

GRID = (44, 49, 58)
AXIS = (88, 96, 112)
TEXT = (225, 228, 232)
DIM = (130, 136, 146)
MARKER = (175, 180, 190)
TAG_BG = (24, 27, 33)
MIN_SPAN = 300.0  # s; the time axis always shows at least five minutes

SHORT = {"green_ns": "N-S", "green_ew": "E-W", "yellow": "Yel", "all_red": "Red"}


def nice_ceiling(v, floor):
    """Round v up to a tidy axis top (1, 2, 2.5, 3, 4, 5, 6 or 8 times a power of ten)."""
    v = max(v, floor)
    p = 10 ** math.floor(math.log10(v))
    for m in (1, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if v <= m * p:
            return m * p
    return 10 * p


def time_ticks(span):
    """Tick spacing in seconds that gives at most about 8 ticks."""
    for step in (60, 120, 300, 600, 1200, 1800, 3600):
        if span / step <= 8:
            return step
    return 7200


def change_tag(diff):
    """{'green_ns': (20, 35)} -> 'N-S 35s'."""
    return ", ".join(f"{SHORT.get(k, k)} {new:g}s" for k, (old, new) in diff.items())


def draw_time_chart(surf, rect, title, series, now, changes, font, y_floor=10.0,
                    show_key=True):
    """series: [(name, colour, [(t, value or None), ...])]; changes: [(t, diff)].

    One y-axis from 0, x from 0 to max(now, MIN_SPAN). Lines break where a value is None.
    Each line is named at its right end (text ink beside a coloured dot)."""
    rect = pygame.Rect(rect)
    t_max = max(now, MIN_SPAN)
    values = [v for _, _, pts in series for _, v in pts if v is not None]
    y_max = nice_ceiling(max(values, default=0.0) * 1.1, y_floor)

    def px(t, v):
        return (rect.x + t / t_max * rect.width, rect.bottom - v / y_max * rect.height)

    # title row, with a key for the change marker on the right
    surf.blit(font.render(title, True, DIM), (rect.x - 30, rect.y - 20))
    if show_key:
        key = font.render("timing change takes effect", True, DIM)
        kx = rect.right + 40 - key.get_width()
        surf.blit(key, (kx, rect.y - 20))
        for y in range(rect.y - 19, rect.y - 5, 6):
            pygame.draw.line(surf, MARKER, (kx - 10, y), (kx - 10, y + 3), 1)
    # gridlines and y labels: 0, half, top
    for frac in (0.0, 0.5, 1.0):
        y = round(rect.bottom - frac * rect.height)
        pygame.draw.line(surf, AXIS if frac == 0 else GRID, (rect.x, y), (rect.right, y), 1)
        lab = font.render(f"{y_max * frac:g}", True, DIM)
        surf.blit(lab, (rect.x - 6 - lab.get_width(), y - lab.get_height() // 2))
    # time ticks
    step = time_ticks(t_max)
    t = 0
    while t <= t_max + 1e-6:
        x = round(rect.x + t / t_max * rect.width)
        pygame.draw.line(surf, AXIS, (x, rect.bottom), (x, rect.bottom + 3), 1)
        text = f"{t // 60:g}" + (" min" if t == 0 else "")
        lab = font.render(text, True, DIM)
        surf.blit(lab, (min(x - lab.get_width() // 2, rect.right - lab.get_width()) if t else x,
                        rect.bottom + 4))
        t += step
    # timing-change markers: dashed vertical line, triangle on the axis, short tag on top
    for t, diff in changes:
        x = round(rect.x + t / t_max * rect.width)
        for y in range(rect.y, rect.bottom, 6):
            pygame.draw.line(surf, MARKER, (x, y), (x, min(y + 3, rect.bottom)), 1)
        pygame.draw.polygon(surf, MARKER, [(x, rect.bottom - 1), (x - 4, rect.bottom + 6),
                                           (x + 4, rect.bottom + 6)])
        tag = font.render(change_tag(diff), True, TEXT)
        tx = x + 5 if x + 5 + tag.get_width() <= rect.right else x - 5 - tag.get_width()
        surf.fill(TAG_BG, pygame.Rect(tx - 2, rect.y + 1, tag.get_width() + 4, tag.get_height()))
        surf.blit(tag, (tx, rect.y + 1))
    # lines
    clip = surf.get_clip()
    surf.set_clip(rect.inflate(4, 4))
    for name, colour, pts in series:
        run = []
        for t, v in pts + [(None, None)]:
            if v is None:
                if len(run) >= 2:
                    pygame.draw.lines(surf, colour, False, run, 2)
                run = []
            else:
                run.append(px(t, v))
    surf.set_clip(clip)
    # direct labels at the line ends, nudged apart if they would collide
    ends = []
    for name, colour, pts in series:
        last = next(((t, v) for t, v in reversed(pts) if v is not None), None)
        if last is not None:
            ends.append([px(*last)[1], name, colour, px(*last)[0]])
    ends.sort()
    for a, b in zip(ends, ends[1:]):
        if b[0] - a[0] < 16:
            b[0] = a[0] + 16
    for y, name, colour, x in ends:
        y = max(rect.y + 6, min(rect.bottom - 6, y))
        pygame.draw.circle(surf, colour, (round(x), round(y)), 4)
        lab = font.render(name, True, TEXT)
        surf.blit(lab, (round(x) + 8, round(y) - lab.get_height() // 2))
