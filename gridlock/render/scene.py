"""Top-down drawing of the intersection and the cars on it."""
import math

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
    gap = max(0.15, 1.5 / view.scale)
    w = max(0.22, 2 / view.scale)
    b = g.BOX_HALF
    for sign in (-1, 1):
        for off in (gap, -gap - w):
            # north and south arms
            surf.fill(YELLOW, view.box(off, sign * b, off + w, sign * half))
            # east and west arms
            surf.fill(YELLOW, view.box(sign * b, off, sign * half, off + w))


def _draw_edge_lines(surf, view, half):
    """Solid white lines along the outer edge of each lane, broken by the crossing box."""
    w = max(0.15, 1.5 / view.scale)
    e = g.ROAD_WIDTH / 2 - 0.35
    b = g.BOX_HALF
    for sign in (-1, 1):
        for side in (-1, 1):
            x0 = side * e
            surf.fill(WHITE, view.box(x0, sign * b, x0 + side * w, sign * half))
            surf.fill(WHITE, view.box(sign * b, x0, sign * half, x0 + side * w))


def _draw_stop_line(surf, view, ap):
    """Thick white bar across the incoming lane only."""
    depth = max(0.45, 3 / view.scale)
    p0 = ap.point(g.STOP_T, 0.0)
    p1 = ap.point(g.STOP_T - depth, g.LANE_WIDTH - 0.35)
    surf.fill(WHITE, view.box(p0[0], p0[1], p1[0], p1[1]))


CAR_COLOURS = [
    (214, 64, 58), (60, 130, 214), (240, 196, 70), (236, 236, 232),
    (70, 170, 110), (150, 90, 200), (230, 130, 50), (40, 160, 170),
]
_sprite_cache = {}


TAIL_DIM = (110, 24, 24)
TAIL_LIT = (255, 52, 40)
SPRITE_PAD = 10  # px of transparent margin so the brake glow can spill past the bumper


def _car_sprite(colour_index, length_px, width_px, angle, braking):
    key = (colour_index % len(CAR_COLOURS), length_px, width_px, angle, braking)
    sprite = _sprite_cache.get(key)
    if sprite is None:
        body = CAR_COLOURS[key[0]]
        roof = tuple(int(c * 0.82) for c in body)
        glass = (34, 40, 52)
        L, W, P = length_px, width_px, SPRITE_PAD
        s = pygame.Surface((L + 2 * P, W + 2 * P), pygame.SRCALPHA)  # drawn facing +x (east)
        if braking:  # soft red glow behind the rear bumper
            for radius, alpha in ((10, 45), (7, 80), (4, 140)):
                for y in (P + 3, P + W - 4):
                    pygame.draw.circle(s, (*TAIL_LIT, alpha), (P - 1, y), radius)
        rad = max(2, W // 4)
        pygame.draw.rect(s, body, (P, P, L, W), border_radius=rad)
        pygame.draw.rect(s, roof, (P + int(L * 0.30), P + 2, int(L * 0.42), W - 4),
                         border_radius=rad // 2)
        pygame.draw.rect(s, glass, (P + int(L * 0.64), P + 3, max(2, int(L * 0.12)), W - 6),
                         border_radius=2)
        pygame.draw.rect(s, glass, (P + int(L * 0.20), P + 3, max(2, int(L * 0.09)), W - 6),
                         border_radius=2)
        head = (255, 246, 200)
        pygame.draw.rect(s, head, (P + L - 2, P + 2, 2, 3))
        pygame.draw.rect(s, head, (P + L - 2, P + W - 5, 2, 3))
        tail = TAIL_LIT if braking else TAIL_DIM
        pygame.draw.rect(s, tail, (P, P + 1, 3, 4))
        pygame.draw.rect(s, tail, (P, P + W - 5, 3, 4))
        sprite = pygame.transform.rotate(s, angle)
        _sprite_cache[key] = sprite
    return sprite


def draw_cars(surf, view, cars):
    clip = surf.get_clip()
    surf.set_clip(view.rect)
    shadow_cache = {}
    for car in cars:
        dx, dy = car.approach.heading
        angle = round(math.degrees(math.atan2(dy, dx)))
        L, W = round(car.length * view.scale), round(car.width * view.scale)
        sprite = _car_sprite(car.colour, L, W, angle, car.braking)
        centre = tuple(round(v) for v in view.px(*car.centre()))
        size = (L, W) if dy == 0 else (W, L)
        shadow = shadow_cache.get(size)
        if shadow is None:
            shadow = shadow_cache[size] = pygame.Surface(size, pygame.SRCALPHA)
            shadow.fill((0, 0, 0, 70))
        surf.blit(shadow, shadow.get_rect(center=(centre[0] + 2, centre[1] + 3)))
        surf.blit(sprite, sprite.get_rect(center=centre))
    surf.set_clip(clip)


LAMP_DIM = {"red": (74, 26, 24), "yellow": (74, 62, 22), "green": (22, 62, 34)}
LAMP_LIT = {"red": (255, 64, 50), "yellow": (255, 200, 40), "green": (70, 235, 120)}
LAMP_R = 4         # px
LAMP_SPACING = 10  # px between lamp centres
_glow_cache = {}


def _glow(colour, radius):
    key = (colour, radius)
    s = _glow_cache.get(key)
    if s is None:
        s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for r, alpha in ((radius, 40), (radius * 2 // 3, 80)):
            pygame.draw.circle(s, (*colour, alpha), (radius, radius), r)
        _glow_cache[key] = s
    return s


def draw_signals(surf, view, light_of):
    """A three-lamp signal head on the sidewalk beside each stop line.
    `light_of(name)` gives 'green', 'yellow' or 'red' for an approach."""
    lateral = g.ROAD_WIDTH / 2 + 0.3 + SIDEWALK_W / 2  # middle of the sidewalk, driver's right
    for ap in g.APPROACHES:
        cx, cy = view.px(*ap.point(g.STOP_T - 1.0, lateral))
        dx, dy = ap.heading[0], -ap.heading[1]   # travel direction on screen
        nx, ny = -dy, dx
        half_len, half_w = LAMP_SPACING + LAMP_R + 3, LAMP_R + 3
        corners = [(cx + dx * a * half_len + nx * b * half_w, cy + dy * a * half_len + ny * b * half_w)
                   for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        pygame.draw.polygon(surf, (22, 24, 28), corners)
        pygame.draw.polygon(surf, (90, 92, 98), corners, 1)
        lit = light_of(ap.name)
        # red nearest the crossing, then yellow, then green
        for k, colour in ((1, "red"), (0, "yellow"), (-1, "green")):
            p = (round(cx + dx * k * LAMP_SPACING), round(cy + dy * k * LAMP_SPACING))
            if colour == lit:
                glow = _glow(LAMP_LIT[colour], LAMP_R * 3)
                surf.blit(glow, glow.get_rect(center=p))
                pygame.draw.circle(surf, LAMP_LIT[colour], p, LAMP_R)
            else:
                pygame.draw.circle(surf, LAMP_DIM[colour], p, LAMP_R)


def _draw_arrow(surf, view, ap, t):
    """Painted 'straight ahead' arrow in the lane, tip at distance t along the approach."""
    lat = g.LANE_WIDTH / 2
    shape = [  # (along, lateral offset from lane centre), in metres
        (0.0, 0.0), (-1.6, 0.8), (-1.6, 0.3), (-4.2, 0.3),
        (-4.2, -0.3), (-1.6, -0.3), (-1.6, -0.8),
    ]
    pts = [view.px(*ap.point(t + a, lat + l)) for a, l in shape]
    pygame.draw.polygon(surf, WHITE, pts)
