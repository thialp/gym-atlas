"""Write data/reference/fact_exercise_muscle.csv: one row per in-scope exercise
and muscle it works, with the muscle's role, an involvement level (1 low,
2 moderate, 3 high), the kind of evidence and the source.

    python tools/make_exercise_muscle.py            (writes into the repo)
    python tools/make_exercise_muscle.py <root>     (writes under another root)
    python tools/make_exercise_muscle.py --report   (prints what the rules changed)

The readings are curated in data/reference/sources/exercise_muscle_evidence.csv
(one row per exercise, muscle and source: what a study or the anatomy table
says, before any rule). This script checks that file and applies the rules
below, in this order, so that no level in the table is typed by hand:

1. Level of one reading (reading_level)
   - EMG with a normalized value (basis "band"): 60% of maximum or more = 3,
     30 to 59% = 2, under 30% = 1. The band is read when the row is curated.
   - A source that only ranks muscles (basis "rank"): top-ranked prime mover 3,
     the others by rank.
   - A study that shows the muscle active but gives no usable magnitude (basis
     "no magnitude"): the anatomy numbers, prime mover 2, others 1. The row
     keeps evidence "emg study".
   - A lab task (match "lab task": the joint movement measured in a lab, not a
     loaded gym exercise): at most 2.
   - A study of the unassisted exercise used for an assisted machine (match
     "unassisted version"): one level down, never below 1.
   - A stabilizer: at most 2.
2. Two readings of the same exercise and muscle (merge_readings): the higher
   evidence wins (emg review, emg study, anatomy derivation, catalog), then the
   higher level. The table never holds two rows for one exercise and muscle.
3. Parts (resolve_parts): an exercise never has a parent muscle beside one of
   its parts. The higher evidence wins; at equal evidence the parts win when a
   study names them, and the parent wins when both come from anatomy.
4. Low-load floor (apply_low_load_floor): when a light test load leaves every
   measured prime mover of an exercise at 1, the top-ranked one is lifted to 2.
5. Consistency (harmonize): exercises in one CONSISTENCY_GROUPS entry are the
   same movement on the same kind of equipment. When they disagree on the role
   or level of a muscle they share, all take the row with the higher evidence,
   then the higher level. A muscle is never added to an exercise this way.
6. Anatomy-derived levels (set_anatomy_levels): prime mover 2, synergist and
   stabilizer 1, and never above the highest EMG level of the same exercise. A
   muscle with a measured twin (twin_of) takes the twin's level when lower.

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
SOURCE_COLUMNS = ["exercise_id", "muscle_id", "role", "evidence", "source_id", "level", "basis", "match",
                  "twin_of", "finding"]

ROLES = ("prime mover", "synergist", "stabilizer")
EVIDENCE_RANK = {"emg review": 3, "emg study": 2, "anatomy derivation": 1, "catalog": 0}
EMG = ("emg review", "emg study")
ANATOMY = "anatomy derivation"
BASES = {"band", "rank", "no magnitude", "anatomy", "twin"}
MATCHES = {"gym exercise", "lab task", "unassisted version"}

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
    # light fixed-rate rowing: rectus femoris is the only prime mover the study recorded
    "ex_rowing_machine": ("mus_rectus_femoris",),
    # stair ascent at walking effort: the two vasti were recorded together
    "ex_stair_climber": ("mus_vastus_lateralis", "mus_vastus_medialis"),
}

# Rule 5. Same movement on the same kind of equipment; an exercise sits in one
# group at most. Members agree on the role and level of every muscle they share.
CONSISTENCY_GROUPS = {
    # flat and seated horizontal presses, harmonized on the bench press review
    "horizontal press": ("ex_dumbbell_bench_press", "ex_one_arm_dumbbell_bench_press",
                         "ex_machine_lying_chest_press", "ex_machine_chest_press"),
    "incline press": ("ex_machine_incline_chest_press", "ex_incline_dumbbell_press"),
    "decline press": ("ex_machine_decline_chest_press", "ex_decline_dumbbell_bench_press"),
    "cable chest press": ("ex_standing_cable_chest_press", "ex_seated_cable_chest_press",
                          "ex_incline_cable_chest_press"),
    "flat fly": ("ex_dumbbell_fly", "ex_one_arm_dumbbell_fly", "ex_flat_bench_cable_fly"),
    "incline fly": ("ex_incline_dumbbell_fly", "ex_incline_cable_fly"),
    "cable crossover": ("ex_cable_crossover", "ex_low_cable_crossover", "ex_single_arm_cable_crossover"),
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
    "triceps extension and pushdown": (
        "ex_triceps_pushdown", "ex_one_arm_cable_triceps_pushdown", "ex_cable_rope_overhead_triceps_extension",
        "ex_standing_one_arm_low_pulley_overhead_triceps_extension", "ex_incline_cable_triceps_extension",
        "ex_kneeling_cable_triceps_extension", "ex_lying_cable_triceps_extension",
        "ex_seated_overhead_dumbbell_triceps_extension", "ex_seated_one_arm_overhead_dumbbell_triceps_extension",
        "ex_lying_dumbbell_triceps_extension", "ex_decline_dumbbell_triceps_extension",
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
                      "ex_standing_rope_crunch", "ex_kneeling_cable_crunch_with_alternating_twists"),
    "bench crunch": ("ex_decline_crunch", "ex_decline_oblique_crunch"),
    "reverse crunch": ("ex_cable_reverse_crunch", "ex_decline_reverse_crunch"),
    "supported leg raise": ("ex_vertical_knee_raise", "ex_flat_bench_lying_leg_raise", "ex_flat_bench_leg_pull_in",
                            "ex_seated_flat_bench_leg_pull_in"),
    "standing cable rotation": ("ex_standing_cable_wood_chop", "ex_standing_cable_lift"),
    "kickback": ("ex_machine_glute_kickback", "ex_one_leg_cable_kickback", "ex_multi_hip_extension"),
    "standing hip abduction": ("ex_standing_hip_abduction", "ex_multi_hip_abduction"),
    "standing hip adduction": ("ex_multi_hip_adduction", "ex_cable_hip_adduction"),
    "leg press": ("ex_seated_leg_press", "ex_45_degree_leg_press"),
    "machine squat": ("ex_hack_squat", "ex_lever_squat", "ex_pendulum_squat"),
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
    "ex_decline_oblique_crunch": {"secondary": {"mov_trunk_rotation": "synergist"}},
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


def reading_level(reading):
    """Rule 1: the level of one reading of the source file."""
    role = reading["role"]
    if reading["evidence"] == ANATOMY or reading["basis"] == "no magnitude":
        return anatomy_level(role)
    level = int(reading["level"])
    if reading["match"] == "lab task":
        level = min(level, 2)
    if reading["match"] == "unassisted version":
        level = max(level - 1, 1)
    if role == "stabilizer":
        level = min(level, 2)
    return level


def _strength(row):
    return (EVIDENCE_RANK[row["evidence"]], row["involvement"])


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
    measured prime mover of the exercise sits at 1. `floor` must name exactly
    those exercises, so an entry cannot go stale and none can be forgotten."""
    measured = {}
    for row in rows:
        if row["evidence"] in EMG and row["role"] == "prime mover":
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


