"""Write data/reference/fact_exercise_muscle.csv: one row per in-scope exercise
and muscle it works, with the muscle's role, an involvement level (1 low,
2 moderate, 3 high), the kind of evidence and the source.

    python tools/make_exercise_muscle.py            (writes into the repo)
    python tools/make_exercise_muscle.py <root>     (writes under another root)
    python tools/make_exercise_muscle.py --report   (prints what the rules changed)

The readings are curated in data/reference/sources/exercise_muscle_evidence.csv
(one row per exercise, muscle and source). A reading holds what the source
reports, never a level: the %MVIC value (pct_mvic), or the muscle's place in
the source's ranking (rank, 1 = top), or neither when the source shows the
muscle active without a usable magnitude. pct_mvic is the midpoint when the
source gives a range, and the mean of the studies or conditions the finding
names when it gives several. Fallback: when those studies disagree by a band
or more and the source itself ranks the muscle, the rank is filed instead.
A muscle with one study's value may also be filed by the source's own ranking
when review of this table chose the rank over the single value (hip thrust
vastus medialis, ranked seventh of eight); its finding states both.
Every level in the table is worked out here, by these rules in this order:

1. Level of one reading (reading_level)
   - basis "band" (band_level): 60 %MVIC or more = 3, 30 to 59 = 2, under 30 = 1.
   - basis "rank" (rank_level): rank 1 = 3, rank 2 = 2, lower ranks = 1.
   - basis "no magnitude": the anatomy numbers, prime mover 2, others 1. The
     row keeps evidence "emg study".
   - top_at_heavy_load "yes": the source reports the muscle as the top-ranked
     prime mover of the loaded gym exercise (a repetition-maximum load, or 60%
     of 1RM and above): 3. The source must have recorded at least two muscles
     in the exercise (muscles_recorded); a one-muscle source cannot rank.
   - match "lab task" (the joint movement measured in a lab, not a loaded gym
     exercise) and match "light steady effort" (cardio machines at an easy to
     moderate steady pace): at most 2.
   - match "unassisted version" (a study of the unassisted exercise used for an
     assisted machine): one level down, never below 1.
   - a stabilizer: at most 2.
2. Two readings of the same exercise and muscle (merge_readings): the stronger
   evidence wins (evidence_strength: emg review, emg study, anatomy derivation,
   catalog), then the higher level. One exception: a review reading of an
   unloaded version of the exercise (match "unloaded version") ranks below a
   study of the loaded gym exercise. The table never holds two rows for one
   exercise and muscle.
3. Parts (resolve_parts): an exercise never has a parent muscle beside one of
   its parts. The higher evidence wins; at equal evidence the parts win when a
   study names them, and the parent wins when both come from anatomy.
4. Low-load floor (apply_low_load_floor): when a light test load leaves every
   prime mover of an exercise that has a %MVIC value at 1, the one with the
   highest value is lifted to 2.
5. Consistency (harmonize): exercises in one CONSISTENCY_GROUPS entry are the
   same movement on equivalent equipment. When they disagree on the role or
   level of a muscle they share, all take the row with the stronger evidence,
   then the higher level. A muscle is never added to an exercise this way. A
   group may be limited to named muscles (the leading muscle of a wider family).
6. Anatomy-derived levels (set_anatomy_levels): prime mover 2, synergist and
   stabilizer 1, and never above the highest EMG level of the same exercise. A
   muscle with a measured twin (twin_of) takes the twin's level when lower.
7. Stabilizers (cap_stabilizers): a stabilizer always sits below the highest
   prime mover level of its exercise, and never below 1.

An in-scope exercise with no reading in the source file gets anatomy-derived
rows from bridge_movement_muscle for its movement (derive_anatomy), plus the
secondary movements and stabilizers listed in DERIVED.
"""
import csv
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REFERENCE = REPO / "data" / "reference"
SOURCE_FILE = REFERENCE / "sources" / "exercise_muscle_evidence.csv"
OUT_COLUMNS = ["exercise_id", "muscle_id", "role", "involvement", "evidence", "source_id"]
SOURCE_COLUMNS = ["exercise_id", "muscle_id", "role", "evidence", "source_id", "pct_mvic", "rank", "basis",
                  "match", "top_at_heavy_load", "muscles_recorded", "twin_of", "finding"]

ROLES = ("prime mover", "synergist", "stabilizer")
EVIDENCE_RANK = {"emg review": 3, "emg study": 2, "anatomy derivation": 1, "catalog": 0}
EMG = ("emg review", "emg study")
ANATOMY = "anatomy derivation"
BASES = {"band", "rank", "no magnitude", "anatomy", "twin"}
MATCHES = {"gym exercise", "lab task", "unassisted version", "light steady effort", "unloaded version"}

