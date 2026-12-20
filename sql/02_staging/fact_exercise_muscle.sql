-- fact_exercise_muscle: one row per in-scope exercise and muscle it works.
-- Written by tools/make_exercise_muscle.py from the curated readings in
-- data/reference/sources/exercise_muscle_evidence.csv. role is the muscle's
-- role in the exercise, involvement is 1 (low), 2 (moderate) or 3 (high),
-- evidence says what kind of source set the row, source_id is that source.
create or replace table fact_exercise_muscle as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/fact_exercise_muscle.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'exercise_id': 'varchar',
        'muscle_id': 'varchar',
        'role': 'varchar',
        'involvement': 'integer',
        'evidence': 'varchar',
        'source_id': 'varchar'
    }
);
