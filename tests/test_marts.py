"""Library marts: mart_library_exercise_muscle and mart_library_coverage."""
from gym_atlas.build import REPO_ROOT, export_marts

EXERCISE_MUSCLE_COLUMNS = [
    "exercise_id", "exercise_name", "movement_id", "laterality", "tier",
    "primary_equipment_type_id", "primary_equipment_type_name", "category",
    "alternative_count", "alternative_equipment_type_ids", "also_needed_equipment_type_ids",
    "muscle_id", "muscle_name", "common_name", "muscle_group_id", "muscle_group_name", "region",
    "layer", "part_of_muscle_id", "shown_as_muscle_id", "map_muscle_id", "view",
    "role", "involvement", "evidence", "source_id",
]
COVERAGE_COLUMNS = ["subject", "subject_id", "subject_name", "measure", "value"]
MEASURES = {
    "equipment type": ["exercises done on it", "exercises it is also needed for"],
    "muscle": ["exercises as prime mover", "exercises as synergist", "exercises as stabilizer"],
    "source": ["exercise-muscle rows", "other reference rows"],
}


def _columns(con, table):
    return [r[0] for r in con.execute(
        "select column_name from information_schema.columns where table_name = ? "
        "order by ordinal_position", [table]).fetchall()]


def _one(con, sql):
    return con.execute(sql).fetchone()[0]


# ---- mart_library_exercise_muscle --------------------------------------------

def test_exercise_muscle_columns(con):
    assert _columns(con, "mart_library_exercise_muscle") == EXERCISE_MUSCLE_COLUMNS


def test_exercise_muscle_has_one_row_per_fact_row(con):
    """The mart carries the primary equipment type and lists the alternatives in
    one column, so it does not fan out over bridge_exercise_equipment: its rows
    are exactly the fact_exercise_muscle rows, one per exercise and muscle."""
    assert _one(con, "select count(*) from mart_library_exercise_muscle") == \
        _one(con, "select count(*) from fact_exercise_muscle")
    assert _one(con, "select count(*) from (select distinct exercise_id, muscle_id "
                     "from mart_library_exercise_muscle)") == \
        _one(con, "select count(*) from fact_exercise_muscle")
    assert _one(con, """
        select count(*) from fact_exercise_muscle f
        left join mart_library_exercise_muscle m using (exercise_id, muscle_id)
        where m.role is distinct from f.role or m.involvement is distinct from f.involvement
           or m.evidence is distinct from f.evidence or m.source_id is distinct from f.source_id
    """) == 0


def test_exercise_muscle_equipment_follows_the_bridge(con):
    assert _one(con, """
        select count(*) from mart_library_exercise_muscle m
        left join bridge_exercise_equipment b
          on b.exercise_id = m.exercise_id and b.requirement = 'primary'
        where b.equipment_type_id is distinct from m.primary_equipment_type_id
    """) == 0
    assert _one(con, """
        with alt as (
            select exercise_id, count(*) as n,
                   string_agg(equipment_type_id, '; ' order by equipment_type_id) as ids
            from bridge_exercise_equipment where requirement = 'alternative' group by exercise_id
        )
        select count(*) from mart_library_exercise_muscle m left join alt using (exercise_id)
        where m.alternative_count <> coalesce(alt.n, 0)
           or m.alternative_equipment_type_ids is distinct from alt.ids
    """) == 0
    assert _one(con, "select count(*) from mart_library_exercise_muscle "
                     "where primary_equipment_type_id is null or tier is null "
                     "or muscle_group_id is null or region is null or map_muscle_id is null") == 0


def test_exercise_muscle_map_muscle_is_always_surface(con):
    """map_muscle_id is the surface muscle a body map lights for the row."""
    assert _one(con, """
        select count(*) from mart_library_exercise_muscle m
        join dim_muscle d on d.muscle_id = m.map_muscle_id
        where d.layer <> 'surface'
           or m.map_muscle_id <> coalesce(m.shown_as_muscle_id, m.muscle_id)
    """) == 0


