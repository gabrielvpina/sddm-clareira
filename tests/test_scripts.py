"""install.sh, restore.sh, sddm_conf.py and clareira-lock, run in temporary folders with fake system commands."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from support import copy_project

LOG = 'echo "${0##*/} $*" >> "$LOG"\n'
FAKES = {
    "sddm-greeter-qt6": "", "xfce4-screensaver": "", "fc-cache": "", "notify-send": LOG, "xrandr": "", "sleep": "",
    "loginctl": LOG + '[ "$1" = show-session ] && echo "${LOCKED_HINT:-no}"\nexit 0\n',
    "busctl": LOG + (
        'for svc in ${LOCKER:-none}; do\n'
        '  case "$*" in *"$svc.ScreenSaver GetActive") echo "b true"; exit 0;; esac\n'
        'done\n'
        'case "$*" in *GetActive) exit 1;; esac\n'
    ),
    "gsettings": 'echo "${LOCK_ENABLED:-true}"\n',
    "xfconf-query": LOG + 'case "$*" in *" -s "*|*" -r") ;; *lock/enabled) echo "${LOCK_ENABLED:-}";; *) echo "${OLD_LOCK:-}";; esac\n',
}
ORIGINAL = """[Theme]
Current=breeze

[General]
GreeterEnvironment=FOO=1,QT_IM_MODULE=ibus