# Rule 4. Exercises whose measured prime movers all sit at 1 because the study
# used a light load, and the prime mover the study ranks highest among them.
LOW_LOAD_FLOOR = {
    # latissimus dorsi about 18% of maximum at 30% of body mass, the leading prime mover
    "ex_straight_arm_pulldown": ("mus_latissimus_dorsi",),
    "ex_incline_straight_arm_cable_pulldown": ("mus_latissimus_dorsi",),
    # barbell pullover at 30% of body mass: the sternal head is the measured prime mover
    "ex_dumbbell_pullover": ("mus_pectoralis_major_sternal",),
    # 50% of estimated 1RM: gluteus maximus 29%, semitendinosus 24%, biceps femoris 21%
    "ex_cable_pull_through": ("mus_gluteus_maximus",),
    # easy steady pedaling: semitendinosus peak 30%, biceps femoris 18%, gluteus maximus 15%
    "ex_recumbent_bike": ("mus_semitendinosus",),
    # light fixed-rate rowing: latissimus dorsi 20 to 25%, rectus femoris 10 to 14%
    "ex_rowing_machine": ("mus_latissimus_dorsi",),
    # stair ascent at walking effort: the two vasti were recorded together
    "ex_stair_climber": ("mus_vastus_lateralis", "mus_vastus_medialis"),
}

