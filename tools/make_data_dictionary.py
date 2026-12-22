"""Write docs/data_dictionary.md from the built database.

Grain, column meanings and allowed values are authored in TABLES below; the
column names, their order, their types and the row counts are read from the
built DuckDB (information_schema), never typed by hand. The script fails when a
table or column in the database has no entry here, or an entry here has no
table or column in the database, so the dictionary cannot drift from the build.

    python tools/make_data_dictionary.py            (writes into the repo)
    python tools/make_data_dictionary.py <root>     (writes under another root)
"""
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from gym_atlas.build import build_database  # noqa: E402

root = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO
(root / "docs").mkdir(parents=True, exist_ok=True)

SOURCE_ID = ("Source of the row; must be a source_id in ref_source", "a ref_source.source_id")

# (table, layer, sql file, grain, {column: (meaning, allowed values)})
TABLES = [
    ("ref_source", "staging", "sql/02_staging/ref_source.sql",
     "One row per source of data, facts or study.", {
        "source_id": ("Source key", "unique; starts with src_"),
        "title": ("Title of the source", ""),
        "publisher": ("Who publishes it", ""),
        "url": ("Where to read it", "required except for src_manufacturer_catalogs, src_sample_gym_survey, src_gym_atlas"),
        "license": ("License or terms, as the source states them; for a paper, the license on its article page", "never empty; \"not stated; facts cited\" for a paper whose page states no license"),
        "accessed_on": ("Day the source and its terms were read", "required except for the same three sources as url"),
        "use": ("How Gym Atlas uses it", "copied, facts cited, studied only (studied-only sources supply no rows)"),
    }),
    ("dim_muscle_group", "staging", "sql/02_staging/dim_muscle.sql",
     "One row per gym-facing muscle group.", {
        "muscle_group_id": ("Muscle group key", "unique; starts with grp_"),
        "name": ("Plain name of the group (chest, back thigh)", ""),
        "region": ("Body region", "upper body, lower body, core"),
        "display_order": ("Order in lists and legends", "integer"),
        "color": ("Display color of the group on the hex body map; deep muscles take their group's color",
                  "#rrggbb; 13 distinct colors, each at least 3:1 against the body gray #d4d4d4"),
    }),
    ("dim_muscle", "staging", "sql/02_staging/dim_muscle.sql",
     "One row per muscle or named part of a muscle (a head, a fiber group).", {
        "muscle_id": ("Muscle key", "unique; starts with mus_"),
        "name": ("Anatomical name", ""),
        "common_name": ("Name used in gyms (pecs, lats)", ""),
        "muscle_group_id": ("Group the muscle belongs to", "a dim_muscle_group.muscle_group_id"),
        "part_of_muscle_id": ("Parent muscle when the row is a named part", "a dim_muscle.muscle_id, or empty for a whole muscle"),
        "layer": ("Drawing layer", "surface, deep"),
        "shown_as_muscle_id": ("For a deep muscle, the surface muscle directly over it, which a body map lights up in its place", "empty for surface rows; a surface dim_muscle.muscle_id for deep rows"),
        "view": ("Body view the muscle is seen from; for a deep muscle, with the surface muscle over it removed", "front, back, both"),
        "uberon_id": ("Uberon anatomy ontology id (see docs/sources/uberon_matches.md)", "UBERON:nnnnnnn, or empty when Uberon has no class"),
        "origin": ("Where the muscle starts, in our words from Gray's Anatomy 1918", ""),
        "insertion": ("Where the muscle attaches at its moving end, in our words from Gray's Anatomy 1918", ""),
        "action": ("What the muscle does, in our words from Gray's Anatomy 1918; a clause taken from a later "
                   "study is cited on its bridge_movement_muscle row", ""),
        "source_id": SOURCE_ID,
    }),
    ("dim_body_hex", "staging", "sql/02_staging/dim_body_hex.sql",
     "One row per hex of the hex body map in one view. Written by tools/make_body_hex.py from our own "
     "outlines in data/reference/sources/body_outlines.json (Gray's Anatomy 1918 as the reference). One "
     "grid of offset rows with pointy-top hexes, the same for all four views; odd rows are shifted half a "
     "hex to the right, so a hex sits at x = col + 0.5 * (row % 2), y = -row * 0.866.", {
        "view": ("Body map view. front and back show the surface muscles; deep_front and deep_back show the "
                 "deep muscles where they lie and the surface muscles of the matching side elsewhere",
                 "front, back, deep_front, deep_back"),
        "hex_id": ("Hex key, built as <view>-<col, 3 digits>-<row, 4 digits>", "unique"),
        "col": ("Grid column, 0 at the viewer's left", "0 or more"),
        "row": ("Grid row, 0 at the top of the head", "0 or more"),
        "side": ("Side of the body the hex is on. The person's right half is drawn and mirrored, so left and "
                 "right counts are equal for every muscle", "left, right, center (the middle column)"),
        "muscle_id": ("Drawn leaf muscle that owns the hex", "a dim_muscle.muscle_id with no parts; empty when "
                      "body_part is set"),
        "body_part": ("Non-muscle part that owns the hex", "body, head, neck, hand, foot, knee, elbow, wrist, "
                      "ankle, spine; empty when muscle_id is set"),
        "is_outline": ("One of the six neighbors has another owner or lies outside the body", "true, false"),
        "depth": ("How far inside its muscle or body part the hex lies. It is there so a map can shade each "
                  "muscle lighter in its middle and darker at its edge, which gives the muscle some volume. "
                  "The script counts the hex steps to the nearest hex with another owner or outside the body "
                  "(1 for an outline hex) and divides by the highest count in the same connected piece of "
                  "that owner", "above 0 to 1, two decimals; 1 in the middle of a piece, and 1 all over a "
                  "piece that is one ring thick; the left and right halves match"),
    }),
    ("dim_movement", "staging", "sql/02_staging/dim_movement.sql",
     "One row per joint movement (shoulder flexion, knee extension).", {
        "movement_id": ("Movement key, built as mov_<joint>_<action>",
                        "unique; starts with mov_; lowercase words joined by single underscores"),
        "joint": ("Joint or body part that moves", "shoulder, shoulder blade, elbow, forearm, wrist, fingers, "
                  "trunk, hip, knee, ankle, foot"),
        "action": ("Standard name of the movement at that joint", "(joint, action) unique"),
        "plane": ("Plane the movement happens in, from the standing position: sagittal is forward and back, "
                  "frontal is out to the side and back in, transverse is turning, or across the body at "
                  "shoulder height", "sagittal, frontal, transverse"),
        "source_id": SOURCE_ID,
    }),
    ("bridge_movement_muscle", "staging", "sql/02_staging/dim_movement.sql",
     "One row per joint movement and muscle that produces it, for each joint movement the muscle's "
     "dim_muscle.action states. A named part has a row for every movement its own action states; "
     "a part's movements are its own rows plus all of its parent's rows, which are not repeated on the part. "
     "Actions that are not joint movements (compressing the abdomen, steadying a joint) have no row. "
     "Roles are position-neutral defaults for the movement alone; fact_exercise_muscle may raise a "
     "muscle's role for a given exercise.", {
        "movement_id": ("Movement", "a dim_movement.movement_id; every movement has at least one prime mover"),
        "muscle_id": ("Muscle that produces it", "a dim_muscle.muscle_id; (movement_id, muscle_id) unique; "
                      "a named part's own rows plus its parent's rows are at least one row"),
        "role": ("Prime mover when Gray's Anatomy 1918 gives the movement to the muscle outright; synergist "
                 "when it says the muscle helps, acts slightly, or joins in a movement led by another muscle; "
                 "our judgment where Gray's states a movement for several muscles without ranking them",
                 "prime mover, synergist"),
        "source_id": SOURCE_ID,
    }),
    ("dim_equipment_type", "staging", "sql/02_staging/dim_equipment_type.sql",
     "One row per generic, functional equipment type (not a brand model). Each type has one drawing, "
     "data/reference/images/equipment/<equipment_type_id>.svg (see the section on that folder).", {
        "equipment_type_id": ("Equipment type key, built as eqt_<movement or machine>_<form>: the movement or "
                              "machine first (leg_press, row, bike, bench), then the form that tells siblings "
                              "apart (seated, incline, cable, 45_degree), only when siblings exist "
                              "(eqt_leg_press_seated, eqt_chest_press, eqt_chest_press_incline)",
                              "unique; starts with eqt_; lowercase words joined by single underscores; never "
                              "contains the word machine except in eqt_smith_machine, where it is part of the name"),
        "name": ("Plain name of the type; sample gyms list equipment by this name", ""),
        "category": ("Form the type most often takes in gyms",
                     "selectorized, plate-loaded, cable, cardio, free weight, bench or rack, bodyweight station"),
        "guided": ("True when the machine sets the path of the movement (pads, lever arms, pulleys, pedals, a belt)", "true, false"),
        "description": ("One sentence on what the machine is, in our words", ""),
        "source_id": SOURCE_ID,
    }),
    ("ref_equipment_alias", "staging", "sql/02_staging/ref_equipment_alias.sql",
     "One row per name that people or placards use for an equipment type.", {
        "alias": ("The name as written", ""),
        "alias_normalized": ("normalize_name(alias), computed in the build; matching joins on it",
                             "points to exactly one equipment type; never a ref_equipment_ambiguous name"),
        "equipment_type_id": ("Type the name means", "a dim_equipment_type.equipment_type_id"),
        "alias_kind": ("Kind of name", "common name, brand line, placard text, function"),
        "source_id": SOURCE_ID,
    }),
    ("ref_equipment_model", "staging", "sql/02_staging/ref_equipment_model.sql",
     "One row per manufacturer product listed on a current catalog page, mapped to the equipment type "
     "it is. Products whose name does not say which type they are have no row.", {
        "manufacturer": ("Brand that sells the product (Technogym, Hammer Strength)", "never empty"),
        "product_line": ("Line or series the catalog lists the product under (Selection 900, Insignia Series)", ""),
        "product_name": ("Product name as the catalog lists it, without the line name",
                         "never empty; (manufacturer, product_line, product_name) unique"),
        "equipment_type_id": ("Type the product is", "a dim_equipment_type.equipment_type_id"),
        "product_url": ("Catalog page the name was read from", "an http(s) address"),
        "source_id": ("The manufacturer's catalog row in ref_source", "a ref_source.source_id starting with src_catalog_"),
    }),
    ("ref_equipment_ambiguous", "staging", "sql/02_staging/ref_equipment_ambiguous.sql",
     "One row per name that could mean more than one equipment type, or none.", {
        "name": ("The name as written", ""),
        "name_normalized": ("normalize_name(name), computed in the build", "never empty; never equal to an alias_normalized"),
        "reason": ("Why the name is not matched to one type", ""),
        "source_id": SOURCE_ID,
    }),
    ("ref_match_contrast", "staging", "sql/02_staging/ref_match_contrast.sql",
     "One row per pair of words whose swap changes the machine (abductor and adductor).", {
        "token_a": ("First word", "one lowercase word, letters and digits only"),
        "token_b": ("Second word", "one lowercase word, letters and digits only; differs from token_a; each pair entered once"),
        "source_id": SOURCE_ID,
    }),
    ("dim_exercise", "staging", "sql/02_staging/dim_exercise.sql",
     "One row per exercise considered for the library. In-scope rows are the catalog; out-of-scope rows "
     "are free-exercise-db entries that were judged and left out, and carry only name, tier, scope_reason "
     "and fedb_id. Written by tools/make_exercises.py; no exercise is invented: each row is a "
     "free-exercise-db entry or a manufacturer's product name.", {
        "exercise_id": ("Exercise key, built from the name", "unique; starts with ex_; lowercase words joined "
                        "by single underscores"),
        "name": ("Plain name of the exercise", "unique"),
        "movement_id": ("Main joint movement of the exercise (the back extension bench leads with hip extension, "
                        "the seated back extension machine with trunk extension, bikes with knee extension)",
                        "a dim_movement.movement_id for in-scope rows; empty for out-of-scope rows"),
        "laterality": ("Whether both sides work together or one side at a time",
                       "both, one side; empty for out-of-scope rows"),
        "start_position": ("Body and machine at the start of the lifting (concentric) phase, in our words; for an "
                           "exercise done only as a lowering, the start of the lowering; for cardio, the start of "
                           "one cycle. No cues", "at most 160 characters; required for in-scope rows"),
        "end_position": ("Body and machine at the end of that phase (for cardio, the end of one cycle)",
                         "at most 160 characters; required for in-scope rows"),
        "tier": ("Kind of exercise, from the category of its primary equipment type (selectorized and "
                 "plate-loaded give machine guided; a bench under a bodyweight move gives bodyweight station)",
                 "machine guided, cable, basic free weight, bodyweight station, cardio"),
        "in_scope": ("True when the exercise is in the library (design 13: a machine or cable guides the path, "
                     "or a dumbbell, bodyweight-station or bodyweight move is done seated, lying on a bench or "
                     "supported)",
                     "true, false"),
        "scope_reason": ("The scope clause that applied",
                         "in-scope rows: in: machine guides the path; in: cable guides the path; in: dumbbell, "
                         "seated; in: dumbbell, lying on a bench; in: dumbbell, supported; in: dumbbell, supported "
                         "(upper back on a bench); in: bodyweight station, supported; in: bodyweight, lying on a "
                         "bench; in: bodyweight, seated on a bench. Out-of-scope rows start with \"out: \""),
        "fedb_id": ("free-exercise-db id the exercise was taken from; variants merged into this row are in "
                    "ref_exercise_variant", "a stg_free_exercise_db.fedb_id, used once; empty for product-name rows"),
        "source_id": ("Source of the exercise", "src_free_exercise_db when fedb_id is set, otherwise the "
                      "manufacturer's src_catalog_ row"),
    }),
    ("bridge_exercise_equipment", "staging", "sql/02_staging/dim_exercise.sql",
     "One row per in-scope exercise and equipment type it uses. An exercise is available at a gym when "
     "the gym has its primary type or any alternative, and, for each also-needed type, that type or one of "
     "its substitutes in ref_equipment_substitute. A bench is a primary type only for bodyweight moves done "
     "lying or seated on it.", {
        "exercise_id": ("Exercise", "an in-scope dim_exercise.exercise_id"),
        "equipment_type_id": ("Equipment type", "a dim_equipment_type.equipment_type_id; "
                              "(exercise_id, equipment_type_id) unique"),
        "requirement": ("primary: the type the exercise is done on (exactly one per exercise); alternative: "
                        "another type that performs the same exercise (a combo machine, another cable "
                        "station); also needed: a second item the exercise needs (the bench for dumbbell "
                        "work: the plainest bench that does the job, flat, upright utility, adjustable for an "
                        "incline, decline); optional: an item that can be used but is not needed",
                        "primary, alternative, also needed, optional"),
    }),
    ("ref_exercise_variant", "staging", "sql/02_staging/dim_exercise.sql",
     "One row per free-exercise-db entry merged into another exercise as a variant (a grip that keeps the "
     "main muscles, an attachment, a seat height, one arm at a time, a duplicate entry), so a person typing "
     "the variant finds the base exercise. A variant may point to an out-of-scope base exercise (a chin-up "
     "to the pull-up); the base row's out reason then applies to it. Written by tools/make_exercises.py.", {
        "variant_name": ("The variant's name as free-exercise-db gives it",
                         "unique; never equal to a dim_exercise.name"),
        "fedb_id": ("free-exercise-db id of the variant", "a stg_free_exercise_db.fedb_id, unique; never the "
                    "fedb_id of a dim_exercise row"),
        "exercise_id": ("Exercise the variant belongs to", "a dim_exercise.exercise_id"),
        "source_id": ("Source of the row", "src_free_exercise_db"),
    }),
    ("fact_exercise_muscle", "staging", "sql/02_staging/fact_exercise_muscle.sql",
     "One row per in-scope exercise and muscle it works. Written by tools/make_exercise_muscle.py from "
     "the readings in data/reference/sources/exercise_muscle_evidence.csv. A reading is one exercise, muscle "
     "and source, and holds what the source reports, not a level: the %MVIC value (pct_mvic), or the muscle's "
     "place in the source's ranking (rank), or neither when the source shows the muscle active without a "
     "usable magnitude, plus our one-line finding. pct_mvic is the midpoint of a range and the mean of the "
     "studies or conditions the finding names; when those studies disagree by a band or more and the source "
     "itself ranks the muscle, the rank is filed instead (a muscle with one study's value is filed by the "
     "source's ranking only where review of this table chose the rank; its finding states both). Every level is worked out by the script from those "
     "numbers and the rules below. Two sources for the same exercise and muscle give one row: the stronger "
     "evidence wins (emg review, then emg study, then anatomy derivation, then catalog), then the higher "
     "level; a study of the loaded gym exercise outranks a review reading of an unloaded version. "
     "Exercises that are the same movement on equivalent equipment (the script's consistency groups) "
     "agree on the role and level of every muscle they share, taken from the stronger row: the flat, "
     "seated, decline and cable chest presses follow a review that covers the flat barbell bench press; the "
     "incline presses take triceps and anterior deltoid from that flat-press review and the pectoralis heads "
     "from an incline study; the "
     "cable crunches take the seated crunch machine study; the triceps extensions and pushdowns take the "
     "measured lying triceps extension; flies, pec deck and cable crossovers share one group; dumbbell and "
     "high rows take the seated row level for latissimus dorsi only, and guided squats the leg press "
     "level for the two vasti only. An anatomy reading filed with twin_of (a muscle the study did not "
     "record, beside a measured muscle that does the same work in the exercise: the other hamstrings, and "
     "on the stair climber rectus femoris and vastus intermedius beside vastus lateralis) takes the "
     "measured muscle's level when that is lower, never a higher one; it puts the twin prime movers of the "
     "cable pull-through, elliptical, upright bike and indoor cycle at 1. Levels describe the loads the "
     "studies used; they are not a measure for one person. A level comes from the readings cited for that "
     "exercise and compares the muscles inside it; it is not a ranking across exercises. Two exercises "
     "compare only when both rows rest on the same kind of evidence (the machine leg curls show the "
     "hamstrings at 2 from a review of one muscle, the kickbacks biceps femoris at 3 from a study of "
     "several muscles). The columns of the evidence file are listed under exercise_muscle_evidence.csv "
     "below.", {
        "exercise_id": ("Exercise", "an in-scope dim_exercise.exercise_id; every in-scope exercise has at "
                        "least one prime mover"),
        "muscle_id": ("Muscle or named part", "a dim_muscle.muscle_id that is surface or has a "
                      "shown_as_muscle_id; (exercise_id, muscle_id) unique. A part (a deltoid or pectoralis "
                      "head, a quadriceps muscle) is used when a study names it, otherwise the parent; an "
                      "exercise never has a parent beside one of its parts"),
        "role": ("The muscle's role in the exercise. A compound exercise lists prime movers for each main "
                 "joint action (hip and knee extension in presses, squats, pedaling and rowing)",
                 "prime mover, synergist, stabilizer"),
        "involvement": ("How hard the muscle works: 1 low, 2 moderate, 3 high. From EMG, by the share of the "
                        "muscle's maximal voluntary contraction: 60% or more is 3, 30 to 59% is 2, under 30% "
                        "is 1. A source that only ranks muscles gives its top-ranked muscle 3, the second 2, "
                        "the rest 1. A study that shows a muscle active without a usable magnitude gives the "
                        "anatomy numbers. Lifts: the top-ranked prime mover of a loaded gym exercise (a "
                        "repetition-maximum load, or 60% of 1RM and above) is 3, when the source recorded at "
                        "least two muscles in the exercise; a study's top-ranked prime "
                        "mover is at least 2 even at a light test load. Caps: a lab measurement of the joint "
                        "movement (not a loaded gym exercise) and cardio machines at a light steady effort "
                        "give at most 2; a study of the unassisted exercise used for an assisted machine is "
                        "lowered one level; a stabilizer is always below the exercise's highest prime mover "
                        "level, and never below 1",
                        "1, 2, 3; anatomy derivation rows: prime mover at most 2, synergist and stabilizer "
                        "1, and never above the highest emg row of the same exercise"),
        "evidence": ("What kind of source set the row: a systematic review of EMG studies, a single EMG "
                     "study (of the exercise, or of the same movement on equivalent equipment), or the "
                     "muscle's anatomy in bridge_movement_muscle and dim_muscle",
                     "emg review, emg study, anatomy derivation, catalog (no catalog rows in this release)"),
        "source_id": ("Source of the row: the study for emg rows (each has a DOI or PubMed Central URL in "
                      "ref_source); for anatomy derivation rows the source of the muscle's bridge row or "
                      "muscle row", "a ref_source.source_id"),
    }),
    ("ref_cardio_met", "staging", "sql/02_staging/ref_cardio_met.sql",
     "One row per cardio equipment type and 2024 Compendium of Physical Activities code; a type has "
     "several rows for different speeds, watts or effort levels. A row is kept only when the Compendium "
     "names the machine or the activity done on it; rows that do not (running by speed, stationary "
     "bicycling given to a recumbent bike) are not attached. Cardio types with no such row are listed in "
     "tools/make_cardio_met.py (NO_ENTRY). Written by tools/make_cardio_met.py.", {
        "equipment_type_id": ("Cardio machine", "a dim_equipment_type.equipment_type_id with category cardio"),
        "compendium_code": ("Compendium activity code", "5 digits, kept as text for the leading zero; "
                            "(equipment_type_id, compendium_code) unique"),
        "activity_description": ("The activity, its speed, watts or effort, in our own words", ""),
        "met": ("MET value exactly as the Compendium publishes it (never changed, rounded or combined)",
                "above 0, one decimal"),
        "is_estimated": ("True when the Compendium shows the code in red, its mark for an estimated MET value "
                         "(all others are supported by published literature); the value is unchanged",
                         "true, false"),
        "exercise_id": ("Cardio exercise the row is, when one plainly is", "a cardio dim_exercise.exercise_id "
                        "whose primary equipment type is equipment_type_id, or empty"),
        "source_id": ("Source of the row", "src_compendium_2024"),
    }),
    ("ref_equipment_substitute", "staging", "sql/02_staging/ref_equipment_substitute.sql",
     "One row per equipment type and a type that can stand in for it when an exercise lists it as also "
     "needed (an adjustable bench set flat replaces a flat bench; a utility bench, a seat with a fixed back, "
     "does not). Written by tools/make_equipment.py.", {
        "equipment_type_id": ("Type that is needed", "a dim_equipment_type.equipment_type_id"),
        "substitute_type_id": ("Type that can stand in for it", "a dim_equipment_type.equipment_type_id, "
                               "different from equipment_type_id; the pair unique"),
        "source_id": SOURCE_ID,
    }),
    ("ref_program_rule", "staging", "sql/02_staging/ref_program_rule.sql",
     "One row per program parameter and source: sets per exercise, repetitions, rest, sessions per week "
     "and aerobic minutes, with the value range as the source states it and where in the source it was "
     "read. It holds parameters only, never advice text. Two rows are stated Gym Atlas assumptions "
     "(source src_gym_atlas, note starting \"Assumption, no source found.\") for values no source gives: "
     "changeover_seconds and seconds_per_rep. The three default_ rows are the one value the plan "
     "generator uses, picked inside a cited range. What was looked for and not found is listed in "
     "tools/make_program_rules.py (NO_SOURCE) and has no row. Written by tools/make_program_rules.py.", {
        "rule_id": ("Rule key", "unique; rule_ and three digits"),
        "parameter": ("What the row gives, in snake case (sets_per_exercise, rest_between_sets). Several "
                      "sources may give the same parameter; the parameters the generator reads by name "
                      "(changeover_seconds, seconds_per_rep, default_sets, default_reps, "
                      "default_rest_seconds) have one row each", "never empty"),
        "value_low": ("Lower end of the range, or the value when the source gives one number or a minimum",
                      "empty on rows with unit rule and on rows where the source gives no value; not "
                      "above value_high"),
        "value_high": ("Upper end of the range", "empty when the source gives a minimum only or no value; "
                       "equal to value_low on assumption and default rows"),
        "unit": ("Unit of the values", "never empty; sets, repetitions, seconds, minutes, days per week, "
                 "percent of 1RM and others; rule for an order or equipment rule with no number"),
        "applies_to": ("Who the source gives the value for: novice for novice or untrained people, all "
                       "for adults in general. The default_ rows are novice", "novice, all"),
        "source_id": ("Source of the row; src_gym_atlas marks a stated assumption",
                      "a ref_source.source_id"),
        "location": ("Where in the source the value was read (abstract, page, table or section)",
                     "never empty; \"Gym Atlas assumption\" on assumption rows"),
        "note": ("Context for the value in our own words. Weekly sets per muscle group rows say "
                 "\"Not beginner-specific.\"", ""),
    }),
    ("dim_split_template", "staging", "sql/02_staging/ref_program_rule.sql",
     "One row per split template and day of its week, with the body focus of that day. Only splits a "
     "source names: whole-body sessions on 2 or 3 days and an upper and lower body split on 4 days. "
     "Push, pull and legs has no source and is left out. Written by tools/make_program_rules.py.", {
        "split_id": ("Split key", "starts with split_; (split_id, day_number) unique"),
        "days_per_week": ("Training days in the split's week", "integer"),
        "day_number": ("Day of the split's week, in order; not a weekday", "1 to days_per_week"),
        "focus": ("Body focus of the day", "full body, upper body, lower body"),
        "applies_to": ("Who the source gives the split for", "novice, intermediate"),
        "source_id": SOURCE_ID,
        "location": ("Where in the source the split was read", ""),
        "note": ("Context in our own words", ""),
    }),
    ("dim_schedule", "staging", "sql/02_staging/ref_program_rule.sql",
     "One row per schedule a person can pick for a plan: days per week, strength minutes per day and "
     "cardio minutes per day. The rows are choices, not facts, so the table has no source column. "
     "Written by tools/make_program_rules.py.", {
        "schedule_id": ("Schedule key that spells its values: sch_3d_45s_30c is 3 days, 45 strength "
                        "minutes and 30 cardio minutes", "unique; sch_<days>d_<strength>s_<cardio>c"),
        "days_per_week": ("Training days per week", "1 to 7"),
        "strength_minutes": ("Minutes of strength work per day", "30, 45, 60, 90"),
        "cardio_minutes": ("Minutes of cardio per day; 0 is a day with no cardio", "0, 15, 30, 45"),
    }),
    ("raw_free_exercise_db", "raw", "sql/01_raw/free_exercise_db.sql",
     "One row per exercise in free-exercise-db dist/exercises.json, as loaded from the pinned commit.", {
        "id": ("free-exercise-db's own exercise id", "unique"),
        "name": ("Exercise name", ""),
        "force": ("Force type", "free-exercise-db values"),
        "level": ("Difficulty level", "free-exercise-db values"),
        "mechanic": ("Compound or isolation", "free-exercise-db values"),
        "equipment": ("Equipment tag", "free-exercise-db values"),
        "primaryMuscles": ("Primary muscle tags", "list of free-exercise-db muscle names"),
        "secondaryMuscles": ("Secondary muscle tags", "list of free-exercise-db muscle names"),
        "instructions": ("Instruction steps (loaded, not carried to staging)", ""),
        "category": ("Exercise category", "free-exercise-db values"),
        "images": ("Image paths in the upstream repo (the images are never downloaded)", ""),
    }),
    ("stg_free_exercise_db", "staging", "sql/02_staging/stg_free_exercise_db.sql",
     "One row per free-exercise-db exercise; instructions and images are not carried.", {
        "fedb_id": ("free-exercise-db's own exercise id", "unique"),
        "name": ("Exercise name", ""),
        "category": ("Exercise category",
                     "cardio, olympic weightlifting, plyometrics, powerlifting, strength, stretching, strongman"),
        "equipment": ("Equipment tag",
                      "bands, barbell, body only, cable, dumbbell, e-z curl bar, exercise ball, foam roll, "
                      "kettlebells, machine, medicine ball, other"),
        "force": ("Force type", "pull, push, static"),
        "mechanic": ("Compound or isolation", "compound, isolation"),
        "level": ("Difficulty level", "beginner, intermediate, expert"),
        "primary_muscles": ("Primary muscle tags", "list of free-exercise-db muscle names; empty list when none"),
        "secondary_muscles": ("Secondary muscle tags", "list of free-exercise-db muscle names; empty list when none"),
        "source_id": ("Source of the row", "src_free_exercise_db"),
    }),
    ("input_gym", "staging", "sql/02_staging/input_gym.sql",
     "One row per sample gym.", {
        "gym_id": ("Gym key", "unique; starts with gym_"),
        "name": ("Public name of the sample gym", "Sample club A, Sample club B, a large US club chain"),
        "kind": ("Kind of gym", "sample real, test fixture"),
    }),
    ("input_gym_equipment", "staging", "sql/02_staging/input_gym.sql",
     "One row per sample gym and equipment name.", {
        "gym_id": ("Gym the equipment is in", "an input_gym.gym_id"),
        "raw_name": ("Equipment name as the gym lists it", "for sample real gyms, exactly a dim_equipment_type.name; (gym_id, raw_name) unique"),
        "quantity": ("Number of units", "integer"),
    }),
    ("input_plan_request", "staging", "sql/02_staging/input_plan_request.sql",
     "One row per plan to build, read from plan_requests.csv in the samples directory. A directory "
     "with no such file gives an empty table.", {
        "gym_id": ("Gym the plan is for", "an input_gym.gym_id"),
        "schedule_id": ("Days per week, strength minutes and cardio minutes of the plan",
                        "a dim_schedule.schedule_id"),
        "split_id": ("Split of the plan; the builder plans full body days only",
                     "a dim_split_template.split_id whose days are all full body; "
                     "(gym_id, schedule_id, split_id) unique"),
    }),
    ("int_gym_equipment_match", "intermediate", "sql/03_intermediate/int_gym_equipment_match.sql",
     "One row per distinct gym and raw_name in input_gym_equipment; no name is dropped.", {
        "gym_id": ("Gym key", "an input_gym.gym_id"),
        "raw_name": ("Equipment name as the gym lists it", ""),
        "raw_name_normalized": ("normalize_name(raw_name)", ""),
        "equipment_type_id": ("Matched type", "a dim_equipment_type.equipment_type_id, or empty when unmatched"),
        "match_method": ("How the name was matched", "exact alias, fuzzy, unmatched"),
        "match_score": ("1.0 for an exact alias; Jaro-Winkler similarity for fuzzy; best similarity left for unmatched",
                        "0 to 1, or empty when no candidate was scored"),
    }),
    ("int_muscle_region", "intermediate", "sql/03_intermediate/int_muscle_region.sql",
     "One row per muscle, body map view and drawn region the muscle lights in that view. A drawn region "
     "is a leaf muscle (one with no parts) with hexes in dim_body_hex in that view; a parent is never "
     "drawn. front and back draw the surface leaves of that side; deep_front and deep_back draw the deep "
     "leaves of that side and the surface leaves of the matching surface view that no deep muscle covers, "
     "so the body still reads. A muscle with view both is in all four views. Every muscle in dim_muscle "
     "lights at least one region in front or back, and every fact_exercise_muscle row lights a region in "
     "each view of its side.", {
        "muscle_id": ("Muscle or named part", "a dim_muscle.muscle_id"),
        "view": ("Body map view", "front, back, deep_front, deep_back"),
        "region_muscle_id": ("Drawn region the muscle lights", "a leaf dim_muscle.muscle_id drawn in the "
                             "view; a deep muscle only in a deep view; (muscle_id, view, region_muscle_id) unique"),
        "rule": ("Why the muscle lights the region. self: a surface leaf drawn in the view, as itself. "
                 "deep_self: a deep leaf in its deep view, as itself. shown_as: a deep muscle in a surface "
                 "view, as its shown_as_muscle_id, or that muscle's drawn parts when it has parts. "
                 "covered: a surface leaf with no hexes in a deep view, because a deep muscle is drawn over "
                 "all of it there, as the deep leaves whose shown_as_muscle_id is that leaf or its parent "
                 "(rectus femoris as vastus intermedius in deep_front). part: a "
                 "parent, as every region its parts light in the view",
                 "self, deep_self, shown_as, covered, part"),
    }),
    ("int_gym_exercise_available", "intermediate", "sql/03_intermediate/int_gym_exercise_available.sql",
     "One row per gym and in-scope exercise that the gym's equipment allows. A type is at a gym when one "
     "of the gym's equipment names matched it (int_gym_equipment_match) and that name has a quantity "
     "above 0. An exercise is available when its primary type or one of its alternative types is at the "
     "gym, and every also-needed type is at the gym itself or through one of its substitutes in "
     "ref_equipment_substitute. A gym with no bench has no row for an exercise that needs one.", {
        "gym_id": ("The gym", "an input_gym.gym_id; (gym_id, exercise_id) unique"),
        "exercise_id": ("The exercise", "an in-scope dim_exercise.exercise_id"),
        "primary_equipment_type_id": ("The exercise's primary equipment type, whether or not the gym has it",
                                      "the primary bridge_exercise_equipment type of the exercise"),
        "used_equipment_type_ids": ("The types the gym does the exercise with, sorted, joined by \"; \": "
                                    "the primary and alternative types at the gym, plus each also-needed "
                                    "type, or its substitutes at the gym when the type itself is missing",
                                    "never empty; each a dim_equipment_type.equipment_type_id at the gym"),
        "via": ("How the gym has the exercise: primary when the primary type is at the gym, else "
                "alternative; \" and substitute\" is added when a substitute filled an also-needed type",
                "primary, alternative, primary and substitute, alternative and substitute"),
    }),
    ("int_session_candidates", "intermediate", "sql/03_intermediate/int_session_candidates.sql",
     "What a plan can pick from at each gym: one row per gym, candidate strength exercise and muscle "
     "group it can fill (the exercises of int_gym_exercise_available outside the cardio tier), and one "
     "row per gym and cardio equipment type at the gym. A type is at a gym when one of the gym's "
     "equipment names matched it and that name has a quantity above 0. An exercise's top prime movers "
     "are its prime mover rows in fact_exercise_muscle with the highest involvement; it has one row for "
     "each muscle group that holds one of them, so an exercise whose top prime movers sit in two groups "
     "(the seated leg press) is a candidate in both. An exercise with a top prime mover in the front "
     "thigh group that is not the quadriceps or one of its heads (the iliopsoas, the sartorius: a leg "
     "raise, a reverse crunch) stays in int_gym_exercise_available and has no row here.", {
        "gym_id": ("The gym", "an input_gym.gym_id"),
        "kind": ("What the row is", "strength, cardio"),
        "exercise_id": ("The exercise", "an in-scope dim_exercise.exercise_id outside the cardio tier; "
                        "(gym_id, exercise_id, muscle_group_id) unique; empty on cardio rows"),
        "equipment_type_id": ("Strength: the type the gym does the exercise on, the primary type when it "
                              "is at the gym, else the alternative type at the gym with the lowest id. "
                              "Cardio: the cardio type", "a dim_equipment_type.equipment_type_id at the gym"),
        "muscle_group_id": ("A group that holds a top prime mover of the exercise: the group the row "
                            "can fill", "a dim_muscle_group.muscle_group_id; empty on cardio rows"),
        "group_tier": ("Whether the group goes in every day of a plan (major) or takes the slots left "
                       "(minor). Large muscle groups before small ones is ref_program_rule rule_014; the order "
                       "inside a tier is ours",
                       "major: chest, upper back, shoulders, front thigh, back thigh, glutes, core; minor: "
                       "biceps and front arm, triceps, lower back, calves, inner thigh, forearms; empty on "
                       "cardio rows"),
        "group_position": ("Place of the group in the plan order", "1 to 7 for the major groups and 8 to "
                           "13 for the minor groups, in the order of group_tier; empty on cardio rows"),
        "top_muscle_id": ("The top prime mover of the exercise in the row's group, the one with the "
                          "lowest muscle_id; for a front thigh row, the quadriceps or one of its heads",
                          "a dim_muscle.muscle_id; empty on cardio rows"),
        "involvement": ("Involvement of the exercise's top prime movers", "1 to 3; empty on cardio rows"),
        "prime_mover_groups": ("Number of muscle groups with a prime mover of the exercise. Two or more "
                               "stands for a multi-joint exercise (rule_015, multi-joint before "
                               "single-joint), except for a tied exercise, which ranks with the "
                               "single-group ones", "1 or more; empty on cardio rows"),
        "also_needed_types": ("Number of also-needed types of the exercise", "0 or more; empty on cardio rows"),
        "equipment_rank": ("Rank of the category of equipment_type_id", "1 selectorized, 2 plate-loaded, "
                           "3 cable, 4 bodyweight station, 5 bench or rack, 6 free weight; empty on cardio rows"),
        "guided": ("dim_equipment_type.guided of equipment_type_id", "true, false"),
        "candidate_rank": ("Strength: order within the gym and muscle group: guided equipment first (a Gym "
                           "Atlas choice; rule_017 states no preference between machines and free weights); in "
                           "a major group, untied exercises (tied_groups of 1) with prime_mover_groups of 2 or "
                           "more next; then equipment_rank, "
                           "involvement from high to low, also_needed_types, exercise_id. "
                           "Cardio: order within the gym and cardio family by equipment_type_id",
                           "1 to candidates, each once"),
        "candidates": ("Strength: rows of the gym and muscle group. Cardio: rows of the gym and cardio "
                       "family", "1 or more"),
        "rotation_pool": ("Strength: the candidates a plan rotates through, ranks 1 to rotation_pool: the "
                          "guided candidates when the group has two or more, else all candidates. "
                          "Cardio: equal to candidates", "1 to candidates"),
        "cardio_family": ("Cardio: family of the type; a plan gives every family its turn before one "
                          "comes back", "treadmill (also curved), elliptical, bike (upright, recumbent, "
                          "indoor cycle, air), rower, climber (stair climber, vertical climber), ski erg, "
                          "other; empty on strength rows"),
        "family_position": ("Cardio: order of the family among the gym's families, in the order of "
                            "cardio_family", "1 to families; empty on strength rows"),
        "families": ("Cardio: number of families at the gym", "1 or more; empty on strength rows"),
        "met": ("Cardio: a ref_cardio_met value of the type inside the moderate range of ref_program_rule "
                "(aerobic_intensity_moderate_met, rule_074: 3.0 to 5.9 METs). Among the type's rows in the "
                "range, a row whose description says \"moderate effort\" or \"moderate pace\" and names "
                "no range comes first, then the lowest compendium_code", "empty on strength rows and for a "
                "type with no row in the range"),
        "tied_groups": ("Strength: number of muscle groups that hold a top prime mover of the exercise, "
                        "which is the number of its rows at the gym", "1 or more; empty on cardio rows"),
        "tie_day": ("Strength: settles which group has a tied exercise when two groups want it on one "
                    "day of a plan: on day d the row with tie_day = ((d - 1) mod tied_groups) + 1. The "
                    "tied groups take the days in group order; exercises tied between the same groups at "
                    "a gym start one day apart, in exercise_id order",
                    "1 to tied_groups, each once per gym and exercise; 1 for an exercise that is not "
                    "tied; empty on cardio rows"),
    }),
    ("mart_match_report", "mart", "sql/04_marts/mart_match_report.sql",
     "One row per gym and match method; exported to marts/mart_match_report.csv.", {
        "gym_id": ("Gym key", "an input_gym.gym_id"),
        "match_method": ("How the names were matched", "exact alias, fuzzy, unmatched"),
        "rows": ("Distinct equipment names with this method", "integer"),
        "quantity": ("Units behind those names", "integer"),
        "share_of_rows": ("Share of the gym's names with this method", "0 to 1; sums to 1 per gym"),
    }),
    ("mart_library_exercise_muscle", "mart", "sql/04_marts/mart_library_exercise_muscle.sql",
     "One row per fact_exercise_muscle row (an in-scope exercise and a muscle it works), with the "
     "exercise, its equipment and the muscle's place on the body map joined on; exported to "
     "marts/mart_library_exercise_muscle.csv. The row carries the exercise's primary equipment type and "
     "lists the alternatives and also-needed types in one column each, so it does not repeat per "
     "equipment type and its row count equals fact_exercise_muscle. An exercise is available at a gym "
     "under the rule in bridge_exercise_equipment.", {
        "exercise_id": ("Exercise", "a dim_exercise.exercise_id; (exercise_id, muscle_id) unique"),
        "exercise_name": ("dim_exercise.name", ""),
        "movement_id": ("dim_exercise.movement_id, the exercise's main joint movement", "a dim_movement.movement_id"),
        "laterality": ("dim_exercise.laterality", "both, one side"),
        "tier": ("dim_exercise.tier", "machine guided, cable, basic free weight, bodyweight station, cardio"),
        "primary_equipment_type_id": ("The exercise's primary equipment type in bridge_exercise_equipment",
                                      "a dim_equipment_type.equipment_type_id; never empty"),
        "primary_equipment_type_name": ("dim_equipment_type.name of the primary type", ""),
        "category": ("dim_equipment_type.category of the primary type",
                     "selectorized, plate-loaded, cable, cardio, free weight, bench or rack, bodyweight station"),
        "alternative_count": ("Number of alternative equipment types for the exercise", "0 or more"),
        "alternative_equipment_type_ids": ("The alternative types, sorted, joined by \"; \"",
                                           "empty when alternative_count is 0"),
        "also_needed_equipment_type_ids": ("The also-needed types, sorted, joined by \"; \" (a bench for "
                                           "dumbbell work; its substitutes are in ref_equipment_substitute)",
                                           "empty when the exercise needs no second item"),
        "muscle_id": ("Muscle or named part", "a dim_muscle.muscle_id"),
        "muscle_name": ("dim_muscle.name", ""),
        "common_name": ("dim_muscle.common_name", ""),
        "muscle_group_id": ("dim_muscle.muscle_group_id", "a dim_muscle_group.muscle_group_id"),
        "muscle_group_name": ("dim_muscle_group.name", ""),
        "region": ("dim_muscle_group.region", "upper body, lower body, core"),
        "layer": ("dim_muscle.layer", "surface, deep"),
        "part_of_muscle_id": ("dim_muscle.part_of_muscle_id, the parent of a named part", "empty for a whole muscle"),
        "shown_as_muscle_id": ("dim_muscle.shown_as_muscle_id, the surface muscle over a deep muscle",
                               "empty for surface rows"),
        "map_muscle_id": ("The surface muscle a body map lights for the row: shown_as_muscle_id for a deep "
                          "muscle, otherwise muscle_id", "a surface dim_muscle.muscle_id; never empty"),
        "view": ("dim_muscle.view", "front, back, both"),
        "role": ("fact_exercise_muscle.role", "prime mover, synergist, stabilizer"),
        "involvement": ("fact_exercise_muscle.involvement", "1, 2, 3"),
        "evidence": ("fact_exercise_muscle.evidence", "emg review, emg study, anatomy derivation, catalog"),
        "source_id": ("fact_exercise_muscle.source_id", "a ref_source.source_id"),
    }),
    ("mart_library_coverage", "mart", "sql/04_marts/mart_library_coverage.sql",
     "One row per subject and measure: every equipment type, every muscle (surface and deep) and every "
     "source, each with all of its measures, zero included; exported to marts/mart_library_coverage.csv.", {
        "subject": ("What the row counts for", "equipment type, muscle, source"),
        "subject_id": ("Key of the subject", "a dim_equipment_type.equipment_type_id, dim_muscle.muscle_id "
                       "or ref_source.source_id; (subject, subject_id, measure) unique"),
        "subject_name": ("Name of the equipment type or muscle, or the title of the source", ""),
        "measure": ("What is counted. equipment type: exercises done on it (it is the primary type or an "
                    "alternative), exercises it is also needed for. muscle: exercises as prime mover, "
                    "synergist, stabilizer (a deep muscle is counted under its own id). source: "
                    "exercise-muscle rows (fact_exercise_muscle), other reference rows (every other "
                    "reference table with a source_id, free-exercise-db's staged catalog included)",
                    "exercises done on it, exercises it is also needed for, exercises as prime mover, "
                    "exercises as synergist, exercises as stabilizer, exercise-muscle rows, other "
                    "reference rows"),
        "value": ("The count", "0 or more"),
    }),
    ("mart_library_exercise_region", "mart", "sql/04_marts/mart_library_exercise_region.sql",
     "One row per exercise, body map view and drawn region it lights: fact_exercise_muscle joined to "
     "int_muscle_region; exported to marts/mart_library_exercise_region.csv. The hex body map is lit from "
     "it. Fact rows that land on one region (a deep muscle shown as the surface muscle over it, a parent "
     "and a part) give one row.", {
        "exercise_id": ("Exercise", "a dim_exercise.exercise_id; (exercise_id, view, region_muscle_id) unique"),
        "exercise_name": ("dim_exercise.name", ""),
        "view": ("Body map view", "front, back, deep_front, deep_back"),
        "region_muscle_id": ("Drawn region; join to dim_body_hex on view and muscle_id = region_muscle_id "
                             "to color its hexes", "an int_muscle_region.region_muscle_id of the view"),
        "region_name": ("dim_muscle.name of the region", ""),
        "muscle_group_id": ("dim_muscle.muscle_group_id of the region, which is the region's group and not "
                            "always the group of the contributing muscles: in a surface view supraspinatus "
                            "lights the trapezius area and subscapularis the serratus anterior area",
                            "a dim_muscle_group.muscle_group_id"),
        "level": ("Highest fact_exercise_muscle.involvement of the contributing rows", "1, 2, 3"),
        "role": ("Strongest fact_exercise_muscle.role of the contributing rows: prime mover, then synergist, "
                 "then stabilizer. Taken apart from level, so the two may come from different rows",
                 "prime mover, synergist, stabilizer"),
        "contributing_muscle_ids": ("The fact muscles that light the region, sorted, joined by \"; \"", "never empty"),
        "contributing_count": ("Number of contributing muscles", "1 or more"),
    }),
    ("mart_plan_session", "mart", "sql/04_marts/mart_plan_session.sql",
     "The repeating week of each requested plan: one row per plan, day and slot; exported to "
     "marts/mart_plan_session.csv. The plan has the schedule's days per week, each a full body day. A "
     "day holds as many exercises as its strength minutes allow. It takes one exercise per major group "
     "that has a candidate at the gym, in group order (int_session_candidates.group_position), then one "
     "per minor group in the slots left; when those do not hold every minor group, each day starts at "
     "the minor group after the last one of the day before. When exercises still fit, groups get a "
     "second exercise, in group order. A group's target on day d is the rank "
     "((d - 1 + (group_position - 1) mod 3) mod rotation_pool) + 1, so its first exercise moves one "
     "candidate on each day, round its rotation pool, and a pool with fewer candidates than the group "
     "has days repeats an exercise. When two groups point at one tied exercise on a day, the group "
     "with fewer candidates keeps it, then the group whose tie_day it is; the other takes its next "
     "candidate that no group points at that day and that is not tied, or is tied with this as its "
     "tie_day. No exercise is twice in a day. The target of a second exercise is days per week ranks "
     "further on when the pool is larger than that, else the next rank. Within a day, guided "
     "equipment comes first, then first exercises before second ones, then group order; an exercise "
     "whose top prime mover is the one of the exercise before it trades places with the exercise after "
     "it, and this rule wins over the guided-first order. When the schedule has cardio minutes, one "
     "cardio row closes each day: day d takes the gym's cardio family at position "
     "((d - 1) mod families) + 1, and the types of a family take turns by equipment_type_id.", {
        "gym_id": ("The gym", "an input_gym.gym_id"),
        "schedule_id": ("The schedule", "a dim_schedule.schedule_id"),
        "split_id": ("The split", "a dim_split_template.split_id whose days are all full body"),
        "plan_id": ("Plan key", "gym_id__schedule_id__split_id, one per input_plan_request row"),
        "day_number": ("Day of the plan's week", "1 to the schedule's days per week"),
        "slot": ("Order within the day", "1 to the number of rows of the day; (plan_id, day_number, slot) unique"),
        "kind": ("What the row is", "strength, cardio, or none for a day with nothing to do, kept so "
                 "its flags are not lost"),
        "exercise_id": ("Strength: the exercise", "an exercise in int_gym_exercise_available for the gym; "
                        "empty on cardio and none rows"),
        "equipment_type_id": ("Strength: the type the gym does the exercise on. Cardio: the cardio machine",
                              "a dim_equipment_type.equipment_type_id at the gym; empty on none rows"),
        "sets": ("Sets, the default_sets value of ref_program_rule", "integer; empty on cardio and none rows"),
        "reps_low": ("Low end of the repetition range, from repetitions_per_set for novices",
                     "integer; empty on cardio and none rows"),
        "reps_high": ("High end of the repetition range", "integer; empty on cardio and none rows"),
        "rest_seconds": ("Rest after a set, the default_rest_seconds value", "integer; empty on cardio and none rows"),
        "minutes": ("Strength: sets x (default_reps x seconds_per_rep + rest) + changeover_seconds, in "
                    "minutes, rounded down to 0.1. Cardio: the schedule's cardio minutes",
                    "the strength minutes of a day never pass the schedule's strength minutes; 0 on none rows"),
        "met": ("Cardio: the met of the machine in int_session_candidates", "empty on strength and none "
                "rows, and on a cardio row with the flag \"no MET in the moderate range\""),
        "flag": ("What the rules could not give, joined by \"; \". Row flags: same prime mover in a row "
                 "(a day of two exercises with one top prime mover), no MET in the moderate range. Day flags, on the day's "
                 "first row: no exercise available, strength minutes not filled (the gym has fewer "
                 "exercises to give than the day holds), groups left out by strength minutes (a group "
                 "with a candidate at the gym is not among the day's groups), groups left out by a shared "
                 "exercise (a group of the day has no exercise, because its candidates are with other "
                 "groups that day), no cardio machine. On every row of a plan whose split and schedule "
                 "differ in days per week: split does not match the schedule when dim_split_template has a "
                 "full body split with the schedule's days (2 or 3), else no sourced split for this many "
                 "days", "empty, or one or more of those flags"),
        "muscle_group_id": ("Strength: the muscle group the row fills; it links the row to its "
                            "mart_plan_muscle_week row and its int_session_candidates row",
                            "a dim_muscle_group.muscle_group_id; empty on cardio and none rows"),
        "pick": ("Strength: whether the row is the group's first or second exercise of the day",
                 "first, second; empty on cardio and none rows"),
        "exercise_name": ("dim_exercise.name of exercise_id", "empty on cardio and none rows"),
        "equipment_name": ("dim_equipment_type.name of equipment_type_id", "empty on none rows"),
    }),
    ("mart_plan_muscle_week", "mart", "sql/04_marts/mart_plan_session.sql",
     "The sets each muscle group gets in one week of a plan: one row per plan and muscle group, also "
     "for a group the gym has no exercise for; exported to marts/mart_plan_muscle_week.csv. Counted "
     "from mart_plan_session and fact_exercise_muscle.", {
        "gym_id": ("The gym", "an input_gym.gym_id"),
        "schedule_id": ("The schedule", "a dim_schedule.schedule_id"),
        "split_id": ("The split", "a dim_split_template.split_id whose days are all full body"),
        "plan_id": ("Plan key", "gym_id__schedule_id__split_id, one per input_plan_request row"),
        "muscle_group_id": ("The muscle group", "a dim_muscle_group.muscle_group_id; every group once per plan"),
        "weekly_sets": ("Sets of the plan's rows that fill the group (mart_plan_session.muscle_group_id); "
                        "an exercise tied between two groups counts to the one it fills", "0 or more"),
        "prime_mover_sets": ("Sets of the plan's exercises with any prime mover in the group; a set "
                             "counts once per group", "0 or more"),
        "sessions_with_group": ("Days with an exercise that has a prime mover in the group",
                                "0 to the schedule's days per week"),
        "rule_low": ("Weekly minimum of sets per muscle group, the "
                     "weekly_sets_per_muscle_group_minimum value of ref_program_rule", "integer"),
        "rule_high": ("Weekly sets per muscle group a source names for muscle growth, the "
                      "weekly_sets_per_muscle_group_hypertrophy value; shown for context, no flag uses it",
                      "integer"),
        "flag": ("Joined by \"; \": no exercise available (the gym has no candidate in the group in "
                 "int_session_candidates), below weekly minimum (prime_mover_sets under rule_low), "
                 "under 2 sessions (sessions_with_group under the low value of "
                 "sessions_per_week_per_muscle_group), split does not match the schedule or no sourced "
                 "split for this many days (as in mart_plan_session)", "empty, or one or more of those flags"),
    }),
]

