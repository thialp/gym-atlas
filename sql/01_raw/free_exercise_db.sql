-- raw_free_exercise_db: free-exercise-db dist/exercises.json as loaded, one row
-- per exercise, pinned commit (see gym_atlas/fetch.py and the file's SOURCE.md).
-- Columns are declared so an upstream shape change fails the build loudly.
create or replace table raw_free_exercise_db as
select *
from read_json(
    '__REPO_ROOT__/data/raw/free_exercise_db/exercises.json',
    format = 'array',
    columns = {
        'id': 'varchar',
        'name': 'varchar',
        'force': 'varchar',
        'level': 'varchar',
        'mechanic': 'varchar',
        'equipment': 'varchar',
        'primaryMuscles': 'varchar[]',
        'secondaryMuscles': 'varchar[]',
        'instructions': 'varchar[]',
        'category': 'varchar',
        'images': 'varchar[]'
    }
);
