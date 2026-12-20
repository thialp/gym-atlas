-- dim_exercise: one row per exercise considered for the library, in scope or
-- not. Written by tools/make_exercises.py. An in-scope row is a free-exercise-db
-- entry or a manufacturer product name; out-of-scope rows carry only name, tier,
-- fedb_id and the scope reason.
create or replace table dim_exercise as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/dim_exercise.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'exercise_id': 'varchar',
        'name': 'varchar',
        'movement_id': 'varchar',
        'laterality': 'varchar',
        'start_position': 'varchar',
        'end_position': 'varchar',
        'tier': 'varchar',
        'in_scope': 'boolean',
        'scope_reason': 'varchar',
        'fedb_id': 'varchar',
        'source_id': 'varchar'
    }
);

-- bridge_exercise_equipment: one row per in-scope exercise and equipment type
-- it uses. requirement: primary (exactly one per exercise), alternative (another
-- type that performs the same exercise), also needed (a second item the exercise
-- needs, such as the bench for dumbbell work), optional.
create or replace table bridge_exercise_equipment as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/bridge_exercise_equipment.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'exercise_id': 'varchar',
        'equipment_type_id': 'varchar',
        'requirement': 'varchar'
    }
);

-- ref_exercise_variant: one row per free-exercise-db entry merged into another
-- exercise as a variant (a grip, attachment, seat or one-arm version), under its
-- free-exercise-db name, so a person typing the variant finds the base exercise.
create or replace table ref_exercise_variant as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/ref_exercise_variant.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'variant_name': 'varchar',
        'fedb_id': 'varchar',
        'exercise_id': 'varchar',
        'source_id': 'varchar'
    }
);
