"""Exercise catalog (dim_exercise) and exercise-equipment bridge."""
import re
import subprocess
import sys

from gym_atlas.build import REPO_ROOT, run_data_tests

EXERCISE_COLUMNS = ["exercise_id", "name", "movement_id", "laterality", "start_position",
                    "end_position", "tier", "in_scope", "scope_reason", "fedb_id", "source_id"]
BRIDGE_COLUMNS = ["exercise_id", "equipment_type_id", "requirement"]
TIERS = {"machine guided", "cable", "basic free weight", "bodyweight station", "cardio"}


def _failing(con, name):
    return {r.name: r.failing_rows for r in run_data_tests(con)}[name]


def _columns(con, table):
    return [r[0] for r in con.execute(
        "select column_name from information_schema.columns "
        f"where table_name = '{table}' order by ordinal_position").fetchall()]


def _equipment(con, exercise_id):
    return dict(con.execute("""select equipment_type_id, requirement from bridge_exercise_equipment
        where exercise_id = ?""", [exercise_id]).fetchall())


def test_columns(con):
    assert _columns(con, "dim_exercise") == EXERCISE_COLUMNS
    assert _columns(con, "bridge_exercise_equipment") == BRIDGE_COLUMNS
    assert con.execute("select typeof(in_scope) from dim_exercise limit 1").fetchone()[0] == "BOOLEAN"


def test_make_exercises_reproduces_csvs(tmp_path):
    """tools/make_exercises.py is how the exercise CSVs are written."""
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "make_exercises.py"), str(tmp_path)],
                   check=True)
    for rel in ("data/reference/dim_exercise.csv", "data/reference/bridge_exercise_equipment.csv",
                "data/reference/ref_exercise_variant.csv"):
        assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes(), rel


def test_catalog_size_and_tiers(con):
    n_in = con.execute("select count(*) from dim_exercise where in_scope").fetchone()[0]
    assert 150 <= n_in <= 250
    tiers = {r[0] for r in con.execute("select distinct tier from dim_exercise where in_scope").fetchall()}
    assert tiers == TIERS
    assert con.execute("select count(*) from dim_exercise where not in_scope").fetchone()[0] > 0


def test_key_rules_pass_and_catch_bad_rows(con):
    assert _failing(con, "exercise_keys") == 0
    con.execute("""insert into dim_exercise values
        ('ex_Bad-Id', 'Zz one', 'mov_knee_extension', 'both', 's', 'e', 'machine guided', true,
         'in: machine guides the path', null, 'src_catalog_technogym'),
        ('ex_zz_two', '', 'mov_knee_extension', 'left', 's', 'e', 'machine', null,
         'in: machine guides the path', null, 'src_catalog_technogym'),
        ('ex_zz_three', 'Zz three', 'mov_knee_extension', 'both', 's', 'e', 'cable', true,
         'in: cable guides the path', 'Not_A_Fedb_Id', 'src_free_exercise_db'),
        ('ex_zz_four', 'Zz four', 'mov_knee_extension', 'both', 's', 'e', 'cable', true,
         'in: cable guides the path', null, 'src_gym_atlas'),
        ('ex_zz_five', 'Zz five', 'mov_knee_extension', 'both', 's', 'e', 'cable', true,
         'in: cable guides the path', null, 'src_nope')""")
    # bad id 1; blank name 1; laterality/tier/in_scope 1; unknown fedb_id 1;
    # not a catalog source 2 (src_gym_atlas, src_nope); source not in ref_source 1
    assert _failing(con, "exercise_keys") == 7
    con.execute("""insert into dim_exercise select 'ex_zz_six', 'Leg extension', movement_id, laterality,
        start_position, end_position, tier, in_scope, scope_reason, fedb_id, 'src_catalog_technogym'
        from dim_exercise where exercise_id = 'ex_leg_extension'""")
    # name twice 2 rows; fedb_id twice 1; fedb row citing a catalog 1
    assert _failing(con, "exercise_keys") == 11
    con.execute("""insert into bridge_exercise_equipment values
        ('ex_nope', 'eqt_leg_extension', 'primary'),
        ('ex_leg_extension', 'eqt_nope', 'alternative'),
        ('ex_leg_extension', 'eqt_treadmill', 'required'),
        ('ex_leg_extension', 'eqt_leg_extension', 'alternative')""")
    # unknown exercise 1, unknown type 1, requirement 1, pair twice 1
    assert _failing(con, "exercise_keys") == 15


