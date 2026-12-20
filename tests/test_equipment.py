from gym_atlas.build import run_data_tests

TYPE_COLUMNS = ["equipment_type_id", "name", "category", "guided", "description", "source_id"]
ALIAS_COLUMNS = ["alias", "alias_normalized", "equipment_type_id", "alias_kind", "source_id"]
CATEGORIES = {"selectorized", "plate-loaded", "cable", "cardio", "free weight",
              "bench or rack", "bodyweight station"}


def _failing(con, name):
    return {r.name: r.failing_rows for r in run_data_tests(con)}[name]


def _columns(con, table):
    return [r[0] for r in con.execute(
        "select column_name from information_schema.columns "
        f"where table_name = '{table}' order by ordinal_position").fetchall()]


def _match(con, text):
    return [r[0] for r in con.execute(
        "select distinct equipment_type_id from ref_equipment_alias "
        "where alias_normalized = normalize_name(?)", [text]).fetchall()]


def test_type_count(con):
    assert 50 <= con.execute("select count(*) from dim_equipment_type").fetchone()[0] <= 120


def test_every_type_has_its_own_name_as_alias(con):
    assert con.execute("""select count(*) from dim_equipment_type t where not exists
        (select 1 from ref_equipment_alias a where a.equipment_type_id=t.equipment_type_id
         and a.alias_normalized = normalize_name(t.name))""").fetchone()[0] == 0


def test_own_name_alias_is_a_common_name(con):
    assert con.execute("""select count(*) from dim_equipment_type t join ref_equipment_alias a
        on a.equipment_type_id = t.equipment_type_id and a.alias_normalized = normalize_name(t.name)
        where a.alias_kind <> 'common name'""").fetchone()[0] == 0


def test_columns(con):
    assert _columns(con, "dim_equipment_type") == TYPE_COLUMNS
    assert _columns(con, "ref_equipment_alias") == ALIAS_COLUMNS
    assert con.execute("select typeof(guided) from dim_equipment_type limit 1").fetchone()[0] == "BOOLEAN"


def test_every_category_used(con):
    used = {r[0] for r in con.execute("select distinct category from dim_equipment_type").fetchall()}
    assert used == CATEGORIES


def test_types_used_by_later_tasks_exist(con):
    ids = {r[0] for r in con.execute("select equipment_type_id from dim_equipment_type").fetchall()}
    for eqt in ("eqt_leg_press_seated", "eqt_leg_press_45_degree", "eqt_leg_curl_seated",
                "eqt_leg_curl_lying", "eqt_leg_extension", "eqt_chest_press",
                "eqt_pec_fly_rear_delt", "eqt_lat_pulldown", "eqt_row_seated",
                "eqt_cable_crossover", "eqt_dual_adjustable_pulley", "eqt_treadmill",
                "eqt_elliptical", "eqt_rower", "eqt_stair_climber", "eqt_bike_upright",
                "eqt_bike_recumbent", "eqt_dumbbells", "eqt_bench_adjustable", "eqt_bench_flat",
                "eqt_smith_machine", "eqt_pull_up_dip_assisted"):
        assert eqt in ids, eqt


def test_guided_rule(con):
    """Machines and cable stations set the path; dumbbells, benches and bodyweight
    stations do not."""
    exceptions = {"eqt_pull_up_dip_assisted": True}
    for eqt, guided in exceptions.items():
        assert con.execute("select guided from dim_equipment_type where equipment_type_id = ?",
                           [eqt]).fetchone()[0] is guided, eqt
    rows = con.execute("""select category, bool_and(guided), bool_or(guided)
        from dim_equipment_type where equipment_type_id not in ('eqt_pull_up_dip_assisted')
        group by category""").fetchall()
    for category, all_true, any_true in rows:
        if category in ("selectorized", "plate-loaded", "cable", "cardio"):
            assert all_true, category
        else:
            assert not any_true, category


