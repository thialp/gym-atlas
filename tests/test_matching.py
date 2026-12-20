from gym_atlas.build import REPO_ROOT, build_database, export_marts, run_data_tests

MATCH_SQL = REPO_ROOT / "sql" / "03_intermediate" / "int_gym_equipment_match.sql"
REPORT_SQL = REPO_ROOT / "sql" / "04_marts" / "mart_match_report.sql"


def _match(con, raw_name):
    return con.execute(
        "select match_method, equipment_type_id, match_score "
        "from int_gym_equipment_match where raw_name = ?",
        [raw_name],
    ).fetchone()


def test_exact_after_normalize(con_fixture):
    r = con_fixture.execute("select match_method from int_gym_equipment_match where raw_name='Leg-Press'").fetchone()
    assert r[0] == "exact alias"


def test_plural_goes_fuzzy(con_fixture):
    r = con_fixture.execute("select match_method, equipment_type_id from int_gym_equipment_match where raw_name='Seated Leg Curls'").fetchone()
    assert r == ("fuzzy", "eqt_leg_curl_seated")


def test_unknown_stays_unmatched(con_fixture):
    r = con_fixture.execute("select match_method, equipment_type_id from int_gym_equipment_match where raw_name='the swing arm thing'").fetchone()
    assert r == ("unmatched", None)


def test_report_shares_sum_to_one(con_fixture):
    assert abs(con_fixture.execute("select sum(share_of_rows) from mart_match_report where gym_id='gym_fixture'").fetchone()[0] - 1) < 1e-9


def test_plural_abductor_goes_fuzzy(con_fixture):
    method, type_id, score = _match(con_fixture, "hip abductors")
    assert (method, type_id) == ("fuzzy", "eqt_hip_abduction")
    assert score >= 0.90


def test_adductor_never_matches_abduction(con_fixture):
    method, type_id, _ = _match(con_fixture, "Selection 900 Adductors")
    assert type_id == "eqt_hip_adduction"
    assert method == "fuzzy"


def test_ambiguous_name_stays_unmatched(con_fixture):
    assert _match(con_fixture, "ab machine") == ("unmatched", None, None)


def test_exact_alias_with_machine_word(con_fixture):
    assert _match(con_fixture, "leg press machine") == ("exact alias", "eqt_leg_press_seated", 1.0)


def test_every_input_row_matched_once(con_fixture):
    n_input = con_fixture.execute("select count(*) from input_gym_equipment").fetchone()[0]
    n_match = con_fixture.execute("select count(*) from int_gym_equipment_match").fetchone()[0]
    assert n_input == n_match == 8
    assert all(r.failing_rows == 0 for r in run_data_tests(con_fixture))


def test_report_counts(con_fixture):
    rows = con_fixture.execute(
        'select match_method, "rows", quantity from mart_match_report '
        "where gym_id = 'gym_fixture' order by match_method"
    ).fetchall()
    assert rows == [("exact alias", 3, 3), ("fuzzy", 3, 4), ("unmatched", 2, 2)]


def test_cross_type_tie_stays_unmatched(con_fixture):
    # Two synthetic aliases of different types, equally close to the raw name.
    con_fixture.execute(
        "insert into ref_equipment_alias (alias, alias_normalized, equipment_type_id, alias_kind, source_id) values "
        "('zqx widget alphb', 'zqx widget alphb', 'eqt_hip_abduction', 'common name', 'src_gym_atlas'), "
        "('zqx widget alphc', 'zqx widget alphc', 'eqt_hip_adduction', 'common name', 'src_gym_atlas')"
    )
    con_fixture.execute("insert into input_gym_equipment values ('gym_fixture', 'zqx widget alpha', 1)")
    con_fixture.execute(MATCH_SQL.read_text(encoding="utf-8"))
    con_fixture.execute(REPORT_SQL.read_text(encoding="utf-8"))
    method, type_id, score = _match(con_fixture, "zqx widget alpha")
    expected = con_fixture.execute(
        "select jaro_winkler_similarity('zqx widget alpha', 'zqx widget alphb')"
    ).fetchone()[0]
    assert (method, type_id) == ("unmatched", None)
    assert abs(score - expected) < 1e-9
    assert expected >= 0.90