def test_scope_rules_pass_and_catch_bad_rows(con):
    assert _failing(con, "exercise_scope") == 0
    con.execute("""insert into dim_exercise values
        ('ex_zz_barbell_curl', 'Zz barbell curl', 'mov_nope', 'both', '', 'e', 'cable', true,
         'cable guides the path', null, 'src_catalog_technogym'),
        ('ex_zz_out', 'Zz out', null, 'both', null, null, 'cable', false,
         'in: oops', null, 'src_catalog_technogym')""")
    # unknown movement 1, no primary 1, empty start 1, barbell name 1, reason 1, out reason 1
    assert _failing(con, "exercise_scope") == 6
    con.execute("""insert into bridge_exercise_equipment values
        ('ex_zz_barbell_curl', 'eqt_smith_machine', 'primary'),
        ('ex_zz_out', 'eqt_single_cable_column', 'primary'),
        ('ex_leg_extension', 'eqt_leg_curl_seated', 'primary')""")
    # barbell curl now has a primary (-1) on the Smith machine (+1) with a tier that does not
    # follow plate-loaded (+1); out row with equipment (+1); leg extension two primaries (+1)
    assert _failing(con, "exercise_scope") == 9


def test_every_in_scope_exercise_has_one_primary_and_needed_items(con):
    rows = con.execute("""select e.exercise_id,
            count(*) filter (where b.requirement = 'primary'),
            count(*) filter (where b.requirement = 'also needed')
        from dim_exercise e join bridge_exercise_equipment b using (exercise_id)
        where e.in_scope group by e.exercise_id""").fetchall()
    assert len(rows) == con.execute("select count(*) from dim_exercise where in_scope").fetchone()[0]
    assert all(primary == 1 for _, primary, _ in rows)
    # every dumbbell exercise needs a bench, and the bench is the only also-needed item
    bad = con.execute("""select e.exercise_id from dim_exercise e
        join bridge_exercise_equipment p on p.exercise_id = e.exercise_id and p.requirement = 'primary'
        where p.equipment_type_id = 'eqt_dumbbells' and (select count(*) from bridge_exercise_equipment a
            join dim_equipment_type t using (equipment_type_id)
            where a.exercise_id = e.exercise_id and a.requirement = 'also needed'
              and t.category = 'bench or rack') <> 1""").fetchall()
    assert bad == []


def test_types_with_no_exercises_in_this_release(con):
    for eqt in ("eqt_smith_machine", "eqt_neck_4_way", "eqt_grip", "eqt_stretch_trainer"):
        assert con.execute("""select count(*) from bridge_exercise_equipment b join dim_exercise e
            using (exercise_id) where e.in_scope and b.equipment_type_id = ?""", [eqt]).fetchone()[0] == 0, eqt


def test_every_other_type_has_an_exercise(con):
    """Each machine, cable, cardio and station type is reachable by at least one exercise
    (as primary or alternative), apart from the types left empty in this release."""
    missing = [r[0] for r in con.execute("""select equipment_type_id from dim_equipment_type t
        where t.category <> 'bench or rack'
          and equipment_type_id not in ('eqt_smith_machine', 'eqt_neck_4_way', 'eqt_grip',
                                        'eqt_stretch_trainer', 'eqt_pull_up_bar', 'eqt_dip_station')
          and not exists (select 1 from bridge_exercise_equipment b
                          where b.equipment_type_id = t.equipment_type_id
                            and b.requirement in ('primary', 'alternative'))""").fetchall()]
    assert missing == []


