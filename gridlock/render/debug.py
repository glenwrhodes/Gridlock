"""Debug overlay: what each driver is reacting to, how hard it brakes, and queue lengths."""
import pygame

from gridlock.render.scene import SIDEWALK_W
from gridlock.sim import car as carmod
from gridlock.sim import geometry as g

# Line colour by deceleration: green when not braking, yellow at comfortable braking,
# red at hard braking and beyond.
BRAKE_STOPS = [(0.0, (80, 220, 120)), (carmod.COMFORT_DECEL, (250, 210, 60)),
               (5.0, (255, 60, 50))]
STOPPED_COLOUR = (120, 170, 255)  # stopped and holding
GHOST = (240, 80, 80)
LABEL_BG = (18, 20, 24, 210)
LABEL_TEXT = (235, 238, 242)
LABEL_DIM = (160, 166, 176)


def brake_colour(accel, speed=1.0):
    """Colour for a car's follow line, given its acceleration in m/s^2 and speed in m/s."""
    if speed < carmod.STOPPED:
        return STOPPED_COLOUR
    d = max(0.0, -accel)
    for (d0, c0), (d1, c1) in zip(BRAKE_STOPS, BRAKE_STOPS[1:]):
        if d <= d1:
            f = (d - d0) / (d1 - d0)
            return tuple(round(a + (b - a) * f) for a, b in zip(c0, c1))
    return BRAKE_STOPS[-1][1]


def _lane_px(view, ap, t):
    return view.px(*ap.point(t, g.LANE_WIDTH / 2))


def _ghost_rect_points(view, ap):
    """Corners of the virtual stopped car a red light places at the stop line."""
    rear, front = g.STOP_OBSTACLE_T, g.STOP_OBSTACLE_T + carmod.CAR_LENGTH
    hw = carmod.CAR_WIDTH / 2
    lat = g.LANE_WIDTH / 2
    return [view.px(*ap.point(t, lat + s)) for t, s in
            ((rear, -hw), (front, -hw), (front, hw), (rear, hw))]


def draw_debug(surf, view, sim, font):
    clip = surf.get_clip()
    surf.set_clip(view.rect)
    overlay = pygame.Surface(view.rect.size, pygame.SRCALPHA)
    ox, oy = view.rect.topleft

    def local(p):
        return (p[0] - ox, p[1] - oy)

    for ap in g.APPROACHES:
        lane = sim.lanes[ap.name]
        stop_line_active = any(c.reacting_to == carmod.STOP_LINE for c in lane)
        if stop_line_active or sim.light(ap.name) == "red":
            pts = [local(p) for p in _ghost_rect_points(view, ap)]
            pygame.draw.polygon(overlay, (*GHOST, 60), pts)
            pygame.draw.polygon(overlay, (*GHOST, 220), pts, 2)
        for car in lane:
            target = car.reacting_to
            if target is None:
                continue
            # centre to centre, so a queue reads as one continuous chain
            if target == carmod.STOP_LINE:
                end_t = g.STOP_OBSTACLE_T + carmod.CAR_LENGTH / 2
            else:
                end_t = target.t - target.length / 2
            a = local(_lane_px(view, ap, car.t - car.length / 2))
            b = local(_lane_px(view, ap, end_t))
            colour = brake_colour(car.accel, car.speed)
            pygame.draw.line(overlay, (*colour, 230), a, b, 3)
            pygame.draw.circle(overlay, (*colour, 255), (round(a[0]), round(a[1])), 4)
            pygame.draw.circle(overlay, (*colour, 255), (round(b[0]), round(b[1])), 2)
    surf.blit(overlay, view.rect.topleft)

    for ap in g.APPROACHES:
        _draw_queue_label(surf, view, sim, ap, font)
    surf.set_clip(clip)


def _draw_queue_label(surf, view, sim, ap, font):
    queued, waiting = sim.queue_length(ap.name)
    lines = [(f"{ap.name}  queue {queued + waiting}", LABEL_TEXT)]
    if waiting:
        lines.append((f"{waiting} off screen", LABEL_DIM))
    rendered = [font.render(text, True, colour) for text, colour in lines]
    w = max(r.get_width() for r in rendered) + 12
    h = sum(r.get_height() for r in rendered) + 8
    # On the grass to the driver's right, a little way back from the stop line.
    edge = g.ROAD_WIDTH / 2 + 0.3 + SIDEWALK_W + 1.0
    ax, ay = view.px(*ap.point(g.STOP_T - 14.0, edge))
    rx, ry = ap.right[0], -ap.right[1]  # driver's right, in screen terms
    rect = pygame.Rect(0, 0, w, h)
    rect.center = (round(ax + rx * w / 2), round(ay + ry * h / 2))
    box = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(box, LABEL_BG, box.get_rect(), border_radius=5)
    surf.blit(box, rect)
    y = rect.y + 4
    for r in rendered:
        surf.blit(r, (rect.x + 6, y))
        y += r.get_height()


LEGEND_SIZE = (292, 186)


def draw_legend(surf, x, y, font):
    """Key for the debug overlay on a dark translucent card. Returns the next free y."""
    card = pygame.Surface(LEGEND_SIZE, pygame.SRCALPHA)
    pygame.draw.rect(card, LABEL_BG, card.get_rect(), border_radius=8)
    surf.blit(card, (x - 12, y - 10))
    surf.blit(font.render("DEBUG VIEW", True, LABEL_TEXT), (x, y))
    y += 28
    rows = [((80, 220, 120), "following, not braking"),
            ((250, 210, 60), f"braking {carmod.COMFORT_DECEL:g} m/s² (comfortable)"),
            ((255, 60, 50), "braking 5+ m/s² (hard)"),
            (STOPPED_COLOUR, "stopped, holding the brake")]
    for colour, text in rows:
        pygame.draw.line(surf, colour, (x, y + 8), (x + 28, y + 8), 3)
        surf.blit(font.render(text, True, LABEL_DIM), (x + 40, y))
        y += 24
    ghost = pygame.Rect(x, y + 2, 28, 12)
    pygame.draw.rect(surf, (90, 46, 46), ghost)
    pygame.draw.rect(surf, GHOST, ghost, 2)
    surf.blit(font.render("red light's stopped 'ghost' car", True, LABEL_DIM), (x + 40, y))
    y += 24
    surf.blit(font.render("queue: crawling/stopped + off screen", True, LABEL_DIM), (x, y))
    return y + 24