def test_empty_samples_build_has_typed_inputs(tmp_path):
    # An empty samples dir (data/samples now holds the sample gyms).
    con = build_database(samples_dir=str(tmp_path))
    cols = con.execute(
        "select table_name, column_name, data_type from information_schema.columns "
        "where table_name in ('input_gym', 'input_gym_equipment') "
        "order by table_name, ordinal_position"
    ).fetchall()
    assert cols == [
        ("input_gym", "gym_id", "VARCHAR"),
        ("input_gym", "name", "VARCHAR"),
        ("input_gym", "kind", "VARCHAR"),
        ("input_gym_equipment", "gym_id", "VARCHAR"),
        ("input_gym_equipment", "raw_name", "VARCHAR"),
        ("input_gym_equipment", "quantity", "INTEGER"),
    ]
    assert con.execute("select count(*) from int_gym_equipment_match").fetchone()[0] == 0


def test_match_report_is_exported(con_fixture, tmp_path):
    paths = export_marts(con_fixture, str(tmp_path))
    assert any(p.endswith("mart_match_report.csv") for p in paths)


def _rematch(con, names):
    """Add names to the fixture gym and rebuild the match table and report."""
    for n in names:
        con.execute("insert into input_gym_equipment values ('gym_fixture', ?, 1)", [n])
    con.execute(MATCH_SQL.read_text(encoding="utf-8"))
    con.execute(REPORT_SQL.read_text(encoding="utf-8"))


ORDINARY_NAMES = ["Ab Machines", "Seated Leg Extension", "Seated Bicep Curl",
                  "Seated Tricep Extension", "Seated Leg Raise", "Shoulder Raise", "Rows",
                  "leg presses"]


def test_plural_ambiguous_name_stays_unmatched(con_fixture):
    _rematch(con_fixture, ORDINARY_NAMES)
    assert _match(con_fixture, "Ab Machines") == ("unmatched", None, None)
    assert _match(con_fixture, "Rows") == ("unmatched", None, None)


def test_seated_leg_extension_is_never_back_extension(con_fixture):
    _rematch(con_fixture, ORDINARY_NAMES)
    method, type_id, _ = _match(con_fixture, "Seated Leg Extension")
    assert (method, type_id) in {("fuzzy", "eqt_leg_extension"), ("unmatched", None)}


def test_token_gate_blocks_wrong_body_part(con_fixture):
    _rematch(con_fixture, ORDINARY_NAMES)
    wrong = {
        "Seated Bicep Curl": "eqt_leg_curl_seated",
        "Seated Tricep Extension": "eqt_dip_seated",
        "Seated Leg Raise": "eqt_leg_press_seated",
        "Shoulder Raise": "eqt_shoulder_press",
    }
    for name, bad_type in wrong.items():
        method, type_id, _ = _match(con_fixture, name)
        assert type_id != bad_type, name
        assert method in {"fuzzy", "unmatched"}, name


def test_plural_leg_press_goes_fuzzy(con_fixture):
    _rematch(con_fixture, ORDINARY_NAMES)
    method, type_id, score = _match(con_fixture, "leg presses")
    assert (method, type_id) == ("fuzzy", "eqt_leg_press_seated")
    assert score >= 0.90


def test_calf_raise_machine_is_ambiguous(con_fixture):
    assert con_fixture.execute(
        "select count(*) from ref_equipment_alias where alias_normalized = 'calf raise machine'"
    ).fetchone()[0] == 0
    _rematch(con_fixture, ["Calf Raise Machine", "Calf Raise Machines"])
    assert _match(con_fixture, "Calf Raise Machine") == ("unmatched", None, None)
    assert _match(con_fixture, "Calf Raise Machines") == ("unmatched", None, None)