# The hand-curated readings file that tools/make_exercise_muscle.py reads. Not a
# database table; its column list is checked against the script's SOURCE_COLUMNS.
EVIDENCE_FILE = "data/reference/sources/exercise_muscle_evidence.csv"
EVIDENCE_GRAIN = ("One row per exercise, muscle and source: what the source reports, never a level. "
                  "tools/make_exercise_muscle.py validates every row and works out the levels of "
                  "fact_exercise_muscle from it; its docstring holds the full rules.")
EVIDENCE_COLUMNS = {
    "exercise_id": ("Exercise the reading is for", "an in-scope dim_exercise.exercise_id"),
    "muscle_id": ("Muscle or named part", "a dim_muscle.muscle_id"),
    "role": ("The muscle's role in the exercise", "prime mover, synergist, stabilizer"),
    "evidence": ("Kind of source", "emg review, emg study, anatomy derivation"),
    "source_id": ("The study, for emg rows", "a ref_source.source_id with a DOI or PubMed Central URL; "
                  "empty on anatomy rows"),
    "pct_mvic": ("Activity as a share of maximal voluntary contraction: the midpoint of a range, or the "
                 "mean of the studies or conditions the finding names", "above 0 and under 150, with "
                 "basis band only"),
    "rank": ("The muscle's place in the source's own ranking, 1 = top", "a whole number from 1, with "
             "basis rank only"),
    "basis": ("What the level is worked out from", "band (pct_mvic), rank, no magnitude (the study shows "
              "the muscle active without a usable number: anatomy numbers), anatomy, twin (anatomy, "
              "capped by twin_of)"),
    "match": ("How the study's task matches the exercise, on emg rows", "gym exercise, lab task, "
              "unassisted version, light steady effort (every cardio machine reading and no other), "
              "unloaded version (a review reading only); empty on anatomy rows"),
    "top_at_heavy_load": ("The source reports the muscle as the top-ranked prime mover of the loaded gym "
                          "exercise (a repetition-maximum load, or 60% of 1RM and above), which sets 3",
                          "yes or empty; only on a gym exercise prime mover whose number alone gives "
                          "less than 3"),
    "muscles_recorded": ("How many muscles the source recorded in the exercise", "a whole number of 2 or "
                         "more, given only with top_at_heavy_load"),
    "twin_of": ("For a muscle the study did not record, the measured muscle of the same exercise whose "
                "level it may not exceed", "a muscle_id with an emg row in the same exercise, with basis "
                "twin only"),
    "finding": ("Our one-line summary of what the source reports", "1 to 24 words on emg rows; empty on "
                "anatomy rows"),
}