# Rule 5. Same movement on equivalent equipment. Members agree on the role and
# level of every muscle they share; a dict entry limits the group to "muscles".
CONSISTENCY_GROUPS = {
    # flat, seated, decline and cable chest presses, harmonized on the review of the flat bench press
    "horizontal press": ("ex_dumbbell_bench_press", "ex_one_arm_dumbbell_bench_press",
                         "ex_machine_lying_chest_press", "ex_machine_chest_press",
                         "ex_machine_decline_chest_press", "ex_decline_dumbbell_bench_press",
                         "ex_standing_cable_chest_press", "ex_seated_cable_chest_press"),
    # triceps and anterior deltoid come from the flat-press review; the incline study names the pectoralis heads
    "incline press": ("ex_machine_incline_chest_press", "ex_incline_dumbbell_press",
                      "ex_incline_cable_chest_press"),
    # the dumbbell fly study, the pec deck study and the cable crossovers
    "fly": ("ex_dumbbell_fly", "ex_one_arm_dumbbell_fly", "ex_flat_bench_cable_fly",
            "ex_incline_dumbbell_fly", "ex_incline_cable_fly", "ex_decline_dumbbell_fly", "ex_machine_pec_fly",
            "ex_cable_crossover", "ex_low_cable_crossover", "ex_single_arm_cable_crossover"),
    "dumbbell shoulder press": ("ex_seated_dumbbell_shoulder_press", "ex_seated_one_arm_dumbbell_shoulder_press",
                                "ex_seated_arnold_press"),
    "cable shoulder press": ("ex_standing_cable_shoulder_press", "ex_seated_cable_shoulder_press"),
    "lateral raise": ("ex_seated_dumbbell_lateral_raise", "ex_machine_lateral_raise",
                      "ex_standing_cable_lateral_raise"),
    "front raise": ("ex_incline_dumbbell_front_raise", "ex_front_cable_raise"),
    "dumbbell rear delt raise": ("ex_chest_supported_rear_delt_raise", "ex_one_arm_chest_supported_rear_delt_raise",
                                 "ex_seated_bent_over_rear_delt_raise"),
    "cable and machine rear delt fly": ("ex_cable_rear_delt_fly", "ex_seated_bent_over_cable_lateral_raise",
                                        "ex_bent_over_low_pulley_lateral_raise", "ex_machine_reverse_fly"),
    "elbows-out row": ("ex_chest_supported_dumbbell_row_elbows_out", "ex_kneeling_high_pulley_row",
                       "ex_seated_cable_row_to_neck", "ex_face_pull"),
    "lat pulldown": ("ex_lat_pulldown", "ex_one_arm_lat_pulldown", "ex_cross_cable_lat_pulldown"),
    "seated row": ("ex_seated_cable_row", "ex_one_arm_seated_cable_row", "ex_standing_one_arm_low_cable_row",
                   "ex_chest_supported_t_bar_row", "ex_seated_machine_row"),
    "dumbbell row": ("ex_chest_supported_dumbbell_row", "ex_one_arm_dumbbell_row"),
    "high row": ("ex_high_row_machine", "ex_kneeling_single_arm_high_pulley_row"),
    # dumbbell and high rows take the measured seated row level for the leading muscle only
    "row, latissimus": {"members": ("ex_seated_cable_row", "ex_one_arm_seated_cable_row",
                                    "ex_standing_one_arm_low_cable_row", "ex_chest_supported_t_bar_row",
                                    "ex_seated_machine_row", "ex_chest_supported_dumbbell_row",
                                    "ex_one_arm_dumbbell_row", "ex_high_row_machine",
                                    "ex_kneeling_single_arm_high_pulley_row"),
                        "muscles": ("mus_latissimus_dorsi",)},
    "straight-arm pulldown": ("ex_straight_arm_pulldown", "ex_incline_straight_arm_cable_pulldown"),
    "shrug": ("ex_machine_shrug", "ex_cable_shrug"),
    "machine and cable deadlift": ("ex_lever_deadlift", "ex_cable_deadlift"),
    "palms-up curl": ("ex_standing_cable_biceps_curl", "ex_standing_one_arm_cable_curl", "ex_high_cable_curl",
                      "ex_lying_cable_curl", "ex_lying_high_pulley_cable_curl", "ex_cable_preacher_curl",
                      "ex_machine_biceps_curl", "ex_seated_dumbbell_curl", "ex_incline_dumbbell_curl",
                      "ex_concentration_curl", "ex_dumbbell_preacher_curl", "ex_one_arm_dumbbell_preacher_curl",
                      "ex_zottman_preacher_curl", "ex_chest_supported_incline_dumbbell_curl",
                      "ex_lying_dumbbell_curl", "ex_one_arm_dumbbell_curl_over_incline_bench"),
    "neutral-grip curl": ("ex_cable_hammer_curl_with_rope", "ex_incline_dumbbell_hammer_curl",
                          "ex_dumbbell_preacher_hammer_curl"),
    # the measured lying triceps extension (8RM) sets the level; the lab task alone gives 2
    "triceps extension and pushdown": (
        "ex_lying_dumbbell_triceps_extension", "ex_triceps_pushdown", "ex_one_arm_cable_triceps_pushdown",
        "ex_cable_rope_overhead_triceps_extension", "ex_standing_one_arm_low_pulley_overhead_triceps_extension",
        "ex_incline_cable_triceps_extension", "ex_kneeling_cable_triceps_extension",
        "ex_lying_cable_triceps_extension", "ex_seated_overhead_dumbbell_triceps_extension",
        "ex_seated_one_arm_overhead_dumbbell_triceps_extension", "ex_decline_dumbbell_triceps_extension",
        "ex_one_arm_lying_dumbbell_triceps_extension", "ex_seated_bent_over_dumbbell_triceps_extension",
        "ex_seated_bent_over_one_arm_dumbbell_triceps_extension", "ex_machine_triceps_extension",
        "ex_tate_press"),
    "dip machine": ("ex_machine_seated_dip", "ex_assisted_dip"),
    "palms-up wrist curl": ("ex_seated_dumbbell_wrist_curl_palms_up", "ex_seated_one_arm_dumbbell_wrist_curl_palms_up",
                            "ex_seated_cable_wrist_curl"),
    "palms-down wrist curl": ("ex_seated_dumbbell_wrist_curl_palms_down",
                              "ex_seated_one_arm_dumbbell_wrist_curl_palms_down"),
    # the cable crunches take the seated crunch machine study as an equivalent loaded crunch
    "loaded crunch": ("ex_abdominal_crunch_machine", "ex_seated_cable_crunch", "ex_kneeling_cable_crunch",
                      "ex_standing_rope_crunch"),
    # the twist crunch shares the crunch only: its obliques turn the trunk and follow rotation anatomy
    "loaded crunch, rectus abdominis": {"members": ("ex_abdominal_crunch_machine", "ex_seated_cable_crunch",
                                                    "ex_kneeling_cable_crunch", "ex_standing_rope_crunch",
                                                    "ex_kneeling_cable_crunch_with_alternating_twists"),
                                        "muscles": ("mus_rectus_abdominis",)},
    "reverse crunch": ("ex_cable_reverse_crunch", "ex_decline_reverse_crunch"),
    "supported leg raise": ("ex_vertical_knee_raise", "ex_flat_bench_lying_leg_raise", "ex_flat_bench_leg_pull_in",
                            "ex_seated_flat_bench_leg_pull_in"),
    "standing cable rotation": ("ex_standing_cable_wood_chop", "ex_standing_cable_lift"),
    "kickback": ("ex_machine_glute_kickback", "ex_one_leg_cable_kickback", "ex_multi_hip_extension"),
    "standing hip abduction": ("ex_standing_hip_abduction", "ex_multi_hip_abduction"),
    "standing hip adduction": ("ex_multi_hip_adduction", "ex_cable_hip_adduction"),
    "leg press": ("ex_seated_leg_press", "ex_45_degree_leg_press"),
    "machine squat": ("ex_hack_squat", "ex_lever_squat", "ex_pendulum_squat"),
    # guided squats take the leg press review for the two vasti only
    "leg press and guided squat, vasti": {"members": ("ex_seated_leg_press", "ex_45_degree_leg_press",
                                                      "ex_hack_squat", "ex_lever_squat", "ex_pendulum_squat",
                                                      "ex_belt_squat"),
                                          "muscles": ("mus_vastus_lateralis", "mus_vastus_medialis")},
    "machine leg curl": ("ex_seated_leg_curl", "ex_lying_leg_curl", "ex_standing_leg_curl", "ex_kneeling_leg_curl"),
    "straight-knee calf raise": ("ex_standing_calf_raise", "ex_horizontal_calf_press",
                                 "ex_calf_press_on_the_leg_press"),
    "seated calf raise": ("ex_seated_calf_raise", "ex_seated_one_leg_dumbbell_calf_raise"),
    "upright pedaling": ("ex_upright_bike", "ex_indoor_cycle"),
    "treadmill running": ("ex_treadmill_running", "ex_curved_treadmill_running"),
}

