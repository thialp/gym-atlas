"""Every count in the README, docs/how-it-works.md and docs/sources.md equals the build
(plan 02 review focus 5).

Each claim is a pattern in the text of the two docs pages (PAGES) with one number group per count, and one
SQL query per group. A claim must appear exactly once. In the "What is in the
library today" section every number must belong to a claim, so a count added to that
section without a claim here fails the test instead of drifting. The README has its own
claims, and every number in it must belong to one."""
import importlib.util
import re

import pytest
from gym_atlas.build import REPO_ROOT

README = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
PAGES = "\n".join((REPO_ROOT / "docs" / page).read_text(encoding="utf-8")
                  for page in ("how-it-works.md", "sources.md"))
DRAWINGS = (REPO_ROOT / "data" / "reference" / "images" / "equipment" / "*.svg").as_posix()
EVIDENCE = (REPO_ROOT / "data" / "reference" / "sources" / "exercise_muscle_evidence.csv").as_posix()
DOWNLOAD = (REPO_ROOT / "download" / "gym-atlas-library" / "gym-equipment.csv").as_posix()
STATION = re.search(r"^STATION_EXERCISES = (\d+)$", (REPO_ROOT / "tools" / "make_library_download.py")
                    .read_text(encoding="utf-8"), flags=re.M).group(1)
LINKED = ("select equipment_type_id from bridge_exercise_equipment join dim_exercise using (exercise_id) "
          "where in_scope")
STUDY = "(url like '%doi.org%' or url like '%pmc.ncbi.nlm.nih.gov%')"
IN_SCOPE = "select count(*) from dim_exercise where in_scope and tier = '{}'"
ROLE = "select count(*) from fact_exercise_muscle where role = '{}'"
INVOLVEMENT = "select count(*) from fact_exercise_muscle where involvement = {}"
EMG = "evidence in ('emg review', 'emg study')"
MUSCLE = "select count(*) from dim_muscle where layer = '{}' and part_of_muscle_id is {} null"
GYM = "select {} from input_gym_equipment where gym_id = '{}'"
DRAWN = "select count(distinct muscle_id) from dim_body_hex where view = '{}'"
RULE = "select value_low::integer from ref_program_rule where parameter = '{}'"
# the two sample schedules: with cardio minutes (> 0) and without (= 0)
SCHEDULE = ("select distinct d.{} from input_plan_request r join dim_schedule d using (schedule_id) "
            "where d.cardio_minutes {}")
STRENGTH = "select distinct {} from mart_plan_session where kind = 'strength'"
DAY_SIZE = ("select distinct n from (select count(*) as n from mart_plan_session s "
            "join dim_schedule d using (schedule_id) where s.kind = 'strength' and d.cardio_minutes {} "
            "group by s.plan_id, s.day_number)")