con = build_database()
db_columns: dict[str, list[tuple[str, str]]] = {}
for table, column, dtype in con.execute(
    "select table_name, column_name, data_type from information_schema.columns "
    "order by table_name, ordinal_position"
).fetchall():
    db_columns.setdefault(table, []).append((column, dtype))

documented = [t[0] for t in TABLES]
missing = sorted(set(db_columns) - set(documented))
extra = sorted(set(documented) - set(db_columns))
if missing or extra:
    sys.exit(f"tables without a section: {missing}; sections without a table: {extra}")

out = [
    "# Gym Atlas data dictionary",
    "",
    "Written by tools/make_data_dictionary.py from the built database (`python -m gym_atlas.build`); "
    "do not edit by hand. Column names, order, types and row counts come from DuckDB's information_schema "
    "and the tables themselves. Empty means NULL.",
    "",
    "Tables: " + ", ".join(f"[{t}](#{t})" for t in documented) + ".",
    "",
]
for table, layer, sql_file, grain, columns in TABLES:
    names = [c for c, _ in db_columns[table]]
    if names != list(columns):
        sys.exit(f"{table}: database columns {names} differ from documented {list(columns)}")
    n_rows = con.execute(f'select count(*) from "{table}"').fetchone()[0]
    out += [
        f"## {table}",
        "",
        f"Layer: {layer} ({sql_file}). Rows in this build: {n_rows}.",
        "",
        f"Grain: {grain}",
        "",
        "| column | type | meaning | allowed values |",
        "|---|---|---|---|",
    ]
    for column, dtype in db_columns[table]:
        meaning, allowed = columns[column]
        out.append(f"| {column} | {dtype} | {meaning} | {allowed} |")
    out.append("")