# Exercises added to dim_exercise after the research: anatomy-derived rows from
# the exercise's movement, plus these. "secondary" maps a second joint movement
# of the exercise to the role its prime movers take (prime mover when it is a
# main joint action of the exercise, synergist otherwise); "stabilizers" hold
# the trunk or pelvis still.
DERIVED = {
    "ex_decline_crunch": {},
    "ex_decline_oblique_crunch": {"secondary": {"mov_trunk_rotation": "prime mover"}},
    "ex_decline_reverse_crunch": {"secondary": {"mov_hip_flexion": "prime mover"}},
    "ex_flat_bench_lying_leg_raise": {"stabilizers": ("mus_rectus_abdominis", "mus_external_oblique")},
    "ex_flat_bench_leg_pull_in": {"stabilizers": ("mus_rectus_abdominis", "mus_external_oblique")},
    "ex_seated_flat_bench_leg_pull_in": {"stabilizers": ("mus_rectus_abdominis", "mus_external_oblique")},
}

# A muscle that helps a second joint movement of an exercise and whose bridge
# rows cite more than one source: the movement whose source the row cites.
SECONDARY_ACTION = {
    ("mus_adductor_magnus", "synergist"): "mov_hip_extension",
}


def fail(msg):
    sys.exit(f"make_exercise_muscle: {msg}")


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def anatomy_level(role):
    """Anatomy numbers: prime mover 2, synergist and stabilizer 1."""
    return 2 if role == "prime mover" else 1


def band_level(pct_mvic):
    """Band of a normalized EMG value: 60 %MVIC or more 3, 30 to 59 2, under 30 1."""
    return 3 if pct_mvic >= 60 else 2 if pct_mvic >= 30 else 1


def rank_level(rank):
    """Level of a muscle a source only ranks: top-ranked 3, second 2, the rest 1."""
    return max(4 - rank, 1)


def reading_level(reading):
    """Rule 1: the level of one reading of the source file."""
    role = reading["role"]
    if reading["evidence"] == ANATOMY:
        return anatomy_level(role)
    if reading["basis"] == "band":
        level = band_level(float(reading["pct_mvic"]))
    elif reading["basis"] == "rank":
        level = rank_level(int(reading["rank"]))
    else:
        level = anatomy_level(role)
    if reading["top_at_heavy_load"] == "yes":
        level = 3
    if reading["match"] in ("lab task", "light steady effort"):
        level = min(level, 2)
    if reading["match"] == "unassisted version" and reading["basis"] != "no magnitude":
        level = max(level - 1, 1)
    if role == "stabilizer":
        level = min(level, 2)
    return level


def top_at_heavy_load_problem(reading):
    """Why a reading may not carry top_at_heavy_load (or muscles_recorded), or
    None. The flag is for a prime mover of the loaded gym exercise whose number
    alone gives less than 3, from a source that recorded at least two muscles
    in the exercise: with one muscle recorded, "top-ranked" says nothing."""
    flag, recorded = reading["top_at_heavy_load"], reading["muscles_recorded"]
    if flag not in ("", "yes"):
        return "top_at_heavy_load is yes or empty"
    if recorded and not recorded.isdigit():
        return "muscles_recorded is a whole number"
    if flag != "yes":
        return "muscles_recorded is given only with top_at_heavy_load" if recorded else None
    if reading["role"] != "prime mover" or reading["match"] != "gym exercise":
        return "top_at_heavy_load is for a prime mover of the loaded gym exercise"
    if not recorded or int(recorded) < 2:
        return "top_at_heavy_load needs a source that recorded at least two muscles (muscles_recorded)"
    if reading_level(dict(reading, top_at_heavy_load="")) == 3:
        return "top_at_heavy_load is only for a reading whose number alone gives less than 3"
    return None


