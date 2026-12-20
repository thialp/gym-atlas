"""Cardio MET values from the 2024 Adult Compendium of Physical Activities (ref_cardio_met)."""
import csv
import importlib.util
import subprocess
import sys

import pytest
from gym_atlas.build import REPO_ROOT, run_data_tests

COLUMNS = ["equipment_type_id", "compendium_code", "activity_description", "met", "is_estimated",
           "exercise_id", "source_id"]
CSV = REPO_ROOT / "data" / "reference" / "ref_cardio_met.csv"


@pytest.fixture(scope="module")
def mk():
    """tools/make_cardio_met.py as a module (importing it writes nothing)."""
    spec = importlib.util.spec_from_file_location(
        "make_cardio_met", REPO_ROOT / "tools" / "make_cardio_met.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _failing(con):
    return {r.name: r.failing_rows for r in run_data_tests(con)}["cardio_met_rules"]


def _csv_rows():
    with CSV.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_columns_and_types(con):
    cols = con.execute("select column_name, data_type from information_schema.columns "
                       "where table_name = 'ref_cardio_met' order by ordinal_position").fetchall()
    assert [c[0] for c in cols] == COLUMNS
    assert dict(cols)["compendium_code"] == "VARCHAR"
    assert dict(cols)["met"] == "DECIMAL(4,1)"
    assert dict(cols)["is_estimated"] == "BOOLEAN"


def test_make_cardio_met_reproduces_csv(tmp_path):
    """tools/make_cardio_met.py is how ref_cardio_met.csv is written."""
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "make_cardio_met.py"), str(tmp_path)],
                   check=True)
    rel = "data/reference/ref_cardio_met.csv"
    assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes(), rel


def test_rules_pass(con):
    assert _failing(con) == 0


def test_rules_catch_bad_rows(con):
    con.execute("""insert into ref_cardio_met values
        ('eqt_leg_extension', '02048', 'x', 5.0, false, null, 'src_compendium_2024'),
        ('eqt_elliptical', '2048', 'x', 5.0, false, null, 'src_compendium_2024'),
        ('eqt_rower', '99998', 'x', 0.0, false, null, 'src_compendium_2024'),
        ('eqt_rower', '99997', 'x', 5.0, false, null, 'src_gym_atlas'),
        ('eqt_rower', '99996', ' ', 5.0, false, null, 'src_compendium_2024'),
        ('eqt_rower', '99995', 'x', 5.0, false, 'ex_elliptical', 'src_compendium_2024'),
        ('eqt_rower', '99994', 'x', 5.0, false, null, 'src_compendium_2024'),
        ('eqt_rower', '99994', 'x', 5.0, false, null, 'src_compendium_2024'),
        ('eqt_rower', '99993', 'x', 5.0, null, null, 'src_compendium_2024')""")
    assert _failing(con) == 9


def test_values_exactly_as_published(mk):
    """Every committed code and MET equals the frozen copy read from the Compendium."""
    rows = _csv_rows()
    assert rows
    for r in rows:
        assert r["compendium_code"] in mk.PUBLISHED, r["compendium_code"]
        assert r["met"] == mk.PUBLISHED[r["compendium_code"]][0], r["compendium_code"]


def test_every_published_value_has_a_reference(mk):
    """Each frozen code carries where it was read (Compendium section and page)."""
    for code, (met, reference) in mk.PUBLISHED.items():
        assert len(code) == 5 and code.isdigit(), code
        assert float(met) > 0 and met == f"{float(met):.1f}", code
        assert reference.strip(), code


def test_every_cardio_type_has_a_row_or_is_listed_as_no_entry(con, mk):
    cardio = {r[0] for r in con.execute(
        "select equipment_type_id from dim_equipment_type where category = 'cardio'").fetchall()}
    with_rows = {r[0] for r in con.execute(
        "select distinct equipment_type_id from ref_cardio_met").fetchall()}
    assert set(mk.NO_ENTRY) <= cardio
    assert not (set(mk.NO_ENTRY) & with_rows)
    assert cardio == with_rows | set(mk.NO_ENTRY)
    assert all(reason.strip() for reason in mk.NO_ENTRY.values())


def test_main_types_have_rows(con):
    with_rows = {r[0] for r in con.execute(
        "select distinct equipment_type_id from ref_cardio_met").fetchall()}
    for eqt in ("eqt_treadmill", "eqt_elliptical", "eqt_rower", "eqt_stair_climber", "eqt_bike_upright"):
        assert eqt in with_rows, eqt


def test_is_estimated_follows_the_compendium_red_codes(con, mk):
    """The Compendium shows estimated MET values with the code in red; of the codes
    used here only 12412 (curved treadmill run, 7.0 to 7.9 mph) is one."""
    assert mk.ESTIMATED == {"12412"}
    assert mk.ESTIMATED <= set(mk.PUBLISHED)
    rows = con.execute("select compendium_code from ref_cardio_met where is_estimated").fetchall()
    assert [r[0] for r in rows] == ["12412"]
    assert con.execute("select count(*) from ref_cardio_met where is_estimated is null").fetchone()[0] == 0
