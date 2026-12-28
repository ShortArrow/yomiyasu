"""yomiyasu_hook.py の、ミューテーションで壊しても既存のテストが落ちなかった動きを確かめる（フォークの追加）。

1 登録する依頼の見分け方（「/yomiyasu」の直後は空白だけ、先頭の空白は無視、codex は $yomiyasu という語そのもの、
  UserPromptExpansion は codex では登録しない、yomiyasu:yomiyasu だけでも登録、「」の中の .html も原稿の候補）。
2 設定の matcher、続けさせる回数の上限の文、語の一覧の引数（--no-words、--words の検査、~、空白のある場所）。
3 ログ（50 行まで、stop_hook_active は真偽値で、指定したときだけ）と hook-errors.log（知らないイベントは unknown、
  シンボリックリンクには書かない、state.json も .gitignore もないフォルダには書かない）。
4 パスの扱い（.git がファイルでも作業場所の根、元の場所の外は絶対パスで表示、兄弟フォルダと相対パスの記録は同じ項目でない、
  UTF-8 でない・フォルダの本文は読まない、~ は HOME が空なら展開しない）。
"""
from pathlib import Path
from unittest import mock
import json
import os
import shlex
import subprocess
import sys
import tempfile
import time
import unittest

from test_v200_check_start import ManagedCase, ROOT

sys.path.insert(0, str(ROOT / "scripts"))
import yomiyasu_check  # noqa: E402
import yomiyasu_hook  # noqa: E402

HOOK = ROOT / "scripts" / "yomiyasu_hook.py"


class RegistrationTests(ManagedCase):
    def hook(self, event, host="claude-code", **data):
        payload = dict(hook_event_name=event, session_id="A", cwd=str(self.root))
        payload.update(data)
        result = subprocess.run([sys.executable, "-B", str(HOOK), "--host", host], input=json.dumps(payload).encode("utf-8"),
                                cwd=str(self.root), env=self.env, capture_output=True, timeout=25)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.decode("utf-8")

    def test_given_the_command_is_followed_by_a_letter_when_submit_then_it_is_not_registered(self):
        self.assertEqual(self.hook("UserPromptSubmit", prompt="/yomiyasux draft.md を直して"), "")
        self.assertFalse((self.state / "armed").exists())

    def test_given_the_prompt_starts_with_spaces_when_submit_then_it_is_registered(self):
        self.assertIn("登録しました", self.hook("UserPromptSubmit", prompt="   /yomiyasu draft.md を直して"))

    def test_given_a_codex_word_that_only_contains_the_name_when_submit_then_it_is_not_registered(self):
        self.assertEqual(self.hook("UserPromptSubmit", "codex", prompt="x$yomiyasuy draft.md を直して"), "")

    def test_given_codex_when_the_expansion_event_comes_then_it_is_not_registered(self):
        self.assertEqual(self.hook("UserPromptExpansion", "codex", command_name="yomiyasu", command_args="draft.md"), "")

    def test_given_the_namespaced_command_name_when_expansion_then_it_is_recognised(self):
        # 名前が yomiyasu だけのときは登録の案内を出し、yomiyasu:yomiyasu のときは案内を出さずに登録だけする
        self.hook("UserPromptExpansion", command_name="yomiyasu:yomiyasu", command_args="draft.md")
        self.assertEqual(len(list((self.state / "armed").glob("*.json"))), 1)

    def test_given_an_html_file_named_inside_japanese_brackets_when_submit_then_it_is_registered(self):
        (self.root / "page.html").write_bytes("<p>確認用の文です。</p>\n".encode("utf-8"))
        self.assertIn("登録しました", self.hook("UserPromptSubmit", prompt="/yomiyasu 「page.html」を直して"))