def test_rulings(con):
    ids = {r[0]: r[1:] for r in con.execute(
        "select exercise_id, in_scope, fedb_id, movement_id, tier from dim_exercise").fetchall()}
    # lever and cable deadlifts are in; Pallof press and the calf-machine shrug are out
    assert ids["ex_lever_deadlift"][0] and ids["ex_cable_deadlift"][0]
    assert ids["ex_pallof_press"][0] is False
    assert ids["ex_calf_machine_shoulder_shrug"][0] is False
    # Ruling 9: the back extension bench leads with hip extension, the seated machine with
    # trunk extension; the glute ham raise stays knee flexion; bikes lead with knee extension
    assert ids["ex_back_extension_on_bench"][2] == "mov_hip_extension"
    assert ids["ex_seated_back_extension_machine"][2] == "mov_trunk_extension"
    assert ids["ex_glute_ham_raise"][2] == "mov_knee_flexion"
    for bike in ("ex_upright_bike", "ex_recumbent_bike", "ex_indoor_cycle", "ex_air_bike"):
        assert ids[bike][2] == "mov_knee_extension", bike
    assert _equipment(con, "ex_back_extension_on_bench") == {
        "eqt_back_extension_bench": "primary", "eqt_glute_ham_developer": "alternative",
        "eqt_glute_ham_reverse_hyper_combo": "alternative"}
    for e in ("ex_triceps_pushdown", "ex_kneeling_cable_crunch", "ex_face_pull"):
        assert _equipment(con, e)["eqt_lat_pulldown"] == "alternative", e
    # Ruling 10: pullover and close-grip press are supported by the upper back on a bench;
    # the lying supination entry is out like the pronation entry
    reasons = dict(con.execute("select exercise_id, scope_reason from dim_exercise").fetchall())
    for e in ("ex_dumbbell_pullover", "ex_close_grip_dumbbell_press"):
        assert reasons[e] == "in: dumbbell, supported (upper back on a bench)", e
    assert ids["ex_dumbbell_lying_supination"][0] is False
    assert con.execute("""select count(*) from ref_exercise_variant
        where fedb_id = 'Dumbbell_Lying_Supination'""").fetchone()[0] == 0
    # bodyweight moves lying or seated on a bench are in, on the bench; bench dips are out
    for e, bench in (("ex_decline_crunch", "eqt_bench_decline"), ("ex_decline_oblique_crunch", "eqt_bench_decline"),
                     ("ex_decline_reverse_crunch", "eqt_bench_decline"),
                     ("ex_flat_bench_lying_leg_raise", "eqt_bench_flat"),
                     ("ex_flat_bench_leg_pull_in", "eqt_bench_flat"),
                     ("ex_seated_flat_bench_leg_pull_in", "eqt_bench_flat")):
        assert ids[e][0] and ids[e][3] == "bodyweight station", e
        assert _equipment(con, e)[bench] == "primary", e
    assert reasons["ex_seated_flat_bench_leg_pull_in"] == "in: bodyweight, seated on a bench"
    assert reasons["ex_bench_dips"] == "out: bodyweight, not supported"
    assert reasons["ex_vertical_swing"] == "out: swings"
    for e in ("ex_smith_machine_bent_over_row", "ex_smith_machine_hip_raise"):
        assert reasons[e] == "out: Smith machine", e
    # two treadmill rows
    assert ids["ex_treadmill_walking"][0] and ids["ex_treadmill_running"][0]
    # behind-the-neck pulldown merged into the lat pulldown; rope pushdown into the pushdown
    fedb = {v[1] for v in ids.values()}
    assert "Wide-Grip_Pulldown_Behind_The_Neck" not in fedb
    assert "Triceps_Pushdown_-_Rope_Attachment" not in fedb
    assert _equipment(con, "ex_lat_pulldown") == {
        "eqt_lat_pulldown": "primary", "eqt_lat_pulldown_low_row_combo": "alternative",
        "eqt_lat_pulldown_high_row_combo": "alternative"}
    # combo machines are alternatives on the base exercise
    assert _equipment(con, "ex_machine_chest_press") == {
        "eqt_chest_press": "primary", "eqt_chest_shoulder_press_combo": "alternative",
        "eqt_chest_press_row_combo": "alternative"}
    # a dumbbell exercise needs its bench
    assert _equipment(con, "ex_incline_dumbbell_press") == {
        "eqt_dumbbells": "primary", "eqt_bench_adjustable": "also needed"}
    assert _equipment(con, "ex_seated_dumbbell_shoulder_press") == {
        "eqt_dumbbells": "primary", "eqt_bench_utility": "also needed"}
    # Smith machine rows and unsupported bodyweight rows are out
    assert con.execute("""select count(*) from dim_exercise where in_scope
        and (name ilike '%smith%' or exercise_id in ('ex_pull_up', 'ex_dip', 'ex_hanging_leg_raise'))
        """).fetchone()[0] == 0
    # assisted pull-up and dip machines are bodyweight stations
    assert ids["ex_assisted_pull_up"][3] == "bodyweight station"


def _words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def test_no_twelve_word_run_copied_from_fedb_instructions(con):
    """Start and end positions are our own words: no run of 12 words appears in any
    free-exercise-db instruction text."""
    runs = set()
    for (steps,) in con.execute("select instructions from raw_free_exercise_db").fetchall():
        words = _words(" ".join(steps or []))
        runs.update(tuple(words[i:i + 12]) for i in range(len(words) - 11))
    copied = []
    for exercise_id, start, end in con.execute(
            "select exercise_id, start_position, end_position from dim_exercise").fetchall():
        for text in (start, end):
            words = _words(text or "")
            if any(tuple(words[i:i + 12]) in runs for i in range(len(words) - 11)):
                copied.append(exercise_id)
    assert copied == []


def test_twelve_word_check_catches_a_copy(con):
    steps = con.execute("""select instructions from raw_free_exercise_db
        where id = 'Leg_Extensions'""").fetchone()[0]
    copy = " ".join(_words(" ".join(steps))[:14])
    con.execute("update dim_exercise set start_position = ? where exercise_id = 'ex_leg_extension'", [copy])
    try:
        test_no_twelve_word_run_copied_from_fedb_instructions(con)
    except AssertionError:
        return
    raise AssertionError("a copied run was not caught")


