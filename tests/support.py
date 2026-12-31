"""Shared helpers: temporary copies of the project and a driver for the real SDDM greeter."""
import http.server
import json
import os
import shutil
import subprocess
import threading
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONF = """[wallpaper]
image = wallpapers/clearing.png
pixel = 4
color_count = 160
[colors]
ink = auto
paper = auto
accent = auto
focus = auto
warning = #8A5A12
error = #B23A58
[lockscreen]
mode = theme
"""


def copy_project(folder, conf=CONF):
    """Copy of the project with a known theme.conf, so tests never touch the real files."""
    target = Path(folder) / "project"
    shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns(".git", "__pycache__", "preview"))
    (target / "theme.conf").write_text(conf)
    return target


def generate(project, *args):
    return subprocess.run(["python3", "generate.py", *args], cwd=project, capture_output=True, text=True, timeout=60)


def has_greeter():
    return shutil.which("sddm-greeter-qt6") is not None


def replace_once(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, f"{path.name}: expected exactly one {old!r}"
    path.write_text(text.replace(old, new))


def run_greeter(project, steps, interval=350):
    """Run the greeter off screen and execute one JavaScript snippet per tick.

    Snippets can call report(name, value) and shot(path). Returns ({name: value}, [other requests]):
    any other request means that the theme reached for the network.
    """
    reports, leaks, finished = {}, [], threading.Event()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            url = urllib.parse.urlparse(self.path)
            if url.path == "/report":
                query = urllib.parse.parse_qs(url.query)
                reports[query["name"][0]] = json.loads(query["value"][0])
                if "finished" in reports:
                    finished.set()
            else:
                leaks.append(self.path)
            self.send_response(204)
            self.end_headers()

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"

    theme = project / "sddm"
    replace_once(theme / "components/LoginScreen.qml", '    property string systemMessages: ""\n',
                 '    property string systemMessages: ""\n    readonly property alias testMessage: loginMessage\n')
    main = theme / "Main.qml"
    text = main.read_text().rstrip()
    assert text.endswith("}")
    cases = "\n".join(f"case {i}: {{ {step} }} break;" for i, step in enumerate(steps))
    main.write_text(text[:-1] + """
    Timer {
        property int step: 0
        interval: %d; repeat: true; running: true
        function report(name, value) {
            var x = new XMLHttpRequest();
            x.open("GET", "%s/report?name=" + name + "&value=" + encodeURIComponent(JSON.stringify(value)));
            x.send();
        }
        function shot(path) { root.Window.window.contentItem.grabToImage(function (r) { r.saveToFile(path); }); }
        onTriggered: {
            var base = "%s", message = loginScreen.testMessage;
            switch (step++) {
            %s
            case %d: report("finished", true);
            }
        }
    }
}
""" % (interval, base, base, cases, len(steps)))
    screens = project / "screens.json"
    screens.write_text(json.dumps({"screens": [{"name": "test", "x": 0, "y": 0, "width": 1920, "height": 1080}]}))
    env = dict(os.environ, LC_ALL="C.UTF-8", QT_IM_MODULE="qtvirtualkeyboard",
               QML2_IMPORT_PATH=f"{theme}/components/", QT_QPA_PLATFORM=f"offscreen:configfile={screens}")
    greeter = subprocess.Popen(["sddm-greeter-qt6", "--test-mode", "--theme", str(theme)], env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        finished.wait(timeout=20 + len(steps) * interval / 1000)
    finally:
        greeter.terminate()
        greeter.wait(timeout=10)
        server.shutdown()
        server.server_close()
    if not reports.pop("finished", False):
        raise AssertionError(f"the greeter did not run to the end; got {reports}")
    return reports, leaks
