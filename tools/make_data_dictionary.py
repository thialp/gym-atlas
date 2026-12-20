"""Write docs/data_dictionary.md from the built database.

Grain, column meanings and allowed values are authored in TABLES below; the
column names, their order, their types and the row counts are read from the
built DuckDB (information_schema), never typed by hand. The script fails when a
table or column in the database has no entry here, or an entry here has no
table or column in the database, so the dictionary cannot drift from the build.

    python tools/make_data_dictionary.py            (writes into the repo)
    python tools/make_data_dictionary.py <root>     (writes under another root)
"""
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
        "license": ("License or terms, as the source states them", "never empty"),
        "accessed_on": ("Day the source and its terms were read", "required except for the same three sources as url"),
        "use": ("How Gym Atlas uses it", "copied, facts cited, studied only (studied-only sources supply no rows)"),
    }),
    ("dim_muscle_group", "staging", "sql/02_staging/dim_muscle.sql",
     "One row per gym-facing muscle group.", {
        "muscle_group_id": ("Muscle group key", "unique; starts with grp_"),
        "name": ("Plain name of the group (chest, back thigh)", ""),
        "region": ("Body region", "upper body, lower body, core"),
        "display_order": ("Order in lists and legends", "integer"),
        "color": ("Display color for the hex body map", "empty until the palette is chosen"),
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
     "One row per generic, functional equipment type (not a brand model).", {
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
    ("mart_match_report", "mart", "sql/04_marts/mart_match_report.sql",
     "One row per gym and match method; exported to marts/mart_match_report.csv.", {
        "gym_id": ("Gym key", "an input_gym.gym_id"),
        "match_method": ("How the names were matched", "exact alias, fuzzy, unmatched"),
        "rows": ("Distinct equipment names with this method", "integer"),
        "quantity": ("Units behind those names", "integer"),
        "share_of_rows": ("Share of the gym's names with this method", "0 to 1; sums to 1 per gym"),
    }),
]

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

(root / "docs" / "data_dictionary.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
