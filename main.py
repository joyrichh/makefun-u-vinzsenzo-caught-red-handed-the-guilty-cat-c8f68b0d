#!/usr/bin/env python3
"""Caught red-handed: a dramatically guilty cat beside a spilled coffee mug.

Pure Python standard library. The scene is drawn at twice final size with
small hand-rolled rasterizers (scanline polygons, rotated ellipses and
capsule strokes), box-downsampled for anti-aliasing, and encoded as PNG
with zlib/struct. No Pillow, no network, no image API.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

# Palette: warm room, orange cat, red mug, dark coffee. High value contrast
# everywhere so the gag survives a small thumbnail.
INK = (43, 30, 34)
WALL_T = (255, 214, 165)
WALL_B = (255, 183, 128)
SPOT = (255, 240, 205)
TABLE = (166, 99, 58)
TABLE_D = (128, 70, 40)
TABLE_L = (196, 128, 76)
CAT = (245, 145, 52)
CAT_D = (205, 102, 32)
CAT_L = (255, 178, 92)
CREAM = (255, 238, 205)
PINK = (244, 128, 140)
PINK_D = (216, 84, 104)
WHITE = (255, 255, 255)
MUG = (214, 45, 55)
MUG_D = (165, 28, 42)
MUG_L = (240, 92, 96)
COFFEE = (92, 48, 24)
COFFEE_L = (140, 82, 40)
COFFEE_D = (62, 32, 16)
GOLD = (250, 196, 64)
GOLD_D = (216, 150, 32)
TEAL = (36, 128, 128)
SWEAT = (110, 200, 240)


def S(v):
    return v * SS


def poly(pts, c):
    """Scanline polygon fill; points are in final 1024-space."""
    p = [(S(x), S(y)) for x, y in pts]
    ys = [q[1] for q in p]
    y0 = max(0, int(min(ys)))
    y1 = min(SH - 1, int(max(ys)) + 1)
    row = bytes(c)
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]
            x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            a = max(0, int(xs[i]))
            b = min(SW - 1, int(xs[i + 1]))
            if b >= a:
                j = (y * SW + a) * 3
                buf[j:j + (b - a + 1) * 3] = row * (b - a + 1)


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    """Filled (optionally rotated) ellipse, solved per scanline."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
    exty = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
    y0 = max(0, int(S(cy - exty)))
    y1 = min(SH - 1, int(S(cy + exty)) + 1)
    row = bytes(c)
    irx = 1.0 / (S(rx) ** 2)
    iry = 1.0 / (S(ry) ** 2)
    ccx, ccy = S(cx), S(cy)
    A = ca * ca * irx + sa * sa * iry
    for y in range(y0, y1 + 1):
        dy = y + 0.5 - ccy
        B = 2.0 * dy * ca * sa * (irx - iry)
        C = dy * dy * (sa * sa * irx + ca * ca * iry) - 1.0
        disc = B * B - 4.0 * A * C
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        lo = max(0, int(math.ceil(ccx + (-B - sq) / (2.0 * A) - 0.5)))
        hi = min(SW - 1, int(math.floor(ccx + (-B + sq) / (2.0 * A) - 0.5)))
        if hi >= lo:
            j = (y * SW + lo) * 3
            buf[j:j + (hi - lo + 1) * 3] = row * (hi - lo + 1)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def capsule(x1, y1, x2, y2, width, c):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(2.0, width * 0.30)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                width / 2.0, width / 2.0, c)


def polyline(pts, width, c, close=False):
    seq = list(pts) + ([pts[0]] if close else [])
    for (x1, y1), (x2, y2) in zip(seq, seq[1:]):
        capsule(x1, y1, x2, y2, width, c)


