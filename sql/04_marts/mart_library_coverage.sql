-- mart_library_coverage: how much of the library each equipment type, muscle
-- and source holds, one row per subject and measure (long form, for Tableau).
-- Every equipment type, every muscle (surface and deep) and every source is
-- listed with each of its measures, zero included, so a gap shows as a 0 row.
--   equipment type: exercises done on it (it is the primary type or an
--     alternative), exercises it is also needed for (bridge requirement
--     'also needed', the bench for dumbbell work)
--   muscle: exercises where it is prime mover, synergist, stabilizer
--     (fact_exercise_muscle; a deep muscle is counted under its own id)
--   source: exercise-muscle rows (fact_exercise_muscle), other reference rows
--     (every other reference table that has a source_id)
create or replace table mart_library_coverage as
with equipment_measures as (
    select 'exercises done on it' as measure, 1 as measure_order, ['primary', 'alternative'] as requirements
    union all
    select 'exercises it is also needed for', 2, ['also needed']
),
equipment as (
    select
        'equipment type' as subject,
        1 as subject_order,
        t.equipment_type_id as subject_id,
        t.name as subject_name,
        q.measure,
        q.measure_order,
        (select count(distinct b.exercise_id)
         from bridge_exercise_equipment b
         where b.equipment_type_id = t.equipment_type_id
           and list_contains(q.requirements, b.requirement)) as value
    from dim_equipment_type t
    cross join equipment_measures q
),
muscle_measures as (
    select 'prime mover' as role, 1 as measure_order
    union all select 'synergist', 2
    union all select 'stabilizer', 3
),
muscle as (
    select
        'muscle' as subject,
        2 as subject_order,
        m.muscle_id as subject_id,
        m.name as subject_name,
        'exercises as ' || q.role as measure,
        q.measure_order,
        (select count(*)
         from fact_exercise_muscle f
         where f.muscle_id = m.muscle_id and f.role = q.role) as value
    from dim_muscle m
    cross join muscle_measures q
),
reference_rows as (
    select source_id from dim_muscle
    union all select source_id from dim_movement
    union all select source_id from bridge_movement_muscle
    union all select source_id from dim_equipment_type
    union all select source_id from ref_equipment_alias
    union all select source_id from ref_equipment_model
    union all select source_id from ref_equipment_ambiguous
    union all select source_id from ref_equipment_substitute
    union all select source_id from ref_match_contrast
    union all select source_id from dim_exercise
    union all select source_id from ref_exercise_variant
    union all select source_id from ref_cardio_met
    union all select source_id from ref_program_rule
    union all select source_id from dim_split_template
    union all select source_id from stg_free_exercise_db
),
source as (
    select
        'source' as subject,
        3 as subject_order,
        s.source_id as subject_id,
        s.title as subject_name,
        'exercise-muscle rows' as measure,
        1 as measure_order,
        (select count(*) from fact_exercise_muscle f where f.source_id = s.source_id) as value
    from ref_source s
    union all
    select
        'source', 3, s.source_id, s.title, 'other reference rows', 2,
        (select count(*) from reference_rows r where r.source_id = s.source_id)
    from ref_source s
)
select subject, subject_id, subject_name, measure, value::integer as value
from (
    select * from equipment
    union all select * from muscle
    union all select * from source
)
order by subject_order, subject_id, measure_order;
