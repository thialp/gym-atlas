"""Exercise-to-muscle table (fact_exercise_muscle) and the rules that set its levels."""
import csv
import importlib.util
import subprocess
import sys

import pytest
from gym_atlas.build import REPO_ROOT, run_data_tests

COLUMNS = ["exercise_id", "muscle_id", "role", "involvement", "evidence", "source_id"]
SOURCE_CSV = REPO_ROOT / "data" / "reference" / "sources" / "exercise_muscle_evidence.csv"
GRAYS = "src_grays_anatomy_1918"
STUDY = "src_stien_2021_lower_limb"


@pytest.fixture(scope="module")
def mk():
    """tools/make_exercise_muscle.py as a module (importing it writes nothing)."""
    spec = importlib.util.spec_from_file_location(
        "make_exercise_muscle", REPO_ROOT / "tools" / "make_exercise_muscle.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _failing(con):
    return {r.name: r.failing_rows for r in run_data_tests(con)}["exercise_muscle_rules"]


def _reading(**kw):
    row = {"exercise_id": "ex_a", "muscle_id": "mus_a", "role": "prime mover", "evidence": "emg study",
           "source_id": "src_s", "level": "3", "basis": "band", "match": "gym exercise", "twin_of": "",
           "finding": "x"}
    row.update(kw)
    return row


def _row(exercise_id="ex_a", muscle_id="mus_a", role="prime mover", evidence="emg study",
         involvement=3, source_id="src_s", twin_of=""):
    return {"exercise_id": exercise_id, "muscle_id": muscle_id, "role": role, "evidence": evidence,
            "involvement": involvement, "source_id": source_id, "twin_of": twin_of}


# ---- the built table ---------------------------------------------------------

def test_columns_and_types(con):
    cols = con.execute("select column_name, data_type from information_schema.columns "
                       "where table_name = 'fact_exercise_muscle' order by ordinal_position").fetchall()
    assert [c[0] for c in cols] == COLUMNS
    assert dict(cols)["involvement"] == "INTEGER"


def test_make_exercise_muscle_reproduces_csv(tmp_path):
    """tools/make_exercise_muscle.py is how fact_exercise_muscle.csv is written."""
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "make_exercise_muscle.py"), str(tmp_path)],
                   check=True)
    rel = "data/reference/fact_exercise_muscle.csv"
    assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes(), rel


def test_every_in_scope_exercise_is_covered(con):
    n_in = con.execute("select count(*) from dim_exercise where in_scope").fetchone()[0]
    covered = con.execute("select count(distinct exercise_id) from fact_exercise_muscle").fetchone()[0]
    assert covered == n_in
    evidence = {r[0] for r in con.execute("select distinct evidence from fact_exercise_muscle").fetchall()}
    assert evidence == {"emg review", "emg study", "anatomy derivation"}


def test_rules_pass_and_catch_bad_rows(con):
    assert _failing(con) == 0
    con.execute(f"""insert into fact_exercise_muscle values
        ('ex_nope', 'mus_biceps_brachii', 'synergist', 1, 'anatomy derivation', '{GRAYS}'),
        ('ex_stiff_legged_dumbbell_deadlift', 'mus_gluteus_maximus', 'synergist', 1, 'anatomy derivation', '{GRAYS}'),
        ('ex_leg_extension', 'mus_nope', 'synergist', 1, 'anatomy derivation', '{GRAYS}'),
        ('ex_leg_extension', 'mus_gluteus_maximus', 'helper', 4, 'guess', 'src_nope')""")
    # unknown exercise 1; out-of-scope exercise 1; unknown muscle 1; role, involvement, evidence, source 4
    assert _failing(con) == 7
    con.execute(f"""insert into fact_exercise_muscle values
        ('ex_leg_extension', 'mus_rectus_femoris', 'prime mover', 3, 'emg study', '{STUDY}'),
        ('ex_leg_extension', 'mus_quadriceps_femoris', 'prime mover', 2, 'anatomy derivation', '{GRAYS}'),
        ('ex_leg_extension', 'mus_soleus', 'synergist', 1, 'emg study', '{GRAYS}')""")
    # pair twice 1; parent beside its parts 1; study row citing a source with no DOI or PMC URL 1
    assert _failing(con) == 10
    con.execute(f"""insert into fact_exercise_muscle values
        ('ex_leg_extension', 'mus_tibialis_anterior', 'stabilizer', 3, 'emg study', '{STUDY}'),
        ('ex_tibialis_raise', 'mus_soleus', 'prime mover', 3, 'anatomy derivation', '{GRAYS}'),
        ('ex_tibialis_raise', 'mus_gastrocnemius', 'synergist', 2, 'anatomy derivation', '{GRAYS}'),
        ('ex_tibialis_raise', 'mus_fibularis_longus', 'stabilizer', 2, 'anatomy derivation', '{GRAYS}')""")
    # stabilizer above 2: 1; anatomy prime mover above 2: 1; anatomy synergist and stabilizer not at 1: 2
    assert _failing(con) == 14


