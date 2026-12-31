"""Show the real xfce4-screensaver password screen in a regular window, without locking anything.
Usage: show_lockscreen.py CONFIG_DIR DATA_DIR [screenshot.png]   Close: Esc or the Cancel button"""
import os
import re
import subprocess
import sys
from pathlib import Path

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("GdkX11", "3.0")
from gi.repository import GLib, GdkX11, Gtk  # noqa: E402,F401

DIALOGS = ("/usr/lib/xfce4-screensaver-dialog", "/usr/libexec/xfce4-screensaver-dialog")


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    config_dir, data_dir = sys.argv[1:3]
    screenshot = str(Path(sys.argv[3]).resolve()) if len(sys.argv) == 4 else None
    dialog = next((p for p in DIALOGS if os.path.exists(p)), None)
    if not dialog:
        sys.exit("xfce4-screensaver not found.")

    window, socket = Gtk.Window(), Gtk.Socket()
    window.set_decorated(False)
    if screenshot:
        window.set_accept_focus(False)
        window.set_keep_below(True)
    window.fullscreen()
    window.add(socket)
    window.show_all()

    screen = window.get_display().get_monitor(0).get_geometry()
    process = subprocess.Popen(
        [dialog, "--monitor=0", f"--height={screen.height}", f"--width={screen.width}"],
        stdout=subprocess.PIPE, text=True,
        env=dict(os.environ, XDG_CONFIG_HOME=config_dir, XDG_DATA_HOME=data_dir),
    )

    def on_output(stream, _condition):
        line = stream.readline()
        found = re.search(r"WINDOW ID=\s*(\d+)", line)
        if found:
            socket.add_id(int(found[1]))
        if not line:
            Gtk.main_quit()
        return bool(line)

    def take_screenshot():
        try:
            subprocess.run(["import", "-window", str(window.get_window().get_xid()), screenshot], check=True)
        except (OSError, subprocess.SubprocessError) as e:
            print(f"Screenshot failed: {e}", file=sys.stderr)
        process.terminate()
        return False

    GLib.io_add_watch(process.stdout, GLib.IO_IN | GLib.IO_HUP, on_output)
    window.connect("destroy", Gtk.main_quit)
    if screenshot:
        GLib.timeout_add(2000, take_screenshot)
    try:
        Gtk.main()
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


if __name__ == "__main__":
    main()
