import hashlib
import json

import pytest

from gym_atlas.build import REPO_ROOT, run_data_tests

FEDB_FILE = REPO_ROOT / "data/raw/free_exercise_db/exercises.json"
STG_COLUMNS = ["fedb_id", "name", "category", "equipment", "force", "mechanic", "level",
               "primary_muscles", "secondary_muscles", "source_id"]


def test_pinned_file_checksum():
    from gym_atlas.fetch import FEDB_SHA256
    data = FEDB_FILE.read_bytes()
    assert hashlib.sha256(data).hexdigest() == FEDB_SHA256


def test_pinned_commit_is_full_sha():
    from gym_atlas.fetch import FEDB_COMMIT
    assert len(FEDB_COMMIT) == 40 and all(c in "0123456789abcdef" for c in FEDB_COMMIT)


def test_catalog_size(con):
    assert con.execute("select count(*) from stg_free_exercise_db").fetchone()[0] >= 800


def test_raw_matches_file(con):
    n = len(json.loads(FEDB_FILE.read_text(encoding="utf-8")))
    assert con.execute("select count(*) from raw_free_exercise_db").fetchone()[0] == n
    assert con.execute("select count(*) from stg_free_exercise_db").fetchone()[0] == n


def test_staging_columns_drop_images_and_instructions(con):
    cols = [r[0] for r in con.execute(
        "select column_name from information_schema.columns "
        "where table_name = 'stg_free_exercise_db' order by ordinal_position").fetchall()]
    assert cols == STG_COLUMNS


def test_staging_muscles_are_lists(con):
    types = dict(con.execute(
        "select column_name, data_type from information_schema.columns "
        "where table_name = 'stg_free_exercise_db'").fetchall())
    assert types["primary_muscles"] == "VARCHAR[]"
    assert types["secondary_muscles"] == "VARCHAR[]"


def test_staging_source_id(con):
    assert con.execute(
        "select distinct source_id from stg_free_exercise_db").fetchall() == [("src_free_exercise_db",)]


def test_fedb_keys_pass(con):
    assert {r.name: r.failing_rows for r in run_data_tests(con)}["fedb_keys"] == 0


def test_fedb_keys_catches_duplicate_and_null(con):
    con.execute("insert into stg_free_exercise_db (fedb_id, name, source_id) "
                "select fedb_id, name, source_id from stg_free_exercise_db limit 1")
    con.execute("insert into stg_free_exercise_db (fedb_id, name, source_id) "
                "values (null, 'x', 'src_free_exercise_db')")
    assert {r.name: r.failing_rows for r in run_data_tests(con)}["fedb_keys"] >= 2


def test_fetch_rejects_bad_checksum(tmp_path, monkeypatch):
    from gym_atlas import fetch
    payload = b'[{"id": "x"}]'
    monkeypatch.setattr(fetch, "_download", lambda url: payload)
    monkeypatch.setattr(fetch, "FEDB_SHA256", "0" * 64)
    dest = tmp_path / "exercises.json"
    with pytest.raises(ValueError):
        fetch.fetch_free_exercise_db(fetch.FEDB_COMMIT, str(dest))
    assert not dest.exists()


def test_fetch_writes_and_returns_sha(tmp_path, monkeypatch):
    from gym_atlas import fetch
    payload = b'[{"id": "x"}]'
    urls = []
    monkeypatch.setattr(fetch, "_download", lambda url: urls.append(url) or payload)
    monkeypatch.setattr(fetch, "FEDB_SHA256", hashlib.sha256(payload).hexdigest())
    dest = tmp_path / "sub" / "exercises.json"
    sha = fetch.fetch_free_exercise_db(fetch.FEDB_COMMIT, str(dest))
    assert sha == hashlib.sha256(payload).hexdigest()
    assert dest.read_bytes() == payload
    assert urls == [f"https://raw.githubusercontent.com/yuhonas/free-exercise-db/{fetch.FEDB_COMMIT}/dist/exercises.json"]