def test_aliases_reach_the_right_type(con):
    cases = {
        "Selection 900 Leg Press": "eqt_leg_press_seated",
        "Pec Deck": "eqt_pec_fly_rear_delt",
        "butterfly": "eqt_pec_fly_rear_delt",
        "Hoist ROC-IT Pec Fly": "eqt_pec_fly_rear_delt",
        "PECTORAL FLY/REAR DELTOID": "eqt_pec_fly_rear_delt",
        "Lat Pull Down": "eqt_lat_pulldown",
        "cable cross": "eqt_cable_crossover",
        "functional trainer": "eqt_dual_adjustable_pulley",
        "StairMaster": "eqt_stair_climber",
        "stepmill": "eqt_stair_climber",
        "rower": "eqt_rower",
        "erg": "eqt_rower",
        "assault bike": "eqt_bike_air",
        "spin bike": "eqt_bike_indoor_cycle",
        "Hammer Strength Iso-Lateral Row": "eqt_row_seated",
        "captain's chair": "eqt_knee_raise_station",
        "Smith machine": "eqt_smith_machine",
        "dumbbell": "eqt_dumbbells",
        "leg press machine": "eqt_leg_press_seated",
        "chest fly": "eqt_pec_fly_rear_delt",
        "fly machine": "eqt_pec_fly_rear_delt",
        "reverse fly": "eqt_pec_fly_rear_delt",
        "ab crunch": "eqt_abdominal_crunch",
        "arc trainer": "eqt_elliptical",
        "cable fly": "eqt_cable_crossover",
    }
    for text, eqt in cases.items():
        assert _match(con, text) == [eqt], text


def test_ambiguous_names_left_out(con):
    for text in ("multi station", "roman chair", "press", "row machine", "exercise bike",
                 "calf raise", "squat machine", "cable machine", "machine", "bench",
                 "incline press"):
        assert _match(con, text) == [], text


def test_ambiguous_names_are_recorded(con):
    names = {r[0] for r in con.execute("select name_normalized from ref_equipment_ambiguous").fetchall()}
    for text in ("machine", "cable", "cable tower", "bench", "bike", "stepper", "ab machine",
                 "chest machine", "glute machine", "incline press", "multi station", "roman chair"):
        assert text in names, text
    assert "leg press machine" not in names
    assert _columns(con, "ref_equipment_ambiguous") == ["name", "name_normalized", "reason", "source_id"]


def test_ambiguous_rule_catches_an_alias(con):
    assert _failing(con, "equipment_ambiguous") == 0
    con.execute("""insert into ref_equipment_alias values
        ('Machine', 'machine', 'eqt_treadmill', 'common name', 'src_gym_atlas')""")
    con.execute("""insert into ref_equipment_ambiguous values
        ('x', 'x', 'no reason', 'src_nope'), ('--', '', 'r', 'src_gym_atlas')""")
    assert _failing(con, "equipment_ambiguous") == 3


def test_contrast_pairs(con):
    assert _columns(con, "ref_match_contrast") == ["token_a", "token_b", "source_id"]
    pairs = {frozenset(r) for r in con.execute("select token_a, token_b from ref_match_contrast").fetchall()}
    for a, b in (("abductor", "adductor"), ("abduction", "adduction"), ("abductors", "adductors"),
                 ("biceps", "triceps"), ("bicep", "tricep"), ("incline", "decline"),
                 ("bench", "machine"), ("bike", "bench"), ("curl", "press"), ("curl", "extension"),
                 ("front", "rear"), ("upright", "recumbent"), ("run", "row"), ("push", "pull"),
                 ("chest", "shoulder"), ("lat", "leg"), ("air", "arm"), ("skillrow", "skillrun"),
                 ("rowerg", "skierg")):
        assert frozenset((a, b)) in pairs, (a, b)


def test_contrast_rule_catches_bad_rows(con):
    assert _failing(con, "match_contrast_tokens") == 0
    con.execute("""insert into ref_match_contrast values
        ('curl', 'curl', 'src_gym_atlas'), ('', 'x', 'src_gym_atlas'),
        ('leg press', 'row', 'src_gym_atlas'), ('Curl', 'row', 'src_gym_atlas'),
        ('aa', 'bb', 'src_nope'), ('biceps', 'triceps', 'src_gym_atlas')""")
    assert _failing(con, "match_contrast_tokens") == 6


