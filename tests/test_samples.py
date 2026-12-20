"""The public sample gyms (data/samples): types and counts only."""
from pathlib import Path

import pytest

from gym_atlas.build import build_database, run_data_tests

SAMPLE_GYMS = {
    "gym_sample_a": "Sample club A",
    "gym_sample_b": "Sample club B, a large US club chain",
}


def _failing(con, name):
    return {r.name: r.failing_rows for r in run_data_tests(con)}[name]


def test_both_sample_gyms_present(con):
    rows = con.execute("select gym_id, name, kind from input_gym order by gym_id").fetchall()
    assert rows == [(g, n, "sample real") for g, n in sorted(SAMPLE_GYMS.items())]


def test_every_sample_row_matches_by_exact_alias(con):
    n = con.execute("select count(*) from input_gym_equipment").fetchone()[0]
    assert n > 0
    bad = con.execute(
        "select gym_id, raw_name, match_method from int_gym_equipment_match "
        "where match_method <> 'exact alias'").fetchall()
    assert bad == []
    assert con.execute("select count(*) from int_gym_equipment_match").fetchone()[0] == n


def test_each_sample_gym_has_equipment(con):
    gyms = {r[0] for r in con.execute(
        "select distinct gym_id from input_gym_equipment where quantity > 0").fetchall()}
    assert gyms == set(SAMPLE_GYMS)


def test_sample_data_tests_pass(con):
    for name in ("samples_allow_list", "input_gym_equipment_keys"):
        assert _failing(con, name) == 0


def _write_samples(tmp_path, gyms, equipment):
    (tmp_path / "input_gym.csv").write_text(
        "gym_id,name,kind\r\n" + "".join(f"{r}\r\n" for r in gyms), encoding="utf-8")
    (tmp_path / "input_gym_equipment.csv").write_text(
        "gym_id,raw_name,quantity\r\n" + "".join(f"{r}\r\n" for r in equipment), encoding="utf-8")
    return build_database(samples_dir=str(tmp_path))


@pytest.mark.parametrize("gym_row", [
    "gym_sample_x,Sample club X,sample real",
    "gym_sample_y,\"Sample club Y, a large US club chain\",sample real",
])
def test_allowed_gym_rows_pass(tmp_path, gym_row):
    gym_id = gym_row.split(",")[0]
    con = _write_samples(tmp_path, [gym_row], [f"{gym_id},treadmill,1"])
    assert _failing(con, "samples_allow_list") == 0


@pytest.mark.parametrize("gym_row", [
    "gym_sample_x,Exampleville Fitness,sample real",
    "gym_sample_x,Sample club X of Exampleville,sample real",
    "gym_sample_x,sample club x,sample real",
    "gym_sample_x,Sample club XY,sample real",
    "gym_sample_x,\"Sample club X, a club in Exampleville\",sample real",
    "gym_sample_x,,sample real",
])
def test_gym_name_outside_allow_list_fails(tmp_path, gym_row):
    con = _write_samples(tmp_path, [gym_row], ["gym_sample_x,treadmill,1"])
    assert _failing(con, "samples_allow_list") == 1


@pytest.mark.parametrize("gym_id", ["gym_x", "gym_sample_xy", "gym_sample_X", "gym_exampleville",
                                    "gym_sample_x-01", "gym_fixture_2"])
def test_gym_id_outside_allow_list_fails(tmp_path, gym_id):
    con = _write_samples(tmp_path, [f"{gym_id},Sample club X,sample real"],
                         [f"{gym_id},treadmill,1"])
    # once in input_gym, once in input_gym_equipment
    assert _failing(con, "samples_allow_list") == 2


def test_raw_name_outside_type_list_fails(tmp_path):
    con = _write_samples(tmp_path, ["gym_sample_x,Sample club X,sample real"],
                         ["gym_sample_x,treadmill,1", "gym_sample_x,Leg-Press,2",
                          "gym_sample_x,Exampleville rope 03,1"])
    assert _failing(con, "samples_allow_list") == 2


def test_equipment_key_rules(tmp_path):
    con = _write_samples(tmp_path, ["gym_sample_x,Sample club X,sample real"],
                         ["gym_sample_x,treadmill,1", "gym_sample_x,treadmill,2", ",elliptical,1",
                          "gym_sample_y,elliptical,1"])
    # duplicate pair, null gym_id, unknown gym_sample_y
    assert _failing(con, "input_gym_equipment_keys") == 3


def test_fixture_exemption_needs_fixture_gym_id(tmp_path):
    # kind 'test fixture' alone does not exempt a gym from the type-name rule.
    con = _write_samples(tmp_path, ["gym_sample_x,Sample club X,test fixture"],
                         ["gym_sample_x,Leg-Press,1", "gym_sample_x,treadmill,1"])
    assert _failing(con, "samples_allow_list") == 1


def test_fixture_gym_is_exempt(tmp_path):
    con = _write_samples(tmp_path, ["gym_fixture,Fixture gym,test fixture"],
                         ["gym_fixture,Leg-Press,1"])
    assert _failing(con, "samples_allow_list") == 0


def test_fixture_gym_id_with_other_kind_not_exempt(tmp_path):
    # name rule and type-name rule both apply
    con = _write_samples(tmp_path, ["gym_fixture,Fixture gym,sample real"],
                         ["gym_fixture,Leg-Press,1"])
    assert _failing(con, "samples_allow_list") == 2


def test_gym_key_rules(tmp_path):
    con = _write_samples(tmp_path,
                         ["gym_sample_x,Sample club X,sample real", "gym_sample_x,Sample club X,sample real",
                          ",Sample club N,sample real", "gym_sample_y,Sample club Y,made up",
                          "gym_sample_z,Sample club Z,"],
                         ["gym_sample_x,treadmill,1"])
    # duplicate gym_sample_x, null gym_id, bad kind for gym_sample_y, null kind for gym_sample_z
    assert _failing(con, "input_gym_keys") == 4


def test_gym_keys_pass_on_samples(con):
    assert _failing(con, "input_gym_keys") == 0