def bezier(p0, p1, p2, p3, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        x = (u ** 3 * p0[0] + 3 * u * u * t * p1[0]
             + 3 * u * t * t * p2[0] + t ** 3 * p3[0])
        y = (u ** 3 * p0[1] + 3 * u * u * t * p1[1]
             + 3 * u * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


def arc_pts(cx, cy, rx, ry, a0, a1, rot=0.0, n=40):
    """Points along an ellipse arc; angles in degrees."""
    r = math.radians(rot)
    pts = []
    for i in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * i / n)
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * math.cos(r) - y * math.sin(r),
                    cy + x * math.sin(r) + y * math.cos(r)))
    return pts


def outlined_ellipse(cx, cy, rx, ry, fill, rot=0.0, ow=9):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


def outlined_poly(pts, fill, ow=10):
    polyline(pts, ow * 2, INK, close=True)
    poly(pts, fill)


def blob(cx, cy, rx, ry, c, wobble=0.16, seed=0.0, rot=0.0):
    """Irregular puddle-like blob from a wobbled radial outline."""
    r = math.radians(rot)
    pts = []
    for i in range(56):
        t = 2.0 * math.pi * i / 56
        k = (1.0 + wobble * math.sin(3 * t + seed)
             + 0.55 * wobble * math.sin(5 * t + seed * 2.7)
             + 0.35 * wobble * math.cos(8 * t - seed))
        x, y = rx * k * math.cos(t), ry * k * math.sin(t)
        pts.append((cx + x * math.cos(r) - y * math.sin(r),
                    cy + x * math.sin(r) + y * math.cos(r)))
    poly(pts, c)
    return pts


def paw_print(cx, cy, scale, rot, c):
    """One coffee paw print: main pad plus four toe beans."""
    r = math.radians(rot)

    def place(dx, dy):
        return (cx + (dx * math.cos(r) - dy * math.sin(r)) * scale,
                cy + (dx * math.sin(r) + dy * math.cos(r)) * scale)

    x, y = place(0, 8)
    ellipse(x, y, 21 * scale, 16 * scale, c, rot)
    for dx, dy, s in ((-24, -10, 8.5), (-9, -19, 9.5),
                      (8, -19, 9.5), (23, -10, 8.5)):
        x, y = place(dx, dy)
        ellipse(x, y, s * scale, s * 1.25 * scale, c, rot)


def draw_room():
    # Warm wall, graded in horizontal bands.
    bands = 48
    for i in range(bands):
        t = i / (bands - 1)
        c = tuple(int(WALL_T[k] + (WALL_B[k] - WALL_T[k]) * t)
                  for k in range(3))
        y0 = 742 * i / bands
        y1 = 742 * (i + 1) / bands + 1
        poly([(0, y0), (W, y0), (W, y1), (0, y1)], c)
    # A pale spotlight pool behind the culprit, like an interrogation lamp.
    ellipse(430, 455, 455, 430, SPOT)
    ellipse(430, 455, 400, 378, (255, 246, 220))
    # Tabletop the whole crime happened on.
    poly([(0, 742), (W, 742), (W, H), (0, H)], TABLE)
    poly([(0, 742), (W, 742), (W, 792), (0, 792)], TABLE_L)
    capsule(0, 742, W, 742, 10, INK)
    for y in (845, 925):
        capsule(0, y, W, y - 14, 6, TABLE_D)
    for x in (120, 940):
        capsule(x, 806, x - 30, 1006, 5, TABLE_D)


