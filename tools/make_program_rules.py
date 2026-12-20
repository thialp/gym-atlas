"""Write the plan generator's reference tables:
data/reference/ref_program_rule.csv, dim_split_template.csv and dim_schedule.csv.

    python tools/make_program_rules.py            (writes into the repo)
    python tools/make_program_rules.py <root>     (writes under another root)

Importing this file writes nothing; tests read RULES, NO_SOURCE and SPLITS from it.

Rules
- ref_program_rule holds parameters only, never advice text. Each value is as
  the source states it, with where it was read (location: abstract, page,
  table or section). Page numbers were read through a web reader and the
  abstract values are the most reliable; see ref_source for each source.
- Sources: src_acsm_2009_progression (the 2009 ACSM progression stand, the only
  ACSM text read with explicit novice values), src_acsm_2026 (the 2026 ACSM
  stand, an overview of reviews for healthy adults with no novice tier; its
  stated license is CC BY-NC-ND 4.0, and Gym Atlas cites its facts only),
  src_garber_2011_quantity_quality, src_hhs_2018_activity_guidelines,
  src_schoenfeld_2017_weekly_volume and src_iversen_2021_time_efficient.
- applies_to is novice when the source gives the value for novice or untrained
  people, all when it gives it for adults in general.
- Where no source gives a value the generator needs, the row is a stated Gym
  Atlas assumption (source src_gym_atlas) whose note starts with
  "Assumption, no source found.": changeover_seconds and seconds_per_rep.
- Generator defaults (default_sets, default_reps, default_rest_seconds) are one
  value picked inside the cited ranges, each with the source of its range.
  Their applies_to is novice, because the generator plans for beginners.
- Weekly sets per muscle group are context rows for all adults: no source read
  gives a beginner-specific value, and each such note says so.
- NO_SOURCE lists what was looked for and not found; those get no row.
- dim_split_template keeps only splits a source names: whole-body sessions on
  2 or 3 days for novices and an upper and lower body split on 4 days for
  intermediate lifters (2009 stand, p. 693). Push, pull and legs has no source
  and is left out.
- dim_schedule is the grid of plan inputs: days per week 1 to 7, strength
  minutes 30, 45, 60 or 90, cardio minutes 0, 15, 30 or 45. It holds choices,
  not facts, so it has no source column.
"""
import csv
import sys
from pathlib import Path

A09 = "src_acsm_2009_progression"
A26 = "src_acsm_2026"
G11 = "src_garber_2011_quantity_quality"
H18 = "src_hhs_2018_activity_guidelines"
S17 = "src_schoenfeld_2017_weekly_volume"
I21 = "src_iversen_2021_time_efficient"
GA = "src_gym_atlas"

T2 = "Table 2, p. 1336"
NOT_BEGINNER = "Not beginner-specific."
ASSUMPTION = "Assumption, no source found."

