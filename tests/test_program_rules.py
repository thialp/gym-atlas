"""Program rules, split templates and schedules (ref_program_rule, dim_split_template,
dim_schedule), all written by tools/make_program_rules.py."""
import csv
import importlib.util
import re
import subprocess
import sys

import pytest
from gym_atlas.build import REPO_ROOT, run_data_tests

CSVS = ["data/reference/ref_program_rule.csv", "data/reference/dim_split_template.csv",
        "data/reference/dim_schedule.csv"]
RULE_COLUMNS = ["rule_id", "parameter", "value_low", "value_high", "unit", "applies_to", "source_id",
                "location", "note"]
SPLIT_COLUMNS = ["split_id", "days_per_week", "day_number", "focus", "applies_to", "source_id",
                 "location", "note"]
SCHEDULE_COLUMNS = ["schedule_id", "days_per_week", "strength_minutes", "cardio_minutes"]


@pytest.fixture(scope="module")
def mk():
    """tools/make_program_rules.py as a module (importing it writes nothing)."""
    spec = importlib.util.spec_from_file_location(
        "make_program_rules", REPO_ROOT / "tools" / "make_program_rules.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _failing(con, name):
    return {r.name: r.failing_rows for r in run_data_tests(con)}[name]


def _columns(con, table):
    return [r[0] for r in con.execute(
        "select column_name from information_schema.columns "
        f"where table_name = '{table}' order by ordinal_position").fetchall()]


def test_make_program_rules_reproduces_csvs(tmp_path):
    """tools/make_program_rules.py is how the three CSVs are written."""
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "make_program_rules.py"), str(tmp_path)],
                   check=True)
    for rel in CSVS:
        assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes(), rel


def test_importing_the_tool_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    spec = importlib.util.spec_from_file_location(
        "make_program_rules_import", REPO_ROOT / "tools" / "make_program_rules.py")
    spec.loader.exec_module(importlib.util.module_from_spec(spec))
    assert list(tmp_path.iterdir()) == []


def test_columns(con):
    assert _columns(con, "ref_program_rule") == RULE_COLUMNS
    assert _columns(con, "dim_split_template") == SPLIT_COLUMNS
    assert _columns(con, "dim_schedule") == SCHEDULE_COLUMNS


# ref_program_rule

def test_every_rule_row_cites_a_source_in_ref_source(con):
    rows = con.execute("""select rule_id, source_id from ref_program_rule
        where source_id is null or source_id not in (select source_id from ref_source)""").fetchall()
    assert rows == []
    assert con.execute("select count(*) from ref_program_rule").fetchone()[0] > 0


def test_program_rule_data_test_passes(con):
    assert _failing(con, "program_rule_rules") == 0


def test_program_rule_data_test_catches_bad_rows(con):
    con.execute("""insert into ref_program_rule values
        ('rule_901', 'x', 1, 2, 'sets', 'novice', 'src_nope', 'p. 1', null),
        ('rule_902', 'x', 1, 2, 'sets', 'novice', null, 'p. 1', null),
        ('rule_903', 'x', 3, 2, 'sets', 'novice', 'src_acsm_2009_progression', 'p. 1', null),
        ('rule_904', 'x', 1, 2, 'sets', 'beginner', 'src_acsm_2009_progression', 'p. 1', null),
        ('rule_905', 'x', 1, 2, 'sets', 'novice', 'src_acsm_2009_progression', '', null),
        ('rule_906', 'x', 1, 2, 'sets', 'novice', 'src_gym_atlas', 'Gym Atlas', 'a pick'),
        ('rule_001', 'y', 1, 2, 'sets', 'novice', 'src_acsm_2009_progression', 'p. 1', null),
        ('Rule_907', 'z', 1, 2, 'sets', 'novice', 'src_acsm_2009_progression', 'p. 1', null),
        ('rule_908', '', 1, 2, 'sets', 'novice', 'src_acsm_2009_progression', 'p. 1', null),
        ('rule_909', 'w', 1, 2, '', 'novice', 'src_acsm_2009_progression', 'p. 1', null)""")
    # unknown source, null source, low above high, bad applies_to, empty location,
    # src_gym_atlas row whose note does not say it is an assumption, duplicate rule_id
    # (both rows), bad rule_id, empty parameter, empty unit
    assert _failing(con, "program_rule_rules") == 11