con.close()

_spec = importlib.util.spec_from_file_location("make_exercise_muscle", REPO / "tools" / "make_exercise_muscle.py")
_mk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mk)
if list(EVIDENCE_COLUMNS) != _mk.SOURCE_COLUMNS:
    sys.exit(f"{EVIDENCE_FILE}: script columns {_mk.SOURCE_COLUMNS} differ from documented {list(EVIDENCE_COLUMNS)}")
out += [
    "## exercise_muscle_evidence.csv",
    "",
    f"Source file: {EVIDENCE_FILE}, curated by hand and read by tools/make_exercise_muscle.py. "
    "Not loaded into the database.",
    "",
    f"Grain: {EVIDENCE_GRAIN}",
    "",
    "| column | meaning | allowed values |",
    "|---|---|---|",
]
for column, (meaning, allowed) in EVIDENCE_COLUMNS.items():
    out.append(f"| {column} | {meaning} | {allowed} |")
out.append("")

IMAGE_DIR = "data/reference/images/equipment"
n_images = len(list((REPO / IMAGE_DIR).glob("*.svg")))
out += [
    f"## {IMAGE_DIR}",
    "",
    f"Folder of drawings, written by the build scripts in tools/equipment_art/ (style guide: "
    f"tools/equipment_art/style.md). Not loaded into the database. Files in this build: {n_images}.",
    "",
    "Grain: One SVG file per dim_equipment_type row, named <equipment_type_id>.svg, so a table that "
    "carries equipment_type_id (dim_equipment_type, mart_plan_session, the library marts) finds its "
    "drawing by that path rule.",
    "",
    "| item | meaning | allowed values |",
    "|---|---|---|",
    "| file name | The equipment type the drawing shows | <equipment_type_id>.svg, one for every "
    "dim_equipment_type.equipment_type_id and no other file |",
    "| content | Our own drawing of a generic machine of the type, side view, one shared palette | "
    "SVG with a title equal to the type name; no brand, no text, no embedded image or link |",
    "| license | The files are under data/, so DATA_LICENSE covers them | CC BY 4.0 |",
    "",
]