# rule_id, parameter, value_low, value_high, unit, applies_to, source_id, location, note
RULES = [
    ("rule_001", "sets_per_exercise", "1", "3", "sets", "novice", A09,
     "p. 691 (strength, volume); p. 694 (hypertrophy)", "Evidence grade A as reported in the text."),
    ("rule_002", "repetitions_per_set", "8", "12", "repetitions", "novice", A09, "Abstract; p. 690",
     "Stated as an 8-12 repetition maximum load."),
    ("rule_003", "load_strength", "60", "70", "percent of 1RM", "novice", A09, "p. 690",
     "For 8-12 repetitions."),
    ("rule_004", "load_learning_phase", "50", "60", "percent of 1RM", "novice", A09, "p. 690",
     "A lighter load at the start, while form is learned."),
    ("rule_005", "load_hypertrophy", "70", "85", "percent of 1RM", "novice", A09, "p. 694",
     "Novice to intermediate, 8-12 repetitions per set."),
    ("rule_006", "rest_between_sets_core_exercise", "120", "180", "seconds", "novice", A09, "p. 692",
     "The source gives at least 2-3 min for core (multi-joint, heavier) exercises, for novice, "
     "intermediate and advanced lifters."),
    ("rule_007", "rest_between_sets_assistance_exercise", "60", "120", "seconds", "novice", A09, "p. 692",
     "The source gives 1-2 min for assistance exercises."),
    ("rule_008", "rest_between_sets_hypertrophy", "60", "120", "seconds", "novice", A09, "Abstract; p. 695",
     "The source gives 1-2 min for novice to intermediate hypertrophy programs."),
    ("rule_009", "sessions_per_week", "2", "3", "days per week", "novice", A09, "Abstract; p. 693",
     "Whole-body sessions, so each muscle group is trained 2-3 times per week."),
    ("rule_010", "repetition_tempo_concentric", "1", "2", "seconds", "all", A09, "Abstract; p. 692",
     "Moderate velocity. The source names slow and moderate velocities for novices (p. 693)."),
    ("rule_011", "repetition_tempo_eccentric", "1", "2", "seconds", "all", A09, "Abstract; p. 692",
     "Moderate velocity."),
    ("rule_013", "load_increase_step", "2", "10", "percent of load", "all", A09, "Abstract; p. 690",
     "The source applies it when 1-2 repetitions over the target are possible on two sessions in a row, "
     "with the lower end for small-muscle exercises."),
    ("rule_014", "order_large_before_small_muscle", "", "", "rule", "all", A09, "Abstract; p. 692",
     "Order rule, no numeric value."),
    ("rule_015", "order_multi_joint_before_single_joint", "", "", "rule", "all", A09, "Abstract; p. 692",
     "Order rule, no numeric value."),
    ("rule_016", "order_higher_before_lower_intensity", "", "", "rule", "all", A09, "Abstract; p. 692",
     "Order rule, no numeric value. The source also allows upper and lower body exercises, or agonist "
     "and antagonist exercises, in turn."),
    ("rule_017", "equipment_machines_and_free_weights", "", "", "rule", "novice", A09, "p. 691",
     "Novice to intermediate programs include both free weights and machines. No preference for "
     "machines is stated."),
    ("rule_018", "exercise_type_emphasis_multi_joint", "", "", "rule", "novice", A09, "p. 691",
     "Single- and multi-joint, unilateral and bilateral exercises, with emphasis on multi-joint ones."),
    ("rule_020", "sessions_per_week_intermediate", "3", "4", "days per week", "all", A09, "Abstract; p. 693",
     "Context for split templates: 3 for total-body sessions, 4 for an upper and lower body split."),
    ("rule_021", "sessions_per_week_advanced", "4", "6", "days per week", "all", A09, "p. 693; p. 695",
     "Context. The abstract says 4-5; the body text says 4-6."),
    ("rule_030", "sets_per_exercise_strength", "2", "3", "sets", "all", A26, "Abstract; Table 6",
     f"Healthy adults. {NOT_BEGINNER}"),
    ("rule_031", "sets_per_exercise_minimum", "2", "", "sets", "all", A26, "Discussion",
     "At least two sets per exercise. The 2009 stand gives a lower bound of 1 set (rule_001)."),
    ("rule_032", "load_strength", "80", "", "percent of 1RM", "all", A26, "Abstract; Table 6",
     f"80 percent or more favored strength. {NOT_BEGINNER}"),
    ("rule_033", "sessions_per_week_strength", "2", "", "sessions per week", "all", A26, "Abstract; Table 6",
     "Two or more sessions per week."),
    ("rule_034", "weekly_sets_per_muscle_group_hypertrophy", "10", "", "sets per week", "all", A26,
     "Abstract; Table 6; Hypertrophy section",
     f"Ten or more weekly sets per muscle group. {NOT_BEGINNER}"),
    ("rule_035", "weekly_sets_diminishing_returns", "18", "20", "sets per week", "all", A26, "Discussion",
     "Returns diminish beyond about 18-20 weekly sets (hypertrophy) and 2-3 sets per exercise "
     f"(strength). {NOT_BEGINNER}"),
    ("rule_036", "effort_repetitions_in_reserve", "2", "3", "repetitions in reserve", "all", A26, "Discussion",
     "One way the source gives to reach enough effort; it says the evidence is insufficient for exact "
     "targets. Failure is not required."),
    ("rule_037", "order_priority_exercise_first", "", "", "rule", "all", A26, "Abstract; Table 6",
     "Strength improved for the exercise done at the start of the session."),
    ("rule_038", "range_of_motion_full", "", "", "rule", "all", A26, "Abstract",
     "Complete range of motion favored strength."),
    ("rule_039", "equipment_type_no_consistent_effect", "", "", "rule", "all", A26, "Abstract",
     "Equipment type did not consistently change outcomes."),
    ("rule_040", "rest_between_sets", "", "", "seconds", "all", A26, "Table 4; Strength section",
     "No recommended value. Short (under 1 min) versus longer rest did not change strength."),
    ("rule_050", "sets_per_exercise", "2", "4", "sets", "all", G11, T2,
     "Most adults. A single set can be effective for older and novice exercisers."),
    ("rule_051", "repetitions_per_set", "8", "12", "repetitions", "all", G11, T2,
     "Most adults. 10-15 for middle-aged and older beginners; 15-20 for endurance."),
    ("rule_052", "load_strength", "60", "70", "percent of 1RM", "novice", G11, T2,
     "Novice to intermediate exercisers."),
    ("rule_053", "load_sedentary_beginner", "40", "50", "percent of 1RM", "novice", G11, T2,
     "Older adults new to exercise; may also suit sedentary beginners (panel judgment)."),
    ("rule_054", "rest_between_sets", "120", "180", "seconds", "all", G11, T2, "The source gives 2-3 min."),
    ("rule_055", "sessions_per_week_per_muscle_group", "2", "3", "days per week", "all", G11, f"Abstract; {T2}",
     "Each major muscle group."),
    ("rule_056", "rest_between_sessions_same_muscle", "48", "", "hours", "all", G11, T2, "At least 48 hours."),
    ("rule_057", "exercises_per_muscle_group", "", "", "exercises", "all", G11, "p. 1343",
     "No count. Target sets per muscle group can come from one exercise or several."),
    ("rule_060", "aerobic_minutes_per_session_moderate", "30", "60", "minutes", "all", G11, f"Abstract; {T2}",
     "On 5 or more days per week."),
    ("rule_061", "aerobic_minutes_per_session_vigorous", "20", "60", "minutes", "all", G11, f"Abstract; {T2}",
     "On 3 or more days per week."),
    ("rule_062", "aerobic_minutes_per_week_moderate", "150", "", "minutes per week", "all", G11,
     f"Abstract; {T2}", "At least 150."),
    ("rule_063", "aerobic_minutes_per_week_vigorous", "75", "", "minutes per week", "all", G11,
     f"Abstract; {T2}", "At least 75."),
    ("rule_064", "aerobic_days_per_week_moderate", "5", "", "days per week", "all", G11, f"Abstract; {T2}",
     "Five or more; 3-5 for a mix of moderate and vigorous."),
    ("rule_065", "aerobic_days_per_week_vigorous", "3", "", "days per week", "all", G11, f"Abstract; {T2}",
     "Three or more."),
    ("rule_066", "aerobic_intensity_moderate_hrr", "40", "59", "percent heart rate reserve", "all", G11,
     "Table 5, p. 1341", "Also 64-76 percent of maximal heart rate."),
    ("rule_067", "aerobic_intensity_moderate_rpe", "12", "13", "RPE (6-20 scale)", "all", G11,
     "Table 5, p. 1341", "Fairly light to somewhat hard."),
    ("rule_068", "aerobic_intensity_vigorous_hrr", "60", "89", "percent heart rate reserve", "all", G11,
     "Table 5, p. 1341", "Also 77-95 percent of maximal heart rate."),
    ("rule_069", "aerobic_intensity_vigorous_rpe", "14", "17", "RPE (6-20 scale)", "all", G11,
     "Table 5, p. 1341", "Somewhat hard to very hard."),
    ("rule_070", "aerobic_minutes_per_session_sedentary_start", "20", "", "minutes", "novice", G11, T2,
     "About 20 min per day can benefit previously sedentary people."),
    ("rule_071", "aerobic_minutes_per_week_moderate", "150", "300", "minutes per week", "all", H18,
     "Key guidelines for adults, p. 8", "US federal guideline."),
    ("rule_072", "aerobic_minutes_per_week_vigorous", "75", "150", "minutes per week", "all", H18,
     "Key guidelines for adults, p. 8", "US federal guideline."),
    ("rule_073", "muscle_strengthening_days_per_week", "2", "", "days per week", "all", H18,
     "Key guidelines for adults, p. 8",
     "Two or more days, all major muscle groups. No sets or repetitions given (p. 30)."),
    ("rule_074", "aerobic_intensity_moderate_met", "3.0", "5.9", "METs", "all", H18, "p. 20",
     "Moderate is 3.0 to under 6.0 METs; vigorous is 6.0 or more."),
    ("rule_080", "weekly_sets_per_muscle_group_context", "10", "", "sets per week", "all", S17,
     "Abstract (categories under 5, 5-9, 10+)",
     f"Context only. {NOT_BEGINNER} Graded dose-response; the three-level comparison was a trend "
     "(P = 0.074)."),
    ("rule_081", "weekly_sets_per_muscle_group_minimum", "4", "", "sets per week", "all", I21,
     "Table 1; Practical applications",
     f"Time-efficient minimum; up to 10 or more if time allows. {NOT_BEGINNER}"),
    ("rule_082", "repetitions_per_set", "6", "15", "repetitions", "all", I21, "Table 1", "Stated as 6-15 RM."),
    ("rule_083", "rest_between_sets_untrained", "60", "120", "seconds", "novice", I21, "Rest periods section",
     "About 1-2 min for untrained people; at least 2 min for trained people."),
    ("rule_084", "minimum_movement_set", "", "", "rule", "all", I21, "Abstract; Table 1",
     "At least one leg exercise, one upper-body pull and one upper-body push, bilateral and multi-joint."),
    ("rule_085", "equipment_machines_for_inexperienced", "", "", "rule", "novice", I21,
     "Machines versus free weights section",
     "No evidence that either is superior; machines may suit inexperienced lifters."),
    ("rule_086", "warm_up_exercise_specific_only", "", "", "rule", "all", I21, "Table 1",
     "General warm-up not a priority when time is short."),
    # Stated Gym Atlas assumptions: no source read gives these values.
    ("rule_101", "changeover_seconds", "60", "60", "seconds", "all", GA, "Gym Atlas assumption",
     f"{ASSUMPTION} Time to move to the next exercise and set it up. The 2009 stand ties changeover "
     "only to the walk to the next station in circuit training (p. 697) and gives no number."),
    ("rule_102", "seconds_per_rep", "3", "3", "seconds", "all", GA, "Gym Atlas assumption",
     f"{ASSUMPTION} The middle of the 1-2 s up and 1-2 s down tempo of rule_010 and rule_011, "
     "1.5 s each way; no source states seconds per repetition."),
    # Generator defaults: one value inside the cited ranges.
    ("rule_103", "default_sets", "2", "2", "sets", "novice", A26, "Discussion",
     "Generator default: at least two sets per exercise (rule_031), inside the 2009 range of 1-3 "
     "(rule_001)."),
    ("rule_104", "default_reps", "10", "10", "repetitions", "novice", A09, "Abstract; p. 690",
     "Generator default: the middle of the 8-12 repetition range (rule_002)."),
    ("rule_105", "default_rest_seconds", "90", "90", "seconds", "novice", A09, "p. 692",
     "Generator default: inside the 1-2 min rest for assistance exercises (rule_007)."),
]

