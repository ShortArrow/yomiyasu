"""docs/user-actions-table-start-export.md の行をもとに、check ツールの start・end・export コマンド、ネットワークがない場合、2 台のデバイスの場合をテストにします。各テストの docstring には対応する行の ID（S-nn、E-nn、N-nn、T-nn）を記します。後半では、表とテストの対応関係を確認します。
この文章は Codex が書いた。
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "yomiyasu_check.py"
TABLE = ROOT / "docs" / "user-actions-table-start-export.md"
THIS_FILE = "tests/test_fork_start_export_actions.py"

DRAFT = "原稿です。\n"
FINAL = "最終稿です。\n"
RUN_ARGS = ("run", "--source", "draft.md", "--final", "final.md", "--doc-type", "article", "--stance=説明")

OFFLINE = '''import os
import socket

_MARK = os.environ.get("TEST_NETWORK_ATTEMPTS")


def _note(name):
    if _MARK:
        with open(_MARK, "a") as stream:
            stream.write(name + "\\n")


def _refusing(name):
    def refuse(*args, **kwargs):
        _note(name)
        raise OSError("network is unreachable (test)")
    return refuse


_original_init = socket.socket.__init__


def _noting_init(self, *args, **kwargs):
    _note("socket")
    _original_init(self, *args, **kwargs)


socket.socket.__init__ = _noting_init
for _name in ("connect", "connect_ex", "send", "sendall", "sendto"):
    setattr(socket.socket, _name, _refusing(_name))
for _name in ("create_connection", "getaddrinfo", "gethostbyname"):
    setattr(socket, _name, _refusing(_name))
'''


def _text(path):
    """チェックアウトの改行（LF でも CRLF でも）によらず、LF に直した本文を返す。"""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


class _Scratch(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.work = Path(holder.name) / "device-a"
        self.work.mkdir()
        home = Path(holder.name) / "home"
        home.mkdir()
        home.joinpath("gitconfig").write_bytes(b"")
        self.env = dict(os.environ, PYTHONIOENCODING="utf-8", HOME=str(home), USERPROFILE=str(home), XDG_CONFIG_HOME=str(home),
                        GIT_CONFIG_GLOBAL=str(home / "gitconfig"), GIT_CONFIG_NOSYSTEM="1")
        self.env.pop("YOMIYASU_STATE_DIR", None)
        self.env.pop("YOMIYASU_SESSION", None)

    def put(self, name, text, where=None):
        (where or self.work).joinpath(name).write_bytes(text.encode("utf-8"))

    def check(self, *args, where=None, env=None, stdin=b""):
        process = subprocess.run([sys.executable, "-B", str(CHECK)] + [str(arg) for arg in args], cwd=str(where or self.work),
                                 env=env or self.env, capture_output=True, timeout=120, input=stdin)
        return process.returncode, (process.stdout + process.stderr).decode("utf-8")

    def git(self, *args, where=None):
        return subprocess.run(["git", "-C", str(where or self.work), *args], env=self.env, capture_output=True, timeout=60)

    def drafted(self):
        self.git("init", "-q")
        self.put("draft.md", DRAFT)
        self.put("final.md", FINAL)

    def ran(self):
        self.drafted()
        code, output = self.check(*RUN_ARGS)
        self.assertEqual(code, 0, output)

    def exports(self, where=None):
        """exports の下にできたファイルを、名前や深さによらず全部返す。"""
        return sorted(path for path in (where or self.work).joinpath(".yomiyasu", "exports").rglob("*") if path.is_file())


class StartAndEnd(_Scratch):
    def test_given_a_draft_when_start_then_exit_0_and_the_draft_is_registered(self):
        """S-01"""
        self.drafted()
        code, output = self.check("start", "--source", "draft.md", "--final", "final.md")
        self.assertEqual(code, 0, output)
        self.assertIn("yomiyasu-check: started", output)

    def test_given_text_on_stdin_when_start_with_a_dash_then_exit_2(self):
        """S-02"""
        self.drafted()
        code, output = self.check("start", "--source", "-", stdin="原稿です。\n".encode("utf-8"))
        self.assertEqual(code, 2, output)
        self.assertIn("標準入力（-）は使えません", output)

    def test_given_a_registered_draft_when_end_then_exit_0_and_the_draft_is_no_longer_registered(self):
        """S-03"""
        self.drafted()
        self.check("start", "--source", "draft.md", "--final", "final.md")
        code, output = self.check("end", "--source", "draft.md")
        self.assertEqual(code, 0, output)
        self.assertIn("yomiyasu-check: ended", output)
        again_code, again = self.check("end", "--source", "draft.md")
        self.assertEqual(again_code, 1, again)

    def test_given_a_draft_never_registered_when_end_then_exit_1(self):
        """S-04"""
        self.drafted()
        code, output = self.check("end", "--source", "draft.md")
        self.assertEqual(code, 1, output)


class Export(_Scratch):
    def test_given_a_checked_final_when_export_then_the_copy_has_the_same_bytes_under_exports(self):
        """E-01"""
        self.ran()
        code, output = self.check("export", "--final", "final.md")
        self.assertEqual(code, 0, output)
        copies = self.exports()
        self.assertEqual(len(copies), 1, output)
        self.assertEqual(copies[0].read_bytes(), self.work.joinpath("final.md").read_bytes())

    def test_given_a_final_changed_after_the_check_when_export_then_exit_1_and_no_copy_is_made(self):
        """E-02"""
        self.ran()
        self.put("final.md", "変えた。\n")
        code, output = self.check("export", "--final", "final.md")
        self.assertEqual(code, 1, output)
        self.assertIn("final_changed", output)
        self.assertEqual(self.exports(), [])

    def test_given_a_final_never_checked_when_export_then_exit_1_and_no_copy_is_made(self):
        """E-03"""
        self.drafted()
        code, output = self.check("export", "--final", "final.md")
        self.assertEqual(code, 1, output)
        self.assertIn("no_record", output)
        self.assertEqual(self.exports(), [])

    def test_given_text_on_stdin_when_export_with_a_dash_then_exit_2(self):
        """E-04"""
        self.ran()
        code, output = self.check("export", "--final", "-", stdin="最終稿です。\n".encode("utf-8"))
        self.assertEqual(code, 2, output)
        self.assertIn("標準入力（-）は使えません", output)
        self.assertEqual(self.exports(), [])

    def test_given_a_copy_was_made_when_export_then_the_output_says_it_is_not_a_pass(self):
        """E-05"""
        self.ran()
        code, output = self.check("export", "--final", "final.md")
        self.assertEqual(code, 0, output)
        self.assertIn("合格の判定ではありません", output)


class NoNetwork(_Scratch):
    def test_given_a_refused_network_when_the_commands_run_then_each_gives_its_usual_exit_code_and_none_tries_to_connect_or_send(self):
        """N-01"""
        site = self.work.parent / "offline"
        site.mkdir()
        site.joinpath("sitecustomize.py").write_bytes(OFFLINE.encode("utf-8"))
        attempts = self.work.parent / "attempts.txt"
        offline = dict(self.env, PYTHONPATH=str(site) + os.pathsep + self.env.get("PYTHONPATH", ""), TEST_NETWORK_ATTEMPTS=str(attempts))
        probe = subprocess.run([sys.executable, "-B", "-c", "import socket; socket.create_connection(('127.0.0.1', 9))"],
                               env=offline, capture_output=True, timeout=60)
        self.assertNotEqual(probe.returncode, 0)
        self.assertIn(b"network is unreachable (test)", probe.stderr)
        self.assertIn("create_connection", attempts.read_bytes().decode("utf-8"))
        attempts.unlink()
        self.drafted()
        expected = [(("start", "--source", "draft.md", "--final", "final.md"), 0), (RUN_ARGS, 0),
                    (("verify", "--final", "final.md"), 0), (("export", "--final", "final.md"), 0),
                    (("end", "--source", "draft.md"), 0)]
        for args, code_expected in expected:
            code, output = self.check(*args, env=offline)
            self.assertEqual(code, code_expected, "%s\n%s" % (args[0], output))
        self.assertEqual(len(self.exports()), 1)
        self.assertFalse(attempts.exists(), attempts.read_bytes().decode("utf-8") if attempts.exists() else "")


class TwoDevices(_Scratch):
    def carried_to_another_device(self):
        """git が運ぶファイルだけを、別のフォルダ（別の端末に clone したもの）へ写す。"""
        self.git("add", "-A")
        listed = self.git("ls-files", "-z").stdout.decode("utf-8").split("\0")
        other = self.work.parent / "device-b"
        other.mkdir()
        for name in filter(None, listed):
            target = other / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.work / name, target)
        return other, [name for name in listed if name]

    def test_given_the_check_ran_on_one_device_when_git_carries_the_files_then_the_record_is_not_among_them(self):
        """T-01"""
        self.ran()
        other, carried = self.carried_to_another_device()
        self.assertEqual(sorted(carried), ["draft.md", "final.md"])
        self.assertFalse(other.joinpath(".yomiyasu").exists())

    def test_given_the_check_ran_on_one_device_when_verify_on_another_then_exit_1_and_no_record(self):
        """T-02"""
        self.ran()
        other, _ = self.carried_to_another_device()
        code, output = self.check("verify", "--final", "final.md", where=other)
        self.assertEqual(code, 1, output)
        self.assertIn("no_record", output)


class TableLink(unittest.TestCase):
    def rows(self):
        text = _text(TABLE)
        return {cells[0]: cells for cells in ([c.strip() for c in line.strip().strip("|").split("|")] for line in text.splitlines()
                                              if re.match(r"\| [SENT]-\d\d ", line))}

    def test_given_the_table_when_read_then_each_test_named_in_it_exists(self):
        tree = _text(ROOT / THIS_FILE)
        for row_id, cells in self.rows().items():
            named = re.findall(r"`tests/test_fork_start_export_actions\.py::(\w+)::(\w+)`", cells[5])
            for class_name, test_name in named:
                self.assertRegex(tree, r"class %s\b[\s\S]*?def %s\(" % (class_name, test_name), row_id)

    def test_given_the_tests_when_read_then_each_names_a_row_of_the_table(self):
        rows = self.rows()
        source = _text(ROOT / THIS_FILE)
        named = re.findall(r'def (test_\w+)\(self\):\n        """([SENT]-\d\d)"""', source)
        self.assertTrue(named)
        for test_name, row_id in named:
            self.assertIn(row_id, rows, test_name)
            self.assertIn(test_name, rows[row_id][5], row_id)

    def test_given_an_undecided_row_when_read_then_it_has_no_test(self):
        source = _text(ROOT / THIS_FILE)
        for row_id, cells in self.rows().items():
            if "未決" in cells[5]:
                self.assertNotIn('"""%s"""' % row_id, source, row_id)
                self.assertEqual(cells[4].split("（")[0], "なし", row_id)


if __name__ == "__main__":
    unittest.main()