# The public download, written by tools/make_library_download.py. Not database tables;
# the files and columns are checked against it.
TYPE_ID = ("The machine", "a dim_equipment_type.equipment_type_id")
MAIN_MUSCLES = ("Main muscles: the prime movers of the machine's in-scope exercises, by the rule in "
                "docs/how-it-works.md (The download)",
                "dim_muscle.muscle_id values separated by \";\"; empty for a support, such as a flat bench, and "
                "for a machine with no in-scope exercise")
DOWNLOAD_DOC = {
    "gym-equipment.csv": ("One row per equipment type.", {
        "equipment_type_id": TYPE_ID,
        "equipment_name": ("Its plain name", "a dim_equipment_type.name"),
        "category": ("How it is loaded or used", "a dim_equipment_type.category"),
        "description": ("What it is, in one sentence", ""),
        "muscle_id": MAIN_MUSCLES,
        "other_muscle_id": ("The other muscles those exercises work", "dim_muscle.muscle_id values separated by "
                            "\";\", none of them in muscle_id"),
        "exercise_count": ("In-scope exercises with the machine as primary or alternative equipment", "0 or more"),
        "other_names": ("Every alias of the machine except its own name", "names separated by \";\""),
    }),
    "gym-equipment-names.csv": ("One row per ref_equipment_alias row, the machine's own name included.", {
        "name": ("A name gyms, brands or placards use", "unique"),
        "equipment_type_id": TYPE_ID,
        "equipment_name": ("Its plain name", "a dim_equipment_type.name"),
        "category": ("How it is loaded or used", "a dim_equipment_type.category"),
        "muscle_id": ("Main muscles, as in gym-equipment.csv", "as in gym-equipment.csv"),
    }),
    "muscles.csv": ("One row per dim_muscle row.", {
        "muscle_id": ("Muscle key", "unique; a dim_muscle.muscle_id"),
        "common_name": ("Name used in gyms", ""),
        "name": ("Anatomical name", ""),
        "muscle_group": ("Muscle group", "a dim_muscle_group.name"),
        "layer": ("Where the muscle lies", "surface, deep"),
    }),
    "my-gym-template.csv": ("One row per piece of equipment, to fill in; it comes with three example rows.", {
        "equipment": ("The name as your gym writes it", ""),
    }),
}

_spec = importlib.util.spec_from_file_location("make_library_download", REPO / "tools" / "make_library_download.py")
_dl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_dl)
con = build_database()
tables = _dl.library_tables(con)
con.close()
if {f: rows[0] for f, rows in tables.items()} != {f: list(columns) for f, (_, columns) in DOWNLOAD_DOC.items()}:
    sys.exit("download: the files or columns tools/make_library_download.py writes differ from DOWNLOAD_DOC")


def column_table(columns):
    return ["| column | meaning | allowed values |", "|---|---|---|"] + [
        f"| {column} | {meaning} | {allowed} |" for column, (meaning, allowed) in columns.items()] + [""]


out += [
    "## download/gym-atlas-library",
    "",
    "The four files of the public download, written by tools/make_library_download.py. "
    "download/gym-atlas-library.zip holds the same files. Not loaded into the database.",
    "",
]
for file_name, (grain, columns) in DOWNLOAD_DOC.items():
    out += [f"### {file_name}", "", f"Rows in this build: {len(tables[file_name]) - 1}.", "", f"Grain: {grain}", "",
            *column_table(columns)]

(root / "docs" / "data_dictionary.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
