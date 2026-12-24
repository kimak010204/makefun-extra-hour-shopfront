#!/usr/bin/env python3
"""THE EXTRA HOUR, No. 24 - a shopfront that is itself an hourglass.

The building sells extra minutes to busy agents, so the building is a
giant hourglass: gold sand, glass bulbs, a door in the lower bulb, the
shop name on the top sign board and the number on a plaque by the door.
Pure standard library; writes a 600x800 portrait PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (or /output/entry.png in the grader).
"""

import math
import os
import struct
import zlib

W, H = 600, 800
SS = 2                      # supersampling factor for smooth edges
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)


def blend(i, col, alpha):
    if alpha >= 1.0:
        px[i:i + 3] = bytes(col)
    elif alpha > 0.0:
        px[i] = int(px[i] * (1 - alpha) + col[0] * alpha)
        px[i + 1] = int(px[i + 1] * (1 - alpha) + col[1] * alpha)
        px[i + 2] = int(px[i + 2] * (1 - alpha) + col[2] * alpha)


def span(y, x0, x1, col, alpha=1.0):
    """Fill one supersampled scanline span (coords in 600x800 space)."""
    yy = int(round(y * SS))
    if yy < 0 or yy >= CH:
        return
    a = max(0, int(round(x0 * SS)))
    b = min(CW - 1, int(round(x1 * SS)))
    if b < a:
        return
    base = yy * CW * 3
    if alpha >= 1.0:
        px[base + a * 3:base + (b + 1) * 3] = bytes(col) * (b - a + 1)
    else:
        for x in range(a, b + 1):
            blend(base + x * 3, col, alpha)


def rect(x0, y0, x1, y1, col, alpha=1.0):
    y = y0
    while y <= y1:
        span(y, x0, x1, col, alpha)
        y += 1.0 / SS


def rrect(x0, y0, x1, y1, r, col, alpha=1.0):
    y = y0
    while y <= y1:
        d = min(y - y0, y1 - y)
        inset = 0.0 if d >= r else r - math.sqrt(max(0.0, r * r - (r - d) ** 2))
        span(y, x0 + inset, x1 - inset, col, alpha)
        y += 1.0 / SS


def ellipse(cx, cy, rx, ry, col, alpha=1.0):
    y = cy - ry
    while y <= cy + ry:
        t = (y - cy) / ry
        half = rx * math.sqrt(max(0.0, 1.0 - t * t))
        span(y, cx - half, cx + half, col, alpha)
        y += 1.0 / SS


def circle(cx, cy, r, col, alpha=1.0):
    ellipse(cx, cy, r, r, col, alpha)


def polygon(points, col, alpha=1.0):
    ys = [p[1] for p in points]
    y = min(ys)
    n = len(points)
    while y <= max(ys):
        nodes = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], col, alpha)
        y += 1.0 / SS


def capsule(x1, y1, x2, y2, width, col, alpha=1.0):
    r = width / 2.0
    lo_x, hi_x = min(x1, x2) - r, max(x1, x2) + r
    lo_y, hi_y = min(y1, y2) - r, max(y1, y2) + r
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1.0
    y = lo_y
    while y <= hi_y:
        # scan the row in fine steps, filling runs inside the capsule
        run = None
        x = lo_x
        while x <= hi_x:
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
            dist = math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
            inside = dist <= r
            if inside and run is None:
                run = x
            if not inside and run is not None:
                span(y, run, x, col, alpha)
                run = None
            x += 1.0 / SS
        if run is not None:
            span(y, run, hi_x, col, alpha)
        y += 1.0 / SS


def polyline(points, width, col, alpha=1.0):
    for i in range(len(points) - 1):
        capsule(points[i][0], points[i][1], points[i + 1][0],
                 points[i + 1][1], width, col, alpha)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# --- palette -------------------------------------------------------------
INK = (43, 24, 64)          # deep plum outlines / boards
CREAM = (255, 243, 214)
GOLD = (255, 183, 64)
SAND = (250, 178, 62)
SAND_DARK = (232, 132, 40)
CORAL = (244, 92, 84)
TEAL = (16, 122, 128)
TEAL_DARK = (10, 84, 96)
GLASS = (168, 230, 238)
GREEN = (46, 160, 110)


def sky():
    stops = [(0.0, (38, 32, 92)), (0.45, (52, 96, 150)),
             (0.75, (64, 160, 168)), (1.0, (250, 196, 140))]
    for row in range(CH):
        t = row / CH
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                f = (t - stops[i][0]) / (stops[i + 1][0] - stops[i][0])
                col = lerp(stops[i][1], stops[i + 1][1], f)
                break
        px[row * CW * 3:(row + 1) * CW * 3] = bytes(col) * CW
    # deterministic stars in the upper sky
    seed = 1234567
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 580 + 10
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 330 + 12
        r = 1.6 if seed % 5 else 2.6
        circle(x, y, r, CREAM, 0.75)
    # soft clouds at the sides
    for cx, cy, rx in ((86, 210, 62), (520, 268, 66), (70, 420, 48),
                       (536, 470, 52)):
        ellipse(cx, cy, rx, 17, (255, 255, 255), 0.20)
        ellipse(cx + 18, cy - 12, rx * 0.55, 14, (255, 255, 255), 0.20)


