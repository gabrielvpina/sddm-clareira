# Clareira

A retro pixel art theme for the **login screen (SDDM)** and the **lock screen**.
You choose a wallpaper; the theme pixelates it and picks its colors from it.

![Login](preview/login.png)

## Usage

```bash
./test.sh         # preview the login without installing (quit: Alt+F4)
./test.sh lock    # preview the XFCE lock screen (quit: Esc)
./install.sh      # install login and lock screen (run it without sudo)
./restore.sh      # undo everything
```

`install.sh` and `restore.sh` accept `login` or `lock` to touch only one part.

## Wallpapers

Six original scenes are included; the theme takes its colors from each one:

![The login with each wallpaper](preview/wallpapers.png)

`clearing` (default), `sunset-beach`, `night-camp`, `snow-cabin`, `autumn-path` and `rainy-town`.
They are drawn by `tools/make_wallpapers.py` and are covered by the same license as the theme.
The drawing tools in `tools/pixel.py` include code ported from [Codixel](https://github.com/mankidev/codixel) (MIT).

## Changing the wallpaper and colors

It all lives in **`theme.conf`**:

1. Pick one with `image = wallpapers/night-camp.png`, or point `image` to a picture of yours.
2. Leave the colors on `auto`, or pin the ones you want: `accent = #4F7F42`.
3. Run `./test.sh` to preview and `./install.sh` to apply.

Automatic colors are adjusted so that text stays readable. Colors you pin are used exactly as written, except `warning` and `error`, which are always adjusted.

## Lock screen

SDDM is a login screen, not a screen locker: on its own it does not protect your session.
That is why there are two modes, chosen with `mode` in `theme.conf`:

| mode | what it does | where it works |
|---|---|---|
| `theme` | dresses the `xfce4-screensaver` password screen | XFCE |
| `sddm` | locks with the desktop's own locker and shows SDDM on top | desktops whose locker responds to `loginctl lock-session` |

The `sddm` mode is **experimental**: try it first with `./test.sh lock-sddm`. It applies to the lock
command or shortcut; locking on idle or suspend still shows the desktop's own screen. If the
switch fails, Ctrl+Alt+F2 (or F1, F3...) goes back to the session, which will ask for your password.

## Folders

```
theme.conf     what you edit
wallpapers/    your images
generate.py    reads theme.conf and generates the background, colors and styles
templates/     style templates: sizes, positions and text
sddm/          the login theme (QML)
lockscreen/    the lock screen
tools/         helpers: wallpapers, icons, font, sddm.conf editing
tests/         automated tests
```

`sddm/backgrounds/`, `sddm/configs/` and almost everything in `lockscreen/` are **generated**: edit `theme.conf` or `templates/` instead.
The icons are text drawings inside `tools/art.py`.

## Requirements & Installation

Clareira requires **SDDM with Qt 6** (`sddm-greeter-qt6`), Qt 6 Quick/SVG/VirtualKeyboard, Python 3, and Pillow.

| Category | What it is for |
|---|---|
| **Required** | Login screen (`sddm-greeter-qt6`, Qt 6 Quick/Controls/Layouts, Qt 6 SVG, Qt 6 VirtualKeyboard) and theme generator (`python3`, Pillow) |
| **Optional — XFCE lock screen** | `xfce4-screensaver` (for `mode = theme`) and `xrandr` (aligns the lock card to your screen width; falls back to 1920px if missing or on Wayland) |
| **Optional — lock preview** | PyGObject + GTK 3 bindings (for `./test.sh lock`, X11 only) and ImageMagick (`import`, only if saving a lock screen screenshot) |
| **Optional — `mode = sddm`** | `notify-send` (`libnotify`) to show an alert if no screen locker responds |
| **Optional — tests** | `shellcheck` to lint the shell scripts in `./tests/run.sh` |

### Arch / Manjaro

```bash
# Required
sudo pacman -S --needed sddm qt6-declarative qt6-svg qt6-virtualkeyboard python-pillow

# Optional (lock screen, preview, notifications, lint)
sudo pacman -S --needed xfce4-screensaver xorg-xrandr python-gobject gtk3 libnotify imagemagick shellcheck
```

### Debian 13+ / Ubuntu 24.10+

> Older releases (such as Debian 12 and Ubuntu 24.04) ship SDDM built with Qt 5 and do not include `sddm-greeter-qt6`.

```bash
# Required
sudo apt update
sudo apt install sddm qml6-module-qtquick-controls qml6-module-qtquick-layouts \
  qt6-svg-plugins qt6-virtualkeyboard-plugin qml6-module-qtquick-virtualkeyboard python3-pil

# Optional (lock screen, preview, notifications, lint)
sudo apt install xfce4-screensaver x11-xserver-utils python3-gi gir1.2-gtk-3.0 \
  libnotify-bin imagemagick shellcheck
```

### Fedora

```bash
# Required
sudo dnf install sddm qt6-qtdeclarative qt6-qtsvg qt6-qtvirtualkeyboard python3-pillow

# Optional (lock screen, preview, notifications, lint)
sudo dnf install xfce4-screensaver xrandr python3-gobject gtk3 libnotify ImageMagick ShellCheck
```

### openSUSE Tumbleweed

```bash
# Required
sudo zypper install sddm-qt6 qt6-declarative qt6-svg qt6-virtualkeyboard python3-Pillow

# Optional (lock screen, preview, notifications, lint)
sudo zypper install xfce4-screensaver xrandr python3-gobject gtk3 libnotify-tools ImageMagick ShellCheck
```

### Installing the theme

```bash
git clone https://github.com/gabrielvpina/sddm-clareira.git
cd sddm-clareira
./test.sh          # preview first (optional)
./install.sh       # run without sudo; asks for password only for the system part
```

If SDDM is not yet your active display manager, enable it with `sudo systemctl enable --force sddm`.

What `./install.sh` modifies (and `./restore.sh` reverts):
- **System:** `/usr/share/sddm/themes/clareira` and `/etc/sddm.conf` (backup saved at `/etc/sddm.conf.before-clareira`).
- **User:** `~/.config/gtk-3.0/gtk.css` (prepends one `@import`, preserving symlinks), `~/.local/share/clareira/`, `~/.local/share/fonts/GladePix.ttf`, and XFCE's `/general/LockCommand` when `mode = sddm`.

## Tests

```bash
./tests/run.sh           # run every check; installs nothing and shows nothing on screen
./tests/screenshots.py   # redo the images in preview/
```

The login tests need `sddm-greeter-qt6` and the script lint needs `shellcheck`; without them, those parts are skipped.

## If the login screen does not show up

Press Ctrl+Alt+F3, log in, run `./restore.sh login` and then `sudo systemctl restart sddm`.

## Credits and license

GPL-3.0. The login part is derived from [SilentSDDM](https://github.com/uiriansan/SilentSDDM) by uiriansan (GPL-3.0-or-later).
The virtual keyboard style comes from Qt and is GPL-3.0-only.
Font: Glade Pix, a modified version of [Jersey 10](https://github.com/scfried/soft-type-jersey) (OFL, see `sddm/fonts/OFL.txt`).
