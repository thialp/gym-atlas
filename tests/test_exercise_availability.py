"""int_gym_exercise_available: the in-scope exercises each gym's equipment allows."""
import pytest
from gym_atlas.build import build_database, run_data_tests

COLUMNS = ["gym_id", "exercise_id", "primary_equipment_type_id", "used_equipment_type_ids", "via"]


def _failing(con):
    return {r.name: r.failing_rows for r in run_data_tests(con)}["gym_exercise_available_rules"]


def _gym(tmp_path, equipment):
    """Build with one sample gym whose equipment is listed as (type name, quantity)."""
    (tmp_path / "input_gym.csv").write_text(
        "gym_id,name,kind\r\ngym_sample_x,Sample club X,sample real\r\n", encoding="utf-8")
    (tmp_path / "input_gym_equipment.csv").write_text(
        "gym_id,raw_name,quantity\r\n" + "".join(f"gym_sample_x,{n},{q}\r\n" for n, q in equipment),
        encoding="utf-8")
    con = build_database(samples_dir=str(tmp_path))
    unmatched = con.execute("select raw_name from int_gym_equipment_match "
                            "where equipment_type_id is null").fetchall()
    assert unmatched == []
    return con


def _available(con):
    return {r[0]: r[1:] for r in con.execute(
        "select exercise_id, primary_equipment_type_id, used_equipment_type_ids, via "
        "from int_gym_exercise_available where gym_id = 'gym_sample_x'").fetchall()}


def test_columns(con):
    cols = [r[0] for r in con.execute(
        "select column_name from information_schema.columns "
        "where table_name = 'int_gym_exercise_available' order by ordinal_position").fetchall()]
    assert cols == COLUMNS


def test_gym_without_any_bench_gets_no_exercise_that_needs_one(tmp_path):
    con = _gym(tmp_path, [("dumbbells", 2), ("cable crossover", 1), ("lat pulldown", 1),
                          ("chest press machine", 1)])
    rows = con.execute("""select a.exercise_id from int_gym_exercise_available a
        join bridge_exercise_equipment b
          on b.exercise_id = a.exercise_id and b.requirement in ('primary', 'also needed')
        join dim_equipment_type t on t.equipment_type_id = b.equipment_type_id
        where t.category = 'bench or rack'""").fetchall()
    assert rows == []
    available = _available(con)
    assert "ex_dumbbell_bench_press" not in available
    assert "ex_flat_bench_cable_fly" not in available
    assert "ex_lat_pulldown" in available
    assert _failing(con) == 0


def test_adjustable_bench_stands_in_for_a_flat_bench(tmp_path):
    con = _gym(tmp_path, [("dumbbells", 1), ("adjustable bench", 1)])
    available = _available(con)
    assert available["ex_dumbbell_bench_press"] == (
        "eqt_dumbbells", "eqt_bench_adjustable; eqt_dumbbells", "primary and substitute")
    # the adjustable bench is itself the also-needed type here: no substitute
    assert available["ex_incline_dumbbell_press"] == (
        "eqt_dumbbells", "eqt_bench_adjustable; eqt_dumbbells", "primary")
    assert _failing(con) == 0


def test_utility_bench_does_not_stand_in_for_a_flat_bench(tmp_path):
    con = _gym(tmp_path, [("dumbbells", 1), ("upright utility bench", 1)])
    available = _available(con)
    assert "ex_dumbbell_bench_press" not in available
    assert "ex_incline_dumbbell_press" not in available


def test_flat_bench_present_is_used_directly(tmp_path):
    con = _gym(tmp_path, [("dumbbells", 1), ("flat bench", 1), ("adjustable bench", 1)])
    assert _available(con)["ex_dumbbell_bench_press"] == (
        "eqt_dumbbells", "eqt_bench_flat; eqt_dumbbells", "primary")