def test_anatomy_row_above_the_exercise_emg_level_is_caught(con):
    levels = con.execute("""select evidence, involvement from fact_exercise_muscle
        where exercise_id = 'ex_tibialis_raise'""").fetchall()
    assert levels == [("anatomy derivation", 2)]
    con.execute(f"""insert into fact_exercise_muscle values
        ('ex_tibialis_raise', 'mus_soleus', 'synergist', 1, 'emg study', '{STUDY}')""")
    assert _failing(con) == 1  # the anatomy prime mover at 2 now sits above the EMG level of 1


def test_exercise_without_prime_mover_and_hidden_muscle_are_caught(con):
    con.execute("delete from fact_exercise_muscle where exercise_id = 'ex_leg_extension' and role = 'prime mover'")
    assert _failing(con) == 1
    n = con.execute("select count(*) from fact_exercise_muscle where muscle_id = 'mus_rhomboids'").fetchone()[0]
    assert n > 0
    con.execute("update dim_muscle set shown_as_muscle_id = null where muscle_id = 'mus_rhomboids'")
    assert _failing(con) == 1 + n


def test_study_sources_have_doi_or_pmc_url(con):
    rows = con.execute("""select distinct s.source_id, s.url, s.license, s.use, cast(s.accessed_on as varchar)
        from fact_exercise_muscle f join ref_source s using (source_id)
        where f.evidence in ('emg review', 'emg study')""").fetchall()
    assert len(rows) >= 40
    for source_id, url, license_, use, accessed_on in rows:
        assert url.startswith(("https://doi.org/10.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC")), source_id
        assert source_id.count("_") >= 3 and license_ and use == "facts cited", source_id
        assert accessed_on == "2026-12-20", source_id


def test_parts_are_used_when_a_study_names_them(con):
    parts = dict(con.execute("""select muscle_id, evidence from fact_exercise_muscle
        where exercise_id = 'ex_leg_extension'""").fetchall())
    assert "mus_quadriceps_femoris" not in parts
    assert parts["mus_vastus_lateralis"] == "emg study"
    # the bench press review names the whole muscle, so the flat presses carry the parent
    press = {r[0] for r in con.execute("""select muscle_id from fact_exercise_muscle
        where exercise_id = 'ex_machine_chest_press'""").fetchall()}
    assert "mus_pectoralis_major" in press and "mus_pectoralis_major_sternal" not in press


def test_consistency_groups_agree_on_shared_muscles(con, mk):
    """Equivalent exercises never disagree on the role or level of a muscle they share."""
    in_scope = {r[0] for r in con.execute("select exercise_id from dim_exercise where in_scope").fetchall()}
    seen = set()
    for name, members in mk.CONSISTENCY_GROUPS.items():
        assert len(members) >= 2 and set(members) <= in_scope, name
        assert not seen & set(members), name  # an exercise sits in one group at most
        seen |= set(members)
        marks = ", ".join("?" for _ in members)
        clashes = con.execute(f"""select muscle_id from fact_exercise_muscle
            where exercise_id in ({marks}) group by muscle_id
            having count(distinct role) > 1 or count(distinct involvement) > 1""", list(members)).fetchall()
        assert clashes == [], name


def test_ruling_levels_in_the_built_table(con):
    def level(exercise_id, muscle_id):
        return con.execute("""select role, involvement, evidence from fact_exercise_muscle
            where exercise_id = ? and muscle_id = ?""", [exercise_id, muscle_id]).fetchone()
    # horizontal presses share the bench press review
    for exercise_id in ("ex_dumbbell_bench_press", "ex_machine_chest_press", "ex_machine_lying_chest_press"):
        assert level(exercise_id, "mus_pectoralis_major") == ("prime mover", 3, "emg review")
        assert level(exercise_id, "mus_deltoid_anterior") == ("synergist", 2, "emg review")
    # cable crunches take the crunch machine study
    assert level("ex_kneeling_cable_crunch", "mus_rectus_abdominis") == ("prime mover", 3, "emg study")
    assert level("ex_kneeling_cable_crunch", "mus_rectus_femoris") is None
    # lab-task cap, low-load floor, assisted drop, stabilizer cap
    assert level("ex_lying_dumbbell_triceps_extension", "mus_triceps_brachii") == ("prime mover", 2, "emg study")
    assert level("ex_straight_arm_pulldown", "mus_latissimus_dorsi") == ("prime mover", 2, "emg study")
    assert level("ex_assisted_pull_up", "mus_latissimus_dorsi") == ("prime mover", 2, "emg study")
    assert level("ex_machine_hip_thrust", "mus_erector_spinae") == ("stabilizer", 2, "emg review")
    # an exercise added after the research gets anatomy-derived rows
    assert level("ex_decline_crunch", "mus_rectus_abdominis") == ("prime mover", 2, "anatomy derivation")