CLAIMS = [
    (r"(\d+) muscle groups", ["select count(*) from dim_muscle_group"]),
    (r"(\d+) muscle entries: (\d+) surface entries \((\d+) whole muscles and (\d+) named parts", [
        "select count(*) from dim_muscle",
        "select count(*) from dim_muscle where layer = 'surface'",
        MUSCLE.format("surface", ""), MUSCLE.format("surface", "not")]),
    (r"(\d+) deep entries \((\d+) whole muscles and (\d+) named parts\)", [
        "select count(*) from dim_muscle where layer = 'deep'",
        MUSCLE.format("deep", ""), MUSCLE.format("deep", "not")]),
    (r"(\d+) carry an Uberon anatomy id", ["select count(uberon_id) from dim_muscle"]),
    (r"(\d+) joint movements", ["select count(*) from dim_movement"]),
    (r"(\d+) movement-to-muscle rows", ["select count(*) from bridge_movement_muscle"]),
    (r"(\d+) equipment types, from seated leg press to rowing machine, in (\d+) categories", [
        "select count(*) from dim_equipment_type",
        "select count(distinct category) from dim_equipment_type"]),
    (r"(\d+) aliases", ["select count(*) from ref_equipment_alias"]),
    (r"(\d+) manufacturer products from the current catalogs of (\d+) manufacturers", [
        "select count(*) from ref_equipment_model",
        "select count(distinct manufacturer) from ref_equipment_model"]),
    (r"(\d+) exercises in the library's scope: (\d+) on guided machines, (\d+) on cable stations, "
     r"(\d+) with dumbbells on a bench, (\d+) on bodyweight stations or lying or seated on a bench, "
     r"and (\d+) on cardio machines", [
        "select count(*) from dim_exercise where in_scope",
        IN_SCOPE.format("machine guided"), IN_SCOPE.format("cable"),
        IN_SCOPE.format("basic free weight"), IN_SCOPE.format("bodyweight station"),
        IN_SCOPE.format("cardio")]),
    (r"(\d+) come from free-exercise-db and (\d+) from manufacturer product names; (\d+) more", [
        "select count(*) from dim_exercise where in_scope and fedb_id is not null",
        "select count(*) from dim_exercise where in_scope and fedb_id is null",
        "select count(*) from dim_exercise where not in_scope"]),
    (r"(\d+) variants", ["select count(*) from ref_exercise_variant"]),
    (r"(\d+) exercise-to-muscle rows \(fact_exercise_muscle\) for the (\d+) exercises: "
     r"(\d+) prime mover, (\d+) synergist and (\d+) stabilizer rows", [
        "select count(*) from fact_exercise_muscle",
        "select count(distinct exercise_id) from fact_exercise_muscle",
        ROLE.format("prime mover"), ROLE.format("synergist"), ROLE.format("stabilizer")]),
    (r"Involvement is 3 on (\d+) rows, 2 on (\d+) and 1 on (\d+)", [
        INVOLVEMENT.format(3), INVOLVEMENT.format(2), INVOLVEMENT.format(1)]),
    (r"(\d+) rows rest on EMG \((\d+) from systematic reviews and (\d+) from single studies\) "
     r"and (\d+) on anatomy", [
        f"select count(*) from fact_exercise_muscle where {EMG}",
        "select count(*) from fact_exercise_muscle where evidence = 'emg review'",
        "select count(*) from fact_exercise_muscle where evidence = 'emg study'",
        "select count(*) from fact_exercise_muscle where evidence = 'anatomy derivation'"]),
    (r"(\d+) of the (\d+) exercises have at least one EMG row", [
        f"select count(distinct exercise_id) from fact_exercise_muscle where {EMG}",
        "select count(*) from dim_exercise where in_scope"]),
    (r"(\d+) readings", [f"select count(*) from read_csv('{EVIDENCE}')"]),
    (r"(\d+) cited papers", [f"select count(*) from ref_source where {STUDY}"]),
    (r"(\d+) of them have EMG readings in the evidence file, (\d+) \(Macintosh 1986, Neumann 2010\) are "
     r"the source of muscle actions, and (\d+) are the source of program rules", [
        f"select count(distinct source_id) from read_csv('{EVIDENCE}') where source_id in "
        f"(select source_id from ref_source where {STUDY})",
        f"select count(*) from ref_source where {STUDY} and source_id not in "
        f"(select source_id from read_csv('{EVIDENCE}') where source_id is not null) "
        f"and source_id not in (select source_id from ref_program_rule)",
        f"select count(*) from ref_source where {STUDY} and source_id in "
        f"(select source_id from ref_program_rule)"]),
    (r"(\d+) of the papers with readings are the source of at least one exercise-to-muscle row; "
     r"the readings of the other (\d+)", [
        f"select count(distinct source_id) from fact_exercise_muscle where source_id in "
        f"(select source_id from ref_source where {STUDY})",
        f"select count(distinct source_id) from read_csv('{EVIDENCE}') where source_id in "
        f"(select source_id from ref_source where {STUDY}) and source_id not in "
        f"(select source_id from fact_exercise_muscle where source_id is not null)"]),
    (r"(\d+) program rules \(ref_program_rule\)", ["select count(*) from ref_program_rule"]),
    (r"(\d+) rows cite (\d+) sources \(ACSM position stands, the US physical activity guidelines, "
     r"a meta-analysis and a review\), and (\d+) are stated Gym Atlas assumptions", [
        "select count(*) from ref_program_rule where source_id <> 'src_gym_atlas'",
        "select count(distinct source_id) from ref_program_rule where source_id <> 'src_gym_atlas'",
        "select count(*) from ref_program_rule where source_id = 'src_gym_atlas'"]),
    (r"(\d+) split templates that a source names \(dim_split_template\) and (\d+) schedules", [
        "select count(distinct split_id) from dim_split_template",
        "select count(*) from dim_schedule"]),
    (r"\(int_gym_exercise_available\): (\d+) at Sample club A and (\d+) at Sample club B", [
        "select count(*) from int_gym_exercise_available where gym_id = 'gym_sample_a'",
        "select count(*) from int_gym_exercise_available where gym_id = 'gym_sample_b'"]),
    (r"(\d+) cardio MET values", ["select count(*) from ref_cardio_met"]),
    (r"for (\d+) of the (\d+) cardio machine types", [
        "select count(distinct equipment_type_id) from ref_cardio_met",
        "select count(*) from dim_equipment_type where category = 'cardio'"]),
    (r"The other (\d+) \(", [
        "select count(*) from dim_equipment_type where category = 'cardio' and equipment_type_id "
        "not in (select equipment_type_id from ref_cardio_met)"]),
    (r"(\d+) catalog exercises from free-exercise-db", ["select count(*) from stg_free_exercise_db"]),
    (r"(\d+) sample gyms", ["select count(*) from input_gym where kind = 'sample real'"]),
    (r"(\d+) sources in ref_source: (\d+) copied, (\d+) facts cited and (\d+) studied only", [
        "select count(*) from ref_source",
        "select count(*) from ref_source where use = 'copied'",
        "select count(*) from ref_source where use = 'facts cited'",
        "select count(*) from ref_source where use = 'studied only'"]),
    (r"A hex body map \(dim_body_hex\) in (\d+) views of (\d+) hexes each, with (\d+) drawn muscles in "
     r"front, (\d+) in back, (\d+) in deep_front and (\d+) in deep_back", [
        "select count(distinct view) from dim_body_hex",
        "select case when min(n) = max(n) then min(n) end from "
        "(select count(*) as n from dim_body_hex group by view)",
        DRAWN.format("front"), DRAWN.format("back"), DRAWN.format("deep_front"), DRAWN.format("deep_back")]),
    (r"mart_library_exercise_region has (\d+) rows", ["select count(*) from mart_library_exercise_region"]),
    (r"Sample club A has (\d+) equipment types and (\d+) units, Sample club B has (\d+) types "
     r"and (\d+) units", [
        GYM.format("count(*)", "gym_sample_a"), GYM.format("sum(quantity)", "gym_sample_a"),
        GYM.format("count(*)", "gym_sample_b"), GYM.format("sum(quantity)", "gym_sample_b")]),
    (r"It holds (\d+) requests, (\d+) for each sample gym: (\d+) days a week with (\d+) strength minutes "
     r"and (\d+) cardio minutes a day, and (\d+) days a week with (\d+) strength minutes and no cardio", [
        "select count(*) from input_plan_request",
        "select case when min(n) = max(n) then min(n) end from "
        "(select count(*) as n from input_plan_request group by gym_id)",
        SCHEDULE.format("days_per_week", "> 0"), SCHEDULE.format("strength_minutes", "> 0"),
        SCHEDULE.format("cardio_minutes", "> 0"),
        SCHEDULE.format("days_per_week", "= 0"), SCHEDULE.format("strength_minutes", "= 0")]),
    (r"A strength row has (\d+) sets of (\d+) to (\d+) repetitions with (\d+) seconds of rest", [
        STRENGTH.format("sets"), STRENGTH.format("reps_low"), STRENGTH.format("reps_high"),
        STRENGTH.format("rest_seconds")]),
    (r"One exercise takes (\d+)\.0 minutes: (\d+) sets of (\d+) repetitions at (\d+) seconds each, "
     r"the rest after each set, and (\d+) seconds to change over", [
        STRENGTH.format("minutes::integer"),
        RULE.format("default_sets"), RULE.format("default_reps"), RULE.format("seconds_per_rep"),
        RULE.format("changeover_seconds")]),
    (r"so a (\d+)-minute day has (\d+) and a (\d+)-minute day has (\d+)", [
        SCHEDULE.format("strength_minutes", "> 0"), DAY_SIZE.format("> 0"),
        SCHEDULE.format("strength_minutes", "= 0"), DAY_SIZE.format("= 0")]),
    (r"int_session_candidates has (\d+) rows: (\d+) strength rows and (\d+) cardio machines", [
        "select count(*) from int_session_candidates",
        "select count(*) from int_session_candidates where kind = 'strength'",
        "select count(*) from int_session_candidates where kind = 'cardio'"]),
    (r"The (\d+) major groups go in every day", [
        "select count(distinct muscle_group_id) from int_session_candidates where group_tier = 'major'"]),
    (r"The (\d+) minor groups \(", [
        "select (select count(*) from dim_muscle_group) - count(distinct muscle_group_id) "
        "from int_session_candidates where group_tier = 'major'"]),
    (r"mart_plan_session has (\d+) rows: (\d+) strength rows and (\d+) cardio rows", [
        "select count(*) from mart_plan_session",
        "select count(*) from mart_plan_session where kind = 'strength'",
        "select count(*) from mart_plan_session where kind = 'cardio'"]),
    (r"All (\d+) cardio rows are on machines with no MET in the moderate range", [
        "select count(*) from mart_plan_session where kind = 'cardio' and met is null "
        "and flag like '%no MET in the moderate range%' "
        "and (select count(*) from mart_plan_session where kind = 'cardio' and met is not null) = 0"]),
    (r"\(rule_074, (\d+)\.0 to (\d+)\.(\d+) METs\)", [
        "select floor(value_low)::integer from ref_program_rule where rule_id = 'rule_074'",
        "select floor(value_high)::integer from ref_program_rule where rule_id = 'rule_074'",
        "select ((value_high - floor(value_high)) * 10)::integer from ref_program_rule "
        "where rule_id = 'rule_074'"]),
    (r"(\d+) equipment drawings, one per equipment type, at data/reference/images/equipment/"
     r"<equipment_type_id>\.svg\..*?DATA_LICENSE covers them: CC BY 4\.0", [
        f"select case when count(*) = (select count(*) from dim_equipment_type) then count(*) end "
        f"from glob('{DRAWINGS}')"]),
    (r"mart_plan_muscle_week has (\d+) rows", ["select count(*) from mart_plan_muscle_week"]),
    (r"\"no exercise available\": (\d+) rows, the forearms in each plan", [
        "select count(*) from mart_plan_muscle_week where flag like '%no exercise available%' "
        "and muscle_group_id = 'grp_forearms' and (select count(*) from mart_plan_muscle_week "
        "where flag like '%no exercise available%') = (select count(distinct plan_id) "
        "from mart_plan_muscle_week)"]),
    (r"\(under (\d+) sets a week\) and \"under (\d+) sessions\"", [
        "select value_low::integer from ref_program_rule where rule_id = 'rule_081'",
        "select value_low::integer from ref_program_rule where rule_id = 'rule_055'"]),
    (r"when (\d+) or more exercises have it as primary or alternative equipment, all of those count\. "
     r"The line at (\d+) is a Gym Atlas choice", [f"select {STATION}", f"select {STATION}"]),
    (r"(\d+) of the (\d+) machines with blank muscle columns: (\d+) supports .*? and (\d+) with no in-scope "
     r"exercise", [
        f"select count(*) from read_csv('{DOWNLOAD}', header = true) where muscle_id is null",
        "select count(*) from dim_equipment_type",
        f"select count(*) from read_csv('{DOWNLOAD}', header = true) where muscle_id is null "
        f"and equipment_type_id in ({LINKED})",
        f"select count(*) from dim_equipment_type where equipment_type_id not in ({LINKED})"]),
    (r"full body splits of (\d+) and (\d+) days", [
        "select min(days_per_week) from dim_split_template where focus = 'full body'",
        "select max(days_per_week) from dim_split_template where focus = 'full body'"]),
]

