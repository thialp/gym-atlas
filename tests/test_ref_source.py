def test_ref_source_row_count(con):
    assert con.execute("select count(*) from ref_source").fetchone()[0] == 86


def test_ref_source_columns(con):
    cols = [r[0] for r in con.execute(
        "select column_name from information_schema.columns "
        "where table_name = 'ref_source' order by ordinal_position").fetchall()]
    assert cols == ["source_id", "title", "publisher", "url", "license", "accessed_on", "use"]


def test_ref_source_loads_from_any_cwd(tmp_path, monkeypatch):
    from gym_atlas.build import build_database
    monkeypatch.chdir(tmp_path)
    con = build_database()
    assert con.execute("select count(*) from ref_source").fetchone()[0] == 86
    con.close()


def test_license_is_a_license_not_the_use(con):
    """The license column holds the terms a source states; how Gym Atlas uses the
    source is the use column. A paper with no stated license says so."""
    bad = con.execute("""select source_id from ref_source
        where lower(license) in ('facts cited', 'copied', 'studied only')""").fetchall()
    assert bad == []
    assert con.execute("""select count(*) from ref_source
        where license = 'not stated; facts cited' and use <> 'facts cited'""").fetchone()[0] == 0