def test_assumption_rows(con):
    """Ruling 3: where no source gives a value, a stated Gym Atlas assumption."""
    rows = con.execute("""select parameter, value_low, value_high, unit, note from ref_program_rule
        where source_id = 'src_gym_atlas' order by parameter""").fetchall()
    assert [(r[0], float(r[1]), float(r[2]), r[3]) for r in rows] == [
        ("changeover_seconds", 60.0, 60.0, "seconds"),
        ("seconds_per_rep", 3.0, 3.0, "seconds"),
    ]
    assert all(r[4].startswith("Assumption, no source found.") for r in rows)


def test_generator_defaults_and_their_sources(con):
    rows = dict((r[0], (float(r[1]), float(r[2]), r[3])) for r in con.execute(
        """select parameter, value_low, value_high, source_id from ref_program_rule
           where parameter like 'default_%'""").fetchall())
    assert rows == {
        "default_sets": (2.0, 2.0, "src_acsm_2026"),
        "default_reps": (10.0, 10.0, "src_acsm_2009_progression"),
        "default_rest_seconds": (90.0, 90.0, "src_acsm_2009_progression"),
    }


def test_defaults_sit_inside_the_cited_ranges(con):
    def value(parameter, source, col="value_low"):
        return float(con.execute(f"""select {col} from ref_program_rule
            where parameter = '{parameter}' and source_id = '{source}'""").fetchone()[0])
    assert value("sets_per_exercise_minimum", "src_acsm_2026") <= 2
    assert value("repetitions_per_set", "src_acsm_2009_progression") <= 10 <= \
        value("repetitions_per_set", "src_acsm_2009_progression", "value_high")
    assert value("rest_between_sets_assistance_exercise", "src_acsm_2009_progression") <= 90 <= \
        value("rest_between_sets_assistance_exercise", "src_acsm_2009_progression", "value_high")


def test_one_row_per_generator_parameter(con):
    """The generator reads these parameters by name, so each has exactly one row."""
    for p in ("changeover_seconds", "seconds_per_rep", "default_sets", "default_reps",
              "default_rest_seconds"):
        assert con.execute(f"select count(*) from ref_program_rule where parameter = '{p}'"
                           ).fetchone()[0] == 1, p


def test_weekly_set_rows_are_context_for_all_adults(con):
    rows = con.execute("""select rule_id, applies_to, note from ref_program_rule
        where parameter like 'weekly_sets%'""").fetchall()
    assert len(rows) >= 3
    for rule_id, applies_to, note in rows:
        assert applies_to == "all", rule_id
        assert "Not beginner-specific." in note, rule_id


def test_no_source_found_gaps_are_listed_not_loaded(con, mk):
    """Gaps with no source stay in the tool as NO_SOURCE with the reason; they get no row."""
    assert mk.NO_SOURCE
    assert all(reason.strip() for reason in mk.NO_SOURCE.values())
    params = {r[0] for r in con.execute("select parameter from ref_program_rule").fetchall()}
    assert not (set(mk.NO_SOURCE) & params)
    assert con.execute("select count(*) from ref_program_rule "
                       "where source_id = 'no source found'").fetchone()[0] == 0


def test_rule_notes_follow_the_writing_rules():
    with (REPO_ROOT / CSVS[0]).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    with (REPO_ROOT / CSVS[1]).open(encoding="utf-8", newline="") as f:
        rows += list(csv.DictReader(f))
    banned = ["delve", "tapestry", "testament", "pivotal", "vibrant", "crucial", "foster", "leverage",
              "enhance", "showcase", "underscore", "multifaceted", "robust", "landscape",
              "serves as", "boasts", "stands as", "features"]
    for r in rows:
        text = f"{r.get('note', '')} {r.get('location', '')}"
        assert not re.search("[\u2018\u2019\u201c\u201d]", text), r
        assert "**" not in text, r
        assert not [w for w in banned if re.search(rf"\b{w}", text.lower())], r
        for sentence in re.split(r"(?<=\.)\s+", r.get("note", "").strip()):
            assert not re.search(r"ing\.?$", sentence.split(",")[-1].strip()), sentence


