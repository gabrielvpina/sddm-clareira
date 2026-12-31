"""theme.conf -> background, colors and styles."""
import re
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from support import CONF, ROOT, copy_project, generate

sys.path.insert(0, str(ROOT))
import generate as g  # noqa: E402


def gradient(top, bottom):
    img = Image.new("RGB", (160, 90))
    for y in range(90):
        img.paste(tuple(round(a + (b - a) * y / 89) for a, b in zip(top, bottom)), (0, y, 160, y + 1))
    return img


class Palette(unittest.TestCase):
    def test_text_is_readable_on_any_wallpaper(self):
        images = {}
        for path in (ROOT / "wallpapers").glob("*.png"):
            with Image.open(path) as img:
                images[path.stem] = img.convert("RGB")
        images |= {
            "grey": images["clearing"].convert("L").convert("RGB"),
            "night": gradient((11, 14, 26), (58, 31, 92)), "bright": gradient((255, 255, 255), (207, 232, 245)),
            "sunset": gradient((255, 207, 107), (122, 31, 43)), "black": gradient((0, 0, 0), (0, 0, 0)),
            "white": gradient((255, 255, 255), (255, 255, 255)),
        }
        pairs = (("ink", "paper"), ("ink", "field"), ("ink", "soft"), ("light", "accent"),
                 ("light", "accent_dark"), ("warning", "paper"), ("error", "paper"))
        for name, img in images.items():
            p = g.palette(img, {})
            for text, background in pairs:
                with self.subTest(wallpaper=name, text=text, background=background):
                    self.assertGreaterEqual(g.contrast(p[text], p[background]), 4.5)
            with self.subTest(wallpaper=name, text="focus"):
                self.assertGreaterEqual(g.contrast(p["focus"], p["paper"]), 3)

    def test_pinned_colors_are_kept(self):
        p = g.palette(gradient((0, 0, 0), (90, 90, 200)), {"accent": "#4f7f42", "ink": "#243A47"})
        self.assertEqual((p["accent"], p["ink"]), ("#4F7F42", "#243A47"))

    def test_extreme_warning_and_error_colors_are_adjusted(self):
        img = gradient((0, 0, 0), (255, 255, 255))
        for paper, pinned in (("#000000", "#000000"), ("#FFFFFF", "#FFFFFF")):
            p = g.palette(img, {"paper": paper, "warning": pinned, "error": pinned})
            self.assertGreaterEqual(g.contrast(p["warning"], p["paper"]), 4.5)
            self.assertGreaterEqual(g.contrast(p["error"], p["paper"]), 4.5)


class ThemeConf(unittest.TestCase):
    def run_with(self, conf, prepare=lambda project: None):
        with tempfile.TemporaryDirectory() as tmp:
            project = copy_project(tmp, conf)
            prepare(project)
            result = generate(project)
            self.assertNotIn("Traceback", result.stderr)
            return result

    def test_output_is_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = copy_project(tmp)
            for old in (project / "lockscreen").glob("*.png"):
                old.unlink()
            self.assertEqual(generate(project).returncode, 0)
            css = (project / "lockscreen/lockscreen.css").read_text()
            conf = (project / "sddm/configs/clareira.conf").read_text()
            self.assertNotIn("{{", css + conf)
            for name in re.findall(r'url\("([^"]+)"\)', css):
                self.assertTrue((project / "lockscreen" / name).is_file(), name)
            with Image.open(project / "sddm/backgrounds/background.png") as background:
                self.assertEqual(background.size, (1920, 1080))

    def test_small_colorful_details_survive(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = copy_project(tmp)
            self.assertEqual(generate(project).returncode, 0)
            with Image.open(project / "sddm/backgrounds/background.png") as img:
                r, green, b = img.convert("RGB").getpixel((1092, 508))  # the pink flower in the clearing
            self.assertGreater(min(r, b) - green, 20)

    def test_mistakes_are_explained(self):
        for old, new, expected in (
            ("mode = theme", "mode = x", "mode should be"),
            ("ink = auto", "ink = red", "ink = red"),
            ("pixel = 4", "pixel = big", "theme.conf"),
            ("wallpapers/clearing.png", "nope.png", "could not open the image"),
            ("wallpapers/clearing.png", "README.md", "could not open the image"),
            ("image = wallpapers/clearing.png\n", "", "missing"),
        ):
            with self.subTest(new or "no image"):
                result = self.run_with(CONF.replace(old, new))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(expected, result.stderr)

    def test_percent_sign_in_file_name(self):
        result = self.run_with(CONF.replace("wallpapers/clearing.png", "wallpapers/50% off.png"),
                               lambda p: (p / "wallpapers/clearing.png").rename(p / "wallpapers/50% off.png"))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_colors_use_the_default(self):
        self.assertEqual(self.run_with(CONF.replace("error = #B23A58\n", "")).returncode, 0)


class Placeholders(unittest.TestCase):
    def test_lock_css_only_touches_the_password_screen(self):
        css = re.sub(r"/\*.*?\*/", "", Path(ROOT / "templates/lockscreen.css").read_text(), flags=re.S)
        css = re.sub(r"\{\{\w+\}\}", "x", css)
        for rule in re.findall(r"([^{}]+)\{", css):
            for selector in rule.split(","):
                self.assertRegex(selector.strip(), r"^#(login_window|screen)\b")


if __name__ == "__main__":
    unittest.main()