def test_an_alternative_type_makes_the_exercise_available(tmp_path):
    con = _gym(tmp_path, [("dual adjustable pulley", 1), ("flat bench", 1)])
    assert _available(con)["ex_flat_bench_cable_fly"] == (
        "eqt_cable_crossover", "eqt_bench_flat; eqt_dual_adjustable_pulley", "alternative")
    assert _failing(con) == 0


def test_quantity_zero_is_not_present(tmp_path):
    con = _gym(tmp_path, [("dumbbells", 1), ("flat bench", 0)])
    assert "ex_dumbbell_bench_press" not in _available(con)


def test_out_of_scope_exercises_never_appear(con):
    assert con.execute("""select count(*) from int_gym_exercise_available a
        join dim_exercise e using (exercise_id) where not e.in_scope""").fetchone()[0] == 0


def test_sample_gyms(con):
    counts = dict(con.execute("select gym_id, count(*) from int_gym_exercise_available "
                              "group by gym_id").fetchall())
    assert set(counts) == {"gym_sample_a", "gym_sample_b"}
    assert all(n > 0 for n in counts.values())
    # Sample club A has a decline and a preacher curl bench, no flat or adjustable bench
    rows = con.execute("""select exercise_id from int_gym_exercise_available
        where gym_id = 'gym_sample_a' and (used_equipment_type_ids like '%eqt_bench_flat%'
                                           or used_equipment_type_ids like '%eqt_bench_adjustable%')""").fetchall()
    assert rows == []
    assert con.execute("""select count(*) from int_gym_exercise_available
        where gym_id = 'gym_sample_a' and exercise_id = 'ex_decline_dumbbell_bench_press'""").fetchone()[0] == 1


def test_two_builds_give_identical_rows():
    a = build_database()
    b = build_database()
    q = "select * from int_gym_exercise_available order by gym_id, exercise_id"
    assert a.execute(q).fetchall() == b.execute(q).fetchall()
    a.close()
    b.close()


def test_data_test_passes_on_samples_and_fixture(con, con_fixture):
    assert _failing(con) == 0
    assert _failing(con_fixture) == 0


@pytest.mark.parametrize("statement, expected", [
    # an out-of-scope exercise
    ("""insert into int_gym_exercise_available
        select 'gym_sample_a', exercise_id, null, 'eqt_dumbbells', 'primary'
        from dim_exercise where not in_scope limit 1""", 1),
    # the gym has neither the primary type nor an alternative, nor the flat bench
    ("""insert into int_gym_exercise_available values
        ('gym_sample_b', 'ex_dumbbell_bench_press', 'eqt_dumbbells', 'eqt_bench_flat; eqt_dumbbells',
         'primary')""", 2),
    # a row the equipment allows is missing
    ("""delete from int_gym_exercise_available
        where gym_id = 'gym_sample_a' and exercise_id = 'ex_lat_pulldown'""", 1),
    # the same pair twice
    ("""insert into int_gym_exercise_available select * from int_gym_exercise_available
        where gym_id = 'gym_sample_a' and exercise_id = 'ex_lat_pulldown'""", 2),
    # wrong via, wrong primary type
    ("""update int_gym_exercise_available set via = 'alternative'
        where gym_id = 'gym_sample_a' and exercise_id = 'ex_lat_pulldown'""", 1),
    ("""update int_gym_exercise_available set primary_equipment_type_id = 'eqt_dumbbells'
        where gym_id = 'gym_sample_a' and exercise_id = 'ex_lat_pulldown'""", 1),
    # used types differ from what the gym has for the exercise
    ("""update int_gym_exercise_available set used_equipment_type_ids = 'eqt_lat_pulldown; eqt_treadmill'
        where gym_id = 'gym_sample_a' and exercise_id = 'ex_lat_pulldown'""", 1),
])
def test_data_test_catches_bad_rows(con, statement, expected):
    con.execute(statement)
    assert _failing(con) == expected