def harmonize(rows, groups):
    """Rule 5: inside a group, a muscle shared by several exercises takes one
    role and level. Returns (exercise_id, muscle_id, old row, new row) changes."""
    by_exercise = {}
    for row in rows:
        by_exercise.setdefault(row["exercise_id"], {})[row["muscle_id"]] = row
    changes = []
    for members in groups.values():
        muscles = []
        for exercise_id in members:
            for muscle_id in by_exercise.get(exercise_id, {}):
                if muscle_id not in muscles:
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
                    for field in ("role", "involvement", "evidence", "source_id", "twin_of"):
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
        if muscle_id not in {r["muscle_id"] for r in rows}:
            rows.append({"exercise_id": exercise_id, "muscle_id": muscle_id, "role": role, "evidence": ANATOMY,
                         "source_id": "", "level": "", "basis": "anatomy", "match": "", "twin_of": "",
                         "finding": ""})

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
            if (r["basis"] == "no magnitude") != (r["level"] == ""):
                fail(f"{where}: level is given exactly when the source gives a band or a rank")
            if r["level"] not in ("", "1", "2", "3"):
                fail(f"{where}: level must be 1, 2 or 3")
            if not 0 < len(r["finding"].split()) < 25:
                fail(f"{where}: finding must be 1 to 24 words")
        elif r["evidence"] == ANATOMY:
            if r["source_id"] or r["level"] or r["match"] or r["finding"]:
                fail(f"{where}: an anatomy reading carries no source, level, match or finding")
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
             "involvement": reading_level(r)} for r in readings]
    rows, merged = merge_readings(rows)
    rows, parts_dropped = resolve_parts(rows, parent_of)
    lifted = apply_low_load_floor(rows, LOW_LOAD_FLOOR)
    harmonized = harmonize(rows, CONSISTENCY_GROUPS)
    set_anatomy_levels(rows)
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
                      parts_dropped=parts_dropped, readings=len(readings))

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
