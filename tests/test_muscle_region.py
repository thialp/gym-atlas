"""Region rollup (int_muscle_region) and the exercise-region mart
(mart_library_exercise_region) that the hex body map is lit from."""

VIEWS = ["back", "deep_back", "deep_front", "front"]
RULES = ["covered", "deep_self", "part", "self", "shown_as"]
REGION_COLUMNS = ["muscle_id", "view", "region_muscle_id", "rule"]
MART_COLUMNS = [
    "exercise_id", "exercise_name", "view", "region_muscle_id", "region_name", "muscle_group_id",
    "level", "role", "contributing_muscle_ids", "contributing_count",
]


def _columns(con, table):
    return [r[0] for r in con.execute(
        "select column_name from information_schema.columns where table_name = ? "
        "order by ordinal_position", [table]).fetchall()]


def _one(con, sql, params=None):
    return con.execute(sql, params or []).fetchone()[0]


def _regions(con, exercise_id, view):
    return sorted(r[0] for r in con.execute(
        "select region_muscle_id from mart_library_exercise_region "
        "where exercise_id = ? and view = ?", [exercise_id, view]).fetchall())


def _rollup(con, muscle_id, view):
    return sorted(con.execute(
        "select region_muscle_id, rule from int_muscle_region where muscle_id = ? and view = ?",
        [muscle_id, view]).fetchall())


# ---- int_muscle_region -------------------------------------------------------

def test_rollup_columns_views_and_rules(con):
    assert _columns(con, "int_muscle_region") == REGION_COLUMNS
    assert sorted(r[0] for r in con.execute("select distinct view from int_muscle_region").fetchall()) == VIEWS
    assert sorted(r[0] for r in con.execute("select distinct rule from int_muscle_region").fetchall()) == RULES


def test_rollup_regions_are_drawn_leaves(con):
    """A region is never a parent, and a deep muscle is a region only in a deep view."""
    assert _one(con, """
        select count(*) from int_muscle_region r
        join dim_muscle d on d.muscle_id = r.region_muscle_id
        where d.muscle_id in (select part_of_muscle_id from dim_muscle where part_of_muscle_id is not null)
           or (d.layer = 'deep' and r.view in ('front', 'back'))
    """) == 0


def test_rollup_parent_maps_to_its_parts(con):
    assert _rollup(con, "mus_pectoralis_major", "front") == [
        ("mus_pectoralis_major_clavicular", "part"), ("mus_pectoralis_major_sternal", "part")]
    assert _rollup(con, "mus_deltoid", "front") == [
        ("mus_deltoid_anterior", "part"), ("mus_deltoid_lateral", "part")]
    assert _rollup(con, "mus_deltoid", "back") == [
        ("mus_deltoid_lateral", "part"), ("mus_deltoid_posterior", "part")]
    assert _rollup(con, "mus_quadriceps_femoris", "front") == [
        ("mus_rectus_femoris", "part"), ("mus_vastus_lateralis", "part"), ("mus_vastus_medialis", "part")]
    # rectus femoris has no hexes in deep_front: vastus intermedius covers it
    assert _rollup(con, "mus_quadriceps_femoris", "deep_front") == [
        ("mus_vastus_intermedius", "part"), ("mus_vastus_lateralis", "part"), ("mus_vastus_medialis", "part")]
    assert _rollup(con, "mus_iliopsoas", "deep_front") == [
        ("mus_iliacus", "part"), ("mus_psoas_major", "part")]


def test_rollup_deep_muscles(con):
    """A deep muscle is shown as its surface muscle in a surface view (expanded to
    that muscle's drawn parts), and drawn as itself in its deep view."""
    assert _rollup(con, "mus_vastus_intermedius", "front") == [("mus_rectus_femoris", "shown_as")]
    assert _rollup(con, "mus_vastus_intermedius", "deep_front") == [("mus_vastus_intermedius", "deep_self")]
    assert _rollup(con, "mus_iliopsoas", "front") == [("mus_sartorius", "shown_as")]
    assert _rollup(con, "mus_psoas_major", "front") == [("mus_sartorius", "shown_as")]
    assert _rollup(con, "mus_pectoralis_minor", "front") == [
        ("mus_pectoralis_major_clavicular", "shown_as"), ("mus_pectoralis_major_sternal", "shown_as")]
    assert _rollup(con, "mus_pectoralis_minor", "back") == []
    assert _rollup(con, "mus_rhomboids", "deep_back") == [("mus_rhomboids", "deep_self")]


def test_rollup_surface_leaves_are_drawn_in_their_deep_view(con):
    """Every surface leaf maps to itself in its surface view and the matching deep
    view, unless a deep muscle covers all of it there (rule covered, ruling 11); a
    view "both" leaf in all four."""
    assert _rollup(con, "mus_biceps_brachii", "front") == [("mus_biceps_brachii", "self")]
    assert _rollup(con, "mus_biceps_brachii", "deep_front") == [("mus_biceps_brachii", "self")]
    assert _rollup(con, "mus_biceps_brachii", "back") == []
    for view in VIEWS:
        assert _rollup(con, "mus_deltoid_lateral", view) == [("mus_deltoid_lateral", "self")], view
    assert _one(con, """
        with leaf as (
            select muscle_id, view from dim_muscle
            where layer = 'surface'
              and muscle_id not in (select part_of_muscle_id from dim_muscle where part_of_muscle_id is not null)
        ), expected as (
            select muscle_id, v.view from leaf
            join (values ('front', 'front'), ('deep_front', 'front'), ('back', 'back'), ('deep_back', 'back'))
                 v(view, base) on leaf.view in (v.base, 'both')
        )
        select count(*) from expected e
        left join int_muscle_region r
          on r.muscle_id = e.muscle_id and r.view = e.view and r.region_muscle_id = e.muscle_id
         and r.rule = 'self'
        where r.muscle_id is null
          and not exists (select 1 from int_muscle_region c
                          where c.muscle_id = e.muscle_id and c.view = e.view and c.rule = 'covered')
    """) == 0


