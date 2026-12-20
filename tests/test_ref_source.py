def test_ref_source_has_22_rows(con):
    assert con.execute("select count(*) from ref_source").fetchone()[0] == 22


def test_ref_source_columns(con):
    cols = [r[0] for r in con.execute(
        "select column_name from information_schema.columns "
        "where table_name = 'ref_source' order by ordinal_position").fetchall()]
    assert cols == ["source_id", "title", "publisher", "url", "license", "accessed_on", "use"]


def test_ref_source_loads_from_any_cwd(tmp_path, monkeypatch):
    from gym_atlas.build import build_database
    monkeypatch.chdir(tmp_path)
    con = build_database()
    assert con.execute("select count(*) from ref_source").fetchone()[0] == 22
    con.close()
