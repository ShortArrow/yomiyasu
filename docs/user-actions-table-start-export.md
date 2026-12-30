# 利用者の行動の表（start・end・export、ネットワークなし、2 台の端末）

`docs/user-actions-table.md`（`run` と `verify`）と `docs/user-actions-table-lint-diff.md`（`lint` と `diff`）の続きで、`start`・`end`・`export`、ネットワークがないとき、2 台の端末で使うときの行動を Given / When / Then で書いた表です。各行に、その行の Then が出てくる仕様の文（`docs/tools.md` の文）を書きます。仕様の文がない行は「未決」とし、試験を作りません。仕様に書かれていない振る舞いを試験で決めないためです。

表と試験の結びつきは `tests/test_fork_start_export_actions.py` が確かめます。「試験」の欄の試験が実在すること、試験が docstring で名乗る行の ID が表にあること、「未決」の行に試験がないことを調べます。

ここでいう「2 台の端末」は、同じリポジトリを git で別の端末に運んで使う場合です。同じ端末の中の 2 つのセッションは扱いません。

| ID | 行動 | 状態 | Given / When / Then | 仕様の文（docs/tools.md） | 試験 | 今の動き |
|---|---|---|---|---|---|---|
| S-01 | `start --source 原稿 --final 最終稿` | 初回 | Given 原稿と最終稿のファイルがある。When start する。Then 終了コード 0 で、原稿を登録し、登録のファイルを 1 つ作る。 | 「端末で `python3 -B /path/to/yomiyasu/scripts/yomiyasu_check.py start --source docs/draft.md` を実行します。」（登録のしかた） | `tests/test_fork_start_export_actions.py::StartAndEnd::test_given_a_draft_when_start_then_exit_0_and_the_draft_is_registered` | 同じ |
| S-02 | `start --source -`（標準入力） | 初回 | Given 標準入力に原稿を渡す。When `--source -` で start する。Then 終了コード 2 で、標準入力は使えないと言う。 | 「check の start と export は標準入力を使えません。」、「2が使い方か入力の誤り」 | `tests/test_fork_start_export_actions.py::StartAndEnd::test_given_text_on_stdin_when_start_with_a_dash_then_exit_2` | 同じ |
| S-03 | `end --source 原稿` | 登録がある | Given start で登録した原稿がある。When end する。Then 終了コード 0 で、登録を終えたと言う。続けてもう一度 end すると、登録が見つからないと言う。 | 「`yomiyasu_check.py end --source docs/draft.md` で登録を終えられます。」 | `tests/test_fork_start_export_actions.py::StartAndEnd::test_given_a_registered_draft_when_end_then_exit_0_and_the_draft_is_no_longer_registered` | 同じ |
| S-04 | `end --source 原稿` | 登録がない | Given 登録していない原稿。When end する。Then 終了コードは仕様に書かれていない。 | なし（終了コードの一覧は run と verify の分だけで、end は触れていない） | なし（未決） | 終了コード 1 で、登録が見つからないと言う |
| E-01 | `export --final 最終稿` | 検査したあと | Given run で検査した最終稿。When export する。Then 終了コード 0 で、`.yomiyasu/exports/` の下に、最終稿と同じバイト列の写しを 1 つ作る。 | 「写しは `.yomiyasu/exports/` にでき、検査した最終稿と同じバイト列です。」 | `tests/test_fork_start_export_actions.py::Export::test_given_a_checked_final_when_export_then_the_copy_has_the_same_bytes_under_exports` | 同じ |
| E-02 | `export --final 最終稿` | 検査のあとに最終稿を書き換えた | Given run で検査したあとに最終稿を変えた。When export する。Then 写しを作らない。 | 「照合が合わないときは写しを作りません。」 | `tests/test_fork_start_export_actions.py::Export::test_given_a_final_changed_after_the_check_when_export_then_no_copy_is_made` | 同じ（終了コードは 1） |
| E-03 | `export --final 最終稿` | 検査していない | Given run していない最終稿。When export する。Then 写しを作らない。 | 「照合が合わないときは写しを作りません。」 | なし（確かめていない。試験は書いたが、壊れ方を 3 通り当てても落ちず、検査として働くと確かめられなかったので外した） | 同じ（記録がないと言い、終了コードは 1） |
| E-04 | `export --final -`（標準入力） | 検査したあと | Given 標準入力に最終稿を渡す。When `--final -` で export する。Then 終了コード 2 で、標準入力は使えないと言い、写しを作らない。 | 「check の start と export は標準入力を使えません。」、「2が使い方か入力の誤り」 | `tests/test_fork_start_export_actions.py::Export::test_given_text_on_stdin_when_export_with_a_dash_then_exit_2` | 同じ |
| E-05 | `export --final 最終稿` | 検査したあと | Given run で検査した最終稿。When export する。Then 出力が、合格の判定ではないと言う。 | 「写しができても、合格の判定ではありません。」 | `tests/test_fork_start_export_actions.py::Export::test_given_a_copy_was_made_when_export_then_the_output_says_it_is_not_a_pass` | 同じ |
| E-06 | `export --final 最終稿` | 写しを作れない（E-02、E-03） | Given 照合が合わない最終稿。When export する。Then 終了コードは仕様に書かれていない。 | なし（verify の終了コードは書かれているが、export は触れていない） | なし（未決） | 終了コード 1 になる |
| N-01 | start・run・verify・export・end | ネットワークにつながらない | Given どの接続も失敗する環境。When 5 つのコマンドを順に実行する。Then どれも、つながるときと同じ終了コード 0 で終わり、写しもできる。 | 「記録には原稿の写しが入りますが、外へは送りません。」 | `tests/test_fork_start_export_actions.py::NoNetwork::test_given_an_unreachable_network_when_the_commands_run_then_each_gives_its_usual_exit_code` | 同じ |
| T-01 | run のあとに git で別の端末へ運ぶ | 1 台目で検査した | Given 1 台目で run した。When git が運ぶファイルを数える。Then 原稿と最終稿だけで、`.yomiyasu/` は入らない。 | 「自分を無視する `.gitignore` を作るので、git には出ません。」 | `tests/test_fork_start_export_actions.py::TwoDevices::test_given_the_check_ran_on_one_device_when_git_carries_the_files_then_the_record_is_not_among_them` | 同じ |
| T-02 | `verify --final 最終稿`（2 台目） | 2 台目に記録がない | Given 1 台目で run し、git が運ぶファイルだけを 2 台目に置いた。When 2 台目で verify する。Then 終了コード 1 で、記録がない（`no_record`）と言う。 | 「verify は、記録がない（`no_record`）…ときなどに、完了と扱いません。」、「1が…verify で記録がないか合わない」 | `tests/test_fork_start_export_actions.py::TwoDevices::test_given_the_check_ran_on_one_device_when_verify_on_another_then_exit_1_and_no_record` | 同じ |

## 試験にしなかったこと

- E-03 は、試験を外してある。記録のない最終稿に export したとき、写しを作らないことは、手で動かして確かめた（終了コード 1、`.yomiyasu/exports/` はできない）。試験にするために、写しを作ってしまう壊れ方を 3 通り当てたが、どれも試験を落とせなかった。当てたのは、検査のあとに書き換えた最終稿と同じ扱いにする壊れ方、記録がないときも検査を実行した結果とみなす壊れ方、記録がないとき早く戻る前に写しを作る壊れ方である。
- N-01 の仕様の文は「外へは送りません」で、つながらないときの動きを直接は書いていません。この行は、外へ送らないなら、つながらなくても同じに動く、という読みを試験にしたものです。読みが違うと言われたら、この行を「未決」に直します。
- 2 台の端末で記録をフォルダごと手で写したときは、仕様に書かれていないので、行にしていません。
- 2 つのセッションを同じ端末で動かしたときの `start --session` は、振る舞いの文が「取り違えを避けたいときは指定します」だけなので、行にしていません。