# ---- mart_library_coverage ---------------------------------------------------

def test_coverage_columns_and_measures(con):
    assert _columns(con, "mart_library_coverage") == COVERAGE_COLUMNS
    got = con.execute("select distinct subject, measure from mart_library_coverage").fetchall()
    assert sorted(got) == sorted((s, m) for s, ms in MEASURES.items() for m in ms)


def test_coverage_lists_every_muscle_equipment_type_and_source(con):
    """Zero is allowed but every row is listed: every muscle (surface and deep),
    every equipment type (Ruling 5) and every source, with each of its measures."""
    for subject, table, key in [("muscle", "dim_muscle", "muscle_id"),
                                ("equipment type", "dim_equipment_type", "equipment_type_id"),
                                ("source", "ref_source", "source_id")]:
        n = _one(con, f"select count(*) from {table}")
        assert _one(con, f"select count(*) from mart_library_coverage where subject = '{subject}'") == \
            n * len(MEASURES[subject]), subject
        assert _one(con, f"""
            select count(*) from {table} t
            where t.{key} not in (select subject_id from mart_library_coverage
                                  where subject = '{subject}')
        """) == 0, subject
    surface = _one(con, "select count(*) from dim_muscle where layer = 'surface'")
    assert _one(con, """
        select count(distinct subject_id) from mart_library_coverage c
        join dim_muscle d on d.muscle_id = c.subject_id
        where c.subject = 'muscle' and d.layer = 'surface'
    """) == surface
    # a type with no in-scope exercise shows zero (Ruling 5)
    assert _one(con, """
        select value from mart_library_coverage
        where subject = 'equipment type' and subject_id = 'eqt_smith_machine'
          and measure = 'exercises done on it'
    """) == 0


def test_coverage_values_add_up(con):
    for role in ["prime mover", "synergist", "stabilizer"]:
        assert _one(con, f"select sum(value) from mart_library_coverage "
                         f"where measure = 'exercises as {role}'") == \
            _one(con, f"select count(*) from fact_exercise_muscle where role = '{role}'"), role
    assert _one(con, "select sum(value) from mart_library_coverage "
                     "where measure = 'exercise-muscle rows'") == \
        _one(con, "select count(*) from fact_exercise_muscle")
    assert _one(con, "select sum(value) from mart_library_coverage "
                     "where measure = 'exercises done on it'") == \
        _one(con, "select count(*) from bridge_exercise_equipment "
                  "where requirement in ('primary', 'alternative')")
    assert _one(con, "select sum(value) from mart_library_coverage "
                     "where measure = 'exercises it is also needed for'") == \
        _one(con, "select count(*) from bridge_exercise_equipment where requirement = 'also needed'")
    assert _one(con, "select count(*) from mart_library_coverage where value < 0 or value is null") == 0


def test_committed_marts_equal_the_build(con, tmp_path):
    paths = export_marts(con, str(tmp_path))
    names = sorted(p.split("/")[-1] for p in paths)
    assert "mart_library_exercise_muscle.csv" in names
    assert "mart_library_coverage.csv" in names
    assert names == sorted(p.name for p in (REPO_ROOT / "marts").glob("*.csv"))
    for name in names:
        assert (tmp_path / name).read_bytes() == (REPO_ROOT / "marts" / name).read_bytes(), name


def test_other_reference_rows_cover_every_table_with_a_source_id(con):
    """A new reference table with a source_id is counted without editing the mart
    by hand, or this test names it."""
    tables = [r[0] for r in con.execute(
        "select table_name from information_schema.columns where column_name = 'source_id' "
        "and table_name not in ('ref_source', 'fact_exercise_muscle') "
        "and table_name not like 'mart\\_%' escape '\\'").fetchall()]
    total = sum(_one(con, f"select count(source_id) from {t}") for t in tables)
    assert _one(con, "select sum(value) from mart_library_coverage "
                     "where measure = 'other reference rows'") == total
