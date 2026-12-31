"""Edit sddm.conf, touching only the keys this theme needs. The result goes to stdout.

    sddm_conf.py enable CONF THEME_DIR    turn the theme on
    sddm_conf.py restore CONF BACKUP      put those keys back as they are in BACKUP
"""
import re
import sys
from pathlib import Path

KEYS = (("Theme", "Current"), ("General", "InputMethod"), ("General", "GreeterEnvironment"))


def read(path):
    p = Path(path)
    return p.read_text(encoding="utf-8").splitlines() if p.exists() else []


def _section_name(line):
    t = line.strip()
    m = re.match(r"^\[([^\]]+)\]\s*(?:[#;].*)?$", t)
    return m.group(1).strip() if m else None


def find_all(lines, section, key):
    """([matching line indices], end of the last matching section or None)."""
    current, end, matches = None, None, []
    for i, line in enumerate(lines):
        t = line.strip()
        sec = _section_name(line)
        if sec is not None:
            current = sec
            if current == section:
                end = i + 1
        elif current == section and t:
            end = i + 1
            if not t.startswith(("#", ";")) and "=" in t and t.split("=", 1)[0].strip() == key:
                matches.append(i)
    return matches, end


def get(lines, section, key):
    matches, _ = find_all(lines, section, key)
    return None if not matches else lines[matches[-1]].split("=", 1)[1].strip()


def put(lines, section, key, value):
    matches, end = find_all(lines, section, key)
    if value is None:
        for i in reversed(matches):
            del lines[i]
    elif matches:
        lines[matches[-1]] = f"{key}={value}"
        for i in reversed(matches[:-1]):
            del lines[i]
    elif end is not None:
        lines.insert(end, f"{key}={value}")
    else:
        lines.extend(([""] if lines else []) + [f"[{section}]", f"{key}={value}"])


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ("enable", "restore"):
        sys.exit(__doc__)
    action, conf, other = sys.argv[1:]
    lines = read(conf)
    if action == "enable":
        theme = other.rstrip("/")
        if any(c in theme for c in ("\n", "\r", ",")):
            sys.exit(f"Invalid theme path for sddm.conf: {theme!r}")
        env = (get(lines, "General", "GreeterEnvironment") or "").split(",")
        env = [v.strip() for v in env if v.strip() and v.split("=", 1)[0].strip() not in ("QML2_IMPORT_PATH", "QT_IM_MODULE")]
        env += [f"QML2_IMPORT_PATH={theme}/components/", "QT_IM_MODULE=qtvirtualkeyboard"]
        for (section, key), value in zip(KEYS, (Path(theme).name, "qtvirtualkeyboard", ",".join(env))):
            put(lines, section, key, value)
    else:
        before = read(other)
        for section, key in KEYS:
            put(lines, section, key, get(before, section, key))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