def draw_cat_body():
    # Tail curling round the left side, tip twitching on the table.
    tail = bezier((255, 790), (105, 815), (105, 945), (300, 952), 30)
    tail += bezier((300, 952), (420, 958), (500, 930), (545, 955), 20)[1:]
    polyline(tail, 84, INK)
    polyline(tail, 62, CAT)
    for x, y, a in ((150, 880, 55), (205, 930, 80), (300, 948, 95),
                    (410, 945, 95), (500, 935, 70)):
        capsule(x - 26 * math.cos(math.radians(a)),
                y - 26 * math.sin(math.radians(a)),
                x + 26 * math.cos(math.radians(a)),
                y + 26 * math.sin(math.radians(a)), 20, CAT_D)
    # Upright, stiff, far-too-innocent sitting body.
    outlined_ellipse(405, 705, 222, 252, CAT, ow=10)
    outlined_ellipse(232, 845, 92, 118, CAT, rot=18, ow=9)   # haunches
    outlined_ellipse(578, 845, 92, 118, CAT, rot=-18, ow=9)
    ellipse(405, 735, 128, 185, CREAM)                       # chest bib
    # One front leg planted dead straight and stiff: "I have been
    # sitting like this the whole time."
    capsule(338, 822, 336, 892, 96, INK)
    capsule(338, 822, 336, 892, 74, CAT_L)
    outlined_ellipse(336, 906, 68, 38, CREAM, ow=9)
    for dx in (-26, 0, 26):
        capsule(336 + dx, 886, 336 + dx, 912, 7, INK)
    # The other paw is still raised mid-swat, and it is coffee-brown.
    capsule(515, 655, 648, 562, 98, INK)
    capsule(515, 655, 648, 562, 76, CAT)
    outlined_ellipse(678, 522, 60, 72, CAT_L, rot=-18, ow=10)
    ellipse(678, 548, 34, 28, COFFEE, rot=-18)               # stained pad
    for dx, dy in ((-38, -34), (-13, -48), (14, -48), (38, -32)):
        ellipse(678 + dx, 522 + dy, 13, 17, COFFEE, rot=-18)  # stained toes
    # A drip falls from the guilty paw.
    poly([(664, 596), (690, 596), (677, 640)], COFFEE)
    circle(677, 596, 14, COFFEE)
    circle(677, 664, 11, COFFEE)


def draw_cat_head():
    # Ears flattened sideways: the universal cat confession.
    outlined_poly([(268, 262), (92, 366), (212, 440), (312, 356)], CAT, 10)
    outlined_poly([(542, 262), (718, 366), (598, 440), (498, 356)], CAT, 10)
    poly([(252, 304), (152, 362), (224, 404)], PINK)
    poly([(558, 304), (658, 362), (586, 404)], PINK)
    # Big round head.
    outlined_ellipse(405, 382, 216, 196, CAT, ow=11)
    for dx in (-62, 0, 62):                                  # forehead stripes
        capsule(405 + dx, 196, 405 + dx, 248, 20, CAT_D)
    for x, y, dx in ((212, 430, 52), (598, 430, -52)):       # cheek stripes
        capsule(x, y, x + dx, y + 14, 16, CAT_D)
    ellipse(405, 478, 126, 84, CREAM)                        # muzzle
    ellipse(262, 478, 42, 26, (250, 170, 150))               # blush
    ellipse(548, 478, 42, 26, (250, 170, 150))
    # Huge side-eye, pupils jammed toward the mug (and the viewer).
    for cx in (322, 488):
        outlined_ellipse(cx, 378, 64, 74, WHITE, ow=10)
    for cx in (322, 488):
        circle(cx + 40, 400, 27, INK)
        circle(cx + 49, 388, 9, WHITE)
    # Worried brows, inner ends lifted: pure pleading.
    capsule(258, 302, 372, 272, 19, INK)
    capsule(552, 302, 438, 272, 19, INK)
    # Nose and a tight, wobbly, saying-nothing mouth.
    poly([(378, 448), (432, 448), (405, 482)], PINK_D)
    polyline([(405, 482), (405, 498)], 8, INK)
    polyline([(348, 508), (376, 496), (405, 508), (434, 496), (462, 508)],
             10, INK)
    # Coffee smudge at the mouth corner: somebody had a lick.
    blob(486, 512, 30, 17, COFFEE, wobble=0.22, seed=1.7, rot=18)
    # Drooping whiskers.
    for sx, sy, ex, ey in ((300, 462, 150, 438), (298, 492, 158, 502),
                           (510, 462, 660, 438), (512, 492, 652, 502)):
        capsule(sx, sy, ex, ey, 7, INK)
    # Sweat drops flying off: caught, and he knows it.
    for cx, cy, s in ((648, 268, 1.0), (696, 338, 0.62)):
        poly([(cx, cy - 44 * s), (cx - 24 * s, cy + 16 * s),
              (cx + 24 * s, cy + 16 * s)], SWEAT)
        circle(cx, cy + 14 * s, 24 * s, SWEAT)
        circle(cx - 8 * s, cy + 6 * s, 7 * s, WHITE)
    # A crooked halo, worn for the performance of innocence.
    halo = arc_pts(392, 118, 128, 36, 0, 360, rot=-13, n=64)
    polyline(halo, 26, GOLD_D, close=True)
    polyline(halo, 15, GOLD, close=True)