def evidence_strength(row):
    """Order of evidence for rule 2 and rule 5. A review reading of an unloaded
    version of the exercise sits between a study and anatomy derivation, so a
    study of the loaded gym exercise outranks it."""
    if row["evidence"] == "emg review" and row.get("match") == "unloaded version":
        return 1.5
    return EVIDENCE_RANK[row["evidence"]]


def _strength(row):
    return (evidence_strength(row), row["involvement"])


def merge_readings(rows):
    """Rule 2: one row per exercise and muscle. Returns (kept, dropped), dropped
    as (losing row, winning row) pairs for the report."""
    best = {}
    dropped = []
    for row in rows:
        key = (row["exercise_id"], row["muscle_id"])
        if key not in best:
            best[key] = row
        elif _strength(row) > _strength(best[key]):
            dropped.append((best[key], row))
            best[key] = row
        else:
            dropped.append((row, best[key]))
    kept = [row for row in rows if best[(row["exercise_id"], row["muscle_id"])] is row]
    return kept, dropped


def apply_low_load_floor(rows, floor):
    """Rule 4: lift the top-ranked measured prime mover to 2 where every
    prime mover of the exercise with a %MVIC value sits at 1. `floor` must name
    exactly those exercises, so an entry cannot go stale and none can be forgotten."""
    measured = {}
    for row in rows:
        if row["evidence"] in EMG and row["role"] == "prime mover" and row.get("basis", "band") == "band":
            measured.setdefault(row["exercise_id"], []).append(row)
    needs = {e for e, prime in measured.items() if max(r["involvement"] for r in prime) == 1}
    if needs != set(floor):
        fail(f"LOW_LOAD_FLOOR is out of step: missing {sorted(needs - set(floor))}, "
             f"not needed {sorted(set(floor) - needs)}")
    lifted = []
    for exercise_id, muscles in floor.items():
        by_muscle = {r["muscle_id"]: r for r in measured[exercise_id]}
        for muscle_id in muscles:
            if muscle_id not in by_muscle:
                fail(f"LOW_LOAD_FLOOR: {exercise_id} has no measured prime mover {muscle_id}")
            by_muscle[muscle_id]["involvement"] = 2
            lifted.append((exercise_id, muscle_id))
    return lifted


def group_scope(group):
    """(members, muscles) of a CONSISTENCY_GROUPS entry; muscles None = every shared muscle."""
    if isinstance(group, dict):
        return tuple(group["members"]), tuple(group["muscles"])
    return tuple(group), None


def harmonize(rows, groups):
    """Rule 5: inside a group, a muscle shared by several exercises takes one
    role and level. Returns (exercise_id, muscle_id, old row, new row) changes."""
    by_exercise = {}
    for row in rows:
        by_exercise.setdefault(row["exercise_id"], {})[row["muscle_id"]] = row
    changes = []
    for group in groups.values():
        members, scope = group_scope(group)
        muscles = []
        for exercise_id in members:
            for muscle_id in by_exercise.get(exercise_id, {}):
                if muscle_id not in muscles and (scope is None or muscle_id in scope):
                    muscles.append(muscle_id)
        for muscle_id in muscles:
            shared = [by_exercise[e][muscle_id] for e in members if muscle_id in by_exercise.get(e, {})]
            best = shared[0]
            for row in shared[1:]:
                if _strength(row) > _strength(best):
                    best = row
            for row in shared:
                if (row["role"], row["involvement"]) != (best["role"], best["involvement"]):
                    old = dict(row)
                    for field in ("role", "involvement", "evidence", "source_id", "twin_of", "match", "basis"):
                        if field in best:
                            row[field] = best[field]
                    changes.append((row["exercise_id"], muscle_id, old, dict(row)))
    return changes


