from gym_atlas.build import build_database, run_data_tests, main


def test_empty_build_runs(tmp_path):
    con = build_database(samples_dir=str(tmp_path))
    assert all(r.failing_rows == 0 for r in run_data_tests(con))


def test_main_returns_zero_when_clean(tmp_path):
    assert main(out_dir=str(tmp_path)) == 0


def test_data_test_wrapper_handles_trailing_comments(tmp_path):
    (tmp_path / "a_comment_no_semicolon.sql").write_text(
        "select 1 as x union all select 2\n-- note\n", encoding="utf-8")
    (tmp_path / "b_semicolon_then_comment.sql").write_text(
        "select 1 as x; -- note\n", encoding="utf-8")
    (tmp_path / "c_semicolon_comment_lines.sql").write_text(
        "select 1 as x where false;\n-- note\n-- another\n", encoding="utf-8")
    con = build_database()
    results = {r.name: r.failing_rows for r in run_data_tests(con, tests_dir=str(tmp_path))}
    assert results == {
        "a_comment_no_semicolon": 2,
        "b_semicolon_then_comment": 1,
        "c_semicolon_comment_lines": 0,
    }
