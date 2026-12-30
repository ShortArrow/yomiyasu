# 利用者の行動の表（yomiyasu_lint.py と yomiyasu_diff.py）

`docs/user-actions-table.md`（`run` と `verify`）の続きで、`lint` と `diff` の行動を Given / When / Then で書いた表です。各行に、その行の Then が出てくる仕様の文（`docs/tools.md` の文）を書きます。仕様の文がない行は「未決」とし、試験を作りません。仕様に書かれていない振る舞いを試験で決めないためです。

表と試験の結びつきは `tests/test_fork_lint_diff_actions.py` が確かめます。「試験」の欄の試験が実在すること、試験が docstring で名乗る行の ID が表にあること、「未決」の行に試験がないことを調べます。

この表がまだ扱わないのは、`start`・`export`、2 台の端末、ネットワークがないときです。

| ID | 行動 | 状態 | Given / When / Then | 仕様の文（docs/tools.md） | 試験 | 今の動き |
|---|---|---|---|---|---|---|
| L-01 | `lint 文.md` | 候補がある（error か warn） | Given 候補が出る文章。When `--fail-on` も `--strict` も付けずに lint する。Then 終了コード 0 で、候補を出す。 | 「`--strict` か `--fail-on` を付けなければ、候補があっても終了コードは0です。」 | `tests/test_fork_lint_diff_actions.py::LintActions::test_given_candidates_when_lint_without_fail_on_then_exit_0_and_the_candidates_are_shown` | 同じ |
| L-02 | `lint 文.md --fail-on warn` | warn の候補がある | Given warn の候補が出る文章。When `--fail-on warn` を付けて lint する。Then 終了コード 1 になる。 | 「warn か error の候補があれば終了コード1を返す（CIやGitフック用。--strict と同じ）」 | `tests/test_fork_lint_diff_actions.py::LintActions::test_given_a_warn_candidate_when_lint_with_fail_on_warn_then_exit_1` | 同じ |
| L-03 | `lint 文.md --strict` | warn の候補がある | Given warn の候補が出る文章。When `--strict` を付けて lint する。Then `--fail-on warn` と同じ終了コード 1 になる。 | 同上（「--strict と同じ」） | `tests/test_fork_lint_diff_actions.py::LintActions::test_given_a_warn_candidate_when_lint_with_strict_then_exit_1` | 同じ |
| L-04 | `lint 文.md --fail-on warn` | 候補がない | Given 候補が出ない文章。When `--fail-on warn` を付けて lint する。Then 終了コード 0 になる。 | 「終了コードは、0が検査を最後まで実行して条件に当たらなかったとき」 | `tests/test_fork_lint_diff_actions.py::LintActions::test_given_no_candidates_when_lint_with_fail_on_warn_then_exit_0` | 同じ |
| L-05 | `lint 文.md --fail-on 知らない値` | 初回 | Given `--fail-on` に知らない値を渡す。When lint する。Then 終了コード 2 になる。 | 「2が使い方か入力の誤り」 | `tests/test_fork_lint_diff_actions.py::LintActions::test_given_an_unknown_fail_on_value_when_lint_then_exit_2` | 同じ |
| L-06 | `lint 存在しないファイル` | 初回 | Given 入力のパスにファイルがない。When lint する。Then 終了コード 2 になる。 | 同上 | `tests/test_fork_lint_diff_actions.py::LintActions::test_given_a_missing_file_when_lint_then_exit_2` | 同じ |
| L-07 | `lint 文.md --json` | 候補がある | Given error 1 件、warn 2 件、info 1 件の候補が出る文章。When `--json` を付けて lint する。Then JSON の `counts` が error・warn・info の件数で、`candidate_count` が全部の件数になる。 | 「JSON の `counts`（error、warn、info ごとの件数）と `candidate_count`（全部の件数）を使ってください。」 | `tests/test_fork_lint_diff_actions.py::LintActions::test_given_candidates_when_lint_with_json_then_counts_and_candidate_count_are_given` | 同じ |
| L-08 | `lint 文.md` | 候補がない | Given 候補が出ない文章。When lint する。Then 出力の 1〜3 行目が、検査を実行した旨・見直し候補の件数・意味の保持は判定しない旨になる。 | 「出力の1〜3行目は次の3行で、そのあとに見直し候補を行の順に、規則の ID を付けて並べます。」 | `tests/test_fork_lint_diff_actions.py::LintActions::test_given_no_candidates_when_lint_then_the_first_three_lines_are_the_documented_ones` | 同じ |
| L-09 | `lint -`（標準入力） | 初回 | Given 標準入力に文章を渡す。When `lint -` を実行する。Then ファイルを渡したときと同じ検査をする。 | 「lint と diff は `-`、check の run は `--stdin` の区切りの行か `-`、verify は `-` で受け取ります」 | `tests/test_fork_lint_diff_actions.py::LintActions::test_given_text_on_stdin_when_lint_dash_then_the_same_candidates_as_the_file` | 同じ |
| L-10 | `lint 空のファイル` | 初回 | Given 入力が空のファイル。When lint する。Then 仕様に書かれていない。 | なし | なし（未決） | 終了コード 0 で、候補 0 件と出る |
| D-01 | `diff 原文 最終稿 --fail-on=meaning-risk` | 意味が変わる恐れがある | Given 主語と目的語の入れ替え、数値の変化、否定の有無の変化がある 2 つの文章。When `--fail-on=meaning-risk` を付けて diff する。Then 終了コード 1 になる。 | 「数値・否定・入れ替え・文の種類の変化があれば終了コード1を返す」 | `tests/test_fork_lint_diff_actions.py::DiffActions::test_given_meaning_risks_when_diff_with_fail_on_then_exit_1` | 同じ |
| D-02 | `diff 同じ文 同じ文 --fail-on=meaning-risk` | 変更なし | Given 同じ文章を 2 つ渡す。When `--fail-on=meaning-risk` を付けて diff する。Then 終了コード 0 で、「変更なし」と言う。 | 「0が比べ終わって `--fail-on` に当たらなかったとき」、「状態は「変更なし」「変更はあるが、専用の規則に当たる見直し候補はない」「変更あり」の3つです。」 | `tests/test_fork_lint_diff_actions.py::DiffActions::test_given_the_same_text_when_diff_with_fail_on_then_exit_0_and_no_change` | 同じ |
| D-03 | `diff 原文 最終稿` | 意味が変わる恐れがある | Given D-01 と同じ 2 つの文章。When `--stance=説明` だけを付けて diff する。Then 入れ替え・数値・否定の 3 件を「意味が変わる恐れ」に並べる。 | 出力の例（「■ 意味が変わる恐れ（3件。…）」と、入れ替わった・数値が変わった・否定の有無が変わった） | `tests/test_fork_lint_diff_actions.py::DiffActions::test_given_meaning_risks_when_diff_then_the_three_documented_risks_are_listed` | 同じ |
| D-04 | `diff --endings 文.md` | 初回 | Given 1 つの文章。When `--endings` を付けて diff する。Then 比べずに、文末の種類の分布だけを出す。 | 「文末の種類（敬体・常体・立場）の分布のみを確認」 | `tests/test_fork_lint_diff_actions.py::DiffActions::test_given_a_text_when_diff_endings_then_only_the_distribution_is_shown` | 同じ |
| D-05 | `diff 原文 存在しないファイル` | 初回 | Given 2 つめのパスにファイルがない。When diff する。Then 終了コード 2 になる。 | 「2が使い方か入力の誤り」 | `tests/test_fork_lint_diff_actions.py::DiffActions::test_given_a_missing_file_when_diff_then_exit_2` | 同じ |
| D-06 | `diff 原文 最終稿`（`--fail-on` なし） | 意味が変わる恐れがある | Given D-01 と同じ 2 つの文章。When `--fail-on` を付けずに diff する。Then 終了コードは仕様に書かれていない。 | なし（lint には「付けなければ 0」の文があるが、diff の節にはない） | なし（未決） | 終了コード 0 になる |