def test_arnold_press_is_a_shoulder_abduction_press(con):
    assert con.execute("""select movement_id from dim_exercise
        where exercise_id = 'ex_seated_arnold_press'""").fetchone()[0] == "mov_shoulder_abduction"


# ---- the curated source file ---------------------------------------------------

def test_source_file_findings_are_short_and_private_columns_absent():
    with SOURCE_CSV.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0]) == ["exercise_id", "muscle_id", "role", "evidence", "source_id", "level",
                             "basis", "match", "twin_of", "finding"]
    for r in rows:
        if r["evidence"] == "anatomy derivation":
            assert r["finding"] == "" and r["source_id"] == "" and r["level"] == ""
        else:
            assert 0 < len(r["finding"].split()) < 25, r
            assert r["source_id"].startswith("src_")


# ---- the rules, one by one -------------------------------------------------------

def test_reading_level_bands_and_caps(mk):
    assert mk.reading_level(_reading(level="3")) == 3
    # a study that confirms activity without a magnitude takes the anatomy numbers
    assert mk.reading_level(_reading(level="", basis="no magnitude")) == 2
    assert mk.reading_level(_reading(level="", basis="no magnitude", role="synergist")) == 1
    # lab task: at most 2
    assert mk.reading_level(_reading(level="3", match="lab task")) == 2
    # unassisted study on an assisted machine: one level down, never below 1
    assert mk.reading_level(_reading(level="3", match="unassisted version")) == 2
    assert mk.reading_level(_reading(level="1", match="unassisted version")) == 1
    assert mk.reading_level(_reading(level="", basis="no magnitude", match="unassisted version")) == 2
    # stabilizer: at most 2
    assert mk.reading_level(_reading(level="3", role="stabilizer")) == 2
    # anatomy derivation before the exercise caps
    assert mk.reading_level(_reading(evidence="anatomy derivation", level="", basis="anatomy")) == 2
    assert mk.reading_level(_reading(evidence="anatomy derivation", level="", basis="anatomy",
                                     role="stabilizer")) == 1


def test_merge_keeps_higher_evidence_then_higher_level(mk):
    review = _row(evidence="emg review", involvement=2, source_id="src_review")
    study = _row(evidence="emg study", involvement=3, source_id="src_study")
    kept, dropped = mk.merge_readings([study, review])
    assert kept == [review] and dropped == [(study, review)]
    low = _row(evidence="emg study", involvement=1, source_id="src_low")
    kept, _ = mk.merge_readings([low, study])
    assert kept == [study]
    other = _row(muscle_id="mus_b", evidence="anatomy derivation", involvement=2, source_id="")
    kept, dropped = mk.merge_readings([low, other])
    assert kept == [low, other] and dropped == []


def test_low_load_floor_lifts_the_top_ranked_prime_mover(mk):
    rows = [_row(involvement=1), _row(muscle_id="mus_b", involvement=1),
            _row(muscle_id="mus_c", role="synergist", involvement=1)]
    mk.apply_low_load_floor(rows, {"ex_a": ("mus_a",)})
    assert [r["involvement"] for r in rows] == [2, 1, 1]
    # a floor entry for an exercise that does not need it, or a missing one, is an error
    with pytest.raises(SystemExit):
        mk.apply_low_load_floor([_row(involvement=3)], {"ex_a": ("mus_a",)})
    with pytest.raises(SystemExit):
        mk.apply_low_load_floor([_row(involvement=1)], {})