[Users]
HideUsers=joe
"""


@unittest.skipIf(os.getuid() == 0, "the scripts refuse to run as root")
class Scripts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.project = copy_project(tmp.name)
        self.home, self.themes, fakes = self.dir / "home", self.dir / "themes", self.dir / "bin"
        self.conf, self.log = self.dir / "sddm.conf", self.dir / "log"
        self.gtk = self.home / ".config/gtk-3.0/gtk.css"
        for d in (self.gtk.parent, self.themes, fakes):
            d.mkdir(parents=True)
        for name, body in FAKES.items():
            (fakes / name).write_text("#!/bin/bash\n" + body)
            (fakes / name).chmod(0o755)
        self.log.touch()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("XDG_")}
        self.env.update(HOME=str(self.home), LOG=str(self.log),
                        PATH=f"{fakes}:{os.environ['PATH']}", XDG_CURRENT_DESKTOP="XFCE", XDG_SESSION_ID="2")

    def run_script(self, script, *args, ok=True, **env):
        cmd = ["bash", script, *args]
        if script in ("install.sh", "restore.sh"):
            cmd += ["--themes", str(self.themes), "--conf", str(self.conf), "--no-sudo"]
        r = subprocess.run(cmd, cwd=self.project, env={**self.env, **env}, capture_output=True, text=True, timeout=60)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def use_sddm_mode(self):
        conf = self.project / "theme.conf"
        conf.write_text(conf.read_text().replace("mode = theme", "mode = sddm"))

    def test_install_twice_and_restore(self):
        self.conf.write_text(ORIGINAL)
        self.conf.chmod(0o600)
        self.gtk.write_text("/* keep clareira/lockscreen/ note */\nbutton {}\n")
        self.run_script("install.sh")
        self.assertEqual(self.conf.stat().st_mode & 0o777, 0o600)
        first = self.conf.read_text()
        (self.themes / "clareira/stale").touch()
        self.run_script("install.sh")
        self.assertEqual(self.conf.read_text(), first)
        self.assertFalse((self.themes / "clareira/stale").exists())
        self.assertIn("Current=clareira", first)
        self.assertIn(f"FOO=1,QML2_IMPORT_PATH={self.themes}/clareira/components/,QT_IM_MODULE=qtvirtualkeyboard", first)
        css = self.gtk.read_text()
        self.assertTrue(css.startswith("@import"))
        self.assertEqual(css.count("@import"), 1)
        self.assertIn("/* keep clareira/lockscreen/ note */", css)

        self.conf.write_text(first + "MaximumUid=2000\n")
        self.run_script("restore.sh")
        self.assertEqual(self.conf.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.conf.read_text(), ORIGINAL + "MaximumUid=2000\n")
        self.assertEqual(self.gtk.read_text(), "/* keep clareira/lockscreen/ note */\nbutton {}\n")
        self.assertEqual(list(self.themes.iterdir()), [])
        self.assertEqual([p for p in self.home.rglob("*") if p.is_file()], [self.gtk])

    def test_install_without_any_sddm_conf(self):
        self.run_script("install.sh")
        self.assertIn("[Theme]\nCurrent=clareira", self.conf.read_text())
        self.run_script("restore.sh")
        self.assertNotIn("clareira", self.conf.read_text())

    def test_theme_from_someone_else_is_not_replaced(self):
        other = self.themes / "clareira/file"
        other.parent.mkdir()
        other.touch()
        self.assertNotEqual(self.run_script("install.sh", "login", ok=False).returncode, 0)
        self.assertTrue(other.exists())
        self.assertFalse(self.conf.exists())

    def test_refuses_symlinks_in_theme_dir(self):
        (self.project / "sddm/evil_link").symlink_to("/etc/passwd")
        r = self.run_script("install.sh", "login", ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("symbolic links", r.stderr)

    def test_env_vars_cannot_override_sudo_or_paths(self):
        self.run_script("install.sh", "lock", SUDO="false", THEMES="/nope", CONF="/nope")
        self.assertTrue((self.home / ".local/share/clareira/lockscreen/lockscreen.css").is_file())

    def test_spaces_in_home_are_url_encoded_in_gtk_css(self):
        spaced = self.dir / "my home"
        (spaced / ".config/gtk-3.0").mkdir(parents=True)
        self.run_script("install.sh", "lock", HOME=str(spaced))
        css = (spaced / ".config/gtk-3.0/gtk.css").read_text()
        self.assertIn("my%20home", css)
        self.assertNotIn("my home", css)

    def test_linked_gtk_css_stays_a_link(self):
        real = self.home / "dotfiles.css"
        real.write_text("button {}\n")
        self.gtk.symlink_to(real)
        self.run_script("install.sh", "lock")
        self.assertIn("lockscreen.css", real.read_text())
        self.run_script("restore.sh", "lock")
        self.assertTrue(self.gtk.is_symlink())
        self.assertEqual(real.read_text(), "button {}\n")

    def test_lock_command_goes_back(self):
        self.use_sddm_mode()
        for old, expected in (("my-locker", "-s my-locker"), ("", "/general/LockCommand -r")):
            with self.subTest(old=old):
                self.run_script("install.sh", "lock", OLD_LOCK=old)
                self.assertIn("-s " + str(self.home / ".local/share/clareira/clareira-lock"), self.log.read_text())
                self.log.write_text("")
                self.run_script("restore.sh", "lock")
                self.assertIn(expected, self.log.read_text())

    def test_only_switches_to_sddm_when_really_locked(self):
        for env, switches in (
            ({"LOCKED_HINT": "yes"}, True),
            ({"LOCKER": "org.xfce"}, True),
            ({"LOCKER": "org.xfce", "LOCK_ENABLED": "false"}, False),
            # Disabled desktop locker MUST NOT bypass via org.freedesktop alias
            ({"LOCKER": "org.xfce org.freedesktop", "LOCK_ENABLED": "false"}, False),
            ({"LOCKER": "org.freedesktop", "LOCK_ENABLED": "false", "XDG_CURRENT_DESKTOP": "XFCE"}, False),
            ({"LOCKER": "org.gnome", "LOCK_ENABLED": "true"}, True),
            ({"LOCKER": "org.gnome", "LOCK_ENABLED": "false"}, False),
            ({"LOCKER": "org.gnome org.freedesktop", "LOCK_ENABLED": "false", "XDG_CURRENT_DESKTOP": "GNOME"}, False),
            ({"LOCKER": "org.mate"}, True),
            ({"LOCKER": "org.mate", "LOCK_ENABLED": "false"}, False),
            ({"LOCKER": "org.cinnamon", "LOCK_ENABLED": "false"}, False),
            ({}, False),
        ):
            with self.subTest(**env):
                self.log.write_text("")
                r = self.run_script("lockscreen/clareira-lock", ok=False, **env)
                self.assertEqual(r.returncode == 0, switches)
                self.assertEqual("SwitchToGreeter" in self.log.read_text(), switches)

    def test_sddm_conf_rejects_invalid_theme_path(self):
        r = subprocess.run(
            ["python3", "tools/sddm_conf.py", "enable", str(self.conf), "/tmp/bad,path"],
            cwd=self.project, capture_output=True, text=True, timeout=10,
        )
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
