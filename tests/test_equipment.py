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
    assert 90 <= con.execute("select count(*) from dim_equipment_type").fetchone()[0] <= 130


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
    """Brand lines cite the manufacturer catalogs (the shared row, or one
    manufacturer's catalog row), placard text the sample gym
    survey, everything else our own rows; types are our own rows."""
    assert con.execute("""select count(*) from dim_equipment_type
        where source_id <> 'src_gym_atlas'""").fetchone()[0] == 0
    bad = con.execute("""select count(*) from ref_equipment_alias where
        (alias_kind = 'brand line' and source_id <> 'src_manufacturer_catalogs'
         and source_id not like 'src\\_catalog\\_%' escape '\\')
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
                "data/reference/ref_equipment_ambiguous.csv", "data/reference/ref_match_contrast.csv",
                "data/reference/ref_equipment_model.csv", "data/reference/ref_equipment_substitute.csv"):
        assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes(), rel


def test_equipment_ids_follow_the_convention(con):
    """eqt_<movement or machine>_<form>; machine never in an id but smith machine."""
    ids = {r[0] for r in con.execute("select equipment_type_id from dim_equipment_type").fetchall()}
    assert len(ids) == 90
    assert [i for i in ids if "machine" in i] == ["eqt_smith_machine"]
    for i in ("eqt_leg_press_seated", "eqt_leg_press_45_degree", "eqt_chest_press",
              "eqt_chest_press_incline", "eqt_chest_press_decline", "eqt_row_seated",
              "eqt_row_seated_cable", "eqt_row_t_bar", "eqt_vertical_climber", "eqt_squat_hack",
              "eqt_leg_curl_seated", "eqt_bench_flat"):
        assert i in ids, i


MODEL_COLUMNS = ["manufacturer", "product_line", "product_name", "equipment_type_id",
                 "product_url", "source_id"]
MANUFACTURERS = {"Technogym": "src_catalog_technogym", "Life Fitness": "src_catalog_life_fitness",
                 "Hammer Strength": "src_catalog_hammer_strength", "Cybex": "src_catalog_cybex",
                 "Hoist": "src_catalog_hoist", "Matrix": "src_catalog_matrix",
                 "Precor": "src_catalog_precor", "Nautilus": "src_catalog_nautilus",
                 "Freemotion": "src_catalog_freemotion", "Star Trac": "src_catalog_star_trac",
                 "Concept2": "src_catalog_concept2", "VersaClimber": "src_catalog_versaclimber",
                 "SciFit": "src_catalog_scifit", "Marpo": "src_catalog_marpo"}
NEW_TYPES = ("eqt_hip_abduction_standing", "eqt_calf_raise_horizontal", "eqt_leg_curl_kneeling",
             "eqt_leg_extension_curl_combo", "eqt_chest_shoulder_press_combo",
             "eqt_biceps_triceps_combo", "eqt_abdominal_back_combo", "eqt_neck_4_way", "eqt_shrug",
             "eqt_tibialis_raise", "eqt_nordic_curl", "eqt_reverse_hyper", "eqt_row_high",
             "eqt_chest_press_lying", "eqt_triceps_pushdown", "eqt_stepper_pedal",
             "eqt_knee_raise_dip_combo", "eqt_deadlift_lever", "eqt_squat_pendulum", "eqt_grip",
             "eqt_chest_press_row_combo", "eqt_lat_pulldown_high_row_combo",
             "eqt_glute_ham_reverse_hyper_combo", "eqt_stretch_trainer")


def test_new_types_exist(con):
    ids = {r[0] for r in con.execute("select equipment_type_id from dim_equipment_type").fetchall()}
    for eqt in NEW_TYPES:
        assert eqt in ids, eqt


def test_model_columns(con):
    assert _columns(con, "ref_equipment_model") == MODEL_COLUMNS
    assert con.execute("select count(*) from ref_equipment_model").fetchone()[0] >= 200


def test_every_model_type_exists(con):
    assert con.execute("""select count(*) from ref_equipment_model m where not exists
        (select 1 from dim_equipment_type t where t.equipment_type_id = m.equipment_type_id)
        """).fetchone()[0] == 0


def test_every_model_source_is_a_manufacturer_catalog(con):
    rows = con.execute("""select distinct m.source_id, s.use, s.license, s.accessed_on::varchar
        from ref_equipment_model m left join ref_source s using (source_id)""").fetchall()
    assert rows
    for source_id, use, license, accessed_on in rows:
        assert source_id.startswith("src_catalog_"), source_id
        assert (use, license) == ("facts cited", "Product names cited as facts"), source_id
        assert accessed_on in ("2026-12-19", "2026-12-20"), source_id


def test_each_manufacturer_has_its_catalog_and_models(con):
    rows = dict(con.execute("""select manufacturer, min(source_id) from ref_equipment_model
        group by manufacturer having count(distinct source_id) = 1""").fetchall())
    for manufacturer, source_id in MANUFACTURERS.items():
        assert rows.get(manufacturer) == source_id, manufacturer
    urls = dict(con.execute("select source_id, url from ref_source").fetchall())
    for source_id in MANUFACTURERS.values():
        assert urls[source_id].startswith("https://"), source_id


def test_model_rule_catches_bad_rows(con):
    assert _failing(con, "equipment_model_rules") == 0
    con.execute("""insert into ref_equipment_model values
        ('Technogym', 'Selection 900', 'Zz Press', 'eqt_nope', 'https://x.example', 'src_catalog_technogym'),
        ('Technogym', 'Selection 900', 'Zz Two', 'eqt_treadmill', 'https://x.example', 'src_gym_atlas'),
        ('', 'Selection 900', 'Zz Three', 'eqt_treadmill', 'https://x.example', 'src_catalog_technogym'),
        ('Technogym', 'Selection 900', '', 'eqt_treadmill', 'https://x.example', 'src_catalog_technogym'),
        ('Technogym', 'Selection 900', 'Zz Five', 'eqt_treadmill', 'x.example', 'src_catalog_technogym'),
        ('Technogym', 'Selection 900', 'Zz Six', 'eqt_treadmill', 'https://x.example', 'src_catalog_nope')""")
    # unknown type 1, source not a catalog row 2, blank manufacturer 1, blank name 1, bad url 1
    assert _failing(con, "equipment_model_rules") == 6
    con.execute("""insert into ref_equipment_model
        select * from ref_equipment_model where product_name <> 'Zz Press' limit 1""")
    assert _failing(con, "equipment_model_rules") == 8


def test_new_types_have_beginner_names(con):
    """Each new type has its own name and at least two other common names."""
    rows = dict(con.execute("""select equipment_type_id, count(*) from ref_equipment_alias
        where alias_kind = 'common name' group by equipment_type_id""").fetchall())
    for eqt in NEW_TYPES:
        assert rows.get(eqt, 0) >= 3, eqt


def test_brand_line_aliases_without_model_numbers(con):
    cases = {
        "Selection Leg Press": "eqt_leg_press_seated",
        "Insignia Chest Press": "eqt_chest_press",
        "Hammer Strength Leg Press": "eqt_leg_press_45_degree",
        "Hammer Strength High Row": "eqt_row_high",
        "Aura Prone Leg Curl": "eqt_leg_curl_lying",
        "Magnum Standing Hip Abductor": "eqt_hip_abduction_standing",
        "Epic Selectorized Calf Extension": "eqt_calf_raise_horizontal",
        "Axiom Multi-Press": "eqt_chest_shoulder_press_combo",
        "Pure Strength Standing Abductor": "eqt_hip_abduction_standing",
        "Hammer Strength Pendulum-X Squat": "eqt_squat_pendulum",
    }
    for text, eqt in cases.items():
        assert _match(con, text) == [eqt], text
    assert _match(con, "Pure Strength Leg Press") == []


def test_two_meaning_names_are_ambiguous(con):
    names = {r[0] for r in con.execute("select name_normalized from ref_equipment_ambiguous").fetchall()}
    for text in ("triceps press", "tricep press", "technogym bike", "deadlift", "deadlifts"):
        assert text in names, text
        assert _match(con, text) == [], text
    pairs = {frozenset(r) for r in con.execute("select token_a, token_b from ref_match_contrast").fetchall()}
    assert frozenset(("press", "pressdown")) in pairs


def test_manufacturer_names_only_when_one_type(con):
    assert _match(con, "Life Fitness Leg Press") == ["eqt_leg_press_seated"]
    assert _match(con, "Hammer Strength Shoulder Press") == ["eqt_shoulder_press"]
    assert _match(con, "lat pulldown low row") == ["eqt_lat_pulldown_low_row_combo"]
    assert _match(con, "iso lateral bench press") == ["eqt_chest_press"]
    for text in ("Matrix Low Row", "Hammer Strength Leg Curl", "Nautilus Leg Curl"):
        assert _match(con, text) == [], text
    assert con.execute("""select equipment_type_id from ref_equipment_model where manufacturer =
        'Technogym' and product_name = 'Technogym Bike'""").fetchone()[0] == "eqt_bike_indoor_cycle"


def test_substitutes(con):
    """Ruling 8: an adjustable or utility bench stands in for a flat bench, an adjustable
    bench for a utility bench; the decline bench has no substitute."""
    pairs = set(con.execute("select equipment_type_id, substitute_type_id from ref_equipment_substitute").fetchall())
    assert pairs == {("eqt_bench_flat", "eqt_bench_adjustable"), ("eqt_bench_flat", "eqt_bench_utility"),
                     ("eqt_bench_utility", "eqt_bench_adjustable")}
    assert _columns(con, "ref_equipment_substitute") == ["equipment_type_id", "substitute_type_id", "source_id"]


def test_substitute_rule_catches_bad_rows(con):
    assert _failing(con, "equipment_substitute") == 0
    con.execute("""insert into ref_equipment_substitute values
        ('eqt_nope', 'eqt_bench_flat', 'src_gym_atlas'),
        ('eqt_bench_flat', 'eqt_bench_flat', 'src_gym_atlas'),
        ('eqt_bench_flat', 'eqt_bench_adjustable', 'src_nope')""")
    # unknown type 1, own substitute 1, pair twice 1, unknown source 1
    assert _failing(con, "equipment_substitute") == 4


def test_cardio_and_multi_hip_products(con):
    rows = set(con.execute("""select manufacturer, product_name, equipment_type_id, product_url
        from ref_equipment_model where manufacturer in ('Concept2', 'VersaClimber', 'SciFit', 'Marpo')
        or product_name = 'Multi Hip'""").fetchall())
    assert ("Technogym", "Multi Hip", "eqt_multi_hip",
            "https://www.technogym.com/us/multi-hip-selection-900.html") in rows
    assert {r[2] for r in rows} == {"eqt_multi_hip", "eqt_ski_erg", "eqt_vertical_climber",
                                    "eqt_recumbent_stepper", "eqt_rope_trainer"}
