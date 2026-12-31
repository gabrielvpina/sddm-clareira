#!/usr/bin/env python3
"""Read theme.conf and generate the background, colors and styles for the login (sddm/)
and the lock screen (lockscreen/).

test.sh and install.sh already call this file. The only dependency is Pillow.
"""
import configparser
import math
import re
import subprocess
import sys
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("Pillow is missing. On Arch/Manjaro: sudo pacman -S python-pillow")

ROOT = Path(__file__).resolve().parent
SCREEN = (1920, 1080)
MARGIN, LOCK_CARD = 140, 504  # distance from the right edge; width of the lock screen card
COLORS = {"ink": "auto", "paper": "auto", "accent": "auto", "focus": "auto",
          "warning": "#8A5A12", "error": "#B23A58"}


# ---------- colors (OKLCH: lightness, chroma, hue) ----------
def rgb_lch(rgb):
    r, g, b = [(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (v / 255 for v in rgb)]
    l = (.4122214708 * r + .5363325363 * g + .0514459929 * b) ** (1 / 3)
    m = (.2119034982 * r + .6806995451 * g + .1073969566 * b) ** (1 / 3)
    s = (.0883024619 * r + .2817188376 * g + .6299787005 * b) ** (1 / 3)
    L = .2104542553 * l + .7936177850 * m - .0040720468 * s
    A = 1.9779984951 * l - 2.4285922050 * m + .4505937099 * s
    B = .0259040371 * l + .7827717662 * m - .8086757660 * s
    return L, math.hypot(A, B), math.atan2(B, A)


def lch_hex(L, C, h):
    while True:  # lower the chroma until the color fits in sRGB
        a, b = C * math.cos(h), C * math.sin(h)
        l = (L + .3963377774 * a + .2158037573 * b) ** 3
        m = (L - .1055613458 * a - .0638541728 * b) ** 3
        s = (L - .0894841775 * a - 1.2914855480 * b) ** 3
        rgb = (4.0767416621 * l - 3.3077115913 * m + .2309699292 * s,
               -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s,
               -.0041960863 * l - .7034186147 * m + 1.7076147010 * s)
        if C <= 0 or all(-.0005 <= c <= 1.0005 for c in rgb):
            break
        C = max(0, C - .004)
    out = [(12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055) for c in (min(1, max(0, c)) for c in rgb)]
    return "#%02X%02X%02X" % tuple(round(c * 255) for c in out)


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def contrast(a, b):
    def lum(h):
        r, g, b = [(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (v / 255 for v in rgb(h))]
        return .2126 * r + .7152 * g + .0722 * b
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


def adjust(color, background, minimum, step):
    """Lighten or darken `color` until it has enough contrast with `background`."""
    L, C, h = rgb_lch(rgb(color))
    while contrast(color, background) < minimum and (L < 1 if step > 0 else L > 0):
        L = min(1, max(0, L + step))
        color = lch_hex(L, C, h)
    return color


def palette(img, chosen):
    """Pick the theme colors among the main colors of the wallpaper."""
    small = img.resize((160, 90)).quantize(24, dither=Image.Dither.NONE)
    pal = small.getpalette()
    total = 160 * 90
    groups = [(n / total, *rgb_lch(pal[i * 3:i * 3 + 3])) for n, i in small.getcolors()]

    _, _, dark_c, dark_h = min(groups, key=lambda g: g[1])
    _, _, light_c, light_h = max(groups, key=lambda g: g[1])

    def hue_distance(a, b):
        return abs(math.remainder(a - b, math.tau))

    def presence(g):  # how much of the wallpaper has a similar hue, weighted by chroma
        return sum(n * c for n, l, c, h in groups if hue_distance(h, g[3]) < .6 and .25 < l < .97)

    vivid = sorted(groups, key=lambda g: presence(g) * g[2] ** .5, reverse=True)
    _, _, main_c, main_h = vivid[0]                               # the most present vivid hue
    others = [g for g in vivid if g[2] > .03 and hue_distance(g[3], main_h) > .8]
    _, _, second_c, second_h = others[0] if others else vivid[0]  # the runner-up, a different hue

    def saturate(c, low, high):  # a black and white photo stays black and white
        return min(high, max(low, c)) if c > .02 else c

    p = {
        "ink": lch_hex(.33, min(dark_c, .045), dark_h),
        "paper": lch_hex(.94, min(light_c, .04), light_h),
        "accent": lch_hex(.55, saturate(main_c, .09, .13), main_h),
        "focus": lch_hex(.60, saturate(second_c, .08, .12), second_h),
    }
    chosen = {**COLORS, **chosen}
    for name in COLORS:
        value = chosen[name].strip()
        if value.lower() == "auto":
            if name not in p:
                p[name] = COLORS[name]
        elif re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            p[name] = value.upper()
        else:
            sys.exit(f"theme.conf: '{name} = {value}' should be auto or a hex value such as #4F7F42")

    dark_paper = rgb_lch(rgb(p["paper"]))[0] < .5                 # a dark paper pinned by hand
    step = .02 if dark_paper else -.02

    def is_auto(name):
        return chosen[name].strip().lower() == "auto"

    if is_auto("ink"):
        p["ink"] = adjust(p["ink"], p["paper"], 7, step)
    if is_auto("focus"):
        p["focus"] = adjust(p["focus"], p["paper"], 3, step)
    L, C, h = rgb_lch(rgb(p["paper"]))
    p["field"] = lch_hex(min(.99, L + .045), C * .4, h)
    p["light"] = lch_hex(.98, min(C, .03), h)
    if is_auto("accent"):
        p["accent"] = adjust(p["accent"], p["light"], 4.5, -.01)
    L, C, h = rgb_lch(rgb(p["accent"]))
    p["accent_dark"] = lch_hex(max(0, L - .07), C, h)
    p["soft"] = lch_hex(.40 if dark_paper else .87, min(C, .08), h)
    p["key"] = lch_hex(.45 if dark_paper else .80, min(C, .10), h)
    for name in ("warning", "error"):
        p[name] = adjust(p[name], p["paper"], 4.5, step)
    return p


# ---------- images ----------
def shade(color, factor):
    return tuple(min(255, round(c * factor)) for c in rgb(color))


def frame(target, border, fill, sunken=False):
    """9-slice frame with stepped corners: the same one PixelFrame.qml draws."""
    g = Image.new("RGBA", (12, 12))
    for y in range(12):
        for x in range(12):
            if x in (0, 11) and y in (0, 11):
                continue
            c = rgb(border) if x in (0, 11) or y in (0, 11) else rgb(fill)
            if 0 < x < 11 and y == 1:
                c = shade(fill, .85 if sunken else 1.12)
            if 0 < x < 11 and y == 10 and not sunken:
                c = shade(fill, .85)
            g.putpixel((x, y), (*c, 255))
    g.resize((48, 48), Image.Resampling.NEAREST).save(target)


def screen_width():
    try:
        s = subprocess.run(["xrandr", "--current"], capture_output=True, text=True, timeout=5).stdout
        return min(int(m) for m in re.findall(r"^\s+(\d+)x\d+\S*\s.*\*", s, re.M))
    except (OSError, ValueError, subprocess.SubprocessError):
        return SCREEN[0]


def read_config(path):
    conf = configparser.ConfigParser(interpolation=None)  # "%" is valid in file names
    try:
        if not conf.read(path, encoding="utf-8"):
            sys.exit(f"File not found: {path}")
        mode = conf.get("lockscreen", "mode", fallback="theme").strip()
        if mode not in ("theme", "sddm", "none"):
            sys.exit(f"theme.conf: mode should be theme, sddm or none (it is '{mode}')")
        return {
            "image": ROOT / Path(conf["wallpaper"]["image"]).expanduser(),
            "pixel": min(64, max(1, conf.getint("wallpaper", "pixel", fallback=4))),
            "color_count": min(256, max(2, conf.getint("wallpaper", "color_count", fallback=160))),
            "colors": {k: v for k, v in conf["colors"].items() if k in COLORS} if conf.has_section("colors") else {},
            "mode": mode,
        }
    except KeyError as e:
        sys.exit(f"theme.conf: missing {e}")
    except (ValueError, configparser.Error) as e:
        sys.exit(f"theme.conf: {e}")


def main():
    args = sys.argv[1:]
    conf = read_config(ROOT / "theme.conf")
    if args == ["--mode"]:  # used by install.sh
        print(conf["mode"])
        return
    try:
        with Image.open(conf["image"]) as original:
            img = ImageOps.exif_transpose(original).convert("RGB")
    except (OSError, Image.DecompressionBombError) as e:
        sys.exit(f"theme.conf: could not open the image: {e}")
    img = ImageOps.fit(img, SCREEN, Image.Resampling.LANCZOS)
    p = palette(img, conf["colors"])

    pixel, background = conf["pixel"], img
    if pixel > 1:
        background = img.resize((math.ceil(SCREEN[0] / pixel), math.ceil(SCREEN[1] / pixel)), Image.Resampling.BOX)
        # this method keeps small colorful details, such as a lone flower
        background = background.quantize(conf["color_count"], Image.Quantize.MAXCOVERAGE, kmeans=1, dither=Image.Dither.NONE)
        background = background.resize((background.width * pixel, background.height * pixel), Image.Resampling.NEAREST)
        background = background.crop((0, 0, *SCREEN))
    for d in ("sddm/backgrounds", "sddm/configs", "lockscreen"):
        (ROOT / d).mkdir(parents=True, exist_ok=True)
    background.save(ROOT / "sddm/backgrounds/background.png")
    background.save(ROOT / "lockscreen/background.png")

    d = ROOT / "lockscreen"
    frame(d / "card.png", p["ink"], p["paper"])
    frame(d / "field.png", p["ink"], p["field"], True)
    frame(d / "field-focus.png", p["focus"], p["field"], True)
    frame(d / "button.png", p["ink"], p["paper"])
    frame(d / "button-active.png", p["ink"], p["soft"])
    frame(d / "submit.png", p["ink"], p["accent"])
    frame(d / "submit-active.png", p["ink"], p["accent_dark"])

    values = {**p, "margin": MARGIN, "push": max(0, screen_width() - LOCK_CARD - 2 * MARGIN)}
    for template, target in (("sddm.conf", "sddm/configs/clareira.conf"), ("lockscreen.css", "lockscreen/lockscreen.css")):
        text = (ROOT / "templates" / template).read_text(encoding="utf-8")
        text = re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m[1]]), text)
        (ROOT / target).write_text(text, encoding="utf-8")

    print(f"Background: {conf['image'].name} (pixel {pixel})\nColors:")
    for name in ("ink", "paper", "accent", "focus", "soft", "warning", "error"):
        r, g, b = rgb(p[name])
        print(f"  \033[48;2;{r};{g};{b}m     \033[0m {name:8} {p[name]}")


if __name__ == "__main__":
    main()
