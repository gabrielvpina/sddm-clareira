#!/usr/bin/env python3
"""Draw the wallpapers in wallpapers/. All of them are original artwork, made by this script.

    tools/make_wallpapers.py              draw all of them
    tools/make_wallpapers.py night_camp   draw only one

Every scene is a function that returns a 480x270 image; it is saved four times larger, with sharp
pixels. Keep the right side calm: the login card covers x 340-445, y 85-185. The clock sits at
the top, in the middle.
"""
import math
import random
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 480, 270
SHORE = 150
rnd = random.Random()


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def shore(x):
    return SHORE + round(5 * math.sin(x / 47) + 3 * math.sin(x / 17 + 1))


def blob(draw, cx, cy, r, colors, density=1.0):
    """Foliage: many small leaves, lighter towards the top left."""
    for _ in range(int(r * r * .9 * density)):
        a, d = rnd.uniform(0, math.tau), r * math.sqrt(rnd.random())
        x, y = cx + math.cos(a) * d * 1.35, cy + math.sin(a) * d * .8
        light = .5 - (y - cy) / (2 * r) - (x - cx) / (5 * r) + rnd.uniform(-.25, .25)
        c = colors[min(len(colors) - 1, max(0, int(light * len(colors))))]
        s = rnd.choice((1, 1, 2))
        draw.ellipse((x, y, x + s + 1, y + s), fill=c)


# Ordered dithering: the grainy gradients of old games
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def sky(stops, bands=14, top=0, bottom=H):
    """Vertical gradient made of a few colors, dithered where they meet. stops: (0..1, color)."""
    img = Image.new("RGB", (W, H), stops[-1][1])
    px = img.load()

    def at(t):
        for (a, c), (b, e) in zip(stops, stops[1:]):
            if t <= b:
                return mix(c, e, max(0, (t - a) / (b - a)))
        return stops[-1][1]

    colors = [at(i / (bands - 1)) for i in range(bands)]
    for y in range(top, bottom):
        t = (y - top) / max(1, bottom - top - 1) * (bands - 1)
        for x in range(W):
            px[x, y] = colors[min(bands - 1, int(t + (BAYER[y % 4][x % 4] + .5) / 16))]
    return img


def ridge(base, height, rough, seed):
    """Outline of hills or mountains: one y per column."""
    r = random.Random(seed)
    waves = [(r.uniform(.6, 1.4) * rough * 2 ** i, r.uniform(0, 6.3), .55 ** i) for i in range(6)]
    total = sum(w[2] for w in waves)
    return [base - height * sum(a * math.sin(x / W * f * 6.3 + p) for f, p, a in waves) / total for x in range(W)]


def fill_ridge(img, line, color, bottom=H, fade=None, depth=60):
    """Paint below the outline, optionally fading to another color (mist)."""
    px = img.load()
    for x in range(W):
        for y in range(max(0, round(line[x])), bottom):
            t = min(1, (y - line[x]) / depth) if fade else 0
            t = min(1, int(t * 6 + (BAYER[y % 4][x % 4] + .5) / 16) / 6)
            px[x, y] = mix(color, fade, t) if fade else color


def glow(img, cx, cy, radius, color, strength=.6, squash=1.0):
    """Soft light in visible steps."""
    mask = Image.new("L", (W, H))
    px = mask.load()
    for y in range(max(0, int(cy - radius)), min(H, int(cy + radius) + 1)):
        for x in range(max(0, int(cx - radius)), min(W, int(cx + radius) + 1)):
            d = math.hypot(x - cx, (y - cy) / squash) / radius
            if d < 1:
                level = int((1 - d) ** 1.6 * 9 + (BAYER[y % 4][x % 4] + .5) / 16) / 9
                px[x, y] = round(255 * strength * min(1, level))
    lit = ImageChops.screen(img, Image.new("RGB", (W, H), color))
    img.paste(lit, mask=mask)


def reflect(img, line, tint, amount=.5, stretch=1.0, ripple=2):
    """Mirror everything above `line` on the water below it."""
    src, px = img.copy().load(), img.load()
    for y in range(line, H):
        t = (y - line) / (H - line)
        shift = round(ripple * math.sin(y * 1.7) * (.3 + t))
        for x in range(W):
            sy = max(0, round(line - 1 - (y - line) * stretch))
            px[x, y] = mix(src[min(W - 1, max(0, x + shift)), sy], tint, amount + (1 - amount) * t * .6)


def sparkle(d, x, spread, top, bottom, colors, count):
    """Horizontal glints on the water, wider the closer they are."""
    for _ in range(count):
        y = rnd.randrange(top, bottom)
        t = (y - top) / (bottom - top)
        cx = x + rnd.gauss(0, spread * (.4 + t))
        n = rnd.uniform(1, 4 + 9 * t)
        d.line((cx - n, y, cx + n, y), fill=rnd.choice(colors))


