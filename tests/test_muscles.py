from gym_atlas.build import run_data_tests

MUSCLE_COLUMNS = [
    "muscle_id", "name", "common_name", "muscle_group_id", "part_of_muscle_id",
    "layer", "shown_as_muscle_id", "view", "uberon_id", "origin", "insertion",
    "action", "source_id",
]


def test_surface_muscle_count(con):
    n = con.execute("select count(*) from dim_muscle where layer='surface'").fetchone()[0]
    assert 35 <= n <= 60


def test_every_group_has_a_muscle(con):
    assert con.execute("""select count(*) from dim_muscle_group g
        where not exists (select 1 from dim_muscle m where m.muscle_group_id=g.muscle_group_id)""").fetchone()[0] == 0


def test_thirteen_groups_each_with_a_color(con):
    """The colors themselves are tested in tests/test_body_map.py."""
    assert con.execute("select count(*) from dim_muscle_group").fetchone()[0] == 13
    assert con.execute("select count(*) from dim_muscle_group where color is null").fetchone()[0] == 0


def test_dim_muscle_columns(con):
    cols = [r[0] for r in con.execute(
        "select column_name from information_schema.columns "
        "where table_name = 'dim_muscle' order by ordinal_position").fetchall()]
    assert cols == MUSCLE_COLUMNS


def test_named_parts_point_to_parents(con):
    rows = con.execute("""select muscle_id, part_of_muscle_id from dim_muscle
        where part_of_muscle_id is not null order by muscle_id""").fetchall()
    assert rows == [
        ("mus_deltoid_anterior", "mus_deltoid"),
        ("mus_deltoid_lateral", "mus_deltoid"),
        ("mus_deltoid_posterior", "mus_deltoid"),
        ("mus_iliacus", "mus_iliopsoas"),
        ("mus_pectoralis_major_clavicular", "mus_pectoralis_major"),
        ("mus_pectoralis_major_sternal", "mus_pectoralis_major"),
        ("mus_psoas_major", "mus_iliopsoas"),
        ("mus_rectus_femoris", "mus_quadriceps_femoris"),
        ("mus_vastus_intermedius", "mus_quadriceps_femoris"),
        ("mus_vastus_lateralis", "mus_quadriceps_femoris"),
        ("mus_vastus_medialis", "mus_quadriceps_femoris"),
    ]


def test_hamstrings_extend_the_hip(con):
    rows = con.execute("""select muscle_id, action from dim_muscle
        where muscle_group_id = 'grp_back_thigh' order by muscle_id""").fetchall()
    assert len(rows) == 3
    assert all("hip" in action for _, action in rows)
    assert "long head" in dict(rows)["mus_biceps_femoris"]


def test_muscle_text_fields_filled(con):
    assert con.execute("""select count(*) from dim_muscle
        where trim(coalesce(name, '')) = '' or trim(coalesce(common_name, '')) = ''
           or trim(coalesce(origin, '')) = '' or trim(coalesce(insertion, '')) = ''
           or trim(coalesce(action, '')) = ''""").fetchone()[0] == 0


def _failing(con, name):
    return {r.name: r.failing_rows for r in run_data_tests(con)}[name]


def test_layer_rules_catch_bad_rows(con):
    """The layer rules must already work for the deep muscles of a later plan."""
    assert _failing(con, "muscle_layer_rules") == 0
    base = ("'x', 'x', 'grp_chest', null, {layer}, {shown}, {view}, null, 'o', 'i', 'a', "
            "'src_grays_anatomy_1918'")
    # a correct deep row passes
    con.execute("insert into dim_muscle values ('mus_test_deep_ok', " + base.format(
        layer="'deep'", shown="'mus_pectoralis_major'", view="'front'") + ")")
    assert _failing(con, "muscle_layer_rules") == 0
    # deep without shown_as, surface with shown_as, bad layer, bad view
    con.execute("insert into dim_muscle values ('mus_test_deep_bad', " + base.format(
        layer="'deep'", shown="null", view="'front'") + ")")
    con.execute("insert into dim_muscle values ('mus_test_surface_bad', " + base.format(
        layer="'surface'", shown="'mus_pectoralis_major'", view="'front'") + ")")
    con.execute("insert into dim_muscle values ('mus_test_layer_bad', " + base.format(
        layer="'middle'", shown="null", view="'front'") + ")")
    con.execute("insert into dim_muscle values ('mus_test_view_bad', " + base.format(
        layer="'surface'", shown="null", view="'side'") + ")")
    assert _failing(con, "muscle_layer_rules") == 4


def test_key_and_source_rules_catch_bad_rows(con):
    assert _failing(con, "muscle_keys") == 0
    assert _failing(con, "muscle_sources") == 0
    con.execute("""insert into dim_muscle values
        ('bad_id', 'x', 'x', 'grp_nope', 'mus_nope', 'surface', null, 'front',
         'UBERON:123', 'o', 'i', 'a', 'src_nope')""")
    assert _failing(con, "muscle_keys") == 3
    assert _failing(con, "muscle_sources") == 1


def test_uberon_shape_rule_alone(con):
    """A row that is valid in every other way but has a malformed uberon_id."""
    assert _failing(con, "muscle_sources") == 0
    con.execute("""insert into dim_muscle values
        ('mus_test_uberon', 'x', 'x', 'grp_chest', null, 'surface', null, 'front',
         'UBERON:123', 'o', 'i', 'a', 'src_grays_anatomy_1918')""")
    assert _failing(con, "muscle_sources") == 1
    assert _failing(con, "muscle_keys") == 0


def test_id_shape_rules(con):
    """Ids are lowercase letters, digits and underscores after the prefix."""
    assert _failing(con, "muscle_keys") == 0
    con.execute("""insert into dim_muscle values
        ('mus_Bad-Id', 'x', 'x', 'grp_chest', null, 'surface', null, 'front',
         null, 'o', 'i', 'a', 'src_grays_anatomy_1918')""")
    assert _failing(con, "muscle_keys") == 1
    con.execute("insert into dim_muscle_group values ('grp_Bad Id', 'x', 'upper body', 99, null)")
    assert _failing(con, "muscle_keys") == 2


def test_make_muscles_reproduces_csvs(tmp_path):
    """tools/make_muscles.py is how the reference CSVs are written."""
    import subprocess
    import sys
    from gym_atlas.build import REPO_ROOT
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "make_muscles.py"), str(tmp_path)],
                   check=True)
    for rel in ("data/reference/dim_muscle.csv", "data/reference/dim_muscle_group.csv",
                "docs/sources/uberon_matches.md"):
        assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes(), rel
