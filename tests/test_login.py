"""The login screen, running in the real SDDM greeter (off screen, in test mode)."""
import re
import tempfile
import unittest
from support import ROOT, copy_project, generate, has_greeter, run_greeter


def qml_text_blocks(source):
    """Yield (line_number, block_body) for every QML Text { ... } element."""
    for m in re.finditer(r"\bText\s*\{", source):
        depth, i = 1, m.end()
        while i < len(source) and depth > 0:
            if source[i] == "{":
                depth += 1
            elif source[i] == "}":
                depth -= 1
            i += 1
        yield source.count("\n", 0, m.start()) + 1, source[m.end():i - 1]


class Source(unittest.TestCase):
    def test_no_text_is_parsed_as_html(self):
        qml_files = sorted((ROOT / "sddm").rglob("*.qml"))
        self.assertTrue(qml_files)
        for path in qml_files:
            source = path.read_text(encoding="utf-8")
            for line, body in qml_text_blocks(source):
                with self.subTest(file=str(path.relative_to(ROOT)), line=line):
                    self.assertIn("textFormat: Text.PlainText", body)


@unittest.skipUnless(has_greeter(), "sddm-greeter-qt6 is not installed")
class Login(unittest.TestCase):
    def play(self, *steps):
        with tempfile.TemporaryDirectory() as tmp:
            project = copy_project(tmp)
            self.assertEqual(generate(project).returncode, 0)
            return run_greeter(project, steps)

    def test_system_messages(self):
        expired, locked = "Your password has expired.", "The account is locked due to 3 failed logins."
        got, _ = self.play(
            'root.state = "loginState"; loginScreen.password.text = "secret";',
            'sddm.loginFailed(); report("plain", message.text); report("password", loginScreen.password.text);'
            'report("height", loginScreen.loginContainer.height);',
            f'loginScreen.login(); report("cleared", message.text); sddm.informationMessage("{expired}");',
            'report("during", [loginScreen.state, message.text, message.opacity]);',
            f'sddm.informationMessage("{expired}"); sddm.informationMessage("  "); sddm.informationMessage("{locked}"); sddm.loginFailed();',
            'report("after", [loginScreen.state, message.text, message.opacity, message.truncated]);'
            'report("taller", loginScreen.loginContainer.height);',
            'loginScreen.login(); sddm.loginFailed(); report("next", message.text);',
            f'sddm.informationMessage("{locked}"); report("late", message.text);',
        )
        self.assertEqual(got["plain"], "Login failed")
        self.assertEqual(got["password"], "")
        self.assertEqual(got["cleared"], "")
        self.assertEqual(got["during"], ["authenticating", expired, 1])
        self.assertEqual(got["after"], ["normal", f"Login failed\n{expired}\n{locked}", 1, False])
        self.assertGreater(got["taller"], got["height"])
        self.assertEqual(got["next"], "Login failed")
        self.assertEqual(got["late"], locked)

    def test_password_limits_and_cleanup(self):
        got, _ = self.play(
            'root.state = "loginState";',
            'report("maxLen", loginScreen.password.input.maximumLength);'
            'report("selectMouse", loginScreen.password.input.selectByMouse);'
            'loginScreen.password.text = "secret"; sddm.loginSucceeded();'
            'report("afterSuccess", loginScreen.password.text); report("finished", true);',
        )
        self.assertGreater(got["maxLen"], 0)
        self.assertLessEqual(got["maxLen"], 512)
        self.assertFalse(got["selectMouse"])
        self.assertEqual(got["afterSuccess"], "")

    def test_names_and_messages_cannot_reach_the_network(self):
        got, leaks = self.play(
            'root.state = "loginState"; var html = "<img src=\'" + base + "/leak.png\'>";'
            'loginScreen.userRealName = html; sddm.informationMessage(html);',
            '', 'report("shown", message.text);')
        self.assertIn("<img", got["shown"])
        self.assertEqual(leaks, [])


if __name__ == "__main__":
    unittest.main()