def resolve_parts(rows, parent_of):
    """Rule 3: never a parent muscle beside one of its parts in one exercise.
    Returns (kept, dropped)."""
    by_exercise = {}
    for row in rows:
        by_exercise.setdefault(row["exercise_id"], []).append(row)
    dropped = []
    for exercise_rows in by_exercise.values():
        present = {r["muscle_id"]: r for r in exercise_rows}
        for parent_id in {parent_of[m] for m in present if m in parent_of} & set(present):
            parent = present[parent_id]
            parts = [r for r in exercise_rows if parent_of.get(r["muscle_id"]) == parent_id]
            parent_rank = EVIDENCE_RANK[parent["evidence"]]
            parts_rank = max(EVIDENCE_RANK[r["evidence"]] for r in parts)
            if parent_rank > parts_rank or (parent_rank == parts_rank and parent["evidence"] == ANATOMY):
                dropped.extend(parts)
            else:
                dropped.append(parent)
    kept = [row for row in rows if not any(row is d for d in dropped)]
    return kept, dropped


def set_anatomy_levels(rows):
    """Rule 6: final level of every anatomy-derived row."""
    emg_max = {}
    by_key = {}
    for row in rows:
        by_key[(row["exercise_id"], row["muscle_id"])] = row
        if row["evidence"] in EMG:
            emg_max[row["exercise_id"]] = max(emg_max.get(row["exercise_id"], 0), row["involvement"])
    for row in rows:
        if row["evidence"] != ANATOMY:
            continue
        level = anatomy_level(row["role"])
        if row["exercise_id"] in emg_max:
            level = min(level, emg_max[row["exercise_id"]])
        if row.get("twin_of"):
            twin = by_key.get((row["exercise_id"], row["twin_of"]))
            if twin is None or twin["evidence"] not in EMG:
                fail(f"{row['exercise_id']} {row['muscle_id']}: twin {row['twin_of']} is not a measured row")
            level = min(level, twin["involvement"])
        row["involvement"] = level


def cap_stabilizers(rows):
    """Rule 7: a stabilizer sits below the highest prime mover level of its
    exercise, never below 1. Returns the (exercise_id, muscle_id) lowered."""
    prime_max = {}
    for row in rows:
        if row["role"] == "prime mover":
            prime_max[row["exercise_id"]] = max(prime_max.get(row["exercise_id"], 0), row["involvement"])
    lowered = []
    for row in rows:
        if row["role"] != "stabilizer":
            continue
        cap = max(prime_max.get(row["exercise_id"], 1) - 1, 1)
        if row["involvement"] > cap:
            row["involvement"] = cap
            lowered.append((row["exercise_id"], row["muscle_id"]))
    return lowered


def derive_anatomy(exercise_id, movement_id, bridge, parent_of, extra):
    """Anatomy-derived readings for an exercise with none in the source file.
    `bridge` is (movement_id, muscle_id, role, source_id) rows in file order. A
    part is left out when its parent has a row for the same movement."""
    def movers(movement, roles):
        present = {m for mov, m, _, _ in bridge if mov == movement}
        return [(m, role) for mov, m, role, _ in bridge
                if mov == movement and role in roles and parent_of.get(m) not in present]

    rows = []

    def add(muscle_id, role):
        for row in rows:
            if row["muscle_id"] == muscle_id:
                if role == "prime mover":  # a main second joint action lifts a helper
                    row["role"] = role
                return
        rows.append({"exercise_id": exercise_id, "muscle_id": muscle_id, "role": role, "evidence": ANATOMY,
                     "source_id": "", "pct_mvic": "", "rank": "", "basis": "anatomy", "match": "",
                     "top_at_heavy_load": "", "muscles_recorded": "", "twin_of": "", "finding": ""})

    for muscle_id, role in movers(movement_id, ("prime mover", "synergist")):
        add(muscle_id, role)
    for movement, role in extra.get("secondary", {}).items():
        for muscle_id, _ in movers(movement, ("prime mover",)):
            add(muscle_id, role)
    for muscle_id in extra.get("stabilizers", ()):
        add(muscle_id, "stabilizer")
    return rows


def anatomy_source(movement_id, muscle_id, role, bridge_source, muscle_source, parent_of):
    """Source of an anatomy-derived row: the bridge row of the exercise's
    movement for the muscle (or its parent); for a muscle that works through
    another movement, the source its bridge rows cite; else the muscle's row."""
    ids = [muscle_id] + ([parent_of[muscle_id]] if muscle_id in parent_of else [])
    for m in ids:
        if (movement_id, m) in bridge_source:
            return bridge_source[(movement_id, m)]
    if (muscle_id, role) in SECONDARY_ACTION:
        return bridge_source[(SECONDARY_ACTION[(muscle_id, role)], muscle_id)]
    cited = {s for (mov, m), s in bridge_source.items() if m in ids}
    if len(cited) > 1:
        fail(f"{muscle_id} as {role} outside {movement_id}: bridge rows cite {sorted(cited)}; "
             "add it to SECONDARY_ACTION")
    return cited.pop() if cited else muscle_source[muscle_id]