def pine(d, x, base, height, colors, snow=None):
    """Pine tree in layers; light comes from the left."""
    d.rectangle((x - 1, base - 3, x + 1, base + 1), fill=colors[0])
    layers = max(3, height // 6)
    for i in range(layers):
        t = i / layers
        y = base - 2 - (height - 4) * t
        half = height * .27 * (1 - t) + 1.5
        step = height / layers * 1.5
        d.polygon((x - half, y, x, y - step, x + half, y), fill=colors[0])
        d.polygon((x - half, y, x, y - step, x - half * .1, y - 1), fill=colors[1])
        if snow:
            d.line((x - half, y, x - half * .2, y - step * .55), fill=snow)
            d.line((x - half + 1, y, x, y - step * .5), fill=snow)


def stars(d, count, bottom, colors):
    for _ in range(count):
        d.point((rnd.randrange(W), int(rnd.random() ** 1.4 * bottom)), fill=rnd.choice(colors))


def clearing():
    """A sunny clearing by a lake, with a frog enjoying the view."""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):  # misty blue woods
        d.line((0, y, W, y), fill=mix((38, 74, 128), (112, 160, 160), min(1, y / SHORE)))

    for depth, count, color in ((0, 34, (74, 112, 148)), (1, 20, (70, 94, 116)), (2, 9, (122, 116, 98))):
        for i in range(count):
            x = (i + rnd.uniform(.1, .9)) * W / count
            w = rnd.uniform(2, 4) + depth * 3.5
            lean = rnd.uniform(-7, 7)
            base = 112 + depth * 11
            d.polygon((x + lean, 0, x + lean + w * .7, 0, x + w, base, x - 1, base), fill=color)
            d.line((x + lean + w * .15, 0, x + w * .1, base), fill=mix(color, (232, 222, 180), .35 if depth else .1), width=1 + depth // 2)

    for i in range(16):  # canopy
        x = rnd.uniform(0, W)
        edge = abs(x / W - .5) * 2
        blob(d, x, rnd.uniform(-4, 14 + 38 * edge), rnd.uniform(16, 26),
             ((28, 66, 84), (40, 96, 92), (72, 130, 88), (134, 172, 100)), .8)

    rays = Image.new("L", (W, H))
    rd = ImageDraw.Draw(rays)
    for x, w, a in ((168, 15, 95), (212, 28, 80), (268, 10, 70), (318, 17, 45)):
        rd.polygon((x, 0, x + w, 0, x + w - 62, 142, x - 84, 142), fill=a)
    img.paste((190, 232, 226), mask=rays.filter(ImageFilter.GaussianBlur(1.5)))
    d = ImageDraw.Draw(img)

    for x in range(W):  # grass, sunnier in the middle
        sun = math.exp(-((x - 225) / 105) ** 2)
        top = 122 + round(4 * math.sin(x / 31))
        for y in range(top, shore(x) + 1):
            t = (y - top) / (SHORE - top + 6)
            d.point((x, y), fill=mix(mix((58, 110, 76), (128, 168, 84), t), (228, 232, 142), sun * (.35 + .5 * t)))
    for x, r in ((16, 20), (62, 17), (108, 12), (300, 17), (338, 21), (384, 18), (430, 21), (470, 18)):
        blob(d, x, 116, r, ((36, 78, 74), (64, 114, 74), (112, 154, 82), (170, 194, 110)))
        if r > 16 and x > 200:
            for _ in range(34):
                d.point((x + rnd.gauss(0, r * .6), 108 + rnd.gauss(0, r * .28)), fill=(246, 246, 232))
    for _ in range(420):  # blades of grass
        x = rnd.randrange(W)
        y = rnd.randrange(130, shore(x) + 2)
        d.line((x, y, x + rnd.choice((-2, -1, 1, 2)), y - rnd.randrange(3, 7)),
               fill=rnd.choice(((94, 142, 78), (158, 188, 96), (204, 216, 124))))
    for dx, dy in ((0, 0), (3, -3), (6, 1), (2, 3)):
        d.ellipse((270 + dx, 124 + dy, 272 + dx, 129 + dy), fill=(206, 84, 124))

    for x in range(W):  # lake, with a faint reflection of the woods
        s = shore(x)
        for y in range(s + 1, H):
            t = (y - s) / (H - s)
            water = mix(mix((58, 118, 96), (34, 128, 172), min(1, t * 2.2)), (22, 74, 124), max(0, t - .45))
            mirror = img.getpixel((x, max(0, s - (y - s) * 2)))
            d.point((x, y), fill=mix(water, mirror, .34 * (1 - t) ** 2))
    for _ in range(150):
        x, y = rnd.randrange(-20, W), rnd.randrange(SHORE + 14, H)
        n = rnd.randrange(8, 46)
        base = img.getpixel((min(W - 1, max(0, x)), y))
        d.line((x, y, x + n, y - rnd.choice((0, 0, 1))), fill=mix(base, rnd.choice(((110, 206, 206), (12, 54, 98))), .32))

    for x, y, w, h in ((140, 139, 42, 15), (118, 150, 22, 8), (196, 148, 18, 7)):  # stones
        d.ellipse((x, y, x + w, y + h), fill=(152, 156, 132))
        d.ellipse((x + 1, y, x + w - 3, y + h * .72), fill=(232, 228, 200))
    # somebody has to enjoy the view
    d.ellipse((154, 130, 167, 141), fill=(84, 140, 76))
    d.ellipse((157, 134, 164, 141), fill=(222, 226, 178))
    for x in (155, 163):
        d.ellipse((x, 127, x + 3, 131), fill=(110, 168, 88))
        d.point((x + 1, 129), fill=(28, 44, 52))

    for cx, cy, r, c in ((352, 262, 30, (62, 116, 82)), (396, 232, 29, (138, 178, 96)), (440, 266, 40, (34, 76, 78))):
        d.line((cx, cy, cx - 12, H), fill=mix(c, (20, 40, 50), .4), width=3)  # leaves up close
        d.pieslice((cx - r, cy - r * .62, cx + r, cy + r * .62), 110, 430, fill=c)
        for a in range(130, 420, 36):
            d.line((cx, cy, cx + math.cos(math.radians(a)) * r * .85, cy + math.sin(math.radians(a)) * r * .5),
                   fill=mix(c, (236, 240, 180), .35))
    for _ in range(46):  # reeds
        x = rnd.randrange(440, W + 10)
        d.line((x, 196, x + rnd.randrange(-34, 8), rnd.randrange(136, 176)),
               fill=rnd.choice(((44, 96, 74), (96, 144, 84), (160, 188, 108))))
    return img


def sunset_beach():
    """Low sun over a warm sea, seen from under a palm tree."""
    img = sky(((0, (66, 48, 104)), (.35, (164, 76, 120)), (.65, (238, 128, 108)), (1, (255, 206, 132))), 16, 0, 152)
    d = ImageDraw.Draw(img)
    for cx, cy, w, c in ((70, 46, 60, (206, 100, 126)), (330, 36, 74, (150, 72, 122)), (420, 62, 52, (222, 118, 118)),
                         (250, 84, 64, (252, 164, 120)), (120, 98, 44, (255, 182, 128))):
        for _ in range(26):  # long flat clouds
            x, y, n = cx + rnd.gauss(0, w * .45), cy + rnd.gauss(0, 3.2), rnd.uniform(6, 24)
            d.rectangle((x - n, y, x + n, y + 1), fill=mix(c, (255, 224, 170), rnd.choice((0, 0, .15, .35))))
    glow(img, 218, 140, 120, (255, 170, 90), .75)
    d = ImageDraw.Draw(img)
    d.ellipse((199, 119, 237, 157), fill=(255, 238, 178))
    for y in (137, 142, 147):
        d.line((197, y, 239, y), fill=(255, 196, 124))
    fill_ridge(img, [y + max(0, 26 - abs(x - 246) * .2) ** 1.25 for x, y in enumerate(ridge(141, 9, 1.1, 4))], (138, 72, 116), 152)
    reflect(img, 152, (92, 58, 116), .35, 1.25, 2)
    d = ImageDraw.Draw(img)
    sparkle(d, 218, 26, 153, 226, ((255, 232, 170), (255, 200, 130), (255, 176, 120)), 150)
    sparkle(d, 240, 210, 156, 230, ((226, 120, 124), (118, 66, 122), (190, 96, 122)), 130)
    d.polygon((284, 154, 304, 154, 300, 158, 288, 158), fill=(74, 42, 84))  # sailboat
    d.polygon((293, 128, 293, 152, 281, 152), fill=(255, 226, 184))
    d.polygon((295, 132, 295, 152, 304, 152), fill=(240, 176, 148))
    beach = [232 - 14 * math.exp(-((x - 40) / 130) ** 2) + 5 * math.sin(x / 60) for x in range(W)]
    for x in range(W):
        for y in range(round(beach[x]), H):
            t = (y - beach[x]) / 46
            foam = y - beach[x] < 2
            img.putpixel((x, y), (255, 226, 196) if foam else mix((206, 128, 116), (120, 68, 100), min(1, t + (BAYER[y % 4][x % 4]) / 60)))
    d = ImageDraw.Draw(img)
    dark, rim = (52, 32, 70), (150, 74, 100)
    d.ellipse((14, 240, 58, 252), fill=(98, 54, 92))  # sand around the palm
    for _ in range(26):
        x = rnd.uniform(20, 50)
        d.line((x, 246, x + rnd.uniform(-7, 7), 246 - rnd.uniform(5, 14)), fill=rnd.choice((dark, (84, 46, 86))))
    px = py = None
    for i in range(80):  # palm trunk
        t = i / 79
        x, y = 34 + 44 * t ** 1.7, 246 - 170 * t
        d.line((x - 3 + 1.2 * t, y, x + 3 - 1.2 * t, y), fill=dark, width=3)
        d.point((x + 3 - 1.5 * t, y), fill=rim)
        px, py = x, y
    for angle, size in ((-172, 62), (-146, 56), (-112, 42), (-68, 44), (-34, 58), (-8, 62), (14, 50), (166, 50)):
        a = math.radians(angle)
        for i in range(size):
            t = i / size
            x = px + math.cos(a) * i
            y = py + math.sin(a) * i * .75 + 34 * t * t
            leaf = 11 * math.sin(math.pi * min(1, t * .9 + .1))
            d.line((x, y, x - math.cos(a) * 3, y + leaf), fill=dark if i % 3 else (84, 46, 86))
            d.point((x, y - 1), fill=rim)
    for dx, dy in ((-3, 3), (2, 5), (5, 2)):
        d.ellipse((px + dx - 2, py + dy - 2, px + dx + 2, py + dy + 2), fill=(96, 50, 80))
    for x, y in ((150, 60), (162, 54), (136, 68)):  # birds
        d.line((x - 3, y - 2, x, y), fill=dark)
        d.line((x, y, x + 3, y - 2), fill=dark)
    return img


def night_camp():
    """Tent and campfire by a mountain lake under a big moon."""
    img = sky(((0, (18, 18, 52)), (.5, (48, 40, 96)), (.8, (98, 68, 134)), (1, (150, 98, 150))), 15, 0, 176)
    d = ImageDraw.Draw(img)
    for _ in range(620):  # milky way
        x = rnd.uniform(0, W)
        y = 96 - x * .16 + rnd.gauss(0, 13)
        if 0 <= y < 170:
            d.point((x, y), fill=rnd.choice(((74, 62, 126), (92, 76, 146), (120, 104, 176))))
    stars(d, 230, 150, ((140, 134, 196), (206, 200, 240), (255, 246, 220)))
    for x, y in ((60, 28), (148, 18), (322, 40), (438, 22), (404, 66)):
        d.line((x - 2, y, x + 2, y), fill=(190, 184, 232))
        d.line((x, y - 2, x, y + 2), fill=(190, 184, 232))
        d.point((x, y), fill=(255, 255, 255))
    glow(img, 96, 62, 62, (170, 160, 230), .5)
    d = ImageDraw.Draw(img)
    d.ellipse((78, 44, 114, 80), fill=(246, 236, 212))
    for x, y, r in ((90, 56, 4), (101, 66, 5), (99, 52, 2), (88, 69, 3)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(222, 208, 196))
    fill_ridge(img, ridge(126, 38, 1.5, 11), (66, 56, 116), 178, (122, 86, 146), 56)
    far = ridge(148, 22, 2.2, 23)
    fill_ridge(img, far, (42, 40, 92), 178, (84, 64, 126), 40)
    d = ImageDraw.Draw(img)
    for x in range(-4, W + 6, 7):
        pine(d, x + rnd.randrange(-2, 3), 177, rnd.randrange(14, 30), ((26, 28, 70), (34, 38, 84)))
    reflect(img, 176, (24, 26, 72), .3, 1.1, 2)
    d = ImageDraw.Draw(img)
    sparkle(d, 96, 15, 178, 232, ((230, 214, 214), (178, 164, 214)), 60)
    sparkle(d, 260, 170, 180, 240, ((84, 72, 140), (30, 32, 82)), 110)
    shore_line = [222 + 9 * math.sin(x / 90 + 2.2) + 2 * math.sin(x / 13) for x in range(W)]
    fill_ridge(img, shore_line, (24, 26, 58), H, (12, 14, 38), 40)
    glow(img, 232, 226, 78, (255, 140, 60), .75, .55)
    d = ImageDraw.Draw(img)
    d.polygon((146, 234, 176, 192, 210, 234), fill=(196, 92, 72))  # tent
    d.polygon((176, 192, 210, 234, 194, 234), fill=(240, 152, 88))
    d.polygon((176, 192, 194, 234, 176, 234), fill=(255, 214, 132))
    d.polygon((176, 200, 182, 234, 176, 234), fill=(120, 56, 66))
    d.line((176, 190, 146, 234), fill=(120, 56, 70))
    for a, b in (((226, 238), (242, 233)), ((226, 233), (242, 238))):
        d.line((*a, *b), fill=(74, 42, 48), width=2)
    for r, h, c in ((7, 19, (232, 92, 52)), (5, 14, (255, 158, 64)), (3, 8, (255, 232, 150))):
        d.polygon((234 - r, 234, 233 - r * .5, 234 - h * .55, 235, 234 - h, 235 + r * .6, 234 - h * .5, 234 + r, 234), fill=c)
    for _ in range(16):
        d.point((234 + rnd.gauss(0, 9), rnd.uniform(176, 214)), fill=rnd.choice(((255, 170, 80), (255, 214, 130))))
    d.rectangle((252, 230, 276, 236), fill=(112, 66, 60))  # log
    d.line((253, 230, 276, 230), fill=(214, 128, 80))
    d.ellipse((249, 230, 255, 236), fill=(226, 160, 108), outline=(130, 76, 62))
    for x, h in ((8, 92), (34, 70), (60, 50), (322, 40), (456, 84), (476, 104)):
        pine(d, x, 252, h, ((10, 14, 38), (22, 28, 60)))
    return img


def snow_cabin():
    """Cabin with its lights on, in the snow, under the northern lights."""
    img = sky(((0, (30, 44, 86)), (.5, (62, 96, 140)), (1, (170, 196, 214))), 15, 0, 180)
    d = ImageDraw.Draw(img)
    stars(d, 120, 90, ((150, 176, 212), (232, 242, 250)))
    aurora = Image.new("RGB", (W, H))
    ad = ImageDraw.Draw(aurora)
    for offset, tint, height in ((0, (70, 220, 170), 46), (26, (100, 150, 230), 38), (-20, (170, 120, 220), 26)):
        for x in range(W):
            y = 56 + offset + 15 * math.sin(x / 52 + offset) + 7 * math.sin(x / 19)
            force = .34 + .3 * math.sin(x / 33 + offset) + .1 * math.sin(x / 3.1)
            for i in range(height):
                if y - i >= 0:
                    old = aurora.getpixel((x, int(y - i)))
                    add = tuple(int(c * max(0, force) * (1 - i / height)) for c in tint)
                    ad.point((x, int(y - i)), fill=tuple(min(255, a + b) for a, b in zip(old, add)))
    img = ImageChops.screen(img, aurora)
    peaks = ridge(128, 40, 1.8, 31)
    fill_ridge(img, peaks, (112, 140, 178), 190, (184, 206, 222), 60)
    px = img.load()
    for x in range(1, W):  # snow on the sunny side
        for i in range(int(16 + 7 * math.sin(x * .9) + 5 * math.sin(x * .37))):
            y = round(peaks[x]) + i
            if y < 180:
                px[x, y] = (232, 240, 246) if peaks[x] < peaks[x - 1] else (164, 188, 214)
    d = ImageDraw.Draw(img)
    for x in range(-4, W + 8, 9):
        pine(d, x + rnd.randrange(-3, 4), 176 + rnd.randrange(-3, 3), rnd.randrange(20, 40), ((62, 94, 124), (84, 118, 144)), (206, 222, 234))
    fill_ridge(img, ridge(180, 9, .9, 5), (226, 236, 244), H, (182, 204, 226), 50)
    fill_ridge(img, ridge(214, 10, .8, 9), (240, 246, 250), H, (190, 210, 232), 60)
    glow(img, 164, 192, 74, (255, 190, 100), .5, .6)
    d = ImageDraw.Draw(img)
    d.rectangle((126, 160, 190, 200), fill=(112, 72, 62))  # cabin
    for y in range(163, 200, 4):
        d.line((126, y, 190, y), fill=(84, 52, 52))
    d.rectangle((174, 126, 183, 150), fill=(118, 98, 104))
    d.rectangle((172, 123, 185, 127), fill=(240, 246, 250))
    d.polygon((116, 164, 158, 128, 200, 164, 194, 166, 158, 137, 122, 166), fill=(240, 246, 250))
    d.polygon((124, 165, 158, 137, 192, 165), fill=(96, 60, 56))
    d.line((116, 165, 124, 165), fill=(176, 198, 222))
    d.line((192, 165, 200, 165), fill=(176, 198, 222))
    for x in (133, 169):
        d.rectangle((x, 172, x + 13, 185), fill=(60, 38, 42))
        d.rectangle((x + 1, 173, x + 12, 184), fill=(255, 214, 122))
        d.line((x + 6, 173, x + 6, 184), fill=(150, 92, 60))
        d.line((x + 1, 178, x + 12, 178), fill=(150, 92, 60))
        d.line((x - 1, 186, x + 14, 186), fill=(240, 246, 250))
    d.rectangle((151, 176, 164, 200), fill=(74, 44, 46))
    d.rectangle((153, 178, 162, 200), fill=(150, 78, 60))
    d.ellipse((153, 151, 163, 161), fill=(255, 214, 122), outline=(60, 38, 42))
    for i in range(34):  # smoke
        t = i / 34
        r = 2 + 6 * t
        x, y = 178 + 24 * t * t + 4 * math.sin(i * .5), 120 - 66 * t
        d.ellipse((x - r, y - r * .7, x + r, y + r * .7), fill=mix((214, 222, 234), img.getpixel((int(x), max(0, int(y)))), .35 + .6 * t))
    for i in range(12):  # footprints
        t = i / 11
        x, y = 158 + 46 * t * t + (2 if i % 2 else -2), 204 + 60 * t
        d.ellipse((x - 1 - t, y - .5, x + 1 + t, y + .5 + t), fill=(166, 190, 218))
    for x, base, h in ((22, 236, 104), (62, 222, 70), (98, 208, 44), (262, 210, 38), (300, 220, 56), (466, 246, 118)):
        pine(d, x, base, h, ((40, 70, 98), (62, 98, 122)), (238, 244, 250))
    for x, r in ((236, 7), (236, 5)):  # snowman
        d.ellipse((x - r, 222 - r * 2 + (0 if r == 7 else -7), x + r, 222 + (0 if r == 7 else -12)), fill=(250, 252, 254), outline=(180, 202, 224))
    d.point(((234, 203), (238, 203)), fill=(30, 36, 60))
    d.line((236, 205, 240, 205), fill=(238, 140, 60))
    d.line((231, 210, 241, 210), fill=(204, 70, 78), width=2)
    for _ in range(190):
        x, y = rnd.randrange(W), rnd.randrange(H)
        d.point((x, y), fill=(250, 252, 255))
        if rnd.random() < .2:
            d.point((x + 1, y), fill=(250, 252, 255))
    return img


def autumn_path():
    """Misty hills, a big tree losing its leaves, and a bench."""
    img = sky(((0, (222, 156, 112)), (.5, (244, 200, 146)), (1, (252, 232, 190))), 14, 0, 170)
    glow(img, 300, 88, 110, (255, 244, 200), .8)
    d = ImageDraw.Draw(img)
    d.ellipse((288, 76, 312, 100), fill=(255, 250, 226))
    for base, h, rough, seed, c, f in ((112, 20, 1.3, 3, (214, 150, 122), (246, 208, 164)), (136, 17, 1.6, 8, (188, 112, 90), (236, 178, 130)),
                                       (158, 13, 1.4, 15, (156, 82, 66), (220, 140, 92))):
        line = ridge(base, h, rough, seed)
        fill_ridge(img, line, c, H, f, 34)
        d = ImageDraw.Draw(img)
        for _ in range(90 if base > 130 else 0):
            x = rnd.randrange(W)
            r = rnd.uniform(2, 5) * (base / 136)
            y = line[x] + rnd.uniform(0, 14)
            t = rnd.choice(((196, 90, 54), (222, 130, 62), (150, 66, 58), (234, 170, 86)))
            d.ellipse((x - r, y - r * 1.3, x + r, y + r), fill=mix(t, c, .35))
    ground = ridge(192, 6, .8, 6)
    fill_ridge(img, ground, (206, 126, 62), H, (134, 68, 52), 84)
    d = ImageDraw.Draw(img)
    for y in range(188, H):  # path
        t = (y - 188) / (H - 188)
        cx = 232 + 34 * math.sin(t * 3.4) + 26 * t
        w = 3 + 40 * t ** 1.25
        if y > ground[int(min(W - 1, cx))]:
            d.line((cx - w, y, cx + w, y), fill=mix((246, 208, 152), (208, 146, 104), t))
            d.point((cx - w, y), fill=(160, 88, 62))
            d.point((cx + w, y), fill=(160, 88, 62))
    bark, lit = (74, 42, 48), (128, 74, 62)
    for i in range(110):  # trunk
        t = i / 109
        w = 11 * (1 - t) ** 1.5 + 5
        x = 92 + 5 * math.sin(t * 3)
        d.line((x - w, 226 - i, x + w, 226 - i), fill=bark)
        d.line((x + w * .45, 226 - i, x + w, 226 - i), fill=lit)
    for x0, y0, x1, y1, w in ((93, 140, 46, 92, 5), (95, 136, 146, 86, 5), (94, 124, 92, 62, 5), (62, 108, 24, 102, 3), (128, 104, 170, 98, 3)):
        d.line((x0, y0, x1, y1), fill=bark, width=w)
    leaves = ((132, 48, 50), (176, 66, 48), (214, 98, 50), (238, 146, 66), (250, 194, 100))
    for x, y, r in ((40, 88, 30), (88, 52, 36), (142, 76, 30), (18, 58, 28), (62, 30, 32), (122, 34, 30), (164, 100, 20), (22, 112, 18), (0, 26, 26)):
        blob(d, x, y, r, leaves, .95)
    for _ in range(520):  # fallen leaves, thicker under the tree
        x = int(min(W - 1, max(0, rnd.choice((rnd.gauss(92, 60), rnd.uniform(0, W))))))
        y = rnd.uniform(ground[x] + 4, H)
        d.line((x, y, x + rnd.choice((0, 1)), y), fill=rnd.choice(leaves[1:]))
    for _ in range(46):  # and falling
        x, y = rnd.uniform(20, 330), rnd.uniform(70, 220)
        d.line((x, y, x + 1, y + rnd.choice((-1, 0, 1))), fill=rnd.choice(leaves[1:4]))
    for y in (199, 204, 210):  # bench
        d.rectangle((146, y, 188, y + 2), fill=(112, 62, 52))
        d.line((146, y, 188, y), fill=(196, 122, 82))
    for x in (150, 183):
        d.rectangle((x, 198, x + 2, 220), fill=(58, 34, 44))
    d.ellipse((166, 201, 175, 210), fill=(62, 44, 56))  # cat
    d.ellipse((171, 195, 178, 202), fill=(62, 44, 56))
    d.polygon((171, 197, 172, 192, 174, 196), fill=(62, 44, 56))
    d.polygon((175, 196, 178, 192, 178, 198), fill=(62, 44, 56))
    d.line((166, 208, 160, 212), fill=(62, 44, 56), width=2)
    return img


def rainy_town():
    """Rooftops on a rainy night, with a plant and a hot drink on the window sill."""
    img = sky(((0, (30, 28, 58)), (.6, (66, 52, 98)), (1, (128, 80, 122))), 14, 0, 190)
    d = ImageDraw.Draw(img)
    windows = ((255, 208, 120), (255, 172, 104), (248, 226, 166), (120, 200, 204))
    for depth, (base, low, high, c) in enumerate(((190, 60, 118, (62, 52, 98)), (196, 44, 92, (46, 40, 80)), (214, 30, 74, (32, 30, 62)))):
        x = -6
        while x < W:
            w, h = rnd.randrange(24, 48) + depth * 6, rnd.randrange(low, high)
            top = base - h
            d.rectangle((x, top, x + w, H), fill=c)
            edge = mix(c, (200, 130, 170), .3)
            if rnd.random() < .5:  # gabled roof
                d.polygon((x - 2, top, x + w / 2, top - 11 - depth * 2, x + w + 2, top), fill=mix(c, (90, 50, 90), .4))
                d.line((x - 2, top, x + w / 2, top - 11 - depth * 2), fill=edge)
                d.line((x + w / 2, top - 11 - depth * 2, x + w + 2, top), fill=edge)
            else:
                d.line((x, top, x + w, top), fill=edge)
                if rnd.random() < .6:
                    a = x + rnd.randrange(6, w - 5)
                    d.line((a, top - 9, a, top), fill=edge)
                    d.line((a - 3, top - 7, a + 3, top - 7), fill=edge)
            size = 2 + depth
            for wy in range(top + 6, base + 20, 7 + depth * 3):
                for wx in range(x + 4, x + w - size - 1, 6 + depth * 3):
                    on = rnd.random() < .3
                    light = mix(rnd.choice(windows), c, .45 - .2 * depth) if on else mix(c, (14, 14, 36), .35)
                    d.rectangle((wx, wy, wx + size - 1, wy + size), fill=light)
            x += w + rnd.randrange(0, 5)
        if depth < 2:
            mist = Image.new("L", (W, H))
            md = ImageDraw.Draw(mist)
            for y in range(110, H):
                md.line((0, y, W, y), fill=min(90, (y - 110)))
            img.paste((128, 80, 122), mask=mist)
            d = ImageDraw.Draw(img)
    for x, y, c in ((60, 170, (255, 150, 90)), (206, 178, (255, 196, 110)), (300, 172, (110, 200, 210)), (140, 150, (240, 110, 140))):
        glow(img, x, y, 30, c, .5)
    d = ImageDraw.Draw(img)
    for _ in range(420):
        x, y, n = rnd.randrange(W + 20), rnd.randrange(-6, 214), rnd.randrange(3, 9)
        base = img.getpixel((min(W - 1, max(0, x)), max(0, y)))
        d.line((x, y, x - n / 3, y + n), fill=mix(base, (190, 196, 236), .34))
    for _ in range(80):  # drops on the glass
        x, y, r = rnd.randrange(W), rnd.randrange(210), rnd.choice((1, 1, 2))
        base = img.getpixel((x, y))
        d.ellipse((x - r, y - r, x + r, y + r), fill=mix(base, (214, 216, 246), .3))
        d.point((x - r + 1, y - r + 1), fill=mix(base, (255, 255, 255), .75))
        if rnd.random() < .3:
            d.line((x, y - rnd.randrange(8, 26), x, y - r), fill=mix(base, (214, 216, 246), .18))
    wood, light = (92, 54, 66), (148, 88, 84)
    d.rectangle((0, 222, W, H), fill=wood)  # sill
    d.rectangle((0, 218, W, 223), fill=light)
    d.line((0, 218, W, 218), fill=(206, 134, 104))
    for _ in range(60):
        x, y, n = rnd.randrange(W), rnd.randrange(227, H), rnd.randrange(10, 50)
        d.line((x, y, x + n, y), fill=mix(wood, (54, 32, 50), rnd.uniform(.2, .6)))
    for x in (0, 236, 474):  # window frame
        if x != 236:
            d.rectangle((x, 0, x + 6, 218), fill=wood)
            d.line((x + (6 if x == 0 else 0), 0, x + (6 if x == 0 else 0), 218), fill=light)
    glow(img, 132, 214, 74, (255, 176, 96), .5, .7)
    d = ImageDraw.Draw(img)
    d.rectangle((112, 214, 136, 238), fill=(236, 214, 190))  # mug
    d.rectangle((112, 214, 117, 238), fill=(196, 160, 156))
    d.rectangle((113, 215, 135, 217), fill=(96, 54, 50))
    d.arc((130, 218, 145, 232), -90, 90, fill=(236, 214, 190), width=3)
    d.rectangle((121, 224, 129, 226), fill=(222, 112, 108))
    d.rectangle((123, 226, 127, 229), fill=(222, 112, 108))
    d.point((125, 230), fill=(222, 112, 108))
    for s in (118, 126):
        for i in range(30):
            x = s + 3 * math.sin(i * .35 + s)
            d.point((x, 211 - i), fill=mix((244, 226, 230), img.getpixel((int(x), 211 - i)), .25 + i / 42))
            d.point((x + 1, 211 - i), fill=mix((244, 226, 230), img.getpixel((int(x) + 1, 211 - i)), .5 + i / 62))
    d.rectangle((150, 232, 192, 238), fill=(86, 122, 148))  # books
    d.rectangle((154, 226, 190, 231), fill=(206, 110, 104))
    d.rectangle((154, 229, 190, 229), fill=(240, 214, 190))
    d.rectangle((150, 235, 192, 235), fill=(226, 216, 206))
    d.polygon((36, 212, 72, 212, 67, 240, 41, 240), fill=(190, 98, 84))  # plant
    d.polygon((36, 212, 44, 212, 47, 240, 41, 240), fill=(142, 68, 76))
    d.rectangle((34, 208, 74, 213), fill=(214, 122, 96))
    for angle, size in ((-160, 34), (-135, 44), (-112, 50), (-90, 56), (-66, 50), (-42, 42), (-18, 34)):
        a = math.radians(angle)
        for i in range(size):
            t = i / size
            x, y = 54 + math.cos(a) * i * .9, 208 + math.sin(a) * i + 16 * t * t
            r = 4.2 * math.sin(math.pi * min(1, t * .85 + .12))
            d.line((x - r, y, x + r, y), fill=(54, 104, 96))
            d.line((x - r, y, x - r * .1, y), fill=(98, 156, 116))
            d.point((x, y), fill=(168, 204, 140))
    return img


SCENES = {f.__name__: f for f in (clearing, sunset_beach, night_camp, snow_cabin, autumn_path, rainy_town)}


def main():
    names = sys.argv[1:] or list(SCENES)
    unknown = set(names) - set(SCENES)
    if unknown:
        sys.exit(f"Unknown: {', '.join(sorted(unknown))}. Available: {', '.join(SCENES)}")
    folder = Path(__file__).resolve().parent.parent / "wallpapers"
    folder.mkdir(exist_ok=True)
    for name in names:
        rnd.seed(7)  # always the same drawing
        img = SCENES[name]()
        target = folder / f"{name.replace('_', '-')}.png"
        img.resize((W * 4, H * 4), Image.Resampling.NEAREST).save(target, optimize=True)
        print(target)


if __name__ == "__main__":
    main()