# Looked for and not found in the sources read: no row in ref_program_rule.
NO_SOURCE = {
    "exercises_per_session": "No count in the 2009 stand; it recalls the 1998 standard of 8-10 "
                             "exercises as background only (p. 688).",
    "exercises_per_muscle_group_novice": "No source read gives a count.",
    "weekly_sets_per_muscle_group_novice": "No source read gives a beginner-specific weekly set target.",
    "changeover_time_between_machines": "No source gives a value; rule_101 is the stated assumption.",
    "seconds_per_set": "No source states it; minutes per exercise use seconds_per_rep (rule_102).",
    "session_duration_resistance": "No source read gives a resistance session length; the strength "
                                   "minutes are the person's input (dim_schedule).",
    "split_push_pull_legs": "No source names the template or its day order; a 3-day version trains each "
                            "muscle once a week, below the two or more sessions of the stands.",
}

RULE_COLUMNS = ["rule_id", "parameter", "value_low", "value_high", "unit", "applies_to", "source_id",
                "location", "note"]

SPLIT_COLUMNS = ["split_id", "days_per_week", "day_number", "focus", "applies_to", "source_id",
                 "location", "note"]
FULL_BODY_NOTE = "Novice frequency of 2-3 whole-body sessions per week."
SPLITS = [
    ("split_full_body_2", 2, ["full body", "full body"], "novice", A09, "Abstract; p. 693", FULL_BODY_NOTE),
    ("split_full_body_3", 3, ["full body", "full body", "full body"], "novice", A09, "Abstract; p. 693",
     FULL_BODY_NOTE),
    ("split_upper_lower_4", 4, ["upper body", "lower body", "upper body", "lower body"], "intermediate", A09,
     "Abstract; p. 693",
     "Intermediate template, so each major muscle group is trained twice a week. The alternating day "
     "order is ours; the source does not fix it."),
]

