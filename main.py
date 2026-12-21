#!/usr/bin/env python3
"""Only Over the Laundry - one frame, pure standard library.

The exact second: sunshine on the left, a smug storm cloud parked over
the clothesline on the right, and rain falling only on the fresh wash
while its owner is still clipping the last sock up.
"""
import math
import os
import struct
import zlib

W = 1024
SS = 2
S = W * SS
buf = bytearray(S * S * 3)


def rgb(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def darken(c, f):
    return tuple(max(0, int(v * f)) for v in c)


def lighten(c, f):
    return tuple(min(255, int(v + (255 - v) * f)) for v in c)


def span(y, x0, x1, c):
    if y < 0 or y >= S:
        return
    x0 = max(0, int(x0))
    x1 = min(S - 1, int(x1))
    if x1 < x0:
        return
    i = (y * S + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def poly(points, c):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(S - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c)


def ellipse(cx, cy, rx, ry, c):
    y0 = max(0, int((cy - ry) * SS))
    y1 = min(S - 1, int((cy + ry) * SS))
    for y in range(y0, y1 + 1):
        dy = ((y + 0.5) / SS - cy) / ry
        if abs(dy) >= 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        span(y, (cx - dx) * SS, (cx + dx) * SS, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def rect(x0, y0, x1, y1, c):
    poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def line(x1, y1, x2, y2, w, c):
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], c)
    circle(x1, y1, w / 2, c)
    circle(x2, y2, w / 2, c)


def outline(points, w, c):
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        line(x1, y1, x2, y2, w, c)


def arc(cx, cy, rx, ry, a0, a1, w, c, steps=28):
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


INK = rgb("#26303e")
WHITE = rgb("#ffffff")

# ---------------------------------------------------------------- sky
# Diagonal split: warm sunshine left, storm slate right, in soft bands.
sun_top, sun_bot = rgb("#8fd4f2"), rgb("#fdf3c8")
storm_top, storm_bot = rgb("#46586e"), rgb("#93a7b8")
for i in range(64):
    y0 = i * W / 64
    y1 = (i + 1) * W / 64 + 1
    t = i / 63
    split0 = 640 - 300 * (y0 / W)
    split1 = 640 - 300 * (y1 / W)
    poly([(0, y0), (split0, y0), (split1, y1), (0, y1)], mix(sun_top, sun_bot, t))
    poly([(split0, y0), (W, y0), (W, y1), (split1, y1)],
         mix(storm_top, storm_bot, t))

# ---------------------------------------------------------------- sun
sun_c = rgb("#ffd93b")
for k in range(12):
    a = k * math.pi / 6 + 0.22
    a2 = a + 0.16
    poly([(150 + 92 * math.cos(a), 148 + 92 * math.sin(a)),
          (150 + 138 * math.cos(a + 0.08), 148 + 138 * math.sin(a + 0.08)),
          (150 + 92 * math.cos(a2), 148 + 92 * math.sin(a2))], rgb("#ffb52e"))
circle(150, 148, 92, sun_c)
circle(150, 148, 92, sun_c)
arc(150, 148, 92, 92, 0, 2 * math.pi, 7, rgb("#e8930c"))
# eyes glancing right at the cloud, flat unimpressed mouth, rosy cheeks
for ex in (118, 178):
    ellipse(ex, 132, 17, 22, WHITE)
    circle(ex + 8, 136, 8, INK)
    circle(ex + 11, 132, 3, WHITE)
line(96, 104, 138, 116, 8, INK)
line(202, 104, 164, 116, 8, INK)
line(122, 186, 180, 182, 8, INK)
ellipse(92, 170, 20, 12, rgb("#ffb27d"))
ellipse(210, 170, 20, 12, rgb("#ffb27d"))

# ---------------------------------------------------------------- house
rect(28, 500, 300, 790, rgb("#ffe3b3"))
rect(28, 500, 300, 790, rgb("#ffe3b3"))
for i in range(6):  # wall shading bands
    rect(28, 500 + i * 48, 300, 524 + i * 48, rgb("#ffd9a0"))
poly([(8, 512), (164, 408), (322, 512)], rgb("#c75146"))
poly([(8, 512), (164, 408), (322, 512), (300, 512), (164, 432), (30, 512)],
     rgb("#a83e35"))
rrect(66, 556, 196, 696, 10, rgb("#7a4a2b"))
rect(78, 568, 184, 684, rgb("#bfe8f7"))
line(131, 568, 131, 684, 8, rgb("#7a4a2b"))
line(78, 626, 184, 626, 8, rgb("#7a4a2b"))
# cat silhouette watching from the window, dry and smug
ellipse(104, 656, 26, 30, rgb("#3a3f4a"))
circle(104, 618, 20, rgb("#3a3f4a"))
poly([(88, 606), (92, 584), (104, 600)], rgb("#3a3f4a"))
poly([(120, 606), (116, 584), (104, 600)], rgb("#3a3f4a"))
circle(97, 616, 3.5, rgb("#ffd93b"))
circle(111, 616, 3.5, rgb("#ffd93b"))
arc(150, 668, 34, 16, math.pi * 0.9, math.pi * 1.9, 7, rgb("#3a3f4a"))
rrect(222, 580, 282, 790, 8, rgb("#8a5a33"))
circle(268, 692, 6, rgb("#ffd93b"))

# ---------------------------------------------------------------- ground
poly([(0, 786), (430, 786), (360, 1024), (0, 1024)], rgb("#69b84f"))
poly([(430, 786), (1024, 786), (1024, 1024), (360, 1024)], rgb("#3f7a4e"))
poly([(430, 786), (1024, 786), (1024, 850), (405, 850)], rgb("#356b43"))
# fence
for fx in range(330, 1010, 62):
    poly([(fx, 726), (fx + 18, 706), (fx + 36, 726), (fx + 36, 824),
          (fx, 824)], rgb("#a9743f") if fx < 560 else rgb("#7d5a38"))
rect(320, 748, 1024, 766, rgb("#8a5f34"))
rect(320, 792, 1024, 810, rgb("#8a5f34"))
# bushes
for bx, by, br, bc in ((356, 806, 52, "#4c9a45"), (452, 822, 44, "#57aa4e"),
                       (946, 812, 58, "#2f6b40"), (60, 812, 56, "#57aa4e"),
                       (176, 828, 46, "#4c9a45")):
    circle(bx, by, br, rgb(bc))
    circle(bx - br * 0.5, by + 12, br * 0.62, rgb(bc))
    circle(bx + br * 0.5, by + 12, br * 0.62, rgb(bc))
    circle(bx - 14, by - 16, 7, rgb("#ff8fab"))
    circle(bx + 20, by - 6, 6, rgb("#ffd93b"))

# deterministic texture: dry grass + flowers left, wet speckles right
seed = 20261222


def rnd():
    global seed
    seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
    return seed / 0x7FFFFFFF


for _ in range(260):
    x = rnd() * 430
    y = 800 + rnd() * 215
    line(x, y, x - 4 + rnd() * 8, y - 14 - rnd() * 12, 3.4,
         rgb("#57aa4e") if rnd() < 0.7 else rgb("#8fd45e"))
for _ in range(46):
    x = 16 + rnd() * 400
    y = 820 + rnd() * 190
    c = [rgb("#ff8fab"), rgb("#ffd93b"), WHITE, rgb("#c39bff")][int(rnd() * 4)]
    for k in range(5):
        a = k * 2 * math.pi / 5
        circle(x + 7 * math.cos(a), y + 7 * math.sin(a), 5.5, c)
    circle(x, y, 4, rgb("#ff9f1c"))
for _ in range(180):
    x = 470 + rnd() * 540
    y = 800 + rnd() * 215
    ellipse(x, y, 5 + rnd() * 9, 2.4, rgb("#2f5f3d"))

# puddle under the laundry side, with ripples
ellipse(800, 956, 225, 52, rgb("#6fb7d9"))
ellipse(800, 950, 205, 44, rgb("#8fcbe8"))
for cx, cy, rx in ((700, 950, 46), (852, 966, 60), (770, 934, 30),
                   (918, 942, 34)):
    arc(cx, cy, rx, rx * 0.26, 0, 2 * math.pi, 4.5, WHITE)
    arc(cx, cy, rx * 0.55, rx * 0.15, 0, 2 * math.pi, 4, rgb("#dff4fd"))

# ---------------------------------------------------------------- cloud
# Big smug storm cloud parked exactly over the line's right half.
cloud = rgb("#4a5d75")
cloud_hi = rgb("#657d99")
for cx, cy, r in ((640, 196, 86), (730, 142, 112), (842, 122, 124),
                  (946, 160, 100), (700, 222, 80), (830, 216, 96),
                  (952, 226, 72)):
    circle(cx, cy, r, cloud)
for cx, cy, r in ((716, 118, 62), (836, 96, 70), (640, 168, 44)):
    circle(cx, cy, r, cloud_hi)
ellipse(800, 252, 235, 44, cloud)
# sly half-lidded eyes looking down at the laundry
for ex in (742, 852):
    ellipse(ex, 196, 30, 24, WHITE)
    circle(ex - 4, 208, 11, INK)
    circle(ex, 203, 4, WHITE)
    poly([(ex - 34, 172), (ex + 34, 172), (ex + 34, 192), (ex - 34, 198)],
         cloud)
line(700, 158, 782, 176, 10, INK)
line(894, 158, 814, 176, 10, INK)
# wide grin with one fang
arc(798, 226, 74, 44, math.pi * 0.12, math.pi * 0.88, 11, INK)
poly([(742, 256), (762, 258), (750, 292)], WHITE)
outline([(742, 256), (762, 258), (750, 292)], 3.5, INK)
ellipse(676, 238, 24, 13, rgb("#5b718c"))
ellipse(924, 238, 24, 13, rgb("#5b718c"))

# ------------------------------------------------------------ clothesline
line(96, 300, 96, 800, 13, rgb("#7a4a2b"))
line(962, 292, 962, 800, 13, rgb("#5d3d24"))
circle(96, 296, 12, rgb("#8a5a33"))
circle(962, 288, 12, rgb("#6e4a2c"))
# sagging line in segments
line_pts = []
for i in range(41):
    t = i / 40
    x = 96 + (962 - 96) * t
    y = 300 + (292 - 300) * t + 44 * math.sin(math.pi * t)
    line_pts.append((x, y))
for i in range(40):
    line(line_pts[i][0], line_pts[i][1], line_pts[i + 1][0],
         line_pts[i + 1][1], 6, INK)


def line_y(x):
    t = (x - 96) / (962 - 96)
    return 300 - 8 * t + 44 * math.sin(math.pi * t)


def pin(x, c=rgb("#ffb52e")):
    y = line_y(x)
    rrect(x - 7, y - 16, x + 7, y + 22, 5, c)
    line(x - 7, y + 2, x + 7, y + 2, 4, darken(c, 0.72))


def garment_shadow(x0, x1, ytop, ybot):
    poly([(x0 + 14, ytop + 16), (x1 + 14, ytop + 16), (x1 + 8, ybot + 14),
          (x0 + 20, ybot + 14)], rgb("#000000"))


# towel, still dry and sunny, yellow stripes + fringe
ty = line_y(200)
poly([(132, ty), (272, line_y(272)), (266, 540), (138, 548)], rgb("#ffd93b"))
poly([(226, line_y(226)), (272, line_y(272)), (266, 540), (222, 544)],
     rgb("#f2c230"))
for fy in (452, 486):
    line(136, fy, 268, fy - 6, 15, rgb("#ff8fab"))
    line(136, fy + 22, 268, fy + 16, 8, WHITE)
for fx in range(146, 262, 16):
    line(fx, 546, fx - 3, 574, 5, rgb("#f2c230"))
line(180, ty + 8, 176, 540, 5, rgb("#e0aa1e"))
outline([(132, ty), (272, line_y(272)), (266, 540), (138, 548)], 6, INK)
pin(150)
pin(254)

# jeans, blue, pockets + stitching, legs parting
jy = line_y(345)
poly([(288, jy), (404, line_y(404)), (398, 596), (356, 596), (346, 470),
      (336, 596), (294, 596)], rgb("#2f6fd0"))
poly([(356, jy), (404, line_y(404)), (398, 596), (356, 596), (346, 470)],
     rgb("#265db2"))
rect(288, jy, 404, jy + 30, rgb("#265db2"))
arc(318, jy + 44, 26, 30, 0, math.pi, 5, rgb("#ffd93b"))
arc(376, jy + 44, 26, 30, 0, math.pi, 5, rgb("#ffd93b"))
for sx in (306, 386):
    for sy in range(int(jy) + 120, 580, 26):
        line(sx, sy, sx, sy + 13, 4.5, rgb("#ffd93b"))
circle(346, jy + 15, 7, rgb("#ffd93b"))
outline([(288, jy), (404, line_y(404)), (398, 596), (356, 596), (346, 470),
         (336, 596), (294, 596)], 6, INK)
pin(306)
pin(386)

# white shirt hero: already spotted by the first fat drops, splash crown
sy = line_y(500)
shirt = [(452, sy), (548, line_y(548)), (606, sy + 62), (560, sy + 118),
         (556, 586), (444, 586), (440, sy + 118), (394, sy + 62)]
poly(shirt, WHITE)
poly([(512, sy + 4), (548, line_y(548)), (606, sy + 62), (560, sy + 118),
      (556, 586), (512, 586)], rgb("#dbe7f2"))
arc(500, sy + 6, 34, 26, 0, math.pi, 7, rgb("#b9cbdd"))
line(478, sy + 130, 474, 580, 5, rgb("#c4d6e8"))
line(526, sy + 130, 530, 580, 5, rgb("#c4d6e8"))
for sx, syy, sr in ((472, 420, 17), (528, 452, 22), (492, 512, 14),
                    (548, 540, 12), (452, 556, 10), (520, 392, 11)):
    ellipse(sx, syy, sr, sr * 0.78, rgb("#9fc9e8"))
    ellipse(sx, syy, sr * 0.55, sr * 0.42, rgb("#6fb7d9"))
outline(shirt, 6.5, INK)
pin(462)
pin(538)
# splash crown where a drop just landed on the shirt
for a in (-1.15, -0.7, -0.25, 0.25, 0.7, 1.15):
    line(528, 452, 528 + 34 * math.sin(a), 452 - 30 * math.cos(a), 6,
         rgb("#4aa3d8"))
    circle(528 + 38 * math.sin(a), 452 - 34 * math.cos(a), 6.5,
           rgb("#4aa3d8"))

# red floral dress, hem already dripping
dy = line_y(618)
dress = [(584, dy), (652, line_y(652)), (684, 588), (546, 588)]
poly(dress, rgb("#e63950"))
poly([(622, dy), (652, line_y(652)), (684, 588), (628, 588)],
     rgb("#c92a42"))
rect(580, dy + 74, 656, dy + 94, rgb("#ffd93b"))
for fx, fy in ((592, 452), (642, 486), (600, 536), (656, 552), (622, 420)):
    for k in range(5):
        a = k * 2 * math.pi / 5
        circle(fx + 9 * math.cos(a), fy + 9 * math.sin(a), 7, WHITE)
    circle(fx, fy, 5, rgb("#ffd93b"))
outline(dress, 6.5, INK)
pin(594)
pin(642)
for dx in (574, 616, 662):
    ellipse(dx, 612, 7, 13, rgb("#4aa3d8"))
    line(dx, 588, dx, 602, 4, rgb("#4aa3d8"))

# last sock, teal, hanging by ONE pin, tilted - being clipped right now.
# Kept clear of her head so the one-pin joke reads at thumbnail size.
# its yellow mate is already up with both pins, just left of the last sock
sock2 = [(700, 326), (746, 334), (742, 404), (776, 432), (764, 466),
         (714, 452), (698, 404)]
poly(sock2, rgb("#ffd93b"))
line(702, 350, 744, 358, 8, rgb("#12b5a5"))
outline(sock2, 6, INK)
pin(708)
pin(736)
# LAST sock, teal, at the end of the line: ONE pin in its left corner,
# right corner drooping unpinned - she is clipping it this second.
sock = [(800, 320), (858, 334), (852, 406), (892, 436), (878, 472),
        (818, 456), (796, 404)]
poly(sock, rgb("#12b5a5"))
poly([(800, 320), (858, 334), (854, 372), (798, 360)], rgb("#ffd93b"))
line(802, 344, 856, 356, 7, rgb("#e63950"))
ellipse(852, 446, 29, 23, rgb("#0d9488"))
outline(sock, 7, INK)
pin(806, rgb("#ff8fab"))

# ---------------------------------------------------------------- owner
skin = rgb("#f2b183")
skin_sh = rgb("#dd9668")
hair = rgb("#4a2c1a")
dress_c = rgb("#147d8a")
# legs: one foot in the puddle, one on dry grass
line(668, 900, 640, 986, 40, skin)
line(762, 900, 796, 978, 40, skin)
ellipse(628, 992, 34, 15, rgb("#e63950"))
ellipse(812, 988, 36, 15, rgb("#e63950"))
for a in (-0.9, -0.45, 0, 0.45, 0.9):  # puddle splash at wet foot
    line(812, 984, 812 + 40 * math.sin(a), 984 - 30 * math.cos(a), 6,
         rgb("#4aa3d8"))
    circle(812 + 44 * math.sin(a), 984 - 34 * math.cos(a), 6,
           rgb("#4aa3d8"))
# body: teal dress + cream apron
poly([(628, 712), (800, 712), (846, 936), (586, 936)], dress_c)
poly([(760, 712), (800, 712), (846, 936), (772, 936)], darken(dress_c, 0.8))
poly([(656, 742), (776, 742), (800, 930), (632, 930)], rgb("#fff6e0"))
line(656, 742, 640, 700, 12, rgb("#fff6e0"))
line(776, 742, 792, 700, 12, rgb("#fff6e0"))
outline([(656, 742), (776, 742), (800, 930), (632, 930)], 5.5, INK)
# apron pocket spilling spare pins
rrect(686, 836, 762, 908, 12, rgb("#ffe9bd"))
outline([(686, 836), (762, 836), (762, 908), (686, 908)], 5, INK)
for px, pc in ((700, "#ff8fab"), (724, "#ffb52e"), (748, "#12b5a5")):
    line(px, 852, px + 6, 812, 11, rgb(pc))
# raised right arm, routed right of her head so it never hides the sock;
# her hand is at the sock's one pin, clipping it NOW
line(796, 730, 882, 560, 42, dress_c)
line(882, 560, 904, 384, 34, skin)
line(904, 384, 822, 348, 29, skin)
circle(816, 342, 25, skin)
for fx, fy in ((796, 320), (816, 312), (836, 322)):
    line(816, 340, fx, fy, 12, skin)
rrect(800, 288, 816, 326, 6, rgb("#ff8fab"))  # pin in her fingers
# left arm down to the basket
line(636, 736, 548, 842, 42, dress_c)
line(548, 842, 520, 884, 34, skin)
circle(516, 890, 24, skin)
# neck + head, big, looking up-right at the cloud
rect(694, 676, 738, 726, skin_sh)
circle(716, 606, 104, skin)
ellipse(716, 540, 108, 66, hair)
circle(716, 606, 104, skin)
ellipse(716, 526, 110, 62, hair)
circle(806, 486, 40, hair)  # bun
for px, pc in ((788, "#ffb52e"), (812, "#ff8fab"), (834, "#12b5a5")):
    line(px, 500, px + 14, 452, 10, rgb(pc))  # spare pins in the bun
arc(716, 606, 104, 104, math.pi * 1.02, math.pi * 1.98, 9, hair)
ellipse(620, 626, 17, 24, skin)
ellipse(812, 626, 17, 24, skin)
# huge betrayed eyes aimed up at the cloud
for ex in (676, 756):
    ellipse(ex, 606, 27, 34, WHITE)
    circle(ex + 10, 588, 13, INK)
    circle(ex + 15, 582, 4.5, WHITE)
line(642, 552, 700, 572, 11, INK)
line(792, 552, 738, 572, 11, INK)
# nose with a fat drop splashing on it right now
arc(722, 640, 14, 20, -0.4, 2.2, 6, skin_sh)
ellipse(730, 632, 11, 15, rgb("#4aa3d8"))
for a in (-1.1, -0.55, 0, 0.55, 1.1):
    line(730, 628, 730 + 21 * math.sin(a), 628 - 18 * math.cos(a), 5,
         rgb("#4aa3d8"))
    circle(730 + 24 * math.sin(a), 628 - 21 * math.cos(a), 5,
           rgb("#4aa3d8"))
# open betrayed mouth
ellipse(714, 686, 30, 24, rgb("#7a2436"))
ellipse(714, 696, 19, 12, rgb("#e63950"))
rect(692, 664, 736, 678, WHITE)
ellipse(644, 664, 24, 14, rgb("#ff9e8a"))
ellipse(788, 664, 24, 14, rgb("#ff9e8a"))

# basket in her left hand, woven, pink sock escaping
arc(452, 862, 86, 60, math.pi, 2 * math.pi, 10, rgb("#8a5a33"))
poly([(372, 862), (532, 862), (504, 982), (400, 982)], rgb("#c98d4b"))
for i in range(4):
    yy = 886 + i * 26
    line(380 + i * 4, yy, 524 - i * 4, yy, 7, rgb("#a9743f"))
for vx in range(404, 512, 27):
    line(vx, 864, vx - 8, 980, 6, rgb("#a9743f"))
outline([(372, 862), (532, 862), (504, 982), (400, 982)], 6, INK)
ellipse(452, 856, 82, 26, rgb("#8a5a33"))
ellipse(420, 838, 48, 30, WHITE)
ellipse(486, 842, 42, 26, rgb("#8fd4f2"))
# escaping pink sock over the basket rim
poly([(372, 846), (408, 830), (424, 884), (452, 906), (436, 934),
      (396, 916), (378, 884)], rgb("#ff8fab"))
line(380, 858, 414, 846, 8, WHITE)
outline([(372, 846), (408, 830), (424, 884), (452, 906), (436, 934),
         (396, 916), (378, 884)], 5.5, INK)

# ------------------------------------------------- cat, dry, bottom-left
cat = rgb("#f59b3c")
cat_sh = rgb("#dd7f26")
ellipse(196, 946, 104, 44, cat)
ellipse(196, 930, 96, 38, lighten(cat, 0.12))
circle(102, 916, 42, cat)
poly([(72, 892), (78, 852), (102, 880)], cat)
poly([(128, 890), (138, 852), (150, 884)], cat)
poly([(80, 888), (84, 866), (98, 882)], rgb("#ff8fab"))
poly([(126, 886), (132, 866), (142, 882)], rgb("#ff8fab"))
arc(92, 914, 13, 9, math.pi * 0.1, math.pi * 0.9, 5.5, INK)  # eye shut
circle(122, 910, 6, INK)  # one eye open, watching the rain miss her
circle(124, 908, 2.2, WHITE)
poly([(102, 928), (112, 928), (107, 936)], rgb("#e63950"))
for sx in (176, 216, 254):
    arc(sx, 922, 16, 26, math.pi * 1.15, math.pi * 1.85, 7, cat_sh)
arc(300, 950, 52, 30, math.pi * 1.1, math.pi * 2.05, 15, cat)
arc(300, 950, 52, 30, math.pi * 1.55, math.pi * 2.05, 15, cat_sh)
ellipse(140, 976, 30, 13, cat)
ellipse(252, 978, 30, 13, cat)

# ------------------------------------------- umbrella, inverted, useless
line(922, 990, 892, 838, 11, rgb("#7a4a2b"))
arc(868, 838, 26, 24, math.pi * 0.5, math.pi * 1.9, 10, rgb("#7a4a2b"))
# canopy flipped inside-out by the gust, bowl up, collecting the rain
poly([(782, 856), (818, 924), (872, 950), (930, 924), (978, 856),
      (930, 884), (880, 866), (828, 884)], rgb("#e63950"))
poly([(880, 866), (930, 884), (978, 856), (930, 924), (872, 950)],
     rgb("#c92a42"))
line(828, 884, 872, 948, 5, rgb("#a81f36"))
line(930, 884, 886, 948, 5, rgb("#a81f36"))
ellipse(880, 888, 40, 17, rgb("#8fcbe8"))  # rain pooling in it
outline([(782, 856), (818, 924), (872, 950), (930, 924), (978, 856)],
        6, INK)

# ---------------------------------------------------------------- rain
# ONLY over the laundry side. Fat first drops + diagonal streaks.
rain_c = rgb("#4aa3d8")
rain_hi = rgb("#8fcbe8")
for _ in range(96):
    x = 520 + rnd() * 495
    y = 268 + rnd() * 640
    if 580 < x < 860 and 450 < y < 760:
        continue  # keep her face and the sock readable
    ln = 32 + rnd() * 36
    line(x, y, x - ln * 0.32, y + ln, 5, rain_c if rnd() < 0.7 else rain_hi)
for _ in range(26):
    x = 560 + rnd() * 445
    y = 300 + rnd() * 560
    if 580 < x < 860 and 450 < y < 760:
        continue
    r = 8 + rnd() * 7
    poly([(x, y - r * 1.9), (x + r, y + r * 0.4), (x - r, y + r * 0.4)],
         rain_c)
    ellipse(x, y + r * 0.35, r, r * 0.85, rain_c)
    circle(x - r * 0.32, y, r * 0.28, WHITE)
# a few hero drops falling straight onto the wash
for hx, hy in ((500, 330), (652, 300), (766, 286), (878, 272), (596, 356)):
    poly([(hx, hy - 34), (hx + 15, hy + 8), (hx - 15, hy + 8)], rain_c)
    ellipse(hx, hy + 8, 15, 13, rain_c)
    circle(hx - 5, hy, 4.5, WHITE)

# soft vignette corners
for cx, cy in ((0, 0), (1024, 0), (0, 1024), (1024, 1024)):
    for r, f in ((300, 0.94), (220, 0.92), (140, 0.90)):
        pass  # flat shapes already carry the frame; skip muddying corners


def downsample():
    out = bytearray(W * W * 3)
    for y in range(W):
        r0 = (2 * y) * S * 3
        r1 = (2 * y + 1) * S * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) // 4
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] +
                          buf[i1 + 4]) // 4
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] +
                          buf[i1 + 5]) // 4
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