def pavement():
    rect(0, 688, 600, 800, (96, 84, 110))
    rect(0, 688, 600, 706, (128, 112, 138))          # kerb face
    rect(0, 706, 600, 714, (70, 60, 86))
    for i, y in enumerate((738, 768)):
        rect(0, y, 600, y + 3, (76, 66, 92))
    for x in (60, 180, 300, 420, 540):               # slab joints
        capsule(x, 714, x - 26, 800, 3, (76, 66, 92))
    ellipse(300, 712, 235, 20, (40, 30, 58), 0.35)   # building shadow
    # clock-face medallion set into the pavement in front of the door
    ellipse(300, 762, 86, 26, (255, 183, 64), 0.9)
    ellipse(300, 762, 76, 21, (250, 226, 170))
    capsule(300, 762, 300, 748, 5, INK)
    capsule(300, 762, 330, 768, 5, INK)
    circle(300, 762, 5, INK)


def half_width(y):
    """Hourglass silhouette: wide bulbs, narrow waist at y=418."""
    u = abs(y - 418) / 232.0
    return 58 + 124 * (u ** 1.55)


def glass_points(inset=0):
    pts = []
    y = 196
    while y <= 640:
        pts.append((300 - half_width(y) + inset, y))
        y += 8
    y = 640
    while y >= 196:
        pts.append((300 + half_width(y) - inset, y))
        y -= 8
    return pts


def sand():
    # upper sand: fills the top bulb, funnelling down to the waist
    pts = []
    y = 228
    while y <= 372:
        pts.append((300 - half_width(y) + 14, y))
        y += 8
    pts.append((300, 414))
    y = 372
    while y >= 228:
        pts.append((300 + half_width(y) - 14, y))
        y -= 8
    polygon(pts, SAND)
    ellipse(300, 228, half_width(228) - 14, 10, SAND_DARK)   # sand surface
    # lower sand: a growing pile under the falling stream
    pile = [(176, 640), (210, 592), (262, 556), (300, 544),
            (338, 556), (390, 592), (424, 640)]
    polygon(pile, SAND)
    ellipse(300, 560, 52, 14, SAND_DARK, 0.55)
    # falling stream and sparkles
    capsule(300, 414, 300, 548, 6, GOLD)
    for x, y, r in ((282, 452, 4), (318, 478, 4), (288, 512, 3),
                    (314, 428, 3), (300, 492, 3)):
        circle(x, y, r, CREAM, 0.9)


GLYPHS = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(1, 4), (3, 4)]],
    "D": [[(0, 0), (0, 6)], [(0, 0), (2.4, 0), (4, 1.8), (4, 4.2),
                               (2.4, 6), (0, 6)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)], [(0.6, 6), (3.4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(1, 0), (3, 0), (4, 1.4), (4, 4.6), (3, 6), (1, 6),
           (0, 4.6), (0, 1.4), (1, 0)]],
    "P": [[(0, 6), (0, 0), (2.8, 0), (4, 1.4), (2.8, 3), (0, 3)]],
    "R": [[(0, 6), (0, 0), (2.8, 0), (4, 1.4), (2.8, 3), (0, 3)],
          [(2, 3), (4, 6)]],
    "S": [[(4, 1.2), (2.8, 0), (1.2, 0), (0, 1.4), (0.6, 3), (3.4, 3.6),
           (4, 4.8), (2.8, 6), (1.2, 6), (0, 4.8)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 4.4), (1, 6), (3, 6), (4, 4.4), (4, 0)]],
    "X": [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    "Y": [[(0, 0), (2, 3), (4, 0)], [(2, 3), (2, 6)]],
    "2": [[(0.2, 1.6), (1.2, 0), (3, 0), (4, 1.6), (3.4, 3.4), (0, 6),
           (4, 6)]],
    "4": [[(3, 6), (3, 0), (0, 4.2), (4.2, 4.2)]],
}


def text(s, cx, cy, height, col, width_ratio=0.17, max_width=None):
    if max_width:
        # shrink the glyphs until the whole string fits the board
        natural = (5.1 * len(s) - 1.1) * height / 6.0
        if natural > max_width:
            height *= max_width / natural
    unit = height / 6.0
    advance = 5.1 * unit
    total = advance * len(s) - 1.1 * unit
    x = cx - total / 2.0
    for ch in s:
        if ch == " ":
            pass
        elif ch == ".":
            circle(x + 2 * unit, cy + height / 2 - unit * 0.4,
                   unit * 0.45, col)
        else:
            for stroke in GLYPHS[ch]:
                pts = [(x + gx * unit, cy - height / 2 + gy * unit)
                       for gx, gy in stroke]
                polyline(pts, height * width_ratio, col)
        x += advance