def draw_spill_and_mug():
    # Puddle first: a broad coffee slick whose pointed end aims straight
    # at the cat, like an arrow in a detective diagram.
    poly([(452, 918), (585, 862), (600, 972)], COFFEE)
    blob(688, 914, 238, 64, COFFEE, wobble=0.13, seed=0.6)
    blob(700, 902, 185, 44, COFFEE_L, wobble=0.16, seed=2.4)
    blob(690, 896, 120, 26, COFFEE, wobble=0.18, seed=4.1)
    # Paw-print trail across the spill, leading straight back to the
    # culprit; pale prints so they read against the dark coffee.
    paw_print(648, 920, 1.0, -74, (205, 150, 92))
    paw_print(548, 940, 0.94, -82, (205, 150, 92))
    paw_print(460, 922, 0.88, -70, (205, 150, 92))
    # Mug handle, arcing up behind the body of the mug.
    handle = arc_pts(918, 712, 82, 74, -175, 95, n=44)
    polyline(handle, 40, INK)
    polyline(handle, 24, MUG)
    # The mug itself, knocked clean onto its side.
    outlined_ellipse(838, 798, 148, 108, MUG, rot=-16, ow=11)
    outlined_ellipse(958, 758, 38, 84, MUG_D, rot=-16, ow=9)  # base
    capsule(770, 722, 850, 700, 26, MUG_L)                    # highlight
    circle(862, 800, 52, WHITE)                               # paw emblem
    paw_print(862, 806, 0.95, 0, MUG)
    # Open mouth of the mug, facing the cat, still pouring.
    outlined_ellipse(714, 840, 50, 94, WHITE, rot=-16, ow=10)
    ellipse(714, 840, 38, 80, COFFEE_D, rot=-16)
    ellipse(706, 812, 24, 44, COFFEE, rot=-16)
    poly([(700, 872), (748, 884), (724, 934), (678, 920)], COFFEE)
    # Splash frozen mid-air around the rim.
    for cx, cy, r in ((648, 748, 19), (618, 800, 14), (672, 700, 12),
                      (640, 862, 11), (716, 668, 10)):
        circle(cx, cy, r, COFFEE)
        circle(cx - r * 0.3, cy - r * 0.3, max(3, r * 0.32), COFFEE_L)
    pts = bezier((706, 762), (672, 736), (652, 740), (632, 720))
    polyline(pts, 8, COFFEE)
    # Steam curling off the mug, well clear of the raised paw.
    for x0 in (828, 896):
        pts = bezier((x0, 648), (x0 - 30, 596), (x0 + 30, 552),
                     (x0 - 6, 496), 30)
        polyline(pts, 11, (255, 250, 240))


def render():
    draw_room()
    ellipse(420, 952, 300, 46, TABLE_D)      # soft shadows on the table
    ellipse(845, 918, 185, 40, TABLE_D)
    draw_cat_body()
    draw_spill_and_mug()
    draw_cat_head()


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            acc0 = acc1 = acc2 = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc0 += buf[i]
                    acc1 += buf[i + 1]
                    acc2 += buf[i + 2]
            j = (y * W + x) * 3
            n = SS * SS
            out[j] = acc0 // n
            out[j + 1] = acc1 // n
            out[j + 2] = acc2 // n
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    render()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