# dim_split_template

def test_split_templates_are_the_sourced_ones(con):
    rows = con.execute("""select split_id, days_per_week, count(*), min(day_number), max(day_number)
        from dim_split_template group by all order by split_id""").fetchall()
    assert rows == [
        ("split_full_body_2", 2, 2, 1, 2),
        ("split_full_body_3", 3, 3, 1, 3),
        ("split_upper_lower_4", 4, 4, 1, 4),
    ]
    assert con.execute("""select count(*) from dim_split_template
        where focus in ('push', 'pull', 'legs') or split_id like '%push%'""").fetchone()[0] == 0


def test_split_template_data_test_passes_and_catches(con):
    assert _failing(con, "split_template_rules") == 0
    con.execute("""insert into dim_split_template values
        ('split_x', 2, 3, 'full body', 'novice', 'src_acsm_2009_progression', 'p. 1', null),
        ('split_y', 2, 1, 'push', 'novice', 'src_acsm_2009_progression', 'p. 1', null),
        ('split_z', 2, 1, 'full body', 'novice', 'src_nope', 'p. 1', null),
        ('split_full_body_2', 2, 1, 'full body', 'novice', 'src_acsm_2009_progression', 'p. 1', null)""")
    # day_number above days_per_week, focus outside the list, unknown source,
    # duplicate (split_id, day_number) (both rows)
    assert _failing(con, "split_template_rules") == 5


# dim_schedule

def test_schedule_grid(con):
    assert con.execute("select count(*), count(distinct schedule_id) from dim_schedule").fetchone() == (112, 112)
    assert [r[0] for r in con.execute("select distinct days_per_week from dim_schedule order by 1").fetchall()] == \
        list(range(1, 8))
    assert [r[0] for r in con.execute("select distinct strength_minutes from dim_schedule order by 1").fetchall()] == \
        [30, 45, 60, 90]
    assert [r[0] for r in con.execute("select distinct cardio_minutes from dim_schedule order by 1").fetchall()] == \
        [0, 15, 30, 45]
    assert con.execute("""select days_per_week, strength_minutes, cardio_minutes from dim_schedule
        where schedule_id = 'sch_3d_45s_30c'""").fetchone() == (3, 45, 30)


def test_schedule_data_test_passes_and_catches(con):
    assert _failing(con, "schedule_rules") == 0
    con.execute("""insert into dim_schedule values
        ('sch_3d_45s_30c', 3, 45, 30), ('sch_8d_45s_30c', 8, 45, 30),
        ('sch_2d_40s_0c', 2, 40, 0), ('sch_2d_45s_5c', 2, 45, 5), ('sch_2d_45s_99c', 2, 45, 30)""")
    # duplicate id (both rows), days outside 1-7, strength minutes outside the list,
    # cardio minutes outside the list, id that does not spell its values
    assert _failing(con, "schedule_rules") == 6


# ref_source rows for the program rules

def test_program_rule_sources(con):
    rows = dict(con.execute("""select source_id, license from ref_source where source_id in
        (select distinct source_id from ref_program_rule)""").fetchall())
    assert set(rows) == {"src_acsm_2009_progression", "src_acsm_2026", "src_garber_2011_quantity_quality",
                         "src_hhs_2018_activity_guidelines", "src_schoenfeld_2017_weekly_volume",
                         "src_iversen_2021_time_efficient", "src_gym_atlas"}
    assert rows["src_acsm_2026"] == "CC BY-NC-ND 4.0 (stated on the PubMed Central page); facts cited only"
    assert rows["src_iversen_2021_time_efficient"] == "CC BY 4.0"
