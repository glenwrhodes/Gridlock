"""Static PNG chart of a green-split sweep: average wait against the split."""
import pygame

from gridlock.render.charts import nice_ceiling
from gridlock.render.panel import GROUP_COLOUR
from gridlock.sweep import duration_text

BG = (24, 27, 33)
TEXT = (225, 228, 232)
DIM = (130, 136, 146)
GRID = (44, 49, 58)
AXIS = (88, 96, 112)
ALL = TEXT          # the headline series uses the text ink: neutral, not a category hue
SIZE = (1000, 580)


def draw_sweep_chart(path, results, best, baseline, total_green, seeds, warmup, measure,
                     rates_text):
    """results: [SplitResult]; baseline: SplitResult for the current timings or None."""
    pygame.font.init()
    surf = pygame.Surface(SIZE)
    surf.fill(BG)
    f_title = pygame.font.Font(None, 34)
    f = pygame.font.Font(None, 24)
    f_small = pygame.font.Font(None, 21)

    surf.blit(f_title.render(f"Best green split, {rates_text}", True, TEXT), (40, 24))
    sub = (f"Average wait of all cars arriving over {duration_text(measure)} after a "
           f"{duration_text(warmup)} warm-up, {len(seeds)} seeds. N-S + E-W green = "
           f"{total_green:g} s. Band: best to worst seed.")
    surf.blit(f_small.render(sub, True, DIM), (40, 58))

    plot = pygame.Rect(140, 156, 810, 320)
    xs = [r.green_ns for r in results]
    x_lo, x_hi = min(xs), max(xs)
    peak = best.avg_all * 4
    y_max = nice_ceiling(peak * 1.1, 10)

    def px(x, y):
        return (plot.x + (x - x_lo) / (x_hi - x_lo) * plot.width,
                plot.bottom - y / y_max * plot.height)

    # legend row (names carry identity; the lines are never colour-alone)
    lx = 40
    items = [(ALL, "all cars"), (GROUP_COLOUR["N-S"], "north-south cars"),
             (GROUP_COLOUR["E-W"], "east-west cars")]
    for colour, name in items:
        pygame.draw.line(surf, colour, (lx, 96), (lx + 26, 96), 2)
        img = f_small.render(name, True, TEXT)
        surf.blit(img, (lx + 34, 89))
        lx += 34 + img.get_width() + 28
    if baseline and baseline.avg_all <= y_max:
        for x in range(lx, lx + 26, 6):
            pygame.draw.line(surf, DIM, (x, 96), (x + 3, 96), 2)
        surf.blit(f_small.render(
            f"today's {baseline.green_ns:g}/{baseline.green_ew:g} s, all cars", True, TEXT),
            (lx + 34, 89))

    # grid and y labels
    for i in range(5):
        v = y_max * i / 4
        y = round(px(x_lo, v)[1])
        pygame.draw.line(surf, AXIS if i == 0 else GRID, (plot.x, y), (plot.right, y), 1)
        lab = f.render(f"{v:g}", True, DIM)
        surf.blit(lab, (plot.x - 10 - lab.get_width(), y - lab.get_height() // 2))
    surf.blit(f_small.render("avg wait, s", True, DIM), (40, plot.y - 28))
    # x ticks: N-S green, with the matching E-W green underneath
    for x in range(int(x_lo), int(x_hi) + 1):
        if x % 5:
            continue
        sx = round(px(x, 0)[0])
        pygame.draw.line(surf, AXIS, (sx, plot.bottom), (sx, plot.bottom + 4), 1)
        a = f.render(f"{x:g}", True, TEXT)
        b = f_small.render(f"{total_green - x:g}", True, DIM)
        surf.blit(a, (sx - a.get_width() // 2, plot.bottom + 8))
        surf.blit(b, (sx - b.get_width() // 2, plot.bottom + 30))
    surf.blit(f_small.render("N-S green, s", True, TEXT), (40, plot.bottom + 10))
    surf.blit(f_small.render("E-W green, s", True, DIM), (40, plot.bottom + 31))

    clip = surf.get_clip()
    surf.set_clip(plot.inflate(2, 2))
    # seed band for all cars
    band = pygame.Surface(SIZE, pygame.SRCALPHA)
    pts = [px(r.green_ns, r.hi_all) for r in results] + \
          [px(r.green_ns, r.lo_all) for r in reversed(results)]
    pygame.draw.polygon(band, (*ALL, 38), pts)
    surf.blit(band, (0, 0))
    on_scale = baseline is not None and baseline.avg_all <= y_max
    if on_scale:
        y = round(px(x_lo, baseline.avg_all)[1])
        for x in range(plot.x, plot.right, 10):
            pygame.draw.line(surf, DIM, (x, y), (x + 5, y), 2)
    for colour, attr in ((GROUP_COLOUR["E-W"], "avg_ew"), (GROUP_COLOUR["N-S"], "avg_ns"),
                         (ALL, "avg_all")):
        pygame.draw.lines(surf, colour, False,
                          [px(r.green_ns, getattr(r, attr)) for r in results], 2)
    surf.set_clip(clip)

    # best split: ringed marker and a label in text ink
    bx, by = (round(v) for v in px(best.green_ns, best.avg_all))
    pygame.draw.circle(surf, BG, (bx, by), 8)
    pygame.draw.circle(surf, ALL, (bx, by), 6)
    label = (f"best: N-S {best.green_ns:g} s / E-W {best.green_ew:g} s, "
             f"{best.avg_all:.1f} s average")
    # summary in the plot's empty top-left (every line there is off the scale), and a short
    # tag under the marker itself
    surf.blit(f.render(label, True, TEXT), (plot.x + 16, plot.y + 52))
    tag = f_small.render("best", True, TEXT)
    surf.blit(tag, (bx - tag.get_width() // 2, by + 10))
    if baseline:
        note = (f"{baseline.green_ns:g}/{baseline.green_ew:g} s today: "
                f"{baseline.avg_all:.1f} s average")
        if not on_scale:
            note += " (above the scale)"
        img = f_small.render(note, True, TEXT)
        if on_scale:
            y = round(px(x_lo, baseline.avg_all)[1])
            surf.blit(img, (plot.right - img.get_width(), y - 22 if y > plot.y + 30 else y + 6))
        else:  # off the scale: say so under the summary, where the plot is empty
            surf.blit(img, (plot.x + 16, plot.y + 80))
    surf.blit(f_small.render(f"Lines that leave the top are above {y_max:g} s.", True, DIM),
              (40, SIZE[1] - 34))
    surf.blit(f_small.render("© 2026 Tiny Moosh Games Inc.", True, DIM),
              (SIZE[0] - 230, SIZE[1] - 34))
    pygame.image.save(surf, path)
