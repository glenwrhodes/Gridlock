"""Top-down drawing of the intersection."""
import pygame

from gridlock.sim import geometry as g

GRASS = (74, 104, 70)
SIDEWALK = (150, 150, 146)
CURB = (120, 120, 116)
ASPHALT = (54, 56, 62)
YELLOW = (230, 190, 60)
WHITE = (235, 235, 230)

SIDEWALK_W = 2.5  # m


class View:
    """Maps world metres (y up) to pixels (y down) inside a square area."""

    def __init__(self, rect):
        self.rect = pygame.Rect(rect)
        self.scale = self.rect.width / g.VIEW_SIZE  # px per metre
        self.cx, self.cy = self.rect.center

    def px(self, x, y):
        return (self.cx + x * self.scale, self.cy - y * self.scale)

    def box(self, x0, y0, x1, y1):
        """pygame.Rect covering the world rectangle with corners (x0, y0) and (x1, y1)."""
        ax, ay = self.px(x0, y0)
        bx, by = self.px(x1, y1)
        left, top = min(ax, bx), min(ay, by)
        return pygame.Rect(round(left), round(top),
                           round(max(ax, bx) - left), round(max(ay, by) - top))


def draw_intersection(surf, view):
    half = g.VIEW_SIZE / 2
    r = g.ROAD_WIDTH / 2
    s = r + SIDEWALK_W
    surf.fill(GRASS, view.rect)
    clip = surf.get_clip()
    surf.set_clip(view.rect)

    # Sidewalks with a curb edge, then the roads on top.
    for rr, colour in ((s, SIDEWALK), (r + 0.3, CURB), (r, ASPHALT)):
        surf.fill(colour, view.box(-rr, -half, rr, half))
        surf.fill(colour, view.box(-half, -rr, half, rr))

    _draw_centre_lines(surf, view, half)
    _draw_edge_lines(surf, view, half)
    for ap in g.APPROACHES:
        _draw_stop_line(surf, view, ap)
        _draw_arrow(surf, view, ap, t=g.STOP_T - 9.0)

    surf.set_clip(clip)


def _draw_centre_lines(surf, view, half):
    """Double yellow line down the middle of every arm, stopping at the crossing box."""
    gap = 0.15
    w = 0.22
    b = g.BOX_HALF
    for sign in (-1, 1):
        for off in (gap, -gap - w):
            # north and south arms
            surf.fill(YELLOW, view.box(off, sign * b, off + w, sign * half))
            # east and west arms
            surf.fill(YELLOW, view.box(sign * b, off, sign * half, off + w))


def _draw_edge_lines(surf, view, half):
    """Solid white lines along the outer edge of each lane, broken by the crossing box."""
    w = 0.15
    e = g.ROAD_WIDTH / 2 - 0.35
    b = g.BOX_HALF
    for sign in (-1, 1):
        for side in (-1, 1):
            x0 = side * e
            surf.fill(WHITE, view.box(x0, sign * b, x0 + side * w, sign * half))
            surf.fill(WHITE, view.box(sign * b, x0, sign * half, x0 + side * w))


def _draw_stop_line(surf, view, ap):
    """Thick white bar across the incoming lane only."""
    depth = 0.45
    p0 = ap.point(g.STOP_T, 0.0)
    p1 = ap.point(g.STOP_T - depth, g.LANE_WIDTH - 0.35)
    surf.fill(WHITE, view.box(p0[0], p0[1], p1[0], p1[1]))


def _draw_arrow(surf, view, ap, t):
    """Painted 'straight ahead' arrow in the lane, tip at distance t along the approach."""
    lat = g.LANE_WIDTH / 2
    shape = [  # (along, lateral offset from lane centre), in metres
        (0.0, 0.0), (-1.6, 0.8), (-1.6, 0.3), (-4.2, 0.3),
        (-4.2, -0.3), (-1.6, -0.3), (-1.6, -0.8),
    ]
    pts = [view.px(*ap.point(t + a, lat + l)) for a, l in shape]
    pygame.draw.polygon(surf, WHITE, pts)
