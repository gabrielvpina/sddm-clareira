#!/usr/bin/env python3
"""Draw the wallpapers in wallpapers/. All of them are original artwork, made by this script.

    tools/make_wallpapers.py              draw all of them
    tools/make_wallpapers.py night_camp   draw only one

Every scene is a function that returns a 480x270 image; it is saved four times larger, with sharp
pixels. The drawing tools live in pixel.py. House rules:

- One light per scene, coming from what is seen in it (the sun, the moon, a fire...).
- Colors come from short ramps, written dark to light: shadows lean to blue, lights to yellow.
- Flat bands of color, dithered only in the thin strip where two of them meet.
- Keep the right side calm: the login card covers x 340-445, y 85-185. The clock sits at the top,
  in the middle (x 170-306, y 20-78). There are buttons at the bottom, in both corners.
"""
import math
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image
from pixel import (H, W, Canvas, cell, clamp, conifer, cumulus, fbm, foliage, grass, haze, level, limb, mix,
                   noise, pal, pick, polygon, reflect, ridged, smooth, stone, swell, terrain, unit)


FROG = ("...kkk....",  # left half
        "..kLLLkkkk",
        "..kLwKkLLL",
        "..kLKKLLLL",
        ".kLLLLLLLL",
        ".kgLLLLLLL",
        ".kpkkkkkkk",
        "..kgcccccc",
        ".kgkccCCCC",
        "kLgkcCCCCC",
        "kLggkcCCCC",
        "kgggkccCCC",
        "kkgkggkccc",
        ".kkkkkkkkk")


def lily_pad(b, cx, cy, rx, ry, colors, notch, flip=1):
    """Floating leaf seen at an angle: a notch, veins, a lit rim and its shadow on the water."""
    b.veil(lambda x, y: .8 if ((x - cx + 2) / rx) ** 2 + ((y - cy - 3) / ry) ** 2 < 1 else 0, (14, 44, 74),
           (int(cx - rx - 4), int(cy - ry), int(cx + rx + 4), int(cy + ry + 6)))

    def paint(x, y):
        dx, dy = (x - cx) / rx, (y - cy) / ry
        q, a = math.hypot(dx, dy), math.atan2(dy, dx)
        off = abs(math.remainder(a - notch, math.tau))
        if off < .2 and q > .12:
            return None
        if q > .93:  # the rim curls up
            return colors[-1] if dy < .1 else colors[1]
        vein = abs(math.remainder((a - notch) * 11 / math.tau, 1)) / 11 * math.tau * q * rx
        if vein < .55 and .14 < q < .82:
            return colors[-2]
        v = .5 + .2 * dx * flip - .22 * dy + .12 * math.sin((a - notch) * 11) * q
        return pick(colors[:-1], v, x, y)
    b.oval(cx, cy, rx, ry, paint)


