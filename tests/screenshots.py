#!/usr/bin/env python3
"""Redo the images in preview/, without personal data (name, photo)."""
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
from support import CONF, ROOT, copy_project, generate, has_greeter, replace_once, run_greeter

OUT = ROOT / "preview"
WALLPAPERS = ("clearing", "sunset-beach", "night-camp", "snow-cabin", "autumn-path", "rainy-town")


def capture(name, folder):
    """Login screen with one wallpaper; the first one also gets the clock and a message."""
    project = copy_project(folder, CONF.replace("clearing.png", f"{name}.png"))
    generate(project).check_returncode()
    components = project / "sddm/components"
    replace_once(components / "Avatar.qml", 'generic: source === ""', 'generic: true || source === ""')
    replace_once(components / "LoginScreen.qml", 'text: loginScreen.userRealName || loginScreen.userName || ""', 'text: "traveler"')
    steps = ["", f'shot("{folder}/welcome.png");', "", 'root.state = "loginState"; loginScreen.resetFocus();', "",
             f'shot("{folder}/login.png");', ""]
    if name == WALLPAPERS[0]:
        steps += ['loginScreen.login(); sddm.informationMessage("Your password has expired."); sddm.loginFailed();', "",
                  f'shot("{folder}/message.png");', ""]
    run_greeter(project, steps, interval=700)
    images = {}
    for path in Path(folder).glob("*.png"):
        with Image.open(path) as img:
            images[path.stem] = img.convert("RGB")
    return images


def main():
    if not has_greeter():
        sys.exit("sddm-greeter-qt6 is not installed.")
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(3) as pool:
        folders = [Path(tmp) / name for name in WALLPAPERS]
        for folder in folders:
            folder.mkdir()
        shots = list(pool.map(capture, WALLPAPERS, folders))
    for name, img in shots[0].items():
        img.save(OUT / f"{name}.png", optimize=True)
    gallery = Image.new("RGB", (2 * 960 + 12, 3 * 540 + 24), "white")
    for i, shot in enumerate(shots):
        gallery.paste(shot["login"].resize((960, 540), Image.Resampling.BOX), (i % 2 * 972, i // 2 * 552))
    gallery.save(OUT / "wallpapers.png", optimize=True)


if __name__ == "__main__":
    main()