def test_harmonize_copies_the_best_row_to_members_that_disagree(mk):
    rows = [_row("ex_a", "mus_a", evidence="emg study", involvement=3, source_id="src_study"),
            _row("ex_b", "mus_a", evidence="anatomy derivation", involvement=2, source_id=""),
            _row("ex_b", "mus_b", role="synergist", evidence="anatomy derivation", involvement=1, source_id=""),
            _row("ex_c", "mus_a", evidence="emg study", involvement=3, source_id="src_other")]
    changed = mk.harmonize(rows, {"group": ("ex_a", "ex_b", "ex_c")})
    by = {(r["exercise_id"], r["muscle_id"]): r for r in rows}
    assert by["ex_b", "mus_a"]["evidence"] == "emg study" and by["ex_b", "mus_a"]["involvement"] == 3
    assert by["ex_b", "mus_a"]["source_id"] == "src_study"
    assert by["ex_c", "mus_a"]["source_id"] == "src_other"  # already agreed: keeps its own source
    assert ("ex_a", "mus_b") not in by  # a muscle is never added to an exercise
    assert [(c[0], c[1]) for c in changed] == [("ex_b", "mus_a")]


def test_resolve_parts_never_leaves_a_parent_beside_a_part(mk):
    parent_of = {"mus_part": "mus_whole", "mus_part2": "mus_whole"}
    review_parent = _row(muscle_id="mus_whole", evidence="emg review")
    study_part = _row(muscle_id="mus_part", evidence="emg study")
    kept, dropped = mk.resolve_parts([review_parent, study_part], parent_of)
    assert kept == [review_parent] and dropped == [study_part]
    study_parent = _row(muscle_id="mus_whole", evidence="emg study")
    kept, dropped = mk.resolve_parts([study_parent, study_part], parent_of)
    assert kept == [study_part] and dropped == [study_parent]  # a study names the part
    anatomy_parent = _row(muscle_id="mus_whole", evidence="anatomy derivation")
    anatomy_part = _row(muscle_id="mus_part", evidence="anatomy derivation")
    kept, dropped = mk.resolve_parts([anatomy_parent, anatomy_part], parent_of)
    assert kept == [anatomy_parent] and dropped == [anatomy_part]  # no study: the parent
    kept, dropped = mk.resolve_parts([anatomy_parent, study_part], parent_of)
    assert kept == [study_part]
    kept, dropped = mk.resolve_parts([anatomy_part], parent_of)
    assert kept == [anatomy_part] and dropped == []


def test_anatomy_levels_are_capped_by_role_emg_level_and_twin(mk):
    rows = [_row(muscle_id="mus_emg", involvement=1),
            _row(muscle_id="mus_p", evidence="anatomy derivation", involvement=None),
            _row(muscle_id="mus_s", role="synergist", evidence="anatomy derivation", involvement=None),
            _row("ex_b", "mus_p", evidence="anatomy derivation", involvement=None),
            _row("ex_b", "mus_t", role="stabilizer", evidence="anatomy derivation", involvement=None),
            _row("ex_c", "mus_emg", involvement=1), _row("ex_c", "mus_top", involvement=3),
            _row("ex_c", "mus_twin", evidence="anatomy derivation", involvement=None, twin_of="mus_emg")]
    mk.set_anatomy_levels(rows)
    by = {(r["exercise_id"], r["muscle_id"]): r["involvement"] for r in rows}
    assert by["ex_a", "mus_p"] == 1      # never above the exercise's highest EMG level
    assert by["ex_a", "mus_s"] == 1
    assert by["ex_b", "mus_p"] == 2      # no EMG row in the exercise: prime mover 2
    assert by["ex_b", "mus_t"] == 1
    assert by["ex_c", "mus_twin"] == 1   # takes its measured twin's level when that is lower


def test_derive_anatomy_uses_parent_rows_and_secondary_movements(mk):
    bridge = [("mov_x", "mus_whole", "prime mover", "src_g"), ("mov_x", "mus_part", "prime mover", "src_g"),
              ("mov_x", "mus_help", "synergist", "src_g"), ("mov_y", "mus_other", "prime mover", "src_g"),
              ("mov_y", "mus_help2", "synergist", "src_g"), ("mov_y", "mus_lone_part", "prime mover", "src_g")]
    parent_of = {"mus_part": "mus_whole", "mus_lone_part": "mus_absent"}
    rows = mk.derive_anatomy("ex_a", "mov_x", bridge, parent_of,
                             {"secondary": {"mov_y": "synergist"}, "stabilizers": ("mus_hold",)})
    assert [(r["muscle_id"], r["role"]) for r in rows] == [
        ("mus_whole", "prime mover"), ("mus_help", "synergist"),
        ("mus_other", "synergist"), ("mus_lone_part", "synergist"), ("mus_hold", "stabilizer")]
    assert all(r["evidence"] == "anatomy derivation" for r in rows)