def test_brand_line_names_without_model_numbers_match_exactly(con_fixture):
    names = {"Selection Leg Press": "eqt_leg_press_seated",
             "Insignia Chest Press": "eqt_chest_press",
             "Hammer Strength Leg Press": "eqt_leg_press_45_degree"}
    _rematch(con_fixture, list(names))
    for name, eqt in names.items():
        assert _match(con_fixture, name) == ("exact alias", eqt, 1.0), name


def test_new_type_contrasts_hold(con_fixture):
    """A kneeling leg curl is not a lying one; a high row is not a low row; a
    standing hip abductor is not the seated one."""
    names = {"Kneeling Leg Curls": "eqt_leg_curl_kneeling", "Lying Leg Curls": "eqt_leg_curl_lying",
             "High Rows": "eqt_row_high",
             "Standing Hip Abductors": "eqt_hip_abduction_standing",
             "Hip Abductors": "eqt_hip_abduction"}
    _rematch(con_fixture, list(names))
    for name, eqt in names.items():
        assert _match(con_fixture, name)[:2] == ("fuzzy", eqt), name


def test_triceps_press_is_never_a_pushdown(con_fixture):
    _rematch(con_fixture, ["Triceps Press", "Tricep Press", "Triceps Presses", "Tricep Presses"])
    # the -es plural meets the ambiguous guard like the singular
    for name in ("Triceps Press", "Tricep Press", "Triceps Presses", "Tricep Presses"):
        assert _match(con_fixture, name) == ("unmatched", None, None), name


def test_low_row_alone_is_ambiguous_and_brand_low_rows_keep_their_alias(con_fixture):
    """Brands sell "Low Row" as the seated row machine; people also say it for the
    seated cable row. The bare name is ambiguous; brand names stay exact."""
    assert con_fixture.execute("""select count(*) from ref_equipment_alias
        where alias_normalized = 'low row'""").fetchone()[0] == 0
    assert con_fixture.execute("""select count(*) from ref_equipment_ambiguous
        where name_normalized = 'low row'""").fetchone()[0] == 1
    _rematch(con_fixture, ["Low Row", "Low Rows", "Technogym Low Row"])
    assert _match(con_fixture, "Low Row") == ("unmatched", None, None)
    assert _match(con_fixture, "Low Rows") == ("unmatched", None, None)
    assert _match(con_fixture, "Technogym Low Row") == ("exact alias", "eqt_row_seated", 1.0)


def test_hip_abductor_and_adductor_names_match_the_single_machines(con_fixture):
    names = {"Life Fitness Hip Abductor": "eqt_hip_abduction", "Hip Abductor": "eqt_hip_abduction",
             "Abductor": "eqt_hip_abduction", "Adductor": "eqt_hip_adduction",
             "Hip Adductor": "eqt_hip_adduction"}
    _rematch(con_fixture, list(names))
    for name, eqt in names.items():
        assert _match(con_fixture, name) == ("exact alias", eqt, 1.0), name


def test_manufacturer_and_exercise_names(con_fixture):
    _rematch(con_fixture, ["Life Fitness Leg Press", "Hammer Strength Row", "Matrix Low Row",
                           "Technogym Bike", "Hammer Strength Iso-Lateral Bench Press"])
    assert _match(con_fixture, "Life Fitness Leg Press") == ("exact alias", "eqt_leg_press_seated", 1.0)
    assert _match(con_fixture, "Hammer Strength Row") == ("exact alias", "eqt_row_seated", 1.0)
    assert _match(con_fixture, "Hammer Strength Iso-Lateral Bench Press") == (
        "exact alias", "eqt_chest_press", 1.0)
    # Matrix sells a plate-loaded and a cable low row: two types, no alias
    assert _match(con_fixture, "Matrix Low Row")[:2] == ("unmatched", None)
    assert _match(con_fixture, "Technogym Bike") == ("unmatched", None, None)