# Numbers in the "## What is in the library today" section that are not counts (years).
NOT_COUNTS = {"1918", "2024", "1986", "2010"}  # years


def _section(heading):
    start = PAGES.index(heading)
    end = PAGES.find("\n#", start + len(heading))
    return PAGES[start:end if end != -1 else len(PAGES)]


@pytest.mark.parametrize("pattern, queries", CLAIMS, ids=[c[0][:40] for c in CLAIMS])
def test_page_count_equals_build(con, pattern, queries):
    found = list(re.finditer(pattern, PAGES))
    assert len(found) == 1, f"claim found {len(found)} times: {pattern}"
    numbers = [int(g) for g in found[0].groups()]
    expected = [con.execute(q).fetchone()[0] for q in queries]
    assert numbers == expected, pattern


def test_every_number_in_the_library_section_is_a_checked_claim():
    section = _section("## What is in the library today")
    offset = PAGES.index(section)
    # A number inside a claim's match is either a checked group or fixed text of
    # the pattern itself (the levels 3, 2 and 1 in the involvement claim).
    spans = [m.span() for pattern, _ in CLAIMS for m in re.finditer(pattern, PAGES)]
    loose = [m.group() for m in re.finditer(r"\d+", section)
             if not any(a <= offset + m.start() < b for a, b in spans)
             and m.group() not in NOT_COUNTS]
    assert loose == []


