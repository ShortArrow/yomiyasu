# 利用者の行動の表（start・end・export、ネットワークなし、2 台の端末）

`docs/user-actions-table.md`（`run` と `verify`）と `docs/user-actions-table-lint-diff.md`（`lint` と `diff`）の続きで、`start`・`end`・`export`、ネットワークがないとき、2 台の端末で使うときの行動を Given / When / Then で書いた表です。各行に、その行の Then が出てくる仕様の文を書きます。仕様の文は `docs/tools.md` またはツール自身の `--help`（`scripts/yomiyasu_check.py` の「終了コード:」の部分）から取っています。

表とテストの結びつきは `tests/test_fork_start_export_actions.py` が確かめます。「テスト」の欄のテストが実在すること、テストが名乗る行の ID が表にあることを調べます。

ここでいう「2 台の端末」は、同じリポジトリを git で別の端末に運んで使う場合です。同じ端末の中の 2 つのセッションは扱いません。

| ID | 行動 | 状態 | Given / When / Then | 仕様の文 | テスト | 今の動き |
|---|---|---|---|---|---|---|
| S-01 | `start --source 原稿 --final 最終稿` | 初回 | Given 原稿と最終稿のファイルがある。When start する。Then 終了コード 0 で、出力の状態行が "started"（yomiyasu-check: started）になる。 | 「start: 登録した（started）」（`--help`、終了コード 0）、「端末で `python3 -B /path/to/yomiyasu/scripts/yomiyasu_check.py start --source docs/draft.md` を実行します。」（`docs/tools.md`） | `tests/test_fork_start_export_actions.py::StartAndEnd::test_given_a_draft_when_start_then_exit_0_and_the_draft_is_registered` | 同じ |
| S-02 | `start --source -`（標準入力） | 初回 | Given 標準入力に原稿を渡す。When `--source -` で start する。Then 終了コード 2 で、標準入力（-）は使えないというメッセージが出る。 | 「check の start と export は標準入力を使えません。」（`docs/tools.md`）、「使い方か入力の誤り」（`--help`、終了コード 2） | `tests/test_fork_start_export_actions.py::StartAndEnd::test_given_text_on_stdin_when_start_with_a_dash_then_exit_2` | 同じ |
| S-03 | `end --source 原稿` | 登録がある | Given start で登録した原稿がある。When end する。Then 1 回目は終了コード 0 で、状態行が "ended" になる。同じ原稿で 2 回目に end すると、終了コード 1 になる。 | 「end: 登録を終えた（ended）」（`--help`、終了コード 0）、「end: 登録がない」（`--help`、終了コード 1）、「`yomiyasu_check.py end --source docs/draft.md` で登録を終えられます。」（`docs/tools.md`） | `tests/test_fork_start_export_actions.py::StartAndEnd::test_given_a_registered_draft_when_end_then_exit_0_and_the_draft_is_no_longer_registered` | 同じ |
| S-04 | `end --source 原稿` | 登録がない | Given 登録していない原稿がある。When end する。Then 終了コード 1 になる。 | 「end: 登録がない」（`--help`、終了コード 1） | `tests/test_fork_start_export_actions.py::StartAndEnd::test_given_a_draft_never_registered_when_end_then_exit_1` | 同じ |
| E-01 | `export --final 最終稿` | 検査したあと | Given run で検査した最終稿がある。When export する。Then 終了コード 0 で、`.yomiyasu/exports/` の下に最終稿と同じバイト列の写しがちょうど 1 つできる。 | 「写しは `.yomiyasu/exports/` にでき、検査した最終稿と同じバイト列です。」（`docs/tools.md`）、「export: 写しを書いた（exported）」（`--help`、終了コード 0） | `tests/test_fork_start_export_actions.py::Export::test_given_a_checked_final_when_export_then_the_copy_has_the_same_bytes_under_exports` | 同じ |
| E-02 | `export --final 最終稿` | 検査のあとに最終稿を書き換えた | Given run で検査したあとに最終稿を変えた。When export する。Then 終了コード 1 で、理由 `final_changed` が表示され、`.yomiyasu/exports/` の下には深さや名前に関係なくファイルが 1 つもできない。 | 「照合が合わないときは写しを作りません。」（`docs/tools.md`）、「export: 照合が合わない」（`--help`、終了コード 1） | `tests/test_fork_start_export_actions.py::Export::test_given_a_final_changed_after_the_check_when_export_then_exit_1_and_no_copy_is_made` | 同じ |
| E-03 | `export --final 最終稿` | 検査していない | Given run で検査していない最終稿がある。When export する。Then 終了コード 1 で、`no_record` が表示され、`.yomiyasu/exports/` の下にはファイルが 1 つもできない。 | 「照合が合わないときは写しを作りません。」（`docs/tools.md`）、「export: 照合が合わない」（`--help`、終了コード 1） | `tests/test_fork_start_export_actions.py::Export::test_given_a_final_never_checked_when_export_then_exit_1_and_no_copy_is_made` | 同じ |
| E-04 | `export --final -`（標準入力） | 検査したあと | Given 標準入力に最終稿を渡す。When `--final -` で export する。Then 終了コード 2 で、標準入力（-）は使えないというメッセージが出て、写しはできない。 | 「check の start と export は標準入力を使えません。」（`docs/tools.md`）、「使い方か入力の誤り」（`--help`、終了コード 2） | `tests/test_fork_start_export_actions.py::Export::test_given_text_on_stdin_when_export_with_a_dash_then_exit_2` | 同じ |
| E-05 | `export --final 最終稿` | 検査したあと | Given run で検査した最終稿がある。When export する。Then 出力に、合格の判定ではないと表示される。 | 「写しができても、合格の判定ではありません。」（`docs/tools.md`） | `tests/test_fork_start_export_actions.py::Export::test_given_a_copy_was_made_when_export_then_the_output_says_it_is_not_a_pass` | 同じ |
| N-01 | start・run・verify・export・end | ネットワークにつながらない | Given どの接続も失敗する環境がある。When 5 つのコマンドを順に実行する。Then 5 つのコマンドがそれぞれ終了コード 0 で終わり、写しが 1 つできる。接続や送信の試みは 1 件も起きない（試みはすべて拒否して記録し、記録は空）。 | 「記録には原稿の写しが入りますが、外へは送りません。」（`docs/tools.md`）、`--help` の終了コード 0（start・run・verify・export・end） | `tests/test_fork_start_export_actions.py::NoNetwork::test_given_a_refused_network_when_the_commands_run_then_each_gives_its_usual_exit_code_and_none_tries_to_connect_or_send` | 同じ |
| T-01 | run のあとに git で別の端末へ運ぶ | 1 台目で検査した | Given 1 台目で run し、`git add -A` のあとに `git ls-files` が一覧にするファイルの写しだけを持つ 2 台目のフォルダを作る。そのフォルダは通常の兄弟フォルダで、`.git` はなく、テストの HOME・USERPROFILE・XDG_CONFIG_HOME とグローバル git 設定は実際のものではなく一時ファイルを指す。When git が運ぶファイルを確認する。Then git が運ぶファイルは原稿と最終稿だけで、`.yomiyasu/` は入らない。2 台目に置いたのは、そのファイルの写しだけを持つ `.git` のないフォルダで、テストの HOME・git の設定は一時フォルダを指す。 | 「自分を無視する `.gitignore` を作るので、git には出ません。」（`docs/tools.md`） | `tests/test_fork_start_export_actions.py::TwoDevices::test_given_the_check_ran_on_one_device_when_git_carries_the_files_then_the_record_is_not_among_them` | 同じ |
| T-02 | `verify --final 最終稿`（2 台目） | 2 台目に記録がない | Given 1 台目で run し、`git add -A` のあとに `git ls-files` が一覧にするファイルの写しだけを持つ、`.git` のない 2 台目のフォルダを作る。テストの HOME・USERPROFILE・XDG_CONFIG_HOME とグローバル git 設定は実際のものではなく一時ファイルを指す。When 2 台目で verify する。Then 終了コード 1 で、`no_record` が表示される。 | 「verify は、記録がない（`no_record`）…ときなどに、完了と扱いません」（`docs/tools.md`）、「verify: 記録がない、または記録と合わない」（`--help`、終了コード 1） | `tests/test_fork_start_export_actions.py::TwoDevices::test_given_the_check_ran_on_one_device_when_verify_on_another_then_exit_1_and_no_record` | 同じ |

## テストにしなかったこと

- `end` と `export` の終了コードの仕様はツール自身の `--help` にありますが、`docs/tools.md` の「終了コード」の説明は `run` と `verify` についてだけです。これは文書の抜けとしてここに記録します。未決の振る舞いではありません。
- 記録のフォルダを手で別の端末へコピーした場合は、何が起きるかを示す仕様の文がないため、行にしていません。
- 同じ端末で 2 つのセッションを動かす `start --session` も、何が起きるかを示す仕様の文がないため、行にしていません。

この文書の文章は Codex が書いた。