def validate(readings, exercises, muscles, sources, bridge):
    in_scope = {e["exercise_id"] for e in exercises if e["in_scope"] == "true"}
    cardio = {e["exercise_id"] for e in exercises if e["tier"] == "cardio"}
    prime_somewhere = {m for _, m, role, _ in bridge if role == "prime mover"}
    moves_something = {m for _, m, _, _ in bridge}
    parent_of = {m["muscle_id"]: m["part_of_muscle_id"] for m in muscles if m["part_of_muscle_id"]}
    study_urls = ("https://doi.org/10.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC")
    seen = set()
    for n, r in enumerate(readings, start=2):
        where = f"{SOURCE_FILE.name} line {n} ({r['exercise_id']}, {r['muscle_id']})"
        if r["exercise_id"] not in in_scope:
            fail(f"{where}: not an in-scope exercise")
        if r["muscle_id"] not in {m["muscle_id"] for m in muscles}:
            fail(f"{where}: unknown muscle")
        if r["role"] not in ROLES or r["evidence"] not in EVIDENCE_RANK or r["basis"] not in BASES:
            fail(f"{where}: role, evidence or basis not allowed")
        key = (r["exercise_id"], r["muscle_id"], r["evidence"], r["source_id"])
        if key in seen:
            fail(f"{where}: the same reading twice")
        seen.add(key)
        if r["evidence"] in EMG:
            if r["source_id"] not in sources:
                fail(f"{where}: source {r['source_id']} is not in ref_source")
            if not sources[r["source_id"]]["url"].startswith(study_urls):
                fail(f"{where}: study source without a DOI or PubMed Central URL")
            if r["basis"] not in ("band", "rank", "no magnitude") or r["match"] not in MATCHES or r["twin_of"]:
                fail(f"{where}: basis, match or twin_of not allowed on a study reading")
            if (r["basis"] == "band") != (r["pct_mvic"] != "") or (r["basis"] == "rank") != (r["rank"] != ""):
                fail(f"{where}: pct_mvic goes with basis band, rank with basis rank, neither with no magnitude")
            if r["pct_mvic"] and not 0 < float(r["pct_mvic"]) < 150:
                fail(f"{where}: pct_mvic out of range")
            if r["rank"] and not r["rank"].isdigit() or r["rank"] == "0":
                fail(f"{where}: rank must be a whole number from 1")
            if (r["match"] == "light steady effort") != (r["exercise_id"] in cardio):
                fail(f"{where}: every study reading of a cardio machine, and no other, is light steady effort")
            if r["match"] == "unloaded version" and r["evidence"] != "emg review":
                fail(f"{where}: unloaded version marks a review reading")
            problem = top_at_heavy_load_problem(r)
            if problem:
                fail(f"{where}: {problem}")
            if not 0 < len(r["finding"].split()) < 25:
                fail(f"{where}: finding must be 1 to 24 words")
        elif r["evidence"] == ANATOMY:
            if (r["source_id"] or r["pct_mvic"] or r["rank"] or r["match"] or r["top_at_heavy_load"]
                    or r["muscles_recorded"] or r["finding"]):
                fail(f"{where}: an anatomy reading carries no source, number, match or finding")
            if (r["basis"] == "twin") != bool(r["twin_of"]) or r["basis"] not in ("anatomy", "twin"):
                fail(f"{where}: basis and twin_of disagree")
            ids = {r["muscle_id"], parent_of.get(r["muscle_id"])}
            if r["role"] == "prime mover" and not ids & prime_somewhere:
                fail(f"{where}: no bridge row makes this muscle a prime mover of any movement")
            if r["role"] == "synergist" and not ids & moves_something:
                fail(f"{where}: no bridge row has this muscle")
        else:
            fail(f"{where}: evidence {r['evidence']} has no rule yet")