def test_roadmap_lists_the_items_without_dates():
    roadmap = _section("## What is coming")
    for item in ["hex body map", "plan generator", "Claude artifact"]:
        assert item in roadmap, item
    # How-To #5 is live, so its page is linked in the body map section and not promised here.
    assert "How-To" not in roadmap
    assert "https://public.tableau.com/app/profile/thialp/viz/" in _section("### How to draw it in Tableau")
    assert not re.search(r"\b(19|20)\d\d\b", roadmap)
    months = r"\b(January|February|March|April|May|June|July|August|September|October|November|December|Q[1-4])\b"
    assert not re.search(months, roadmap)


TYPES = "select count(*) from dim_equipment_type"
README_CLAIMS = [
    (r"It has (\d+) machines, the names gyms use for them, a drawing of each, and (\d+) muscles", [
        f"select case when count(*) = ({TYPES}) then count(*) end from glob('{DRAWINGS}')",
        "select count(*) from dim_muscle"]),
    (r"Drawings of 24 of the (\d+) machines", [TYPES]),
    (r"\| (\d+) machines, one per row, with the muscles they work \((\d+) have none yet\)", [
        TYPES,
        f"select count(*) from read_csv('{REPO_ROOT.as_posix()}/download/gym-atlas-library/gym-equipment.csv',"
        " header = true, all_varchar = true) where muscle_id is null"]),
    (r"\| ([\d,]+) names, each with its machine", ["select count(*) from ref_equipment_alias"]),
    (r"\| (\d+) muscles, with", ["select count(*) from dim_muscle"]),
]
# Numbers in the README that are not counts; the zip size and the picture are in test_docs.py.
README_FIXED = [r"\]\([^)]*\)", r"^\d\. ", r"under 1 MB", r"How-To #5", r"CC BY 4\.0"]


@pytest.mark.parametrize("pattern, queries", README_CLAIMS, ids=[c[0][:40] for c in README_CLAIMS])
def test_readme_count_equals_build(con, pattern, queries):
    found = list(re.finditer(pattern, README))
    assert len(found) == 1, f"claim found {len(found)} times: {pattern}"
    numbers = [int(g.replace(",", "")) for g in found[0].groups()]
    assert numbers == [con.execute(q).fetchone()[0] for q in queries], pattern


def test_every_number_in_the_readme_is_a_checked_claim():
    patterns = [p for p, _ in README_CLAIMS] + README_FIXED
    spans = [m.span() for p in patterns for m in re.finditer(p, README, flags=re.M)]
    loose = [m.group() for m in re.finditer(r"\d+", README)
             if not any(a <= m.start() < b for a, b in spans)]
    assert loose == []


def test_the_picture_script_shows_the_number_the_readme_states():
    spec = importlib.util.spec_from_file_location(
        "make_equipment_picture", REPO_ROOT / "tools" / "make_equipment_picture.py")
    picture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(picture)
    assert len(picture.SHOWN) == len(set(picture.SHOWN)) == 24
    assert picture.page().count("<figure>") == 24
