"""語の一覧のフォルダを探す処理（find_words_folder）のうち、これまでどのテストも確かめていなかった 6 つの動き（フォークの追加）。

ミューテーションで、次の 6 か所を壊してもテストが落ちないことが分かった。それぞれの Given / When / Then をそのままテストにした。
1 --words の値が「~」だけのとき、ホームフォルダになる。
2 --words の値が「~」とパスの区切り文字で始まるとき、ホームフォルダの下になる。
3 元の checkout の git の設定に core.worktree があっても値が空なら、ないものとして扱い、.git の親を checkout とする。
4 元の checkout の .yomiyasu-words が、フォルダでなくファイルのとき、見つからないものとして None を返す。
5 作業フォルダの .yomiyasu-words が、フォルダでなくファイルのとき、同じく None を返す。
6 作業ディレクトリを読めない（cwd が None）で --words もないとき、探さずに None を返す。
"""

from pathlib import Path
from unittest import mock
import os
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import markdown_visibility  # noqa: E402

WORDS = markdown_visibility.WORDS_FOLDER


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


class _Scratch(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.base = Path(os.path.realpath(holder.name))

    def linked_worktree(self, config_text):
        """元の checkout（main）と、そこから作った linked worktree（linked）を作り、linked の絶対パスを返す。"""
        git_dir = self.base / "main" / ".git"
        admin = git_dir / "worktrees" / "linked"
        _write(git_dir / "config", config_text)
        _write(admin / "commondir", "../..\n")
        linked = self.base / "linked"
        _write(linked / ".git", "gitdir: {}\n".format(admin))
        return linked


class TestWordsOptionHome(_Scratch):
    def setUp(self):
        super().setUp()
        self.home = self.base / "home"
        (self.home / "words").mkdir(parents=True)
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ("HOMEDRIVE", "HOMEPATH"):
            os.environ.pop(name, None)

    def test_given_words_is_a_bare_tilde_when_find_then_it_is_the_home_folder(self):
        found = markdown_visibility.find_words_folder(str(self.base), "~")
        self.assertEqual(found, str(self.home))

    def test_given_words_starts_with_tilde_and_the_separator_when_find_then_it_is_under_the_home_folder(self):
        found = markdown_visibility.find_words_folder(str(self.base), "~" + os.sep + "words")
        self.assertEqual(found, str(self.home / "words"))


class TestSharedCheckoutWordsFolder(_Scratch):
    def test_given_core_worktree_is_empty_when_find_from_a_linked_worktree_then_the_parent_of_dot_git_is_the_checkout(self):
        linked = self.linked_worktree("[core]\n\tworktree =\n")
        (self.base / "main" / WORDS).mkdir()
        found = markdown_visibility.find_words_folder(str(linked))
        self.assertEqual(found, str(self.base / "main" / WORDS))

    def test_given_the_checkout_words_entry_is_a_file_when_find_from_a_linked_worktree_then_none(self):
        linked = self.linked_worktree("[core]\n")
        _write(self.base / "main" / WORDS, "folder ではありません\n")
        self.assertIsNone(markdown_visibility.find_words_folder(str(linked)))


class TestWordsEntryThatIsNotAFolder(_Scratch):
    def test_given_the_words_entry_in_the_working_folder_is_a_file_when_find_then_none(self):
        plain = self.base / "plain"
        _write(plain / WORDS, "folder ではありません\n")
        self.assertIsNone(markdown_visibility.find_words_folder(str(plain)))

    def test_given_no_working_directory_and_no_option_when_find_then_none(self):
        self.assertIsNone(markdown_visibility.find_words_folder(None))


if __name__ == "__main__":
    unittest.main()