def test_every_muscle_maps_somewhere(con):
    """Every muscle in dim_muscle, and so every fact muscle, lights at least one
    region in front or back."""
    assert _one(con, """
        select count(*) from dim_muscle d
        where not exists (select 1 from int_muscle_region r
                          where r.muscle_id = d.muscle_id and r.view in ('front', 'back'))
    """) == 0
    assert _one(con, """
        select count(distinct f.muscle_id) from fact_exercise_muscle f
        where not exists (select 1 from int_muscle_region r
                          where r.muscle_id = f.muscle_id and r.view in ('front', 'back'))
    """) == 0


# ---- mart_library_exercise_region --------------------------------------------

def test_mart_columns(con):
    assert _columns(con, "mart_library_exercise_region") == MART_COLUMNS


def test_pec_deck_lights_both_pectoralis_heads(con):
    """The machine pec fly (the pec deck) has a pectoralis major parent row."""
    assert _one(con, "select count(*) from fact_exercise_muscle "
                     "where exercise_id = 'ex_machine_pec_fly' and muscle_id = 'mus_pectoralis_major'") == 1
    regions = _regions(con, "ex_machine_pec_fly", "front")
    assert "mus_pectoralis_major_clavicular" in regions
    assert "mus_pectoralis_major_sternal" in regions
    assert "mus_pectoralis_major" not in regions


def test_deltoid_row_lights_every_head_in_its_views(con):
    ex = _one(con, "select min(exercise_id) from fact_exercise_muscle f "
                   "where muscle_id = 'mus_deltoid' and not exists ("
                   "select 1 from fact_exercise_muscle g join dim_muscle d on d.muscle_id = g.muscle_id "
                   "where g.exercise_id = f.exercise_id and d.part_of_muscle_id = 'mus_deltoid')")
    assert ex is not None
    expected = {
        "front": ["mus_deltoid_anterior", "mus_deltoid_lateral"],
        "back": ["mus_deltoid_lateral", "mus_deltoid_posterior"],
        "deep_front": ["mus_deltoid_anterior", "mus_deltoid_lateral"],
        "deep_back": ["mus_deltoid_lateral", "mus_deltoid_posterior"],
    }
    for view, heads in expected.items():
        got = [r for r in _regions(con, ex, view) if r.startswith("mus_deltoid")]
        assert got == heads, (ex, view)


def test_mart_has_no_duplicate_region(con):
    assert _one(con, """
        select count(*) from (
            select exercise_id, view, region_muscle_id from mart_library_exercise_region
            group by all having count(*) > 1)
    """) == 0


def test_mart_level_role_and_contributors_follow_the_fact_rows(con):
    """level = max involvement of the contributing rows; role = strongest
    (prime mover > synergist > stabilizer); contributors sorted, "; " joined."""
    assert _one(con, """
        with c as (
            select f.exercise_id, r.view, r.region_muscle_id,
                   max(f.involvement) as level,
                   min(case f.role when 'prime mover' then 1 when 'synergist' then 2 else 3 end) as role_rank,
                   string_agg(distinct f.muscle_id, '; ' order by f.muscle_id) as ids,
                   count(distinct f.muscle_id) as n
            from fact_exercise_muscle f
            join int_muscle_region r on r.muscle_id = f.muscle_id
            group by all
        )
        select count(*) from mart_library_exercise_region m
        full join c using (exercise_id, view, region_muscle_id)
        where m.level is distinct from c.level
           or m.role is distinct from (case c.role_rank when 1 then 'prime mover'
                                       when 2 then 'synergist' else 'stabilizer' end)
           or m.contributing_muscle_ids is distinct from c.ids
           or m.contributing_count is distinct from c.n
    """) == 0


def test_two_rows_on_one_region_give_one_mart_row(con):
    """The machine pec fly has a pectoralis major row (level 3) and a deltoid
    anterior row; vastus intermedius and rectus femoris land on one front region."""
    row = con.execute("""
        select level, role, contributing_count from mart_library_exercise_region
        where exercise_id = 'ex_machine_pec_fly' and view = 'front'
          and region_muscle_id = 'mus_pectoralis_major_sternal'
    """).fetchone()
    assert row == (3, "prime mover", 1)
    multi = _one(con, "select count(*) from mart_library_exercise_region where contributing_count > 1")
    assert multi > 0
    assert _one(con, """
        select count(*) from mart_library_exercise_region
        where contributing_count <> len(string_split(contributing_muscle_ids, '; '))
    """) == 0


def test_mart_row_count_equals_rollup_join(con):
    expected = _one(con, """
        select count(*) from (
            select distinct f.exercise_id, r.view, r.region_muscle_id
            from fact_exercise_muscle f
            join int_muscle_region r on r.muscle_id = f.muscle_id)
    """)
    assert expected > 0
    assert _one(con, "select count(*) from mart_library_exercise_region") == expected


def test_mart_names_and_groups_come_from_the_region_muscle(con):
    assert _one(con, """
        select count(*) from mart_library_exercise_region m
        left join dim_muscle d on d.muscle_id = m.region_muscle_id
        left join dim_exercise e on e.exercise_id = m.exercise_id
        where d.name is distinct from m.region_name
           or d.muscle_group_id is distinct from m.muscle_group_id
           or e.name is distinct from m.exercise_name
    """) == 0