def build(report=None):
    """Return the fact rows as lists in OUT_COLUMNS order. `report`, when a
    dict, is filled with what each rule changed."""
    exercises = read_csv(REFERENCE / "dim_exercise.csv")
    muscles = read_csv(REFERENCE / "dim_muscle.csv")
    sources = {s["source_id"]: s for s in read_csv(REFERENCE / "ref_source.csv")}
    bridge = [(b["movement_id"], b["muscle_id"], b["role"], b["source_id"])
              for b in read_csv(REFERENCE / "bridge_movement_muscle.csv")]
    readings = read_csv(SOURCE_FILE)
    if list(readings[0]) != SOURCE_COLUMNS:
        fail(f"{SOURCE_FILE.name}: columns must be {SOURCE_COLUMNS}")
    validate(readings, exercises, muscles, sources, bridge)

    parent_of = {m["muscle_id"]: m["part_of_muscle_id"] for m in muscles if m["part_of_muscle_id"]}
    muscle_order = {m["muscle_id"]: i for i, m in enumerate(muscles)}
    muscle_source = {m["muscle_id"]: m["source_id"] for m in muscles}
    bridge_source = {(mov, m): s for mov, m, _, s in bridge}
    in_scope = [e for e in exercises if e["in_scope"] == "true"]
    movement = {e["exercise_id"]: e["movement_id"] for e in in_scope}

    covered = {r["exercise_id"] for r in readings}
    uncovered = [e["exercise_id"] for e in in_scope if e["exercise_id"] not in covered]
    if set(uncovered) != set(DERIVED):
        fail(f"DERIVED is out of step with the source file: no readings for {sorted(uncovered)}, "
             f"DERIVED has {sorted(DERIVED)}")
    for exercise_id in uncovered:
        readings.extend(derive_anatomy(exercise_id, movement[exercise_id], bridge, parent_of, DERIVED[exercise_id]))

    rows = [{"exercise_id": r["exercise_id"], "muscle_id": r["muscle_id"], "role": r["role"],
             "evidence": r["evidence"], "source_id": r["source_id"], "twin_of": r["twin_of"],
             "match": r["match"], "basis": r["basis"], "involvement": reading_level(r)} for r in readings]
    rows, merged = merge_readings(rows)
    rows, parts_dropped = resolve_parts(rows, parent_of)
    lifted = apply_low_load_floor(rows, LOW_LOAD_FLOOR)
    harmonized = harmonize(rows, CONSISTENCY_GROUPS)
    set_anatomy_levels(rows)
    stabilizers_lowered = cap_stabilizers(rows)
    for row in rows:
        if row["evidence"] == ANATOMY:
            row["source_id"] = anatomy_source(movement[row["exercise_id"]], row["muscle_id"], row["role"],
                                              bridge_source, muscle_source, parent_of)
    without_prime = [e["exercise_id"] for e in in_scope
                     if not any(r["exercise_id"] == e["exercise_id"] and r["role"] == "prime mover" for r in rows)]
    if without_prime:
        fail(f"no prime mover: {without_prime}")
    if report is not None:
        report.update(derived=uncovered, merged=merged, lifted=lifted, harmonized=harmonized,
                      parts_dropped=parts_dropped, stabilizers_lowered=stabilizers_lowered,
                      readings=len(readings))

    exercise_order = {e["exercise_id"]: i for i, e in enumerate(exercises)}
    rows.sort(key=lambda r: (exercise_order[r["exercise_id"]], ROLES.index(r["role"]), -r["involvement"],
                             muscle_order[r["muscle_id"]]))
    return [[r[c] for c in OUT_COLUMNS] for r in rows]


def print_report():
    report = {}
    rows = build(report)
    print(f"readings {report['readings']}, rows {len(rows)}")
    print(f"anatomy rows derived for: {', '.join(report['derived'])}")
    print("merged (loser -> winner):")
    for lost, won in report["merged"]:
        print(f"  {lost['exercise_id']} {lost['muscle_id']}: {lost['role']} {lost['involvement']} {lost['evidence']} "
              f"{lost['source_id']} -> {won['role']} {won['involvement']} {won['evidence']} {won['source_id']}")
    print("low-load floor:")
    for exercise_id, muscle_id in report["lifted"]:
        print(f"  {exercise_id} {muscle_id} -> 2")
    print("harmonized:")
    for exercise_id, muscle_id, old, new in report["harmonized"]:
        print(f"  {exercise_id} {muscle_id}: {old['role']} {old['involvement']} {old['evidence']} -> "
              f"{new['role']} {new['involvement']} {new['evidence']} {new['source_id']}")
    print("stabilizers lowered below the top prime mover:")
    for exercise_id, muscle_id in report["stabilizers_lowered"]:
        print(f"  {exercise_id} {muscle_id}")
    print("parent or part rows dropped:")
    for row in report["parts_dropped"]:
        print(f"  {row['exercise_id']} {row['muscle_id']} {row['evidence']} {row['source_id']}")


def main(argv):
    if "--report" in argv:
        print_report()
        return
    root = Path(argv[0]) if argv else REPO
    (root / "data" / "reference").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "reference" / "fact_exercise_muscle.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(OUT_COLUMNS)
        w.writerows(build())


if __name__ == "__main__":
    main(sys.argv[1:])
