-- stg_free_exercise_db: one row per free-exercise-db exercise. fedb_id is the
-- dataset's own id. Images and instructions are not carried. Empty muscle
-- arrays stay as empty lists; JSON nulls stay NULL.
create or replace table stg_free_exercise_db as
select
    id               as fedb_id,
    name,
    category,
    equipment,
    force,
    mechanic,
    level,
    primaryMuscles   as primary_muscles,
    secondaryMuscles as secondary_muscles,
    'src_free_exercise_db' as source_id
from raw_free_exercise_db;
