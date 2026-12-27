"""input_path_problem の、本物の macOS 以外では通らない分岐と、場所を決められないときの断り方を確かめる（フォークの追加）。

test_v300_input_paths.py は、同じフォルダを別の綴りで渡す経路（commonpath が合わず、samestat で上のフォルダをたどる）を、
NFC と NFD の違いを区別するファイルシステムでしか通らない。ここでは commonpath を ValueError にして、その経路へどの環境でも入る。
決まりは「場所を決められないときは、読まずに断る」と「作業フォルダの中の、点で始まる部分のないファイルだけ読む」の 2 つ。
"""

from pathlib import Path
from unittest import mock
import os
import sys
import tempfile
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import markdown_visibility  # noqa: E402

OUTSIDE = markdown_visibility.INPUT_PATH_OUTSIDE
HIDDEN = markdown_visibility.INPUT_PATH_HIDDEN
NO_CWD = markdown_visibility.INPUT_PATH_NO_CWD


class _Proxy:
    """本物のモジュールをそのまま見せ、指定した名前だけ差し替える（os と os.path の全体を書き換えない）。"""

    def __init__(self, real, **overrides):
        self._real = real
        self._overrides = overrides

    def __getattr__(self, name):
        if name in self._overrides:
            return self._overrides[name]
        return getattr(self._real, name)


def fake_os(path_overrides=None, **os_overrides):
    path = _Proxy(os.path, **(path_overrides or {}))
    return _Proxy(os, path=path, **os_overrides)


def force_fallback():
    """commonpath が合わない（別のドライブや綴りの違い）ことにして、samestat で上のフォルダをたどる経路へ入れる。"""
    def commonpath(paths):
        raise ValueError("forced")
    return fake_os({"commonpath": commonpath})


class FallbackTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(os.path.realpath(tmp.name))
        self.work = root / "work"
        for name in ("final.md", "docs/note.md", ".env", "sub/.secret/x.md"):
            path = self.work / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"x\n")
        self.outside = root / "outside.md"
        self.outside.write_bytes(b"x\n")
        previous = os.getcwd()
        os.chdir(str(self.work))
        self.addCleanup(os.chdir, previous)

    def problem(self, path, fake):
        with mock.patch.object(markdown_visibility, "os", fake):
            return markdown_visibility.input_path_problem(str(path))

    def test_unreadable_working_folder_refuses_everything_but_stdin(self):
        def gone():
            raise OSError("cwd removed")
        fake = fake_os(getcwd=gone)
        for path in ("final.md", ".env", str(self.outside), ""):
            with self.subTest(path=path):
                self.assertEqual(self.problem(path, fake), NO_CWD)
        self.assertIsNone(self.problem("-", fake))

    def test_unresolvable_target_is_outside(self):
        real = os.path.realpath
        for error in (OSError, ValueError, TypeError):
            def realpath(path, error=error):
                if path == os.getcwd():
                    return real(path)
                raise error("realpath")
            with self.subTest(error=error.__name__):
                self.assertEqual(self.problem("final.md", fake_os({"realpath": realpath})), OUTSIDE)

    def test_fallback_reads_inside_and_refuses_hidden_and_outside(self):
        fake = force_fallback()
        for path in ("final.md", "docs/note.md", "missing.md", self.work / "docs" / "note.md"):
            with self.subTest(allowed=path):
                self.assertIsNone(self.problem(path, fake))
        for path in (".env", "sub/.secret/x.md", self.work / ".env"):
            with self.subTest(hidden=path):
                self.assertEqual(self.problem(path, fake), HIDDEN)
        for path in (self.outside, "../outside.md"):
            with self.subTest(outside=path):
                self.assertEqual(self.problem(path, fake), OUTSIDE)

    def test_fallback_without_file_numbers_cannot_tell_so_refuses(self):
        # ファイルの番号（st_ino）を持たないファイルシステムでは、同じフォルダか決められない。決められないときは断る
        def stat(path):
            return types.SimpleNamespace(st_ino=0)
        fake = _Proxy(os, path=_Proxy(os.path, commonpath=force_fallback().path.commonpath), stat=stat)
        for path in ("final.md", ".env"):
            with self.subTest(path=path):
                self.assertEqual(self.problem(path, fake), OUTSIDE)

    def test_fallback_stat_value_error_means_outside(self):
        # 上のフォルダをたどる途中で stat が ValueError を出しても、落ちずに外として断る（最初の 1 回は作業フォルダの stat）
        real = os.stat
        calls = []

        def stat(path):
            calls.append(path)
            if len(calls) == 1:
                return real(path)
            raise ValueError("stat")
        fake = _Proxy(os, path=_Proxy(os.path, commonpath=force_fallback().path.commonpath), stat=stat)
        self.assertEqual(self.problem("final.md", fake), OUTSIDE)
        self.assertGreater(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