def clearing():
    """A sunny clearing by a lake, with a frog enjoying the view."""
    r = random.Random(7)
    sun = unit(.5, -.7, .5)  # high on the right, behind the crowns
    b = Canvas()
    air = (128, 180, 172)
    b.field(lambda x, y: .1 + .55 * smooth(y, 0, 130) + .55 * math.exp(-((x - 232) / 105) ** 2 - ((y - 116) / 44) ** 2),
            pal("234a6e 2c5c7a 3a7086 4d8691 679d9b 86b4a5 a9cbb0 cde0bd"))

    def shore(x):
        return 151 + round(4 * math.sin(x / 47) + 2.4 * math.sin(x / 17 + 1))

    def bank(x):
        return 121 + round(4 * math.sin(x / 31) - 5 * math.exp(-((x - 160) / 60) ** 2))

    # the woods, from far to near
    bark = pal("2b3145 40414e 5b5355 7a6a5c 9c8a6a c2b283")
    for depth, (count, wide, fade) in enumerate(((30, 1.3, .74), (17, 2.4, .5))):
        wood = haze(bark, (96, 152, 160), fade)
        crowns = [((i + r.random()) * 13, r.uniform(-6, 26 + depth * 6 + 22 * abs(i / 18 - 1)), r.uniform(9, 17), r.random() * 6) for i in range(38)]
        for i in range(count):
            x, lean = (i + r.uniform(.15, .85)) * W / count, r.uniform(-5, 5)
            limb(b, x + lean, -2, x, 128, wide * .8, wide * 1.15, wood, sun, i)
        foliage(b, crowns, haze(pal("1f4a56 2f6a62 4f8d68 86b174"), (90, 146, 156), fade - .08), sun, leaf=2, seed=depth + 3)
        brush = [(i * 11 + r.uniform(-4, 4), 124 + r.uniform(-3, 4) - depth * 2, r.uniform(7, 12), r.random() * 4) for i in range(46)
                 if abs(i * 11 - 215) > 70 - depth * 5]
        foliage(b, brush, haze(pal("1f4a56 2f6a62 4f8d68 86b174"), (110, 166, 162), fade - .1), sun, leaf=2, seed=depth + 5)

    trunks = ((14, 6.5, -5), (92, 5.5, 4), (141, 4.4, -4), (314, 4.6, 4), (352, 6, -4), (458, 7, 5))
    crowns = []
    for i, (x, w, lean) in enumerate(trunks):
        wood = haze(bark, (70, 110, 124), .14)
        limb(b, x + lean, -4, x, 112, w * .72, w, wood, sun, i + 20)
        limb(b, x, 111, x, 125, w, w * 1.35, wood, sun, i + 20)
        for side in (-1, 1):
            limb(b, x + side * w * .8, 119, x + side * w * 1.9, 128, w * .42, 1, wood, sun, i)
            y = 26 + 24 * cell(i, side, 4)  # boughs that hold the crowns
            x1, y1, x2 = x + lean * .8, y - r.uniform(7, 11), x + side * r.uniform(17, 27)
            mid = x1 + (x2 - x1) * .5, y1 + 1
            limb(b, x1, y, *mid, w * .42, w * .28, wood, sun, i)
            limb(b, *mid, x2, y1 - r.uniform(8, 13), w * .28, .6, wood, sun, i)
            limb(b, *mid, mid[0] + side * 7, y1 + 1, w * .2, .5, wood, sun, i)
            for _ in range(9):
                crowns.append((x2 + side * r.gauss(-3, 7), y1 - 9 + r.gauss(0, 5), r.uniform(4, 8.5), r.uniform(2, 10)))
        for y in range(84, 127):  # moss climbs the shaded side
            for k in range(-round(w * 1.3), 1):
                if noise((x + k) * .35, y * .2, 31) > .92 - .5 * smooth(y, 84, 124) + (k + w) * .05 and b.get(x + k, y) in wood:
                    b.set(x + k, y, pick(haze(pal("1f4a48 356a4c 5a8c50"), air, .1), .5 + k / w * .4, x + k, y))

    for i in range(150):
        x = r.uniform(-8, W + 8)
        edge = abs(x / W - .49) * 2
        crowns.append((x, r.uniform(-8, 5 + 34 * edge ** 1.4 * (.4 + noise(x * .045, 1, 6))), r.uniform(5, 11), r.uniform(0, 9)))
    foliage(b, crowns, pal("143247 1a4a52 27665a 438659 74aa5c b0cc70 e2e79a"), sun, leaf=2.5, seed=9, gaps=.05, gain=1.12)

    rays = ((262, 17, .30, -76), (300, 9, .22, -80), (226, 11, .24, -70), (194, 5, .18, -66), (334, 6, .15, -84))

    def ray(x, y):
        a = 0
        for x0, w, force, slant in rays:
            t = y / 140
            half = w * (.55 + .7 * t)
            off = abs(x - x0 - slant * t)
            if off < half:
                a += force * min(1, (half - off) / 3) * (1 - .55 * t) * smooth(y, 2, 26)
        return min(1, a * 1.25)
    b.veil(ray, (232, 240, 190), (90, 0, 360, 140), steps=6)

    # the bank
    lawn = pal("1f4f4a 2f6a4c 4b8850 74a656 a3c262 d0da7c eeeaa0")

    def sunny(x, y):
        return math.exp(-((x - 218 + (y - 120) * .8) / 82) ** 2)
    for x in range(W):
        for y in range(bank(x), shore(x) + 1):
            t = (y - bank(x)) / (shore(x) - bank(x))
            v = .2 + .16 * t + .5 * sunny(x, y) + .22 * (fbm(x * .05, y * .16, 3, 12) - .5)
            b.px[y][x] = pick(lawn, v, x, y)
        s = shore(x)
        for y in range(s - 1 - round(2.4 * noise(x * .16, 3, 8)), s + 3):  # the earth under the grass
            b.set(x, y, pick(pal("1d2f3e 3a3b42 5f5148 8a7355"), .3 + .4 * sunny(x, y) + .5 * (noise(x * .3, y * .6, 9) - .5) - .12 * (y - s), x, y))

    hedge = []
    for x0, x1 in ((-4, 74), (284, W + 6)):
        x = x0
        while x < x1:
            for _ in range(5):
                hedge.append((x + r.uniform(-8, 8), 119 + r.uniform(-9, 6), r.uniform(5, 9.5), r.uniform(0, 7)))
            x += r.uniform(9, 14)
    b.veil(lambda x, y: .7 * smooth(sum(1 for c in ((30, 46), (388, 108)) if abs(x - c[0]) < c[1]) - .01 * abs(y - 128) ** 2, 0, 1),
           (24, 62, 66), (0, 122, W, 138), steps=3)
    foliage(b, hedge, pal("173b4a 1f544f 33704f 5a9253 8db55f c2d47c"), sun, leaf=2.1, seed=21, gain=1.1)
    for _ in range(34):  # white blossom, in bunches on the sunny side
        x, y = r.choice((r.uniform(290, 336), r.uniform(290, W), r.uniform(290, W), r.uniform(4, 66))), r.gauss(111, 4)
        for dx, dy, c in ((0, 0, (255, 255, 240)), (1, 0, (238, 240, 222)), (0, 1, (190, 208, 200)), (-1, 0, (255, 255, 240))):
            if r.random() < .85:
                b.set(x + dx, y + dy, c)

    def spot():
        x = r.uniform(0, W)
        return x, r.uniform(bank(x) + 5, shore(x) + 1)
    grass(b, r, 1000, spot, (3, 7), lawn, density=lambda x, y: .25 + .75 * fbm(x * .06, y * .1, 2, 33) ** 1.1 + .1)
    for _ in range(26):  # daisies
        x, y = spot()
        if 90 < x < 330:
            b.set(x, y, (250, 214, 104))
            for dx, dy in ((1, 0), (-1, 0), (0, -1)):
                b.set(x + dx, y + dy, (250, 250, 232))

    for x, y, tall in ((273, 127, 15), (266, 132, 12), (281, 131, 13)):  # foxgloves
        b.line(x, y + tall - 3, x, y - 5, (62, 120, 74))
        b.line(x + 1, y + tall - 4, x + 3, y + tall - 8, (116, 166, 86))
        b.line(x - 1, y + tall - 3, x - 3, y + tall - 6, (47, 106, 76))
        for k in range(5):
            wide = min(2, (k + 1) // 2)
            for dx in range(-wide, wide + 1):
                c = (150, 48, 108) if dx < 0 and k % 2 else (244, 142, 172) if dx > 0 and k % 2 == 0 else (212, 82, 134)
                b.set(x + dx, y - 5 + 2 * k, c)
                b.set(x + dx, y - 4 + 2 * k, mix(c, (110, 34, 96), .3))

    rock = pal("33435a 4d5f6e 74827f a09f8c cbc3a0 eee4bf")
    moss = pal("2a5a4c 4a804e 7ca65a b4c874")
    for i, (x, y, rx, ry) in enumerate(((176, 146, 11, 6), (118, 151, 12, 6), (151, 146, 25, 12), (204, 152, 9, 5), (129, 156, 6, 3), (296, 153, 10, 5), (38, 155, 13, 6))):
        stone(b, x, y, rx, ry, rock, sun, i + 2, moss if i in (0, 3, 5, 6) else None)
    b.veil(lambda x, y: .6 * (abs(x - 151) < 9), (40, 60, 74), (141, 136, 162, 138), steps=2)
    b.sprite(142, 123, FROG, dict(zip("kKwLgcCp", pal("28504a 12202e ffffff a5cf64 5b9a50 b9c890 f0eec4 e08a7c"))), mirror=True)
    for x, y in ((155, 124), (156, 124), (158, 127), (159, 128)):  # sun on its head
        b.set(x, y, (214, 232, 130))

    # the lake
    lake = pal("3c8482 2f7a88 276d8a 215f86 1c507b 18436d")
    reflect(b, lambda x: shore(x) + 3, lake, keep=.72, fall=.0085, squash=1.15, ripple=1.3)
    for x in range(W):
        for y in range(shore(x) + 3, H):
            s = swell(x, y, 146, 71)
            d = (y - shore(x)) / 110
            if y < shore(x) + 5:
                b.blend(x, y, (16, 48, 66), .45)
            elif s > .36:
                b.blend(x, y, (150, 214, 200), .5 if s > .52 else .24)
            elif s < -.4:
                b.blend(x, y, (12, 44, 82), .4 if s < -.55 else .22)
            glint = math.exp(-((x - 176 + d * 36) / (30 + 40 * d)) ** 2) * (1 - d * .8)
            if s > .62 - .5 * glint and glint > .15:
                b.px[y][x] = (240, 244, 200) if s > .8 - .4 * glint else (182, 224, 190)
    for x, y, rx in ((150, 160, 30), (118, 160, 16), (204, 159, 12), (296, 160, 13), (38, 162, 17)):  # still water around the stones
        for k in range(-rx, rx + 1):
            if noise(k * .3, y, 4) > .3:
                b.set(x + k, y + round(3 * (1 - (k / rx) ** 2)) - 2, (142, 206, 194))

    # up close
    green, deep = pal("1b5552 2b7055 4c8f55 7db35f c3d982"), pal("123f50 1a5252 2a6a53 478755 86b566")
    lily_pad(b, 238, 214, 13, 4, deep, -.5)
    lily_pad(b, 268, 226, 19, 6, green, 2.6)
    lily_pad(b, 330, 212, 20, 6.5, green, .4)
    lily_pad(b, 296, 246, 30, 10, deep, -.9)
    lily_pad(b, 356, 236, 34, 11.5, green, 2.3)
    lily_pad(b, 398, 260, 36, 13, deep, -2.2)
    lily_pad(b, 462, 232, 24, 8, deep, 2.8)
    petals = pal("b4598c dd86a8 f6b9c4 fff0e6")
    x0, y0 = 340, 229  # water lily
    for a, size, c in ((-2.95, 11, 0), (-.2, 11, 1), (-2.55, 11, 1), (-.6, 11, 2), (-2.1, 11, 1), (-1.05, 11, 3), (-1.57, 11, 2)):
        tip = x0 + math.cos(a) * size, y0 + math.sin(a) * size * .85
        side = 2.6 * math.sin(a), -2.6 * math.cos(a)
        mid = (x0 * .45 + tip[0] * .55, y0 * .45 + tip[1] * .55)
        b.shape([(x0, y0), (mid[0] + side[0], mid[1] + side[1]), tip, (mid[0] - side[0], mid[1] - side[1])],
                lambda x, y, c=c, t=tip: petals[min(3, c + (math.hypot(x - t[0], y - t[1]) < 4))])
        b.line(x0, y0, *mid, petals[max(0, c - 1)])
    b.rect(338, 226, 342, 228, (250, 206, 96))
    b.rect(338, 229, 342, 229, (206, 132, 70))

    reed = pal("1a4850 2b6650 4d8850 86ae5c c6d47e")
    for i in range(52):
        x, y = 462 + r.gauss(0, 9), 198 + r.uniform(-6, 5)
        tall, lean = r.uniform(26, 62), r.gauss(-.1, .24)
        for k in range(5):  # reflection
            b.blend(x + noise(k, i) * 2, y + k * 2, (18, 66, 72), .6)
        for k in range(round(tall)):
            u = k / tall
            b.set(x + lean * tall * u ** 2, y - k, pick(reed, .15 + .6 * u + .2 * (cell(i, 2) - .5), i, k))
    for x, y in ((455, 146), (467, 138), (474, 151)):  # cattails
        b.line(x, y + 8, x + 1, 196, reed[2])
        b.line(x, y - 4, x, y, reed[4])
        b.rect(x - 1, y, x + 1, y + 8, (112, 72, 58))
        b.line(x + 1, y, x + 1, y + 8, (168, 114, 76))
        b.line(x - 1, y + 1, x - 1, y + 8, (70, 48, 56))
    for x, y in ((206, 92), (180, 108), (250, 84), (226, 112), (270, 102), (150, 96), (196, 70)):  # pollen in the light
        b.set(x, y, (250, 250, 214))
    return b.image()


def palm(b, base, crown, size, light, seed, wood, leaves):
    """Coconut palm: a curved, ringed trunk and fronds made of separate leaflets."""
    r = random.Random(seed)
    (x0, y0), (px, py) = base, crown
    steps = round(y0 - py) * 2
    for i in range(steps + 1):
        t = i / steps
        x, y = x0 + (px - x0) * t ** 1.7, y0 + (py - y0) * t
        w = size * .062 * (1 - .45 * t) + 3.2 * math.exp(-t * 14)
        ring = (y0 - y) % 5 < 1.1
        for k in range(-round(w), round(w) + 1):
            v = .42 + .5 * light * k / w - .3 * ring + .16 * (cell(round(x) + k, round(y) // 2, seed) - .5)
            b.set(x + k, y + .9 * (k / w) ** 2, pick(wood, v, round(x) + k, round(y), .15))
    fronds = [(-176, .95), (-158, .9), (-138, .95), (-116, .8), (-92, .72), (-66, .8), (-44, .95), (-24, 1), (-4, .95), (18, .75), (162, .72)]
    order = sorted(fronds, key=lambda f: -abs(f[0] + 90) + 200 * (f[0] > 10))
    for n, (angle, long) in enumerate(reversed(order)):
        a, long = math.radians(angle + r.uniform(-5, 5)), long * size * r.uniform(.92, 1.08)
        spine = []
        for i in range(round(long) + 1):
            t = i / long
            spine.append((px + math.cos(a) * i * (1 - .12 * t), py + math.sin(a) * i * .82 + size * .46 * t ** 2))
        sunny = .5 + .5 * light * math.cos(a)
        for i in range(2, len(spine) - 1):
            t = i / long
            (xa, ya), (xb, yb) = spine[i - 1], spine[i + 1]
            along = math.atan2(yb - ya, xb - xa)
            reach = size * .27 * math.sin(math.pi * (t * .86 + .1)) ** .7
            for side in (-1, 1):  # solid by the rib, split into leaflets at the edge
                out = along + side * (1.05 - .45 * t)
                dx, dy = math.cos(out), math.sin(out) + .55
                tooth = (i + 2 * (side > 0)) % 4
                m = reach * (1, .84, .62, .3)[tooth] * (1 if dy > 0 else .55)
                for k in range(round(m * 2) + 1):
                    u = k / max(1, m * 2)
                    v = .16 + .4 * sunny - .12 * u + .16 * (tooth == 0) - .12 * (tooth == 3) - .14 * (dy > .6) + .1 * n / len(order)
                    b.set(spine[i][0] + dx * k / 2, spine[i][1] + dy * k / 2 + 1.6 * u * u, leaves[level(v, len(leaves) - 1, i, k, 0)])
        for i, (x, y) in enumerate(spine):
            b.set(x, y, leaves[-1] if sunny > .45 and i > 3 else leaves[-3])
    for dx, dy in ((-4, 3), (1, 5), (5, 3)):
        b.oval(px + dx, py + dy, 2.4, 2.4, lambda x, y, dx=dx, dy=dy: pick(wood, .4 + .2 * light * (x - px - dx) - .12 * (y - py - dy), x, y))


def sunset_beach():
    """Low sun over a warm sea, seen from under a palm tree."""
    r = random.Random(7)
    sx, sy, sea = 218, 139, 152
    b = Canvas()

    def far(x, y):
        return math.hypot((x - sx) * .62, (y - sy) * 1.12)
    b.field(lambda x, y: 1.03 - (far(x, y) / 178) ** .74, pal("41306e 5c3a80 7f4589 a5508a c96283 e67c78 f59a72 fdb974 ffd489 ffeaaa"))

    def wisp(x, y):
        return fbm(x * .009 + 9, y * .085 + noise(x * .025, 2, 8) * .7, 4, 47) - .52 - .3 * smooth(30 - far(x, y), 0, 30)
    for y in range(2, 124):
        for x in range(W):
            v = wisp(x, y)
            if v > 0:
                d = unit(sx - x, sy - y)
                lit = v - wisp(x + d[0] * 5, y + d[1] * 2.5)
                c = pick(pal("7a4488 a85489 d96f80 f79a78 ffc889"), .62 + lit * 5 - far(x, y) / 260, x, y)
                b.blend(x, y, c, .85 if v > .035 else .45)
    for x0, x1, base, tall, seed in ((-20, 96, 134, 38, 3), (330, 500, 128, 46, 5), (96, 164, 141, 14, 8), (274, 340, 139, 16, 9)):
        rr, puffs = random.Random(seed), []
        for _ in range(round((x1 - x0) * tall / 20) + 14):
            u = rr.random()
            up = rr.random() ** 1.5 * tall * math.sin(math.pi * (.08 + .84 * u)) ** .8 * (.6 + .4 * noise(u * 5, seed))
            puffs.append((x0 + (x1 - x0) * u, base - up, (3 + tall * .17) * rr.uniform(.45, 1.15) * (1 - .35 * up / tall)))
        side = 1 if (x0 + x1) / 2 < sx else -1
        cumulus(b, puffs, base, pal("6b3f86 90498a b95a86 dd7280 f7957a ffbd84 ffdf9e"), unit(side * .8, -.25, .5), (240, 134, 118), .12, seed)
    b.oval(sx, sy, 20, 20, lambda x, y: pick(pal("ffd98a ffedb0 fffad8"), 1.05 - (y - sy + 20) / 44, x, y))
    b.veil(lambda x, y: .55 * (1 - (math.hypot(x - sx, y - sy) - 20) / 26) if math.hypot(x - sx, y - sy) > 20.5 else 0, (255, 236, 168),
           (sx - 48, sy - 48, sx + 49, sea), steps=4)

    # islands
    def islands(x, z):
        left, right = 34 * smooth(150 - x, 0, 120), 27 * smooth(x - 372, 0, 90)
        return (left + right) * (.35 + ridged(x * .021 + 4, z * .04, 4, 71)) * math.sin(math.pi * clamp(z / 50)) ** .6

    def isle(x, y, h, dx, dz, t):
        side = 1 if x < sx else -1
        v = .4 - side * dx * .5 + .3 * (fbm(x * .2, y * .24, 2, 12) - .5) + .1 * smooth(h, 4, 26)
        return mix(pick(pal("4b2c66 673a74 8d4a7c b85f7e e08279"), v, x, y), (238, 138, 116), round(3 * smooth(y, 128, 154)) / 10)
    terrain(b, lambda x, z: islands(x, z) if islands(x, z) > 1.2 else -9, sea - 2, sea, 50, isle)

    # the sea mirrors the sky; swells hide it little by little
    boat = 296
    hull, sail = pal("2f1d48 4a2a58 7a3f64 b8605f"), pal("d98474 f7b184 ffdca0 fff2c4")

    def sailboat():
        b.shape([(boat - 13, 151), (boat + 13, 150), (boat + 8, 156), (boat - 9, 156)], lambda x, y: hull[2 if y < 152 else 1 if x < boat - 2 else 0])
        b.line(boat - 13, 151, boat + 13, 150, hull[3])
        b.line(boat, 118, boat, 150, hull[1])
        b.shape([(boat - 2, 120), (boat - 2, 148), (boat - 15, 148)], lambda x, y: pick(sail, .95 - .035 * (y - 120) + .05 * (boat - 8 - x), x, y))
        b.shape([(boat + 2, 124), (boat + 2, 148), (boat + 11, 148)], lambda x, y: pick(sail, .5 - .02 * (y - 124), x, y))
        b.line(boat - 8, 135, boat - 3, 135, sail[1])
        b.set(boat + 1, 117, (226, 84, 92))
        b.set(boat + 2, 117, (226, 84, 92))
    sailboat()

    def beach(x):
        return 226 - 12 * math.exp(-((x - 40) / 130) ** 2) + 4.5 * math.sin(x / 60) + 1.6 * math.sin(x / 17)
    reflect(b, lambda x: sea, pal("b45a80 9a4c80 80427e 683a78 543270 462c68"), keep=.74, fall=.008, squash=1.55, ripple=2.6)
    sailboat()  # the hull sits in front of the horizon
    for x in range(W):
        for y in range(sea, H):
            if y > 156 or abs(x - boat) > 14:
                s, d = swell(x, y, 147, 91), (y - sea) / 80
                if y == sea:
                    b.blend(x, y, (110, 58, 116), .4)
                elif s < -.32:
                    b.blend(x, y, (70, 40, 104), .5 if s < -.55 else .28)
                elif s > .4:
                    b.blend(x, y, (250, 150, 124), .42 if s > .6 else .22)
                glade = math.exp(-((x - sx) / (13 + 34 * d)) ** 2) * (1 - .25 * d)
                if s > .8 - 1.15 * glade and glade > .1:
                    k = s - .8 + 1.15 * glade
                    b.px[y][x] = (255, 244, 190) if k > .5 else (255, 208, 128) if k > .2 else (246, 150, 108)

    # small waves coming in, then foam, wet sand and dry sand
    sand = pal("5e3664 804868 a45e6c c97c70 e59e7a f7c08c")
    for n, (back, thick) in enumerate(((26, 1.4), (13, 2.4))):
        for x in range(W):
            crest = beach(x) - back + 3.4 * math.sin(x / 38 + n * 2) + 1.4 * math.sin(x / 11 + n)
            body = thick * smooth(noise(x * .022, n, 15), .28, .6)
            for k in range(round(body * 2.4)):
                b.blend(x, crest + 1 + k, (76, 42, 104), .6)
            for k in range(round(body)):
                b.set(x, crest - k, (255, 226, 188) if noise(x * .3, k, 16) > .3 else (244, 168, 138))
    for x in range(W):
        y0 = beach(x)
        wet = 10 + 5 * noise(x * .03, 1, 18)
        for y in range(round(y0), H):
            d, t = y - y0, (y - y0) / 50
            relief = fbm(x * .05, y * .2, 3, 28) - .5
            if d < wet:  # a film of water still holds the sky
                sky = b.get(x, 2 * sea - 26 - d * 5)
                c = mix(sand[1], sky, .42 - .3 * d / wet)
                if abs(x - sx) < 34 and swell(x, y, 200, 14) > .35:
                    c = (255, 200, 136)
            else:
                v = .74 - .5 * t + relief * .48 - .1 * (d < wet + 1.5) - .16 * smooth(abs(x - sx), 90, 330)
                c = pick(sand, v, x, y)
            b.px[y][x] = c
        for k in range(-1, 5):  # lace of foam
            f = noise(x * .17, k * .55, 22) * .7 + noise(x * .5, k * .8, 23) * .3
            if f > .2 + .13 * k:
                b.set(x, y0 + k, (255, 236, 206) if k < 2 else (240, 178, 152))
        b.blend(x, y0 + 5 + round(1.5 * noise(x * .1, 2)), (94, 54, 100), .35)

    for x, y in ((206, 257), (326, 246), (150, 250), (262, 262)):  # shells
        b.sprite(x, y, (".ab.", "abcb", ".dd."), dict(zip("abcd", pal("ffe9c4 f7b99a d98480 6a3c66"))))
    b.sprite(182, 245, ("...a...", "...a...", "aababaa", ".babab.", "..aba..", ".aa.aa.", ".b...b."), {"a": (240, 118, 92), "b": (188, 74, 88)})
    for i in range(12):  # somebody walked along the water
        x, y = 300 + i * 15, 253 - i * .9 + (3 if i % 2 else 0)
        b.rect(x, y, x + 3, y, sand[1])
        b.rect(x, y + 1, x + 3, y + 1, sand[4])

    # palms on a dune
    dark, leafy = pal("2a1a40 432650 6b385c 9c5262 d97f66 ffb87a"), pal("231a42 36254f 52325e 7c4464 b8606a f28f6c")
    for x in range(0, 116):
        hump = 12 * math.exp(-((x - 40) / 34) ** 2) - 1
        if hump < 2:
            continue
        top = 250 - hump + noise(x * .1, 6)
        for y in range(round(top), round(top + 1.7 * max(0, hump)) + 1):
            t = (y - top) / 20
            b.set(x, y, pick(sand, .6 - .5 * t + .1 * (x - 40) / 40 + .4 * (fbm(x * .06, y * .2, 3, 38) - .5) + .04 * (t < .1), x, y))
    b.veil(lambda x, y: .75 * smooth(1.2 - math.hypot((x - 26 + (y - 246) * 1.2) / 30, (y - 248) / 5), 0, .4), (62, 34, 82), (0, 238, 80, 258), steps=3)
    palm(b, (20, 246), (4, 134), 42, 1, 4, dark[:5], leafy[:5])
    palm(b, (40, 246), (78, 76), 62, 1, 9, dark, leafy)
    grass(b, r, 90, lambda: (r.gauss(38, 17), r.uniform(241, 250)), (5, 15), leafy, 1)
    for x, y, n in ((150, 62, 4), (163, 55, 5), (137, 71, 3), (176, 66, 3)):  # birds
        for side in (-1, 1):
            b.line(x, y, x + side * n * .5, y - n * .5, dark[0])
            b.line(x + side * n * .5, y - n * .5, x + side * n, y - n * .3, dark[1])
    return b.image()


def night_camp():
    """Tent and campfire by a mountain lake under a big moon."""
    r = random.Random(7)
    mx, my = 96, 60
    moon, fire = unit(-.5, -.62, .6), (238, 231)
    b = Canvas()
    b.field(lambda x, y: .02 + .8 * (y / 160) ** 1.25 + .3 * math.exp(-math.hypot(x - mx, y - my) / 52),
            pal("10112e 171740 211f55 302a6b 45377f 604690 805798 a66f9f c98da4"))

    def river(x, y):  # the milky way: soft clouds of light around a dark rift
        mid = 112 - x * .23 + 9 * math.sin(x / 70)
        off = (y - mid) / 21
        dust = fbm(x * .035, y * .05, 4, 19)
        v = math.exp(-off * off) * (.35 + 1.1 * dust) - .55 * math.exp(-((off + .15 + (dust - .5) * 1.4) / .2) ** 2)
        return v * smooth(math.hypot(x - mx, y - my), 40, 130)
    b.veil(lambda x, y: .62 * (river(x, y) - .16), (156, 122, 190), (110, 0, W, 130), steps=6)
    b.veil(lambda x, y: .8 * (river(x, y) - .62), (246, 204, 208), (110, 0, W, 130), steps=4)
    for _ in range(900):
        x, y = r.randrange(W), int(r.random() ** 1.25 * 150)
        if math.hypot(x - mx, y - my) < 28 or r.random() > .22 + .9 * max(0, river(x, y)):
            continue
        b.set(x, y, r.choices(pal("6a62ac 9a92d0 cfc8f0 fff4dc"), (5, 4, 2, 1))[0])
    for x, y in ((40, 26), (148, 22), (330, 34), (438, 20), (404, 70), (18, 92)):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            b.set(x + dx, y + dy, (170, 162, 224))
            b.blend(x + dx * 2, y + dy * 2, (170, 162, 224), .4)
        b.set(x, y, (255, 255, 250))

    b.veil(lambda x, y: .6 * (1 - math.hypot(x - mx, y - my) / 46), (206, 190, 236), (40, 10, 150, 110), steps=5)

    def crater(x, y):
        nx, ny = (x - mx) / 19, (y - my) / 19
        v = .8 + .22 * (-.5 * nx - .5 * ny) - .24 * smooth(fbm(x * .085, y * .085, 3, 52), .47, .66)
        for cx, cy, q in ((88, 52, 3.4), (104, 66, 4), (99, 50, 2.2), (90, 71, 2.6), (108, 56, 2), (82, 62, 2)):
            d = math.hypot(x - cx, y - cy) / q
            if d < 1.25:
                v += -.2 if d < .8 else .14 * (1 if x + y > cx + cy else -1)
        return pick(pal("a898c0 c8b8cc e2d6d2 f6ecd8 fffbec"), v, x, y)
    b.oval(mx, my, 19, 19, crater)

    # mountains, lit by the moon
    def peaks(x, z):
        mass = 20 + 44 * math.exp(-((x - 214) / 62) ** 2) + 34 * math.exp(-((x - 342) / 56) ** 2) + 24 * math.exp(-((x - 20) / 60) ** 2) + 26 * math.exp(-((x - 470) / 44) ** 2)
        return mass * (ridged(x * .014 + 7, z * .021, 5, 61) * 1.3 - .1) * math.sin(math.pi * clamp(z / 100)) ** .7
    rock, frost = pal("1e1d4c 2c295f 3f3878 5a4d92"), pal("4a4590 6f68b0 a29aca d6ceea")

    def stone_color(x, y, h, dx, dz, t):
        v = clamp(.44 + dx * .36 - dz * .05)
        c = pick(frost if h > 25 + 16 * noise(x * .07, y * .1, 12) and abs(dx) < 1.5 else rock, v, x, y)
        return mix(c, (112, 80, 144), round(.72 * smooth(y, 108, 170) * 6) / 6)
    terrain(b, peaks, 150, 176, 110, stone_color)
    b.veil(lambda x, y: .75 * smooth(y, 146, 172) * (.45 + .8 * fbm(x * .018, y * .1, 3, 14)), (150, 108, 164), (0, 140, W, 180), steps=5)

    needles, air = pal("0e1232 171c46 25295c 3d3d7a"), (112, 84, 148)
    for row, (y, size, fade, gap) in enumerate(((173, 17, .5, 6), (177, 25, .24, 8))):
        for i in range(W // gap + 2):
            x = i * gap + r.randrange(-3, 4)
            conifer(b, x, y + r.randrange(-1, 2), round(size * r.uniform(.65, 1.4)), haze(needles, air, fade), moon, i + row * 80, .23)
    b.veil(lambda x, y: .34 * math.exp(-((y - 174) / 5) ** 2) * (.3 + fbm(x * .02, y * .2, 3, 24)), (164, 128, 184), (0, 164, W, 184), steps=4)

    # the lake
    reflect(b, lambda x: 178, pal("3a3270 2c2a64 222356 1a1c48 14163c"), keep=.78, fall=.006, squash=1.25, ripple=1.6)
    for x in range(W):
        for y in range(178, 240):
            s, d = swell(x, y, 170, 83), (y - 178) / 60
            if y < 180:
                b.blend(x, y, (12, 14, 42), .5)
            elif s < -.35:
                b.blend(x, y, (14, 15, 48), .45)
            elif s > .4:
                b.blend(x, y, (140, 116, 184), .35)
            glade = math.exp(-((x - mx) / (9 + 26 * d)) ** 2)
            if s > .75 - 1.05 * glade and glade > .12:
                b.px[y][x] = (250, 238, 220) if s > 1.05 - .95 * glade else (176, 158, 212)

    # the shore, lit by the fire
    def edge(x):
        return 219 + 7 * math.sin(x / 90 + 2.2) + 2 * math.sin(x / 13) + 3 * noise(x * .12, 4)

    def warmth(x, y, squash=.42):
        return 1 / (1 + (math.hypot(x - fire[0], (y - fire[1] - 3) / squash) / 27) ** 2)
    soil, glowing = pal("0b0d28 111534 1a1f44 272b56 3a3a6c"), pal("2a1b3c 4a2745 76384a a8524a d97e4c f6b662")
    for x in range(W):
        for y in range(round(edge(x)), H):
            t = (y - edge(x)) / 45
            grain = fbm(x * .06, y * .16, 3, 34) - .5
            heat = warmth(x, y) + grain * .16
            if level(clamp(heat * 3.4), 2, x, y, .35):
                b.px[y][x] = pick(glowing, clamp((heat - .1) * 1.12), x, y)
            else:
                b.px[y][x] = pick(soil, .62 - .5 * t + grain * .5, x, y)
        b.blend(x, edge(x), (150, 130, 190), .5 if noise(x * .2, 8) > .4 else .15)

    def spot():
        x = r.uniform(0, W)
        return x, r.uniform(edge(x) + 1, H + 5)
    grass(b, r, 620, spot, (2, 7), pal("0d1130 171c42 242a58 3a3f74 5a5a92"), -1, lambda x, y: .9 * (warmth(x, y) < .16) * fbm(x * .05, y * .1, 2, 71) * 1.6)
    grass(b, r, 330, lambda: (r.gauss(238, 62), r.uniform(226, 262)), (2, 5), pal("4a2745 76384a a8524a d97e4c f6b662"),
          density=lambda x, y: (warmth(x, y) > .15) * (math.hypot(x - fire[0], (y - fire[1]) * 2) > 26) * .7)

    # the tent: the front looks at the fire, the long side at the moon
    b.veil(lambda x, y: .8 * smooth(1.2 - math.hypot((x - 150) / 56, (y - 240) / 6), 0, .5), (12, 12, 36), (90, 230, 212, 250), steps=3)
    apex, back, left, right, rear = (184, 188), (138, 194), (160, 241), (210, 238), (110, 235)
    canvas_cold, canvas_warm = pal("33244c 57335c 82465f b2605e d6846a"), pal("7c3548 b04f4a dd7a4c f8ac5e ffd98c")

    def side(x, y):
        t = (y - 188) / 50
        fold = math.sin((x - 110 + t * 14) * .42) * .1 * t
        return pick(canvas_cold, .62 - .3 * t + fold + .2 * (fbm(x * .08, y * .05, 2, 9) - .5), x, y)
    b.shape([apex, back, rear, left], side)
    for t0 in (.34, .68):  # seams
        p, q = [tuple(a + (c - a) * t0 for a, c in zip(u, v)) for u, v in ((apex, back), (left, rear))]
        b.line(*p, *q, canvas_cold[1])
    b.shape([apex, left, right], lambda x, y: pick(canvas_warm, .5 + .4 * warmth(x, y, .9) + .25 * (x - 184) / 26 - .1 * math.cos((x - 184) * .5) * (y - 188) / 50, x, y))
    b.shape([(185, 197), (176, 240), (198, 239)], lambda x, y: pick(pal("2a1730 4a2238 7a3640 b8583f"), .15 + .75 * (y - 197) / 44 - .3 * (x < 184), x, y))  # opening
    b.shape([(185, 196), (198, 239), (203, 239), (192, 214)], canvas_warm[4])  # flap folded back
    b.line(185, 196, 198, 239, canvas_warm[1])
    b.shape([(185, 197), (176, 240), (173, 240), (180, 214)], canvas_warm[1])
    b.line(*apex, *left, canvas_warm[0])
    b.line(*apex, *right, canvas_warm[3])
    b.line(*apex, *back, pal("e6a08c")[0])
    b.line(apex[0], apex[1] - 1, back[0], back[1] - 1, canvas_cold[3])
    b.line(*left, *rear, canvas_cold[0])
    b.line(apex[0], 184, apex[0], 188, (122, 78, 78))
    b.line(178, 238, 194, 237, pal("6a7ab0")[0])  # sleeping bag
    b.line(179, 237, 192, 236, pal("8fa2d0")[0])
    for (x0, y0), (x1, y1) in ((apex, (222, 243)), (back, (98, 241)), (apex, (168, 249))):
        b.line(x0, y0 - 1, x1, y1, (150, 104, 118) if x1 > 150 else (92, 82, 140))
        b.line(x1 - 1, y1 - 2, x1, y1, (216, 186, 170))

    # log, with bark, rings and the fire on its near end
    b.veil(lambda x, y: .8 if math.hypot((x - 278) / 24, (y - 242) / 3) < 1 else 0, (22, 14, 36), (250, 236, 304, 246), steps=2)
    for x in range(260, 299):
        for y in range(230, 242):
            t = (y - 230) / 11
            b.set(x, y, pick(pal("24183a 41253f 6a3946 9c5649 d68a55"), .86 - .75 * t - (x - 260) * .009 + .5 * (fbm(x * .12, y * .7, 2, 27) - .5), x, y))
    b.oval(260, 236, 4, 5.6, lambda x, y: (112, 58, 60) if math.hypot((x - 260) / 4, (y - 236) / 5.6) > .84 else pal("d6935e f4c684")[int(math.hypot((x - 260) * 1.4, y - 236)) % 2])
    b.line(286, 231, 291, 225, (106, 57, 70))
    b.line(287, 231, 292, 226, (65, 37, 63))

    # fire: a body of heat with torn tongues
    fx, fy = fire
    b.veil(lambda x, y: .36 * (1 - math.hypot(x - fx, (y - fy + 10) * 1.1) / 58), (255, 138, 70), (180, 160, 298, 262), steps=4)
    for i in range(11):
        a = i / 11 * math.tau
        x, y = fx + 13 * math.cos(a), fy + 4 + 4.4 * math.sin(a)
        if math.sin(a) < 0:
            b.oval(x, y, 2, 1.6, lambda px, py, y=y: pick(pal("6a3a4c a8604f e8a268"), .8 - .3 * (py - y), px, py))
    for (x0, y0), (x1, y1) in (((-10, 5), (6, -1)), ((10, 5), (-6, -1)), ((-4, 6), (3, -3))):
        for k, c in ((0, (150, 74, 60)), (1, (74, 36, 52)), (2, (40, 22, 44))):
            b.line(fx + x0, fy + y0 + k, fx + x1, fy + y1 + k, c)

    def heat(x, y):
        h = (fy + 4 - y) / 38
        if not 0 <= h < 1:
            return None
        half = 1 + 10.5 * (1 - h) ** .9 * (.75 + 1.5 * h * (1 - h))
        off = (x - fx - 2.6 * math.sin(h * 5 + 1) * h) / half
        v = (1 - abs(off) ** 1.7) * (1 - h * .55) + (fbm(x * .2, y * .13, 3, 88) - .5) * (.3 + 1.15 * h)
        return clamp((v - .16) * 1.15) if v > .16 else None
    b.field(heat, pal("b43a42 e2603c f9913f ffc45a fff0a8 fffbe0"), (fx - 16, fy - 36, fx + 17, fy + 5), .3)
    for i in range(11):
        a = i / 11 * math.tau
        x, y = fx + 13 * math.cos(a), fy + 4 + 4.4 * math.sin(a)
        if math.sin(a) >= 0:
            b.oval(x, y, 2.2, 1.8, lambda px, py, y=y: pick(pal("2a1c3a 5a3448 a05a50 e8a268"), .62 - .28 * (py - y), px, py))
    for _ in range(26):  # sparks
        up = r.random() ** 1.3
        x, y = fx + 3 + 13 * up + r.gauss(0, 3 + 7 * up), fy - 28 - 54 * up
        b.set(x, y, (255, 210, 120) if up < .5 else (232, 120, 74))

    near = pal("080a20 0e1230 171b42 292b5c")
    for x, base, tall in ((62, 246, 66), (34, 254, 98), (4, 262, 124), (318, 244, 44), (334, 250, 58), (452, 254, 104), (476, 262, 136)):
        warm = pal("0c0c26 1c1838 3e2a4c 74424e") if 300 < x < 340 else near
        b.veil(lambda px, py: .7 * smooth(1.2 - math.hypot((px - x) / tall / .3, (py - base) / 4), 0, .5), (8, 9, 28), (x - 40, base - 6, x + 40, base + 7), steps=2)
        conifer(b, x, base, tall, warm, (-1, 0, 0), x, .27)
    return b.image()


def snow_cabin():
    """Cabin with its lights on, in the snow, under the northern lights."""
    r = random.Random(7)
    light = unit(-.6, -.62, .5)
    b = Canvas()
    night = pal("16244e 1d3160 284273 365788 4a709d 6a90b3 93b2c8")
    b.field(lambda x, y: y / 165, night)
    for _ in range(150):
        x, y = r.randrange(W), int(r.random() ** 1.3 * 118)
        b.set(x, y, r.choice(pal("5f7fae 8fadd0 c4d8ea f4f8fc")))

    for base, tall, tint, seed, force in ((40, 34, pal("4a5cb0 7a68c8 a888d8"), 2, .5), (62, 46, pal("1f8f8c 38c09a 90eab4"), 5, .8), (92, 36, pal("2a7a9c 3fa9ac 7cdcb8"), 8, .55)):
        def edge(x):
            return base + 13 * math.sin(x / 58 + seed) + 6 * math.sin(x / 23 + seed * 2)

        def curtain(x, y):
            up = (edge(x) - y) / (tall * (.7 + .6 * noise(x * .05, seed, 3)))
            if not -.32 < up < 1:
                return 0
            folds = .45 + .55 * noise(x * .16 + y * .01, seed, 4) * (.5 + noise(x * .025, seed, 9))
            return force * folds * (1 - up) ** 1.2 * (1 if up > 0 else (1 + up / .32) ** 1.6) * (.25 + smooth(noise(x * .013, seed, 11), .2, .6))
        for k, c in enumerate(tint):
            b.veil(lambda x, y: clamp(curtain(x, y) * 1.5 - k * .28), c, (0, int(base - tall - 24), W, base + 24), steps=5)

    # mountains: real slopes, lit from the left
    rock, snow = pal("2c4470 3b5884 4f7099 6c8cae"), pal("5b7fae 7fa2c8 a8c4dc d0e2ee f2f8fb")

    def peaks(x, z):
        mass = 26 + 40 * math.exp(-((x - 68) / 66) ** 2) + 50 * math.exp(-((x - 300) / 74) ** 2) + 34 * math.exp(-((x - 442) / 50) ** 2)
        return mass * (ridged(x * .013 + 2, z * .02, 5, 31) * 1.25 - .1) * math.sin(math.pi * clamp(z / 100)) ** .7

    def cold(x, y, h, dx, dz, t):
        v = clamp(.52 + dx * .34 - dz * .05)
        if h < 9 + 14 * noise(x * .06, y * .09, 12) or abs(dx) > 1.35 + noise(x * .2, y * .2, 5):
            c = pick(rock, v, x, y)
        else:
            c = pick(snow, v, x, y)
        return mix(c, (134, 166, 196), round(.5 * smooth(y, 112, 176) * 6) / 6)
    terrain(b, peaks, 150, 178, 110, cold)
    b.veil(lambda x, y: .7 * smooth(y, 142, 176) * (.6 + .6 * fbm(x * .02, y * .08, 2, 14)), (150, 180, 206), (0, 140, W, 182), steps=5)

    needles, white = pal("152c4a 1e3f5c 2b566e 447686"), pal("6f94ba 9dbdd6 cfe0ec f8fbfc")
    air = (120, 154, 186)
    for row, (y, size, fade, gap) in enumerate(((172, 20, .56, 8), (178, 29, .3, 11))):
        for i in range(W // gap + 2):
            x = i * gap + r.randrange(-3, 4)
            conifer(b, x, y + r.randrange(-3, 3), round(size * r.uniform(.72, 1.35)), haze(needles, air, fade), light, i + row * 50, .25, haze(white, air, fade * .8))

    # snow field, with soft drifts
    drift = pal("6d8fbd 88a8cf a5c0de c0d5e9 d8e6f1 eef5f9")

    def field(x):
        return 180 + 5 * math.sin(x / 70 + 1) + 2 * math.sin(x / 29)

    def lie(x, y):  # height of the snow
        return fbm(x * .012 + y * .006, y * .045, 3, 24) * 2.4 + .3 * fbm(x * .05, y * .16, 2, 25)
    for x in range(W):
        for y in range(round(field(x)), H):
            slope = lie(x + 2, y) - lie(x - 2, y), lie(x, y + 2) - lie(x, y - 2)
            v = .58 + slope[0] * .9 + slope[1] * .75 - .12 * smooth(y, 225, 270)
            b.px[y][x] = pick(drift, v, x, y)

    def shadow(cx, cy, rx, ry, a=.6):
        b.veil(lambda x, y: a * smooth(1.25 - math.hypot((x - cx) / rx, (y - cy) / ry), 0, .5), (112, 148, 194),
               (int(cx - rx * 1.4), int(cy - ry * 1.4), int(cx + rx * 1.4), int(cy + ry * 1.4)), steps=3)

    # the cabin: gable in front, long wall going back to the right
    shadow(196, 205, 62, 7, .8)
    logs = pal("3a2438 57333f 7a4a46 9d6650 c48a62")
    gx0, gx1, wx1, floor, eave, top, mid = 118, 170, 216, 204, 168, 134, 144

    def wall(x0, x1, y0, y1, dim):
        for y in range(y0, y1 + 1):
            row = (y - y0) % 5
            for x in range(x0, x1 + 1):
                v = (.8, .62, .5, .34, .05)[row] - dim + .3 * (fbm(x * .09, (y - y0) // 5 * 3.1, 2, 44) - .5)
                b.set(x, y, pick(logs, v, x, y, .15))
    wall(gx1, wx1, eave, floor, .22)
    for x, y in polygon([(gx0, eave), (mid, top + 4), (gx1, eave), (gx1, floor), (gx0, floor)]):
        row = (y - eave) % 5
        b.px[y][x] = pick(logs, (.86, .7, .56, .38, .06)[row] + .3 * (fbm(x * .09, (y - eave) // 5 * 3.1, 2, 45) - .5), x, y, .15)
    for y in range(eave + 1, floor, 5):  # log ends at the corners
        for x in (gx0 - 2, gx1 - 1, wx1 - 1):
            b.rect(x, y, x + 3, y + 3, logs[1])
            b.rect(x, y, x + 2, y + 2, logs[4])
            b.set(x + 1, y + 1, logs[2])

    b.rect(184, 122, 195, 146, pal("5a5068")[0])  # chimney
    for y in range(123, 146):
        for x in range(184, 196):
            joint = y % 4 == 0 or (x + (y // 4 % 2) * 3) % 6 == 0
            b.set(x, y, pick(pal("43405c 625c74 837a88 a89a9c"), .75 - (x - 184) * .055 - .35 * joint + .2 * (cell(x // 6, y // 4) - .5), x, y))
    b.rect(182, 120, 197, 122, white[2])
    b.rect(182, 119, 194, 119, white[3])
    b.rect(182, 123, 197, 123, white[0])
    roof = [(mid - 1, top - 5), (mid + 48, top - 5), (wx1 + 8, eave + 1), (gx1 + 7, eave + 1)]
    b.shape(roof, lambda x, y: pick(white, .86 - .42 * smooth(y, 126, 176) + .4 * (fbm(x * .06, y * .09, 3, 47) - .5), x, y))
    b.shape([(184, 146), (196, 146), (200, 151), (188, 151)], white[0])  # shadow of the chimney
    for x in range(gx1 + 6, wx1 + 9):  # thick edge and icicles
        b.rect(x, eave + 1, x, eave + 2, white[1])
        n = cell(x // 2, 7, 3)
        for k in range(round(6 * n ** 3)):
            b.set(x, eave + 3 + k, white[3 if k < 2 else 2])
    for side in (-1, 1):  # snow on the two edges of the gable
        x1 = gx0 - 7 if side < 0 else gx1 + 7
        for i in range(101):
            t = i / 100
            x, y = mid + (x1 - mid) * t, top - 5 + (eave + 1 - top + 5) * t
            for k in range(7):
                b.set(x, y + k, white[(3, 3, 2 if side > 0 else 3, 1 if side > 0 else 2, 0)[k]] if k < 5 else logs[0])
    b.rect(gx0 - 8, eave, gx0 - 4, eave + 4, white[2])
    b.rect(gx1 + 4, eave, gx1 + 8, eave + 4, white[1])

    amber = pal("e08a48 f6b658 ffd980 fff2b8")

    def window(x, y, w, h):
        b.rect(x - 1, y - 1, x + w, y + h, logs[0])
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                b.set(xx, yy, pick(amber, .95 - math.hypot(xx - x - w / 2, yy - y - h * .65) / (w * .85), xx, yy))
        b.rect(x + w // 2, y, x + w // 2, y + h - 1, logs[1])
        b.rect(x, y + h // 2, x + w - 1, y + h // 2, logs[1])
        b.rect(x - 2, y + h + 1, x + w + 1, y + h + 1, white[3])
        b.rect(x - 2, y + h + 2, x + w + 1, y + h + 2, white[1])
    window(124, 176, 11, 13)
    window(183, 178, 13, 11)
    b.oval(mid, 156, 5, 5, logs[0])
    b.oval(mid, 156, 4, 4, lambda x, y: pick(amber, 1 - math.hypot(x - mid, y - 157) / 6, x, y))
    b.line(mid, 152, mid, 160, logs[1])
    b.line(mid - 4, 156, mid + 4, 156, logs[1])
    b.rect(145, 177, 160, floor, logs[0])  # door
    for x in range(147, 159):
        for y in range(179, floor + 1):
            b.set(x, y, pick(pal("54273a 84393f b0563f d57d4e"), .72 - .5 * (x % 4 == 2) - (y - 179) * .008, x, y))
    b.set(156, 192, amber[2])
    b.sprite(149, 182, (".ggg.", "g...g", "g...g", ".gRg."), {"g": (64, 122, 92), "R": (232, 84, 80)})
    b.rect(143, floor + 1, 162, floor + 2, white[1])
    b.rect(162, 180, 164, 184, amber[3])  # lantern
    b.rect(162, 179, 164, 179, logs[0])

    # light from the windows on the snow
    def spill(x, y):
        k = (y - floor) / 26
        if not 0 < k < 1:
            return 0
        a = 0
        for x0, x1, lean in ((124, 134, -8), (147, 158, 0), (183, 195, 10)):
            if x0 + lean * k - 7 * k < x < x1 + lean * k + 7 * k:
                a = max(a, .85 * (1 - k) ** .8)
        return a
    b.veil(spill, (255, 206, 128), (90, floor, 236, floor + 28), steps=4)
    b.veil(lambda x, y: .32 * (1 - math.hypot((x - 163) / 22, (y - 182) / 22)), (255, 200, 120), (140, 160, 186, 205), steps=3)

    for i in range(15):  # firewood
        x, y = 200 + (i % 5) * 4 + (i // 5 % 2) * 2, 201 - i // 5 * 4
        b.rect(x, y, x + 3, y + 3, logs[1])
        b.rect(x, y, x + 2, y + 2, logs[4])
        b.set(x + 1, y + 1, logs[3])
    b.rect(200, 191, 220, 192, white[3])

    def smoke(x, y):  # leaves thin, widens and fades as it climbs
        up = (119 - y) / 92
        if not 0 <= up < 1:
            return 0
        cx = 189 + 34 * up ** 1.4 + 9 * math.sin(up * 9 + .5) * up
        wide = 2.6 + 15 * up
        v = 1 - abs(x - cx) / wide + (fbm(x * .09, y * .1, 3, 63) - .5) * (.4 + 2.2 * up)
        return clamp(v * 1.3) * .78 * (1 - up) ** .9
    b.veil(smoke, (196, 212, 232), (160, 24, 260, 120), steps=5)

    for i in range(17):  # footprints, in pairs, up to the door
        t = i / 16
        x, y = 153 + 58 * t * t + (-1 if i % 2 else 1) * (1.4 + 3 * t), 209 + 60 * t
        n = 1 + round(1.4 * t)
        b.rect(x - n, y, x + n, y + round(t), drift[0])
        b.rect(x - n, y + 1 + round(t), x + n, y + 1 + round(t), drift[5])

    for x, base, tall in ((262, 206, 40), (92, 208, 46), (298, 218, 60), (62, 224, 76), (330, 208, 34), (462, 238, 118), (20, 242, 116), (436, 212, 48)):
        shadow(x + tall * .16, base, tall * .34, tall * .06)
        conifer(b, x, base, tall, needles, light, x, .28, white, pal("33263c 5c4048"), .5)

    shadow(243, 226, 11, 3)  # snowman
    ball = pal("6d8fbd 9dbbd9 d3e2ef fcfefe")
    for cy, q in ((219, 8.4), (208, 6.4), (199.5, 5.2)):
        b.oval(237, cy, q, q, (74, 104, 152))
    for cy, q in ((219, 7.4), (208, 5.4), (199.5, 4.2)):
        b.oval(237, cy, q, q, lambda x, y: pick(ball, .62 - .3 * (x - 237) / q - .36 * (y - cy) / q, x, y))
    ink = (34, 38, 66)
    for x, y in ((235, 198), (239, 198), (237, 207), (237, 210)):
        b.set(x, y, ink)
    b.line(237, 200, 241, 201, (240, 142, 62))
    b.rect(232, 203, 241, 204, (214, 70, 82))
    b.rect(232, 204, 236, 204, (160, 48, 76))
    b.rect(239, 205, 240, 209, (214, 70, 82))
    b.rect(233, 191, 241, 195, ink)
    b.rect(231, 195, 243, 195, ink)
    b.rect(233, 194, 241, 194, (214, 70, 82))
    b.rect(233, 190, 240, 190, white[3])
    for side in (-1, 1):
        b.line(237 + side * 5, 208, 237 + side * 11, 203, (92, 60, 62))
        b.line(237 + side * 9, 205, 237 + side * 9, 202, (92, 60, 62))

    for i in range(210):  # snow falling, near flakes are bigger
        x, y = r.randrange(W), r.randrange(H)
        if i % 9 == 0:
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                b.set(x + dx, y + dy, (248, 252, 254))
        else:
            b.blend(x, y, (248, 252, 254), .9 if i % 3 else .5)
    return b.image()


CAT = ("...k..k...",
       "...kkkkr..",
       "..kkkkkkr.",
       "..kykkykr.",
       "..kkkkkkr.",
       "...kkkkr..",
       "..kkkkkkr.",
       ".kkkkkkkr.",
       ".kkkkkkkkr",
       "kkkkkkkkkr",
       "kkkkkkkkkr",
       "kkkkkkkkkr",
       ".kkkkkkkr.")


def autumn_path():
    """Misty hills, a big tree losing its leaves, and a bench."""
    r = random.Random(7)
    sx, sy = 292, 92
    sun = unit(.78, -.42, .42)
    b = Canvas()
    air = (246, 206, 154)

    def far(x, y):
        return math.hypot((x - sx) * .8, (y - sy) * 1.25)
    b.field(lambda x, y: 1.02 - (far(x, y) / 330) ** .72, pal("b8697a cb7c78 dc9275 e8a876 f0bc80 f6ce92 fadfa9 fdecc2"))

    def cloud(x, y):
        return fbm(x * .011 + 3, y * .062 + noise(x * .03, 2, 8) * .5, 4, 40) - .53 - .16 * smooth(y, 70, 130) - .3 * smooth(26 - far(x, y) * .4)
    for y in range(4, 128):  # long clouds, glowing on the side of the sun
        for x in range(W):
            v = cloud(x, y)
            if v > 0:
                d = unit(sx - x, sy - y + .01)
                lit = v - cloud(x + d[0] * 5, y + d[1] * 3)
                c = pick(pal("c0727a d98a7a eaa67e f7c78f fde3ad"), .5 + lit * 5 - far(x, y) / 700, x, y)
                b.blend(x, y, c, .85 if v > .035 else .45)
    b.oval(sx, sy, 12, 12, (255, 250, 222))
    b.veil(lambda x, y: .5 * (1 - math.hypot(x - sx, y - sy) / 34) if math.hypot(x - sx, y - sy) > 12.5 else 0, (255, 246, 208),
           (sx - 34, sy - 34, sx + 35, sy + 35), steps=4)

    leaf_sets = (pal("6e2f45 98404a c25c48 e08a4c f4b862"), pal("7c3a44 b0553f d68140 f0ae50 fad67e"),
                 pal("5f2c48 863648 ab4a48 cf6e4c eb9c5c"), pal("5c4a44 7f6a48 a58e50 cbb060 ead688"))
    layers = ((128, 22, .013, 3, .74, 0), (150, 24, .016, 9, .52, 60), (172, 20, .018, 14, .28, 46))
    for n, (base, tall, freq, seed, fade, count) in enumerate(layers):
        line = [base - tall * fbm(x * freq, seed, 3, seed) * 1.5 + tall * .5 for x in range(W)]
        slope = haze(pal("6a3848 934c4c b9684e d98e58 f0b46c"), air, fade)
        for x in range(W):
            rise = line[min(W - 1, x + 3)] - line[max(0, x - 3)]  # positive: the ground falls to the right
            for y in range(max(0, round(line[x])), H):
                d = (y - line[x]) / 40
                v = .5 + rise * .055 + .3 * (fbm(x * .05, y * .13, 3, seed) - .5) - .25 * smooth(d, 0, .5)
                b.px[y][x] = mix(pick(slope, v, x, y), air, round(.55 * smooth(d, .1, .9) * 6) / 6)
        if not count:
            continue
        woods = sorted((line[min(W - 1, max(0, round(x)))] + r.uniform(0, 5) + 14 * r.random() ** 2, x)
                       for x in (r.uniform(-4, W + 4) for _ in range(count + 26)))
        for y, x in woods:  # forest on the slope, from the farthest
            size = (3.2 + 2.2 * n) * r.uniform(.8, 1.35)
            colors = haze(r.choice(leaf_sets), air, fade + .1 * r.random())
            if r.random() < .2:
                conifer(b, round(x), round(y + 2), size * 3.4, haze(pal("3d3a50 57504e 7a6a50 a08a5a"), air, fade), sun, r.randrange(99), .24)
                continue
            b.line(x, y + 2, x, y - size, haze(pal("4a2c40"), air, fade)[0])
            tree = [(x + r.gauss(0, size * .5), y - size * 1.25 + r.gauss(0, size * .45), size * r.uniform(.5, .85), r.random() * 3) for _ in range(6)]
            foliage(b, tree, colors, sun, leaf=1.7, seed=r.randrange(99), shadow=3, ambient=.26)

    # the meadow
    ground = [189 - 5 * math.sin(x / 90 + .4) - 3 * noise(x * .03, 5) for x in range(W)]
    grassy = pal("6b2f45 8a4048 ab5746 c87446 de9550 efb866 f9d98c")

    def path(y):
        t = (y - 186) / (H - 186)
        return 232 + 34 * math.sin(t * 3.4) + 26 * t, 2.5 + 38 * t ** 1.25, t

    def shade(x, y):  # the tree throws its shadow towards us, away from the sun
        k = (y - 224) / 46
        trunk = abs(x - (86 - 44 * k)) < 11 + 5 * k and k > 0
        crown = math.hypot((x - 34) / 92, (y - 262) / 17) + (noise(x * .14, y * .3, 77) - .5) * .8
        return .26 if trunk or crown < .9 else 0
    for x in range(W):
        for y in range(round(ground[x]), H):
            t = (y - ground[x]) / 80
            sheen = math.exp(-((x - sx + (y - 190) * .5) / 150) ** 2)
            v = .36 + .3 * sheen + .34 * (fbm(x * .03, y * .11, 4, 55) - .5) - .2 * t + .1 * (1 - smooth(t, 0, .12)) - shade(x, y)
            b.px[y][x] = pick(grassy, v, x, y)
    dust = pal("8a5058 b0745f cc9670 e2b685 f3d3a0 fce8bf")
    for y in range(187, H):
        cx, w, t = path(y)
        for x in range(max(0, int(cx - w - 6)), min(W, int(cx + w + 7))):
            if y < ground[x]:
                continue
            k = (x - cx) / (w + (noise(y * .35, x > cx, 60) - .5) * (1 + 6 * t))
            if abs(k) > 1:
                continue
            rut = math.exp(-((abs(k) - .5) / .14) ** 2)  # two wheel ruts
            v = .72 - .16 * rut + .1 * k + .3 * (fbm(x * .05, y * .18, 3, 61) - .5) - .18 * t - .3 * (k < -.86) - shade(x, y) * .8
            b.px[y][x] = pick(dust, v, x, y)
    for _ in range(46):  # pebbles
        y = r.uniform(198, H)
        cx, w, t = path(y)
        x = cx + r.uniform(-.9, .9) * w
        for k in range(1 + round(2 * t)):
            b.set(x + k, y, dust[4 + (k > 0)])
            b.set(x + k, y + 1, dust[1])

    def edge():
        y = r.uniform(192, H + 3)
        cx, w, t = path(y)
        if r.random() < .5:
            return cx + r.choice((-1, 1)) * (w + r.uniform(0, 2 + 5 * t)), y
        x = r.uniform(0, W)
        return x, r.uniform(ground[min(W - 1, int(x))] + 3, H + 3)
    grass(b, r, 520, edge, (2, 6), grassy)

    # the big tree
    wood = pal("2c1d38 452a40 653c46 8c5648 b87a50 e2aa68")
    for x, y, w in ((58, 231, 3.2), (76, 236, 3.6), (112, 235, 3.6), (129, 229, 3)):
        limb(b, 92 + (x - 92) * .2, 217, 92 + (x - 92) * .6, 227, w * 1.7, w, wood, sun, x)
        limb(b, 92 + (x - 92) * .6, 227, x, y, w, .6, wood, sun, x)
    fall = pal("4d2038 7a2c40 a83f3e cf6038 e98a3e f7b650 fddc7e")
    limb(b, 92, 226, 93, 204, 12.5, 9.4, wood, sun, 3)
    limb(b, 93, 204, 94, 176, 9.4, 8, wood, sun, 3)
    options = dict(leaf=2.7, gain=1.12, ambient=.2, gaps=.04, fade=.45)
    r2 = random.Random(5)
    masses = []
    for cx, cy, rx, ry, n in ((88, 22, 64, 24, 90), (28, 60, 46, 26, 74), (138, 58, 44, 24, 70), (86, 72, 40, 22, 52), (10, 98, 32, 14, 28), (166, 88, 22, 11, 22), (54, 104, 16, 8, 10)):
        for _ in range(n):
            a, d = r2.uniform(0, math.tau), math.sqrt(r2.random())
            masses.append((cx + math.cos(a) * d * rx, cy + math.sin(a) * d * ry, r2.uniform(5.5, 11.5), r2.uniform(0, 9) + 6 * (1 - d)))
    foliage(b, [m for m in masses if m[3] < 5], fall[:4], sun, seed=4, **options)
    for *points, w in ((92, 182, 82, 158, 60, 132, 28, 98, 6.4), (94, 180, 97, 148, 90, 112, 84, 60, 7.2), (95, 176, 112, 150, 134, 128, 152, 88, 5.6),
                       (66, 138, 46, 128, 28, 124, 10, 108, 2.8), (126, 134, 144, 126, 160, 116, 176, 96, 2.8), (95, 134, 106, 116, 114, 92, 122, 60, 3.6),
                       (78, 154, 70, 128, 62, 108, 52, 76, 3.4), (92, 122, 84, 108, 72, 96, 66, 78, 2.4), (132, 130, 130, 112, 136, 98, 132, 78, 2.4)):
        for i in range(0, 6, 2):
            limb(b, *points[i:i + 4], w * .74 ** (i / 2), w * .74 ** (i / 2 + 1), wood, sun, i + int(w * 9))
    foliage(b, [m for m in masses if m[3] >= 5], fall, sun, seed=4, **options)
    b.oval(95, 193, 3, 4.4, wood[0])  # knot hole
    b.line(98, 191, 98, 196, wood[4])

    # leaf litter, thick under the tree and swept to the sides of the path
    for _ in range(1000):
        near = r.random() < .62
        x, y = (r.gauss(88, 46), 226 + abs(r.gauss(0, 17)) - 6 * r.random()) if near else edge()
        if not (0 <= x < W and ground[int(x)] + 3 < y < H) or noise(x * .09, y * .2, 90) < (.36 if near else .5):
            continue
        k = r.randrange(2, 7) - (2 if shade(x, y) else 0)
        b.set(x, y, fall[max(1, k)])
        if y > 212 and r.random() < .6:
            b.set(x + r.choice((-1, 1)), y, fall[max(0, k - 1)])
    for i in range(44):  # and the ones still in the air
        x, y = r.uniform(20, 334), r.uniform(84, 214)
        if far(x, y) < 22:
            continue
        c = r.choice(fall[2:6])
        dx, dy = r.choice(((1, 0), (1, 1), (1, -1), (0, 1)))
        b.set(x, y, c)
        b.set(x + dx, y + dy, mix(c, (255, 226, 150), .35))
        if i % 3 == 0:
            b.set(x + dx, y, mix(c, (80, 30, 50), .3))

    # bench
    b.veil(lambda x, y: .75 if abs(x - 160 + (y - 224) * 1.4) < 27 and 221 < y < 229 else 0, (74, 34, 62), (110, 220, 200, 231), steps=3)
    plank = pal("4a2a3e 7a4644 a96a4c d6985e f5cb84")
    for x in (143, 187):
        b.rect(x, 197, x + 1, 225, (44, 29, 56))
        b.line(x + 2, 197, x + 2, 224, (120, 72, 74))
        b.line(x - 5, 214, x - 5, 227, (44, 29, 56))
        b.line(x - 4, 214, x - 4, 227, (92, 56, 68))
    for y in (198, 203, 208):
        for x in range(139, 193):
            b.set(x, y, plank[4 if (x + y) % 23 else 3])
            for k in (1, 2):
                b.set(x, y + k, pick(plank[1:4], .62 - k * .16 + .5 * (noise(x * .2, y + k, 6) - .5), x, y + k))
            b.set(x, y + 3, plank[0])
    for i in range(5):
        for x in range(141 - i, 193 - i):
            b.set(x, 213 + i, plank[4 if i == 0 else 3 - i % 2] if i < 4 else plank[1])
    b.line(136, 218, 188, 218, plank[0])
    b.sprite(164, 201, CAT, {"k": (40, 28, 50), "r": (196, 116, 84), "y": (250, 214, 110)})
    for x, y in ((163, 213), (162, 214), (161, 215), (161, 216), (161, 217), (162, 218), (163, 219)):  # tail
        b.set(x, y, (40, 28, 50))
        b.set(x + 1, y, (40, 28, 50))
    for x, y in ((147, 212), (152, 215), (181, 214), (185, 213)):
        b.line(x, y, x + 1, y, fall[4])
    return b.image()


def rainy_town():
    """Rooftops on a rainy night, with a plant and a hot drink on the window sill."""
    r = random.Random(7)
    b = Canvas()
    b.field(lambda x, y: (y / 200) ** 1.1 + .1 * (noise(x * .012, 1, 2) - .5), pal("191a3a 22204a 2f295c 40336e 573f7e 744c88 965c8c b5718c"))

    def cloud(x, y):
        return fbm(x * .014 + 5, y * .05, 4, 27) - .49
    for y in range(150):  # low clouds, lit from below by the town
        for x in range(W):
            v = cloud(x, y)
            if v > 0:
                b.blend(x, y, pick(pal("1c1c40 2c2858 47397a 6d4f8c 95648f"), .2 + y / 210 + (v - cloud(x + 1, y + 4)) * 3.5, x, y), .75 if v > .04 else .4)

    lamps = pal("ffd27a ffb066 fff0b4 86d8d0")

    def building(x, w, top, base, wall, roof, depth, air, fade):
        """Two faces, a roof with something on it, and windows that light up by floor."""
        wall, roof = haze(wall, air, fade), haze(roof, air, fade)
        side = max(3, w // 4)  # the face turned away from the glow
        for y in range(top, H):
            for xx in range(x, x + w):
                v = (.62 if xx < x + w - side else .24) - .16 * smooth(y, top, top + 60) + .3 * (fbm(xx * .1, y * .1, 2, x) - .5) * (depth > 0)
                b.set(xx, y, pick(wall, v, xx, y, .2))
        b.line(x, top, x, H, wall[-1])
        kind = r.choice(("gable", "flat", "gable", "tank", "flat", "mansard"))
        if kind == "gable":
            peak = 8 + depth * 3 + w // 8
            for y in range(top - peak, top + 1):
                k = (y - top + peak) / peak
                half = (w / 2 + 2) * k
                for xx in range(round(x + w / 2 - half), round(x + w / 2 + half) + 1):
                    v = (.72 if xx < x + w / 2 else .3) - .3 * ((y - top) % 3 == 0) + .2 * (cell(xx // 3, y // 3, x) - .5)
                    b.set(xx, y, pick(roof, v, xx, y, .1))
            b.line(x + w / 2, top - peak, x - 2, top, roof[-1])
            cx = x + round(w * .68)
            b.rect(cx, top - peak - 1, cx + 2 + depth, top - 3, wall[1])
            b.line(cx, top - peak - 1, cx, top - 5, wall[-1])
            b.rect(cx - 1, top - peak - 2, cx + 3 + depth, top - peak - 2, wall[-1])
        elif kind == "mansard":
            for y in range(top - 9 - depth, top + 1):
                k = (top - y) // 4
                for xx in range(x + k, x + w - k):
                    b.set(xx, y, pick(roof, (.66 if xx < x + w - side else .25) - .25 * (y % 3 == 0), xx, y, .1))
            for xx in range(x + 5, x + w - side - 4, 9 + depth):
                b.rect(xx, top - 7, xx + 3, top - 3, mix(lamps[0], air, fade * .8) if r.random() < .5 else wall[0])
                b.line(xx - 1, top - 8, xx + 4, top - 8, roof[-1])
        else:
            b.rect(x - 1, top - 2, x + w, top, wall[-2])
            b.line(x - 1, top - 2, x + w - side, top - 2, wall[-1])
            if kind == "tank" and w > 22:  # water tank on legs
                cx, q = x + w // 3, 4 + depth
                for xx in range(cx - q, cx + q + 1):
                    b.line(xx, top - 8 - 2 * q, xx, top - 7, pick(roof, .62 - .4 * (xx - cx) / q - .2 * (xx % 3 == 0), xx, 0, .1))
                    b.line(xx, top - 9 - 2 * q - (q - abs(xx - cx)) // 2, xx, top - 9 - 2 * q, roof[-1 if xx < cx else 1])
                for xx in (cx - q + 1, cx + q - 1):
                    b.line(xx, top - 7, xx, top - 3, wall[0])
            else:
                a = x + r.randrange(4, max(5, w - 6))
                b.line(a, top - 13 - depth * 2, a, top - 3, wall[-2])
                for k, n in ((0, 3), (3, 4), (6, 2)):
                    b.line(a - n, top - 12 - depth * 2 + k, a + n, top - 12 - depth * 2 + k, wall[-2])
        ww, hh, gx, gy = ((2, 2, 5, 6), (2, 3, 6, 8), (4, 6, 9, 13))[depth]
        for wy in range(top + 5 + depth, 232, gy):
            warm = r.random()
            for wx in range(x + 3 + depth, x + w - side - ww, gx):
                if r.random() < (.62 if warm < .28 else .13):
                    c = mix(r.choices(lamps, (5, 3, 2, 1))[0], air, fade * .75)
                    for yy in range(hh):
                        for xx in range(ww):
                            b.set(wx + xx, wy + yy, mix(c, (178, 78, 84), .16 * yy if depth == 2 else 0))
                    if depth == 2:
                        b.line(wx + 2, wy, wx + 2, wy + hh - 1, mix(c, wall[0], .7))
                        b.blend(wx - 1, wy + hh // 2, c, .3)
                        b.blend(wx + ww, wy + hh // 2, c, .3)
                else:
                    b.rect(wx, wy, wx + ww - 1, wy + hh - 1, wall[0])
                    if depth:
                        b.set(wx, wy, mix(wall[0], (150, 140, 200), .3))
                if depth == 2:
                    b.line(wx - 1, wy + hh, wx + ww, wy + hh, wall[-1])

    air = (124, 78, 134)
    walls = (pal("1b1a3c 272450 383066 51417c"), pal("1a1838 2c2348 43305a 654470"), pal("171b3a 212a50 323d68 4c5682"))
    roofs = (pal("221a3e 3c2650 5e3660 8c4f72"), pal("191c3e 283056 3d4872 5f6892"))
    for depth, (low, high, fade, base) in enumerate(((56, 112, .56, 200), (40, 84, .28, 208), (18, 58, 0, 220))):
        x = -8
        while x < W:
            w = r.randrange(22, 40) + depth * 9
            building(x, w, base - r.randrange(low, high), base, r.choice(walls), r.choice(roofs), depth, air, fade)
            x += w + r.randrange(0, 3 + depth * 3)
        if depth < 2:
            b.veil(lambda x, y: (.5 - .1 * depth) * smooth(y, 104, 206) * (.6 + .7 * fbm(x * .015, y * .05, 3, depth)), (146, 88, 142), (0, 90, W, 224), steps=5)

    # signs and street lamps glow in the wet air
    for x, y, c, q in ((211, 172, (255, 98, 142), 26), (318, 180, (96, 216, 214), 24), (30, 186, (255, 186, 100), 26), (268, 206, (255, 178, 96), 30), (92, 204, (255, 178, 96), 24), (462, 176, (255, 98, 142), 24)):
        b.veil(lambda px, py: .62 * (1 - math.hypot(px - x, py - y) / q) ** 1.3 if math.hypot(px - x, py - y) < q else 0, c, (x - q, y - q, x + q + 1, y + q + 1), steps=5)
    for x, y, c in ((211, 160, pal("5a2450 ff6a94 ffd0d8")), (318, 168, pal("1d3a5c 62d8d4 dcfff2")), (462, 164, pal("5a2450 ff6a94 ffd0d8"))):
        b.rect(x - 4, y, x + 4, y + 25, c[0])
        for px, py in [(x + k, y + j) for k in range(-4, 5) for j in (0, 25)] + [(x + k, y + j) for k in (-4, 4) for j in range(26)]:
            b.set(px, py, c[1])
        for i in range(3):
            glyph = (("#.#", "###", ".#.", "###", "#.#"), ("###", "..#", "###", "#..", "###"), (".#.", "###", ".#.", "#.#", "#.#"))[(i + x) % 3]
            b.sprite(x - 1, y + 3 + i * 7, glyph, {"#": c[2]})
    for x, y in ((268, 205), (92, 203)):
        b.line(x, y, x, 224, (30, 27, 60))
        b.rect(x - 2, y - 2, x + 2, y, (255, 238, 176))
        b.line(x - 3, y - 3, x + 3, y - 3, (30, 27, 60))

    # rain, in gusts
    for _ in range(330):
        x, y = r.randrange(W + 30), r.randrange(-10, 214)
        if noise(x * .02, y * .02, 51) < .36:
            continue
        n = r.randrange(4, 12)
        for k in range(n):
            b.blend(x - k * .3, y + k, (184, 188, 232), .16 + .24 * k / n)
    # drops on the glass: each one is a small lens, bright below, and some leave a clean trail
    for i in range(96):
        x, y = r.randrange(8, W - 8), r.randrange(6, 208)
        q = r.choice((.8, .8, 1.2, 1.6, 2.2))
        if 168 < x < 310 and 16 < y < 80 and q > 1:
            continue
        if q > 1.4 and r.random() < .6:
            wander = 0
            for k in range(r.randrange(14, 46)):
                wander += r.choice((0, 0, 0, -.5, .5))
                b.blend(x + wander, y - k, (170, 174, 226), .26 - .004 * k)
                b.blend(x + wander + 1, y - k, (14, 14, 40), .22)
        under = b.get(x, y + 14)
        for yy in range(-math.ceil(q), math.ceil(q * 1.25) + 1):
            for xx in range(-math.ceil(q), math.ceil(q) + 1):
                if (xx / q) ** 2 + (yy / (q * (1.25 if yy > 0 else 1))) ** 2 <= 1.15:
                    v = .5 + .5 * yy / q
                    b.set(x + xx, y + yy, mix(mix(under, (16, 16, 44), .5), (206, 208, 246), round(v * 3) / 5))
        b.set(x - (q > 1), y - (q > 1), (246, 246, 255) if q > 1 else (190, 192, 236))

    # the room: window frame and sill, lit by a candle
    cx, cy = 102, 213
    wood = pal("241a36 3a2440 5a344a 81494f ab6654 d68c5e f6bd7c")

    def candle(x, y, reach=120, squash=1.0):
        return 1 / (1 + (math.hypot(x - cx, (y - cy) / squash) / reach * 2.2) ** 2)
    for x0, x1 in ((0, 8), (W - 9, W - 1)):
        for x in range(x0, x1 + 1):
            for y in range(219):
                k = x - x0 if x0 == 0 else x1 - x
                v = (.4, .44, .46, .3, .5, .34, .3, .55, .1)[k] + .55 * candle(x, y) - .1 + .2 * (fbm(x * .8, y * .05, 2, 3) - .5)
                b.set(x, y, pick(wood, v, x, y, .2))
    for y in range(0, 5):
        for x in range(9, W - 9):
            b.set(x, y, pick(wood, (.18, .22, .3, .24, .05)[y], x, y))
    for y in range(216, H):
        for x in range(W):
            depth = y - 216
            if depth < 5:  # raised rail against the glass
                v = (.62, .5, .42, .3, .06)[depth] + .5 * candle(x, y) - .22
            else:
                plank = (depth - 5) // 17
                seam = (depth - 5) % 17 == 16
                rings = fbm(x * .018 + plank * 9, y * .22 + 2 * noise(x * .03, plank, 8), 2, 61)
                line = abs((rings * 9) % 1 - .5) < .13
                v = .2 + .72 * candle(x, y + 12, 150, .55) + .22 * (rings - .5) - .1 * line - .2 * seam
            b.px[y][x] = pick(wood, v, x, y, .16)
    b.veil(lambda x, y: .42 * (1 - math.hypot(x - cx, (y - cy + 4) * 1.1) / 62), (255, 170, 92), (30, 146, 176, 216), steps=4)

    def cast(x0, x1, y, away, long):
        """Shadow on the sill, away from the candle."""
        b.veil(lambda x, yy: .75 * smooth(1.15 - math.hypot((x - (x0 + x1) / 2 - away * long / 2) / ((x1 - x0 + long) / 2), (yy - y) / 4.5), 0, .35), (34, 22, 52),
               (min(x0, x0 - long), y - 7, max(x1, x1 + long), y + 8), steps=3)
    cast(38, 70, 239, -1, 34)
    cast(130, 156, 238, 1, 16)
    cast(168, 216, 241, 1, 22)

    # candle in a jar
    b.oval(cx, 238, 10, 3, (58, 34, 60))
    for x in range(cx - 8, cx + 9):
        for y in range(214, 239):
            k = (x - cx) / 8
            if y > 236 and abs(k) > .8:
                continue
            c = pick(pal("b06a54 e29a62 f8c684 fff0c0"), 1.05 - (y - 222) * .05 - .3 * abs(k), x, y) if y > 222 else mix(b.get(x, y), (255, 206, 130), .3)
            b.set(x, y, mix(c, (90, 70, 110), .35) if abs(k) > .9 else c)
    b.line(cx - 6, 216, cx - 6, 234, (255, 240, 206))
    b.line(cx - 8, 213, cx + 8, 213, (232, 190, 160))
    b.rect(cx - 5, 227, cx + 5, 233, (246, 228, 200))
    b.rect(cx - 3, 229, cx + 3, 229, (182, 104, 92))
    b.rect(cx - 2, 231, cx + 2, 231, (182, 104, 92))
    b.line(cx, 219, cx, 222, (70, 40, 50))
    b.sprite(cx - 2, 209, ("..o..", "..o..", ".oyo.", ".oyo.", "oywyo", "oywwo", "oywwo", ".oyo.", "..b.."), {"o": (255, 158, 76), "y": (255, 214, 110), "w": (255, 250, 214), "b": (120, 130, 220)})

    # mug
    clay = pal("5c3c5a 8c5c6c c08c84 ecc8a6 fff0d2")
    for x in range(131, 154):
        for y in range(213, 240):
            k = (x - 142) / 11.5
            if y > 237 and abs(k) > .84:
                continue
            b.set(x, y, pick(clay, .62 - .42 * k - .2 * k * k - .1 * (y > 235), x, y))
    b.oval(142, 213, 11, 2.6, clay[4])
    b.oval(142, 213, 9.4, 1.8, (74, 38, 48))
    b.line(136, 214, 147, 214, (134, 74, 62))
    for i in range(33):  # handle
        a = -1.5 + 3 * i / 32
        for q, c in ((6.8, clay[2]), (5.8, clay[1]), (4.9, clay[0])):
            b.set(153 + math.cos(a) * q, 224 + math.sin(a) * q * 1.12, c)
    b.sprite(138, 221, (".hh.hh.", "hHhhhhh", "hhhhhhd", ".hhhhd.", "..hhd..", "...d..."), {"h": (222, 92, 100), "H": (255, 170, 160), "d": (164, 58, 88)})
    for s, lean in ((138, 1), (146, -1)):  # steam curls and thins out
        for i in range(44):
            t = i / 44
            x = s + 3.6 * math.sin(i * .2 + lean) * (.3 + t) + 4 * t
            for k in range(1 + round(2 * t)):
                b.blend(x + k, 209 - i, (246, 222, 226), .5 * (1 - t) ** 1.1)

    # books
    page = pal("b88c88 ecd0b0")
    for x0, x1, y0, y1, cover in ((168, 214, 233, 241, pal("20304e 31506e 4c7a90 84b4b4")), (172, 210, 225, 232, pal("5a2444 8e3a50 c65e5c f29a78")), (175, 212, 219, 224, pal("5c4038 967044 cca254 f4d684"))):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                v = .82 - .017 * (x - x0) - .12 * (y - y0) / (y1 - y0)
                c = pick(cover, v + .25 * (y == y0), x, y)
                if x > x1 - 6 and y0 < y < y1:
                    c = page[y % 2]
                elif x in (x0 + 5, x0 + 7, x1 - 11):
                    c = cover[3]
                b.set(x, y, c)
        b.line(x0, y1, x1, y1, cover[0])
    b.line(204, 241, 204, 247, (222, 92, 100))  # bookmark
    b.line(205, 241, 205, 246, (164, 58, 88))

    # plant: arching leaves, lit on the side of the candle
    leaf = pal("17324a 1f4c56 2f6e5e 549a66 98c670 e2e08a")
    blades = ((-158, 32, 0), (-24, 34, 0), (-146, 44, 0), (-36, 44, 0), (-104, 56, 0), (-74, 57, 0), (-128, 50, 1), (-52, 50, 1), (-90, 46, 1), (-142, 28, 1), (-40, 29, 1))
    for angle, size, front in blades:
        a = math.radians(angle)
        for i in range(size * 2):
            t = i / size / 2
            x, y = 54 + math.cos(a) * size * t * .95, 209 + math.sin(a) * size * t + 15 * t * t * (.4 + abs(math.cos(a)))
            wide = 4.4 * math.sin(math.pi * min(1, t * .85 + .13)) ** .8
            ny = abs(math.cos(a)) * .8
            for k in range(-round(wide), round(wide) + 1):
                v = .2 + .16 * front + .2 * t + .3 * clamp((x + k - 40) / 46) + (.17 if k * (1 - ny) - k * ny * .6 > 0 else -.05)
                c = pick(leaf, v, round(x + k), round(y), .15)
                b.set(x + k * (1 - ny * .8), y + k * ny, leaf[4 if x > 50 else 3] if k == 0 and t < .9 else c)
    pot = pal("4c2848 7c3e50 b05c54 dc865e ffba80")
    for y in range(207, 241):
        half = 20 if y < 214 else 17 - (y - 214) * .19
        for x in range(math.ceil(54 - half), math.floor(54 + half) + 1):
            k = (x - 54) / half
            v = .44 + .42 * k - .14 * smooth(k, .82, 1) - .28 * (y in (214, 215)) + .12 * (y == 207) + .16 * (fbm(x * .15, y * .2, 2, 5) - .5)
            b.set(x, y, pick(pot, v, x, y))
    for x in range(40, 69):
        zig = 224 + (abs(x % 8 - 4) - 2)
        b.set(x, zig, pot[4 if x > 54 else 3])
        b.set(x, zig + 1, pot[1])
    return b.image()


SCENES = {f.__name__: f for f in (clearing, sunset_beach, night_camp, snow_cabin, autumn_path, rainy_town)}


def draw(name):
    target = Path(__file__).resolve().parent.parent / "wallpapers" / f"{name.replace('_', '-')}.png"
    SCENES[name]().resize((W * 4, H * 4), Image.Resampling.NEAREST).save(target, optimize=True)
    return target


def main():
    names = sys.argv[1:] or list(SCENES)
    unknown = set(names) - set(SCENES)
    if unknown:
        sys.exit(f"Unknown: {', '.join(sorted(unknown))}. Available: {', '.join(SCENES)}")
    (Path(__file__).resolve().parent.parent / "wallpapers").mkdir(exist_ok=True)
    with ProcessPoolExecutor(min(3, len(names))) as pool:
        for target in pool.map(draw, names):
            print(target)


if __name__ == "__main__":
    main()