SCHEDULE_COLUMNS = ["schedule_id", "days_per_week", "strength_minutes", "cardio_minutes"]
DAYS = range(1, 8)
STRENGTH_MINUTES = (30, 45, 60, 90)
CARDIO_MINUTES = (0, 15, 30, 45)


def rule_rows():
    ids = [r[0] for r in RULES]
    if len(ids) != len(set(ids)):
        sys.exit("rule_id listed twice")
    if ids != sorted(ids):
        sys.exit("RULES are not in rule_id order")
    for r in RULES:
        if len(r) != len(RULE_COLUMNS):
            sys.exit(f"{r[0]}: {len(r)} fields")
        if r[1] in NO_SOURCE:
            sys.exit(f"{r[1]}: has a row and is listed in NO_SOURCE")
        if r[6] == GA and not r[8].startswith(ASSUMPTION):
            sys.exit(f"{r[0]}: Gym Atlas row without the assumption note")
    return [list(r) for r in RULES]


def split_rows():
    out = []
    for split_id, days, focus, applies_to, source, location, note in SPLITS:
        if len(focus) != days:
            sys.exit(f"{split_id}: {len(focus)} days listed for {days}")
        for day, f in enumerate(focus, start=1):
            out.append([split_id, days, day, f, applies_to, source, location, note])
    return out


def schedule_rows():
    return [[f"sch_{d}d_{s}s_{c}c", d, s, c]
            for d in DAYS for s in STRENGTH_MINUTES for c in CARDIO_MINUTES]


def _write(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(columns)
        w.writerows(rows)


def main(root):
    ref = root / "data" / "reference"
    _write(ref / "ref_program_rule.csv", RULE_COLUMNS, rule_rows())
    _write(ref / "dim_split_template.csv", SPLIT_COLUMNS, split_rows())
    _write(ref / "dim_schedule.csv", SCHEDULE_COLUMNS, schedule_rows())


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