def test_new_catalog_sources(con):
    rows = {r[0]: r[1:] for r in con.execute(
        "select source_id, url, license, accessed_on::varchar, use from ref_source").fetchall()}
    for source_id in ("src_catalog_concept2", "src_catalog_versaclimber", "src_catalog_marpo",
                      "src_catalog_scifit"):
        url, license, accessed_on, use = rows[source_id]
        assert url.startswith("https://") and license and accessed_on and use == "facts cited", source_id


AVAILABLE = """
with gym(equipment_type_id) as (select unnest(?::varchar[])),
have as (
    select equipment_type_id from gym
    union
    select s.equipment_type_id from ref_equipment_substitute s
    join gym g on g.equipment_type_id = s.substitute_type_id
)
select e.exercise_id from dim_exercise e
where e.in_scope
  and exists (select 1 from bridge_exercise_equipment b join gym using (equipment_type_id)
              where b.exercise_id = e.exercise_id and b.requirement in ('primary', 'alternative'))
  and not exists (select 1 from bridge_exercise_equipment b
                  where b.exercise_id = e.exercise_id and b.requirement = 'also needed'
                    and b.equipment_type_id not in (select equipment_type_id from have))
"""


def test_availability_with_bench_substitutes(con):
    """Dumbbells and one adjustable bench give the flat, upright and incline dumbbell work
    (the adjustable bench stands in for the flat and utility benches), not the decline work."""
    got = {r[0] for r in con.execute(AVAILABLE, [["eqt_dumbbells", "eqt_bench_adjustable"]]).fetchall()}
    for e in ("ex_dumbbell_bench_press", "ex_seated_dumbbell_shoulder_press", "ex_incline_dumbbell_press",
              "ex_seated_dumbbell_curl"):
        assert e in got, e
    assert "ex_decline_dumbbell_bench_press" not in got
    flat_only = {r[0] for r in con.execute(AVAILABLE, [["eqt_dumbbells", "eqt_bench_flat"]]).fetchall()}
    assert "ex_dumbbell_bench_press" in flat_only
    assert "ex_seated_dumbbell_shoulder_press" not in flat_only
    assert "ex_incline_dumbbell_press" not in flat_only
    # a utility bench is a seat with a fixed back: it gives the upright seated work only
    utility_only = {r[0] for r in con.execute(AVAILABLE, [["eqt_dumbbells", "eqt_bench_utility"]]).fetchall()}
    assert "ex_seated_dumbbell_shoulder_press" in utility_only
    for e in ("ex_dumbbell_bench_press", "ex_dumbbell_fly", "ex_lying_dumbbell_triceps_extension",
              "ex_incline_dumbbell_press"):
        assert e not in utility_only, e


def test_bench_primary_only_for_bodyweight_on_a_bench(con):
    assert _failing(con, "exercise_scope") == 0
    con.execute("""update bridge_exercise_equipment set requirement = 'primary'
        where exercise_id = 'ex_dumbbell_bench_press' and equipment_type_id = 'eqt_bench_flat'""")
    con.execute("""update bridge_exercise_equipment set requirement = 'also needed'
        where exercise_id = 'ex_dumbbell_bench_press' and equipment_type_id = 'eqt_dumbbells'""")
    # a bench as primary with a dumbbell reason 1; tier does not follow the bench 1
    assert _failing(con, "exercise_scope") == 2
    con.execute("""update dim_exercise set scope_reason = 'in: bodyweight, lying on a bench'
        where exercise_id = 'ex_leg_extension'""")
    # a bodyweight-on-a-bench reason on a machine primary 1
    assert _failing(con, "exercise_scope") == 3


def test_variants(con):
    assert _columns(con, "ref_exercise_variant") == ["variant_name", "fedb_id", "exercise_id", "source_id"]
    rows = {r[0]: r[1:] for r in con.execute("select fedb_id, variant_name, exercise_id from ref_exercise_variant").fetchall()}
    assert len(rows) >= 40
    assert rows["Wide-Grip_Pulldown_Behind_The_Neck"][1] == "ex_lat_pulldown"
    assert rows["Triceps_Pushdown_-_Rope_Attachment"][1] == "ex_triceps_pushdown"
    names = dict(con.execute("select fedb_id, name from stg_free_exercise_db").fetchall())
    assert all(names[f] == v for f, (v, _) in rows.items())


def test_variant_rule_catches_bad_rows(con):
    assert _failing(con, "exercise_variant") == 0
    con.execute("""insert into ref_exercise_variant values
        ('', 'Chin-Up', 'ex_nope', 'src_gym_atlas'),
        ('Leg extension', 'Leg_Extensions', 'ex_leg_extension', 'src_free_exercise_db')""")
    # row 1: empty name, fedb twice (and the real Chin-Up row with it), unknown exercise,
    # wrong source (5); row 2: equals an exercise name, fedb already an exercise row (2)
    assert _failing(con, "exercise_variant") == 7