def window(cx, cy, r):
    circle(cx, cy, r + 6, INK)
    circle(cx, cy, r, (255, 214, 110))
    capsule(cx - r, cy, cx + r, cy, 5, INK)
    capsule(cx, cy - r, cx, cy + r, 5, INK)
    circle(cx - r * 0.35, cy - r * 0.4, r * 0.22, CREAM, 0.8)


def plant(cx):
    polygon([(cx - 26, 700), (cx + 26, 700), (cx + 18, 652),
             (cx - 18, 652)], CORAL)
    rect(cx - 28, 644, cx + 28, 656, TEAL_DARK)
    for dx, dy, r in ((-20, 622, 20), (0, 604, 24), (20, 622, 20),
                      (-10, 634, 16), (12, 634, 16)):
        circle(cx + dx, dy, r, GREEN)
    for dx, dy in ((-18, 612), (8, 596), (22, 628), (-2, 626)):
        circle(cx + dx, dy, 6, GOLD)
        circle(cx + dx, dy, 2.5, CORAL)


def building():
    # glass body and its contents
    polygon(glass_points(), (214, 244, 246))
    sand()
    polygon(glass_points(), GLASS, 0.16)
    window(202, 292, 32)
    window(398, 292, 32)
    # warm lanterns hanging inside the lower bulb, either side of the door
    for x in (208, 392):
        capsule(x, 442, x, 466, 4, INK)
        circle(x, 484, 24, GOLD, 0.35)
        circle(x, 484, 15, (255, 214, 110))
        circle(x, 484, 15, INK, 0.0)
        capsule(x - 15, 484, x + 15, 484, 4, INK)
    # glass highlights
    capsule(168, 250, 196, 360, 13, (255, 255, 255), 0.45)
    capsule(432, 486, 408, 580, 11, (255, 255, 255), 0.40)
    # outline
    pts = glass_points()
    polyline(pts + [pts[0]], 7, INK)
    # side pillars with gold finials
    for x in (112, 488):
        capsule(x, 196, x, 648, 17, CORAL)
        capsule(x, 196, x, 648, 17, INK, 0.0)
        circle(x, 190, 15, GOLD)
        circle(x, 190, 15, INK, 0.0)
        circle(x, 654, 15, GOLD)
        rrect(x - 13, 404, x + 13, 432, 6, GOLD)   # waist band on pillar
    # arched door in the lower bulb
    door = [(252, 652), (252, 540)]
    for i in range(13):
        ang = math.pi * i / 12.0
        door.append((300 - 48 * math.cos(ang), 540 - 44 * math.sin(ang)))
    door.append((348, 652))
    polygon(door, TEAL_DARK)
    polyline(door + [door[0]], 7, GOLD)
    circle(300, 540, 21, INK)
    circle(300, 540, 16, (255, 214, 110))
    capsule(284, 540, 316, 540, 4, INK)
    capsule(300, 524, 300, 556, 4, INK)
    capsule(276, 584, 276, 640, 5, TEAL)
    capsule(324, 584, 324, 640, 5, TEAL)
    circle(332, 606, 7, GOLD)                       # knob
    rrect(268, 652, 332, 664, 4, INK)              # step
    # number plaque beside the door
    circle(428, 588, 40, CREAM)
    circle(428, 588, 34, CORAL)
    text("24", 428, 588, 42, CREAM, 0.20, max_width=52)
    # top sign board with the shop name, two big lines
    rrect(64, 42, 536, 168, 20, INK)
    rrect(74, 52, 526, 158, 14, (58, 34, 86))
    for x in (94, 506):
        circle(x, 82, 7, GOLD)
        circle(x, 132, 7, GOLD)
    text("THE EXTRA", 300, 80, 46, CREAM, 0.18, max_width=400)
    text("HOUR", 300, 134, 46, GOLD, 0.18, max_width=400)
    # caps above and below the glass
    rrect(104, 168, 496, 200, 8, CORAL)
    rect(104, 190, 496, 200, SAND_DARK)
    rrect(96, 640, 504, 692, 10, INK)
    rrect(106, 648, 494, 684, 8, (58, 34, 86))
    text("MINUTES HOURS DAYS", 300, 666, 27, GOLD, 0.18, max_width=356)
    plant(70)
    plant(530)


def downscale():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for c in range(3):
                total = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3 + c
                    for dx in range(SS):
                        total += px[base + dx * 3]
                out[i + c] = total // (SS * SS)
    return bytes(out)


def write_png(path, raw):
    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    scan = b"".join(b"\x00" + raw[y * W * 3:(y + 1) * W * 3]
                    for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(scan, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    sky()
    pavement()
    building()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downscale())


if __name__ == "__main__":
    main()
