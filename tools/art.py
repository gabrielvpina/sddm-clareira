"""Draw the 12x12 pixel icons and the 16x16 default avatar (each # is one pixel).
Run this script only after changing a drawing.
"""
from pathlib import Path
from PIL import Image

ICONS_DIR = Path(__file__).resolve().parent.parent / "sddm/icons"

SHIFT_OUTLINE = (
    "............ .....##..... ....#..#.... ...#....#... ..#......#.. .#........#. "
    ".###....###. ...#....#... ...#....#... ...#....#... ...######... ............"
)
SHIFT_SOLID = (
    "............ .....##..... ....####.... ...######... ..########.. .##########. "
    ".##########. ...######... ...######... ...######... ...######... ............"
)

ICONS = {
    "arrow-right":       "............ ............ ......#..... ......##.... ......###... .##########. .##########. ......###... ......##.... ......#..... ............ ............",
    "password":          "............ ....####.... ...##..##... ...#....#... ...#....#... ..########.. ..########.. ..###..###.. ..###..###.. ..########.. ..########.. ............",
    "power":             "............ .....##..... ..#..##..#.. .##..##..##. .#...##...#. ##...##...## ##........## ##........## .#........#. .##......##. ..########.. ....####....",
    "power-reboot":      "............ ...#####..#. ..##...##.#. .##.....###. .#.....####. .#.......... .#........#. .#........#. .##......##. ..##....##.. ...######... ............",
    "power-suspend":     "............ ....###..... ...###...... ..###....... ..###....... ..###....... ..###.....#. ..####...##. ...########. ....######.. ............ ............",
    "keyboard":          "............ ............ ############ #..........# #.#.#.##.#.# #..........# #.#.##.#.#.# #..........# #..######..# #..........# ############ ............",
    "language":          "............ ....####.... ..##.##.##.. ..#..##..#.. .#...##...#. .##########. .##########. .#...##...#. ..#..##..#.. ..##.##.##.. ....####.... ............",
    "enter":             "............ .....##..... .....##..... .....##..... .....##..... ..#..##..#.. ..##.##.##.. ...######... ....####.... .....##..... ............ ............",
    "user-default":      "............ ....####.... ...######... ...######... ...######... ....####.... ............ ..########.. .##########. .##########. .##########. ............",
    "enter-key":         "............ ..........#. ..........#. ...#......#. ..##......#. .##########. .##########. ..##........ ...#........ ............ ............ ............",
    "backspace":         "............ ............ ...######### ..#........# .#...#..#..# #.....##...# #.....##...# .#...#..#..# ..#........# ...######### ............ ............",
    "hidekeyboard":      "############ #..........# #.#.##.##.## #..........# #..######..# ############ ............ .##......##. ..##....##.. ...##..##... ....####.... .....##.....",
    "shift":             SHIFT_OUTLINE,
    "shift-upper":       SHIFT_SOLID,
    "shift-fill":        SHIFT_SOLID[:-26] + " ............ ...######...",
    "sessions/default":  "............ ############ #..........# #..........# #..........# #..........# #..........# ############ .....##..... ...######... ............ ............",
    "sessions/hyprland": ".....##..... .....##..... ....####.... ....####.... ...######... ..########.. ..########.. .####..####. .###....###. .###....###. ..###..###.. ....####....",
    "sessions/xfce":     "............ .#........#. ###......### ###......### .#..####..#. ...######... ..#.####.#.. ..########.. ..###..###.. ...######... ....####.... ............",
}

AVATAR_PALETTE = {
    "b": "#7fb7c4", "B": "#5a9db3", "k": "#243a47", "g": "#7db05a", "G": "#5b8c4a",
    "l": "#b2cb78", "w": "#fff9e3", "p": "#e58a9b", "c": "#f3ebcf", "d": "#358ca9",
}
AVATAR_GRID = """
bbbbbbbbbbbbbbbb
bbbbbbbbbbbbbbbb
bbbkkkbbbbkkkbbb
bbkgggkkkkgggkbb
bbkgwkgggggwkkbb
bbkgkkgggggkkkbb
bkgggggggggggGkb
bkggggggggggGGkb
bkgppkggggkppGkb
bkgppgkkkkgppGkb
bbkggccccccgGkbb
bkggcccccccccgkb
bkgGccccccccGgkb
dkkGgccccccgGkkd
dllkkkkkkkkkklld
ddllllllllllllgd
""".split()


def main():
    sessions_dir = ICONS_DIR / "sessions"
    sessions_dir.mkdir(parents=True, exist_ok=True)
    for old in sessions_dir.glob("*.svg"):
        old.unlink()

    for name, raw in ICONS.items():
        grid = [row.ljust(12, ".") for row in raw.split()]
        assert len(grid) == 12 and all(len(row) == 12 for row in grid), (name, len(grid))
        rects = "".join(
            f'<rect x="{x}" y="{y}" width="1" height="1"/>'
            for y, row in enumerate(grid) for x, ch in enumerate(row) if ch == "#"
        )
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
            f'viewBox="0 0 12 12" fill="#fff" shape-rendering="crispEdges">{rects}</svg>\n'
        )
        (ICONS_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")

    avatar = Image.new("RGB", (16, 16))
    for y, row in enumerate(AVATAR_GRID):
        for x, ch in enumerate(row):
            avatar.putpixel((x, y), tuple(bytes.fromhex(AVATAR_PALETTE[ch][1:])))
    avatar.save(ICONS_DIR / "avatar-default.png")


if __name__ == "__main__":
    main()
