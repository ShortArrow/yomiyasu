# 利用者の行動の表（yomiyasu_check.py の run と verify）

利用者が `run` と `verify` で取れる行動を、結果を左右する状態とともに並べ、各行を Given / When / Then で書いた表です。「試験」の欄は、その行を固定している試験です。「なし」は、固定する試験がまだないことを表します。「今の動き」は、いまの動きが Then と同じか、違うかを表します。違う行は、`tests/test_fork_user_actions_table.py` の中で、期待される失敗として印を付けた試験が見張ります。

表と試験の結びつきは `tests/test_fork_user_actions_table.py` が確かめます。「試験」の欄の試験が実在すること、表の行と新しい試験の名乗りが食い違わないこと、「違う」の行に印のある試験があることを調べます。

この表が扱うのは、検査記録を作る `run` と、記録を照らす `verify` の 2 つだけです。ほかのコマンド（`start`・`export`・`lint`・`diff` ほか）と、2 台の端末や、ネットワークがない状態の行は、まだ書いていません。

| ID | 行動 | 状態 | Given / When / Then | 試験 | 今の動き |
|---|---|---|---|---|---|
| B-01 | `run --final --material` | 初回（記録なし） | Given 状態フォルダが空で、最終稿と資料がある。When run を実行する。Then 終了コード 0 で、記録を 1 件書き、1 行目に「新規作成、1回目」と出す。 | `tests/test_fork_user_actions_table.py::TestUnpinnedCells::test_given_no_record_when_run_then_exit_0_and_one_record_is_written` | 同じ |
| B-02 | 同じ `run` を繰り返す | 記録がある | Given B-01 のあと。When 同じ最終稿でもう一度 run する。Then 終了コード 0 で、同じ実行の 2 回目として記録を足す。 | `tests/test_fork_user_actions_table.py::TestUnpinnedCells::test_given_a_record_when_run_the_same_final_again_then_it_is_attempt_2_of_the_same_run` | 同じ |
| B-03 | `verify --final` | 記録なし | Given 記録がない。When verify を実行する。Then 終了コード 1 で、検査記録がないと言い、run を案内する。 | `tests/test_fork_user_actions_table.py::TestUnpinnedCells::test_given_no_record_when_verify_then_exit_1_and_it_says_there_is_no_record` | 同じ |
| B-04 | run のあとで最終稿を直し、`verify` | 記録がある | Given 最終稿を run したあとで直した。When 直した最終稿を verify する。Then 終了コード 1 で、記録がないと言う（直した最終稿は未検査）。 | `tests/test_fork_user_actions_table.py::TestUnpinnedCells::test_given_a_record_when_the_final_is_edited_then_verify_says_there_is_no_record` | 同じ |
| B-05 | `run --final 存在しないファイル` | 初回 | Given 最終稿のパスにファイルがない。When run を実行する。Then 終了コード 2 で、開けないと言い、記録を書かない。 | `tests/test_v200_check.py::TestCommonPromises::test_input_errors_write_nothing` | 同じ |
| B-06 | `run` に空の最終稿 | 初回 | Given 最終稿が空。When run または verify を実行する。Then 「最終稿が空です」と言い、合格として通さない。 | `tests/test_v200_check_harden.py::TestC47EmptyFinal::test_verify_does_not_accept_an_empty_body` | 同じ |
| B-07 | `run` に UTF-8 でない最終稿 | 初回 | Given 最終稿が UTF-8 でない。When run を実行する。Then 終了コード 2 で、UTF-8 として読めないと言い、記録を書かない。 | `tests/test_v200_check.py::TestCommonPromises::test_input_errors_write_nothing` | 同じ |
| B-08 | `run --final フォルダ` | 初回（Windows） | Given 最終稿のパスがフォルダ。When run を実行する。Then 終了コード 2 で、ファイルでないことが分かる文を出す。 | `tests/test_fork_user_actions_table.py::TestUnpinnedCells::test_given_the_final_is_a_folder_when_run_then_the_message_does_not_blame_permission` | 違う（Windows では「ファイルを開けません（Permission denied）」と出て、権限の問題に見える。直すのは上流の `scripts/` なので、案は `references/local/upstream-proposals.txt` に書く） |
| B-09 | `run --doc-type 知らない値` | 初回 | Given 種類に知らない値を渡す。When run を実行する。Then 終了コード 2 で、使える値を並べ、記録を書かない。 | `tests/test_fork_user_actions_table.py::TestUnpinnedCells::test_given_an_unknown_doc_type_when_run_then_exit_2_and_the_allowed_values_are_listed` | 同じ |
| B-10 | `run --fail-on 知らない値` | 初回 | Given --fail-on に知らない値を渡す。When run を実行する。Then 終了コード 2 で、使える値は meaning-risk・warn・error だと言う。 | `tests/test_v200_check.py::TestCommonPromises::test_fail_on_values_ignore_case_and_underscore` | 同じ |
| B-11 | `run --no-record` | 初回 | Given --no-record を付ける。When run を実行する。Then 終了コード 0 で検査はするが記録は書かず、「記録: なし（--no-record）」と言う。 | `tests/test_v200_check.py::TestRecordingFailures::test_k27_no_record_option` | 同じ |
| B-12 | `run`（状態フォルダに書けない） | 権限がない | Given 状態フォルダに書けない。When run を実行する。Then 検査の結果は出し、記録を書けなかったと言う（reason=not_writable）。 | `tests/test_v200_check.py::TestRecordingFailures::test_k26_unwritable_state_folder` | 同じ |
| B-13 | `verify` | 記録が壊れている | Given 記録が JSON として読めない、または空。When verify を実行する。Then 終了コード 1 で invalid_record と言う。 | `tests/test_v200_check.py::TestVerifyDetails::test_broken_and_empty_records_are_invalid` | 同じ |
| B-14 | 壊れた記録のあとで `run`、`verify` | 記録が壊れている | Given 記録が壊れている。When もう一度 run して verify する。Then 新しい記録で終了コード 0 になる。 | `tests/test_fork_user_actions_table.py::TestUnpinnedCells::test_given_a_damaged_record_when_run_again_then_verify_uses_the_new_record` | 同じ |
| B-15 | `verify` | 同じ最終稿の記録が別の原文で複数ある | Given 同じ最終稿を別の原文で 2 回 run した。When verify を実行する。Then 終了コード 1 で ambiguous と言い、--run-id か --source を付けるよう案内する。 | `tests/test_v200_check.py::TestRunThenVerify::test_k16_same_final_from_two_sources_is_ambiguous` | 同じ |
| B-16 | `run --final -`（標準入力） | 初回 | Given 標準入力が UTF-8 でない。When run を実行する。Then 終了コード 2 で標準入力が読めないと言う。 | `tests/test_v200_check.py::TestVerifyDetails::test_non_utf8_stdin_is_an_input_error` | 同じ |
| B-17 | `run --timeout 0` や `abc` | 初回 | Given --timeout に 0 以下や数でない値を渡す。When run を実行する。Then 終了コード 2 で、0 より大きい秒数を求め、記録を書かない。 | `tests/test_v200_check.py::TestCommonPromises::test_input_errors_write_nothing` | 同じ |
| B-18 | `run --final` だけ | 初回 | Given --source も --material も付けない。When run を実行する。Then 終了コード 2 で使い方を出し、記録を書かない。 | `tests/test_fork_user_actions_table.py::TestUnpinnedCells::test_given_neither_source_nor_material_when_run_then_exit_2_with_usage_and_no_record` | 同じ |
| B-19 | `run --final フォルダ` | 初回（Linux・macOS） | Given 最終稿のパスがフォルダ。When run を実行する。Then 終了コード 2 で、権限の問題とは言わず、記録を書かない。 | `tests/test_fork_user_actions_table.py::TestUnpinnedCells::test_given_the_final_is_a_folder_when_run_on_linux_or_macos_then_it_exits_2_without_blaming_permission` | 同じ（Windows の PC では走らず、CI の Linux と macOS のジョブで確かめる） |
