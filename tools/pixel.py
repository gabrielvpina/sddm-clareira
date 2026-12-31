"""Pixel art toolbox used by make_wallpapers.py. Only needs Pillow.

The approach (flat color bands with a thin dithered seam, leaf cells on lit clumps, surfaces lit
by their slope) follows Codixel, and foliage(), limb(), voronoi() and the
noise functions are ported from its core/pixel.js:

    https://github.com/mankidev/codixel - MIT License - Copyright (c) 2026 mankidev

    Permission is hereby granted, free of charge, to any person obtaining a copy of this software
    and associated documentation files (the "Software"), to deal in the Software without
    restriction, including without limitation the rights to use, copy, modify, merge, publish,
    distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the
    Software is furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all copies or
    substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING
    BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
    NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,
    DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""
import math
from PIL import Image, ImageDraw

W, H = 480, 270


# ---------- numbers ----------
def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def smooth(v, a=0.0, b=1.0):
    v = clamp((v - a) / (b - a))
    return v * v * (3 - 2 * v)


def cell(a, b, s=0):
    """A fixed random number (0..1) for a cell of the plane."""
    h = (a * 374761393 + b * 668265263 + s * 2246822519) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return (h ^ (h >> 16)) / 4294967296


def noise(x, y, s=0):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = cell(ix, iy, s), cell(ix + 1, iy, s), cell(ix, iy + 1, s), cell(ix + 1, iy + 1, s)
    return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy


def fbm(x, y, octaves=3, s=0):
    v, amp, total = 0, .5, 0
    for i in range(octaves):
        v += noise(x, y, s + i * 17) * amp
        total += amp
        amp *= .5
        x, y = x * 2, y * 2
    return v / total


def ridged(x, y, octaves=4, s=0):
    """Like fbm, with sharp crests: mountains."""
    v, amp, total = 0, .5, 0
    for i in range(octaves):
        v += (1 - abs(2 * noise(x, y, s + i * 17) - 1)) ** 2 * amp
        total += amp
        amp *= .48
        x, y = x * 2.03, y * 2.03
    return v / total


def voronoi(x, y, s=0):
    """Nearest cell: (cell x, cell y, distance to the border)."""
    ix, iy = math.floor(x), math.floor(y)
    f1 = f2 = 9
    best = ix, iy
    for gy in (iy - 1, iy, iy + 1):
        for gx in (ix - 1, ix, ix + 1):
            d = math.hypot(x - gx - cell(gx, gy, s), y - gy - cell(gx, gy, s + 1))
            if d < f1:
                f1, f2, best = d, f1, (gx, gy)
            elif d < f2:
                f2 = d
    return (*best, f2 - f1)


# ---------- color ----------
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def pal(text):
    """"1b2b44 2e4a63" -> list of colors, dark to light."""
    return [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in text.split()]


def mix(a, b, t):
    t = clamp(t)
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def haze(colors, air, t):
    return [mix(c, air, t) for c in colors]


def level(v, n, x, y, strip=.3):
    """0..1 -> one of n flat bands. Only a strip around each seam is dithered."""
    return int(clamp(v * n + ((BAYER[y & 3][x & 3] + .5) / 16 - .5) * strip, 0, n - 1))


def pick(colors, v, x, y, strip=.3):
    return colors[level(v, len(colors), x, y, strip)]


def unit(*v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


# ---------- canvas ----------
class Canvas:
    """480x270 pixels; everything drawn outside is ignored."""

    def __init__(self, color=(0, 0, 0)):
        self.px = [[color] * W for _ in range(H)]

    def set(self, x, y, c):
        x, y = round(x), round(y)
        if 0 <= x < W and 0 <= y < H:
            self.px[y][x] = c

    def get(self, x, y):
        return self.px[min(H - 1, max(0, round(y)))][min(W - 1, max(0, round(x)))]

    def blend(self, x, y, c, a):
        x, y = round(x), round(y)
        if a > 0 and 0 <= x < W and 0 <= y < H:
            self.px[y][x] = mix(self.px[y][x], c, a)

    def field(self, value, colors, box=(0, 0, W, H), strip=.3):
        """value(x, y) -> 0..1, or None to leave the pixel alone."""
        for y in range(max(0, box[1]), min(H, box[3])):
            row = self.px[y]
            for x in range(max(0, box[0]), min(W, box[2])):
                v = value(x, y)
                if v is not None:
                    row[x] = pick(colors, v, x, y, strip)

    def veil(self, amount, color, box=(0, 0, W, H), steps=5, strip=.4):
        """See-through light, mist or shadow: amount(x, y) -> opacity, in a few steps."""
        for y in range(max(0, box[1]), min(H, box[3])):
            for x in range(max(0, box[0]), min(W, box[2])):
                a = amount(x, y)
                if a > 0:
                    k = level(a, steps + 1, x, y, strip)
                    if k:
                        self.px[y][x] = mix(self.px[y][x], color, k / steps * .999)

    def line(self, x0, y0, x1, y1, c):
        """One pixel wide, corner to corner."""
        n = max(1, round(max(abs(x1 - x0), abs(y1 - y0))))
        for i in range(n + 1):
            self.set(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(round(y0), round(y1) + 1):
            for x in range(round(x0), round(x1) + 1):
                self.set(x, y, c)

    def shape(self, points, paint):
        """Fill a polygon. paint: a color, or a function (x, y) -> color or None."""
        for x, y in polygon(points):
            c = paint(x, y) if callable(paint) else paint
            if c:
                self.px[y][x] = c

    def oval(self, cx, cy, rx, ry, paint):
        for y in range(math.floor(cy - ry), math.ceil(cy + ry) + 1):
            for x in range(math.floor(cx - rx), math.ceil(cx + rx) + 1):
                if ((x - cx) / (rx + .3)) ** 2 + ((y - cy) / (ry + .3)) ** 2 <= 1:
                    c = paint(x, y) if callable(paint) else paint
                    if c:
                        self.set(x, y, c)

    def sprite(self, x, y, rows, colors, mirror=False):
        """Text drawing. mirror: the rows are the left half and end in the middle column."""
        for j, row in enumerate(rows):
            row = row + row[-2::-1] if mirror else row
            for i, ch in enumerate(row):
                if ch in colors:
                    self.set(x + i, y + j, colors[ch])

    def image(self, limit=112):
        img = Image.new("RGB", (W, H))
        img.putdata([c for row in self.px for c in row])
        if len(img.getcolors(W * H)) > limit:
            img = img.quantize(limit, Image.Quantize.MAXCOVERAGE, kmeans=2, dither=Image.Dither.NONE).convert("RGB")
        return img


def polygon(points):
    mask = Image.new("1", (W, H))
    ImageDraw.Draw(mask).polygon([(round(x), round(y)) for x, y in points], fill=1)
    box = mask.getbbox()
    if not box:
        return []
    px = mask.load()
    return [(x, y) for y in range(box[1], box[3]) for x in range(box[0], box[2]) if px[x, y]]


# ---------- land ----------
def terrain(b, height, y_far, y_near, depth, color, x0=0, x1=W, step=1.0):
    """Land seen from the front: height(x, z) in pixels, z from 0 (near) to depth (far).

    color(x, y, h, sx, sz, t): sx and sz are the slopes to the right and away; t is 0 near, 1 far.
    """
    grid = [[height(x, z * step) for z in range(depth + 1)] for x in range(x0, x1 + 1)]
    for x in range(x0, x1):
        col, nxt, low = grid[x - x0], grid[x - x0 + 1], None
        for z in range(depth):
            t = z / depth
            y = round(y_near + (y_far - y_near) * t - col[z])
            if low is None:
                low = y
            for yy in range(y, low + (z == 0)):
                if 0 <= yy < H:
                    b.px[yy][x] = color(x, yy, col[z], nxt[z] - col[z], (col[z + 1] - col[z]) / step, t)
            low = min(low, y)


def stone(b, cx, cy, rx, ry, colors, light, seed=0, moss=None):
    """A faceted boulder with a flat base."""
    for y in range(math.floor(cy - ry) - 1, math.ceil(cy + ry * .45) + 1):
        for x in range(math.floor(cx - rx) - 1, math.ceil(cx + rx) + 2):
            wob = 1 + .22 * (noise(x * .22, y * .22, seed) - .5)
            nx, ny = (x - cx) / rx / wob, (y - cy) / ry / wob
            q = nx * nx + ny * ny
            if q > 1:
                continue
            vx, vy, edge = voronoi(x / max(3, rx * .42), y / max(2.5, ry * .5), seed + 3)
            tx, ty = cell(vx, vy, seed + 5) - .5, cell(vx, vy, seed + 6) - .5
            n = unit(nx + tx * .7, ny + ty * .7, math.sqrt(1 - q) + .25)
            v = .16 + .8 * max(0, sum(p * r for p, r in zip(n, light)))
            v -= .1 * (edge < .09) + .25 * smooth(ny, .05, .5)
            if moss and ny < -.15 + .5 * (noise(x * .3, y * .3, seed + 9) - .5):
                b.set(x, y, pick(moss, v + .05, x, y, .2))
            else:
                b.set(x, y, pick(colors, v, x, y, .2))


# ---------- plants ----------
def foliage(b, clumps, colors, light, leaf=2.2, edge=.7, seed=1, ambient=.2, gain=1.0, shadow=5, gaps=0.0, fade=.4):
    """Leaves on round clumps (x, y, radius, z): every leaf is a small cell with its own tilt."""
    top = {}
    for i, (cx, cy, r, z) in enumerate(clumps):
        for y in range(max(0, math.ceil(cy - r)), min(H - 1, math.floor(cy + r)) + 1):
            for x in range(max(0, math.ceil(cx - r)), min(W - 1, math.floor(cx + r)) + 1):
                d = r * r - (x - cx) ** 2 - (y - cy) ** 2
                if d > 0:
                    depth = z + math.sqrt(d)
                    if (x, y) not in top or top[x, y][0] < depth:
                        top[x, y] = depth, i
    if not top:
        return
    high = max(d for d, _ in top.values())
    flat = math.hypot(light[0], light[1]) or 1
    sx, sy = light[0] / flat * shadow, light[1] / flat * shadow
    for (x, y), (depth, i) in top.items():
        cx, cy, r, _ = clumps[i]
        nx, ny = (x - cx) / r, (y - cy) / r
        q = math.hypot(nx, ny)
        vx, vy, border = voronoi(x / leaf, y / leaf, seed)
        own = cell(vx, vy, seed + 9)
        if q > edge and own < (q - edge) * 3.2 or own < gaps and depth < high * .6:
            continue
        n = unit(nx + (cell(vx, vy, seed + 3) - .5) * .9, ny + (cell(vx, vy, seed + 4) - .5) * .9,
                 math.sqrt(max(0, 1 - q * q)) + .3)
        v = max(0, sum(p * l for p, l in zip(n, light)))
        blocker = top.get((round(x + sx), round(y + sy)))
        if blocker and blocker[0] > depth + 1:
            v *= .4
        v = (ambient + (1 - ambient) * v) * (1 - fade + fade * depth / high) * gain
        b.px[y][x] = pick(colors, v * (.75 if border < .1 else 1), x, y, .2)


def limb(b, x0, y0, x1, y1, w0, w1, colors, light, seed=5):
    """A round piece of wood, wide at one end, with bark along it."""
    length = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    for i in range(math.ceil(length * 2) + 1):
        t = i / math.ceil(length * 2)
        cx, cy, w = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w0 + (w1 - w0) * t
        k = -w
        while k <= w:
            x, y = round(cx - uy * k), round(cy + ux * k)
            side = (-uy * light[0] + ux * light[1]) * k / max(w, .5)
            grain = fbm(k * .7 + 40, (length * t) * .11, 2, seed) - .5
            b.set(x, y, pick(colors, .42 + side * .5 + grain * (.6 if w > 1.5 else .1), x, y, .15))
            k += .5


def conifer(b, x, base, height, colors, light, seed=0, width=.27, snow=None, bark=None, load=.45):
    """Spruce: drooping tiers with ragged tips, each one in the shadow of the tier above."""
    tiers = max(3, round(height / 6.5))
    top = base - height
    bare = max(2, height * .07)
    b.rect(x - (height > 40), base - bare - 3, x + (height > 40), base, (bark or colors)[0])
    if height > 40:
        b.line(x + (1 if light[0] > 0 else -1), base - bare, x + (1 if light[0] > 0 else -1), base, (bark or colors)[1])
    span = (height - bare) / tiers
    for i in range(tiers - 1, -1, -1):  # from the bottom, so the upper tiers cover the lower ones
        y0, y1 = top + span * (i - .55 if i else 0), top + span * (i + 1)
        half = height * width * ((i + 1) / tiers) ** .85
        for side in (-1, 1):
            reach = half * (.86 + .28 * cell(i, side, seed + 40))
            for k in range(round(reach) + 1):
                u = k / max(1, reach)
                roof = y0 + (y1 - y0) * u ** 1.15                       # upper edge of the bough
                tooth = cell(k // 2, i * 3 + side, seed + 41) * span * .5
                floor = y1 + span * .32 * u - tooth * (.4 + .6 * u) + .6  # droops towards the tip
                for y in range(round(roof), max(round(roof), round(floor)) + 1):
                    px, d = x + side * k, (y - roof) / max(1, floor - roof)
                    lit = .5 + .5 * side * u * (1 if light[0] > 0 else -1)
                    v = .12 + .5 * lit + .34 * (1 - d) * (.5 + .5 * lit) - .22 * (1 - u) * (i > 0)
                    v += (cell(px // 2, y, seed + 42) - .5) * .22
                    c = pick(colors, v, round(px), y, .2)
                    if snow:
                        cover = load * (.75 + .5 * lit) * (.45 + .75 * smooth(u, .05, .5)) + (noise(px * .45, y * .5, seed + 43) - .5) * .5
                        if d < cover:
                            c = pick(snow, .25 + .75 * lit - .35 * d + .15 * u, round(px), y, .2)
                    b.set(px, y, c)
    b.set(x, top - 1, snow[-1] if snow else colors[len(colors) // 2])


def grass(b, r, count, spot, size, colors, light_side=1, density=None):
    """Blades that bend at the tip. spot() -> (x, y of the root); drawn from the farthest."""
    for x, y in sorted((spot() for _ in range(count)), key=lambda p: p[1]):
        if density and r.random() > density(x, y):
            continue
        h, lean, tone = r.uniform(*size), r.gauss(0, .3), r.uniform(-.12, .2)
        for k in range(round(h) + 1):
            u = k / h
            b.set(x + lean * h * u * u, y - k, pick(colors, .12 + .62 * u + tone + .1 * light_side * (lean > 0), round(x), round(y - k), .1))


# ---------- water ----------
def reflect(b, line, colors, keep=.6, fall=.006, squash=1.2, ripple=1.0, bottom=H, seed=61):
    """Mirror what is above line(x) on the water below it; the picture breaks up as it gets closer."""
    src = [row[:] for row in b.px]
    for x in range(W):
        y0 = line(x)
        for y in range(max(0, y0), bottom):
            d = y - y0
            wob = (fbm(x * .03, d * .55, 2, seed) - .5) * (1.5 + d * .16) * ripple
            sx = min(W - 1, max(0, round(x + wob)))
            sy = min(y0, line(sx)) - 1 - round(d * squash + (noise(x * .06, d * .4, seed + 5) - .5) * d * .12)
            water = pick(colors, d / (bottom - y0), x, y, .5)
            b.px[y][x] = mix(water, src[max(0, sy)][sx], round(max(0, keep - d * fall) * 12) / 12) if sy > -H else water


def swell(x, y, horizon, seed=0, long=1.0):
    """Ripples in perspective, -1..1: thin near the horizon, wide up close."""
    d = y - horizon + 5
    z = math.sqrt(d) * 5.6
    u = x / d ** .5 * .3 / long
    return (noise(u + noise(u * .5, z * .3, seed + 1) * .8, z, seed) + noise(u * 2.3, z * 1.7, seed + 2) * .5) / .75 - 1


# ---------- sky ----------
def cumulus(b, puffs, base, colors, light, air=None, fade=0.0, seed=1):
    """A pile of round puffs (x, y, radius) with a flat base, lit like a solid."""
    top = {}
    for cx, cy, r in puffs:
        for y in range(max(0, math.ceil(cy - r)), min(H - 1, math.floor(cy + r), math.ceil(base)) + 1):
            for x in range(max(0, math.ceil(cx - r)), min(W - 1, math.floor(cx + r)) + 1):
                nx, ny = (x - cx) / r, (y - cy) / r
                q = nx * nx + ny * ny + (fbm(x * .16, y * .2, 2, seed) - .5) * .5
                if q < 1 and y < base + 2.4 * (noise(x * .1, 1, seed) - .5):
                    z = r * math.sqrt(1 - max(0, q))
                    if (x, y) not in top or top[x, y][0] < z:
                        top[x, y] = z, nx, ny
    if not top:
        return
    left, right = min(x for x, _ in top), max(x for x, _ in top)
    crest = min(y for _, y in top)
    for (x, y), (z, nx, ny) in top.items():
        n = unit(nx, ny, math.sqrt(max(.05, 1 - nx * nx - ny * ny)))
        mass = light[0] * ((x - left) / max(1, right - left) - .5) - .5 * ((y - crest) / max(1, base - crest) - .5)  # the pile as a whole
        v = .3 + .34 * sum(p * l for p, l in zip(n, light)) + .5 * mass + .16 * (fbm(x * .07, y * .12, 2, seed + 3) - .5)
        c = pick(colors, v, x, y)
        b.px[y][x] = mix(b.px[y][x], mix(c, air, fade) if air else c, round(.95 * smooth(base - y, -2, 9) * 6) / 6)