def test_alias_sources(con):
    """Brand lines cite the manufacturer catalogs, placard text the sample gym
    survey, everything else our own rows; types are our own rows."""
    assert con.execute("""select count(*) from dim_equipment_type
        where source_id <> 'src_gym_atlas'""").fetchone()[0] == 0
    bad = con.execute("""select count(*) from ref_equipment_alias where
        (alias_kind = 'brand line' and source_id <> 'src_manufacturer_catalogs')
        or (alias_kind = 'placard text' and source_id <> 'src_sample_gym_survey')
        or (alias_kind in ('common name', 'function') and source_id <> 'src_gym_atlas')""").fetchone()[0]
    assert bad == 0
    kinds = {r[0] for r in con.execute("select distinct alias_kind from ref_equipment_alias").fetchall()}
    assert {"common name", "brand line", "placard text"} <= kinds


def test_alias_unique_catches_an_ambiguous_alias(con):
    assert _failing(con, "alias_unique") == 0
    con.execute("""insert into ref_equipment_alias values
        ('Pec Deck', 'pec deck', 'eqt_chest_press', 'common name', 'src_gym_atlas')""")
    assert _failing(con, "alias_unique") == 1


def test_alias_normalized_rule_catches_bad_rows(con):
    assert _failing(con, "alias_normalized") == 0
    con.execute("""insert into ref_equipment_alias values
        ('Leg-Press X', 'Leg-Press X', 'eqt_leg_press_seated', 'common name', 'src_gym_atlas'),
        ('--', '', 'eqt_leg_press_seated', 'common name', 'src_gym_atlas')""")
    assert _failing(con, "alias_normalized") == 2


def test_key_rules_catch_bad_rows(con):
    assert _failing(con, "equipment_keys") == 0
    con.execute("""insert into dim_equipment_type values
        ('eqt_Bad-Id', 'x', 'selectorized', true, 'd', 'src_gym_atlas'),
        ('eqt_leg_extension', 'x', 'selectorized', true, 'd', 'src_gym_atlas'),
        ('eqt_test_category', 'x', 'machine', true, 'd', 'src_gym_atlas'),
        ('eqt_test_source', 'x', 'cardio', true, 'd', 'src_nope'),
        ('eqt_test_blank', '', 'cardio', null, 'd', 'src_gym_atlas'),
        ('eqt_rowing_machine', 'x', 'cardio', true, 'd', 'src_gym_atlas'),
        ('eqt_machine_row', 'x', 'cardio', true, 'd', 'src_gym_atlas')""")
    # bad id 1 + duplicate id 2 rows + category 1 + source 1 + blank 1 + machine word 2
    assert _failing(con, "equipment_keys") == 8
    con.execute("""insert into ref_equipment_alias values
        ('zz one', 'zz one', 'eqt_nope', 'common name', 'src_gym_atlas'),
        ('zz two', 'zz two', 'eqt_treadmill', 'nickname', 'src_gym_atlas'),
        ('zz three', 'zz three', 'eqt_treadmill', 'common name', 'src_nope'),
        ('treadmill', 'treadmill', 'eqt_treadmill', 'common name', 'src_gym_atlas')""")
    assert _failing(con, "equipment_keys") == 12


def test_make_equipment_reproduces_csvs(tmp_path):
    """tools/make_equipment.py is how the equipment CSVs are written."""
    import subprocess
    import sys
    from gym_atlas.build import REPO_ROOT
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "make_equipment.py"), str(tmp_path)],
                   check=True)
    for rel in ("data/reference/dim_equipment_type.csv", "data/reference/ref_equipment_alias.csv",
                "data/reference/ref_equipment_ambiguous.csv", "data/reference/ref_match_contrast.csv"):
        assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes(), rel


def test_equipment_ids_follow_the_convention(con):
    """eqt_<movement or machine>_<form>; machine never in an id but smith machine."""
    ids = {r[0] for r in con.execute("select equipment_type_id from dim_equipment_type").fetchall()}
    assert len(ids) == 66
    assert [i for i in ids if "machine" in i] == ["eqt_smith_machine"]
    for i in ("eqt_leg_press_seated", "eqt_leg_press_45_degree", "eqt_chest_press",
              "eqt_chest_press_incline", "eqt_chest_press_decline", "eqt_row_seated",
              "eqt_row_seated_cable", "eqt_row_t_bar", "eqt_vertical_climber", "eqt_squat_hack",
              "eqt_leg_curl_seated", "eqt_bench_flat"):
        assert i in ids, i