class ConfigAndWordsTests(unittest.TestCase):
    def test_given_codex_when_config_then_the_matchers_are_the_documented_ones(self):
        hooks = yomiyasu_hook._config("codex")["hooks"]
        self.assertEqual(hooks["PreToolUse"][0]["matcher"], "^Bash$|^mcp__.*")
        self.assertEqual(hooks["PostToolUse"][0]["matcher"], "^Bash$")
        self.assertEqual(yomiyasu_hook._config("claude-code")["hooks"]["UserPromptExpansion"][0]["matcher"],
                         "^(yomiyasu|yomiyasu:yomiyasu)$")

    def test_given_each_stop_reason_when_labelled_then_the_text_names_the_limit(self):
        limits = {"deadline_min": 30, "max_runs": 3}
        self.assertEqual(yomiyasu_hook._limit_label({"status_reason": "stop_limit", "limits": limits}), "続けさせる回数の上限")
        self.assertEqual(yomiyasu_hook._limit_label({"status_reason": "run_limit", "limits": limits}), "run 3回まで")
        self.assertEqual(yomiyasu_hook._limit_label({"status_reason": "deadline", "limits": limits}), "期限30分")

    def test_given_no_words_argument_when_noting_then_the_note_is_empty(self):
        self.assertEqual(yomiyasu_hook._words_note(""), "")
        self.assertIn("--words /w を付けてください", yomiyasu_hook._words_note(" --words /w"))


class WordsArgumentsTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.base = Path(os.path.realpath(holder.name))
        (self.base / "my words").mkdir()
        self.state = self.base / "state"
        self.state.mkdir()

    def arguments(self, **options):
        return yomiyasu_hook._words_arguments(yomiyasu_check, options, str(self.base), [str(self.state)], "Stop")

    def test_given_no_words_when_arguments_then_only_that_flag(self):
        self.assertEqual(self.arguments(**{"--no-words": True}), " --no-words")

    def test_given_both_words_and_no_words_when_arguments_then_nothing_is_attached(self):
        self.assertEqual(self.arguments(**{"--no-words": True, "--words": "my words"}), "")

    def test_given_a_words_folder_that_does_not_exist_when_arguments_then_nothing_is_attached(self):
        self.assertEqual(self.arguments(**{"--words": "missing"}), "")

    def test_given_a_words_folder_with_a_space_when_arguments_then_it_is_quoted(self):
        folder = str(self.base / "my words")
        self.assertEqual(self.arguments(**{"--words": "my words"}), " --words " + shlex.quote(folder))

    def test_given_a_tilde_words_folder_when_arguments_then_the_home_folder_is_used(self):
        home = self.base / "home"
        (home / "w").mkdir(parents=True)
        env = {"HOME": str(home), "USERPROFILE": str(home)}
        with mock.patch.dict(os.environ, env):
            for name in ("HOMEDRIVE", "HOMEPATH"):
                os.environ.pop(name, None)
            self.assertEqual(self.arguments(**{"--words": "~/w"}), " --words " + shlex.quote(str(home / "w")))


class LogTests(unittest.TestCase):
    def test_given_many_events_when_logged_then_the_newest_50_are_kept(self):
        entry = {"log": []}
        for number in range(55):
            yomiyasu_hook._log(entry, "Stop", "r{}".format(number), time.monotonic())
        self.assertEqual(len(entry["log"]), 50)
        self.assertEqual(entry["log"][-1]["result"], "r54")

    def test_given_stop_active_when_logged_then_it_is_a_boolean_only_when_given(self):
        entry = {"log": []}
        yomiyasu_hook._log(entry, "Stop", "a", time.monotonic())
        yomiyasu_hook._log(entry, "Stop", "b", time.monotonic(), stop_active=1)
        self.assertNotIn("stop_hook_active", entry["log"][0])
        self.assertIs(entry["log"][1]["stop_hook_active"], True)


class ErrorLogTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.state = Path(os.path.realpath(holder.name)) / "state"
        self.state.mkdir()

    def test_given_an_unknown_event_name_when_error_logged_then_unknown_is_written(self):
        (self.state / "state.json").write_bytes(b"{}")
        yomiyasu_hook._error_log([str(self.state)], "evil event", RuntimeError("x"))
        text = (self.state / "hook-errors.log").read_bytes().decode("ascii")
        self.assertIn(" unknown RuntimeError ", text)
        self.assertNotIn("evil", text)

    def test_given_a_folder_without_gitignore_and_state_when_error_logged_then_nothing_is_written(self):
        yomiyasu_hook._error_log([str(self.state)], "Stop", RuntimeError("x"))
        self.assertFalse((self.state / "hook-errors.log").exists())

    def test_given_the_log_is_a_symlink_when_error_logged_then_the_target_is_not_written(self):
        (self.state / "state.json").write_bytes(b"{}")
        target = self.state.parent / "target.txt"
        target.write_bytes(b"keep\n")
        try:
            (self.state / "hook-errors.log").symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("シンボリックリンクを作れない環境")
        yomiyasu_hook._error_log([str(self.state)], "Stop", RuntimeError("x"))
        self.assertEqual(target.read_bytes(), b"keep\n")


class PathTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.base = Path(os.path.realpath(holder.name))

    def test_given_dot_git_is_a_file_when_project_state_then_that_folder_is_the_root(self):
        project = self.base / "p"
        (project / "sub").mkdir(parents=True)
        (project / ".git").write_bytes(b"gitdir: elsewhere\n")
        self.assertEqual(yomiyasu_hook._project_state(str(project / "sub")), str(project / ".yomiyasu"))

    def test_given_a_path_outside_the_working_folder_when_shown_then_it_is_absolute(self):
        inside, outside = self.base / "work", self.base / "other" / "a.md"
        inside.mkdir()
        self.assertEqual(yomiyasu_hook._shown(str(outside), str(inside)), str(outside))
        self.assertEqual(yomiyasu_hook._shown(str(inside / "a.md"), str(inside)), "a.md")

    def test_given_a_sibling_folder_and_a_relative_path_when_same_project_then_false(self):
        project = self.base / "proj"
        (project / "sub").mkdir(parents=True)
        (self.base / "projx").mkdir()
        entry = {"cwd": str(project)}
        self.assertTrue(yomiyasu_hook._same_project(entry, str(project / "sub")))
        self.assertFalse(yomiyasu_hook._same_project(entry, str(self.base / "projx")))
        self.assertFalse(yomiyasu_hook._same_project(entry, str(self.base)))

    def test_given_a_relative_recorded_cwd_that_resolves_to_the_current_folder_when_same_project_then_false(self):
        (self.base / "proj").mkdir()
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(str(self.base))
        self.assertFalse(yomiyasu_hook._same_project({"cwd": "proj"}, str(self.base / "proj")))

    def test_given_a_file_that_is_not_utf8_or_is_a_folder_when_read_then_value_error(self):
        bad = self.base / "bad.md"
        bad.write_bytes(b"\xff\xfe\xff")
        with self.assertRaises(ValueError):
            yomiyasu_hook._read_text(str(bad))
        with self.assertRaises(ValueError):
            yomiyasu_hook._read_text(str(self.base))

    def test_given_a_claude_project_dir_when_states_then_only_claude_code_uses_it_and_never_with_a_placeholder(self):
        here, project = self.base / "here", self.base / "project"
        here.mkdir()
        project.mkdir()
        env = {"CLAUDE_PROJECT_DIR": str(project)}
        with mock.patch.dict(os.environ, env):
            os.environ.pop("YOMIYASU_STATE_DIR", None)
            claude = yomiyasu_hook._states(str(here), "claude-code", None)
            codex = yomiyasu_hook._states(str(here), "codex", None)
        self.assertIn(str(project / ".yomiyasu"), claude)
        self.assertNotIn(str(project / ".yomiyasu"), codex)
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": "${CLAUDE_PROJECT_DIR}"}):
            os.environ.pop("YOMIYASU_STATE_DIR", None)
            held = yomiyasu_hook._states(str(here), "claude-code", None)
        self.assertEqual(len(held), 1)

    def test_given_an_empty_home_when_tilde_path_then_it_is_kept(self):
        with mock.patch.dict(os.environ, {"HOME": "", "USERPROFILE": ""}):
            self.assertEqual(yomiyasu_hook._home_path("~/x"), "~/x")
            self.assertEqual(yomiyasu_hook._home_path("~"), "~")


if __name__ == "__main__":
    unittest.main()
