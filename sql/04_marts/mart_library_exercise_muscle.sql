-- mart_library_exercise_muscle: one row per fact_exercise_muscle row (an
-- in-scope exercise and a muscle it works), with the exercise, its equipment
-- and the muscle's place on the body map joined on. It does not fan out over
-- bridge_exercise_equipment: it carries the primary equipment type, and the
-- alternatives and also-needed types as one '; '-separated list each, so the
-- row count equals fact_exercise_muscle. map_muscle_id is the surface muscle a
-- body map lights for the row: the muscle itself, or for a deep muscle the
-- surface muscle over it (shown_as_muscle_id).
create or replace table mart_library_exercise_muscle as
with primary_type as (
    select exercise_id, equipment_type_id
    from bridge_exercise_equipment
    where requirement = 'primary'
),
alternatives as (
    select
        exercise_id,
        count(*) as alternative_count,
        string_agg(equipment_type_id, '; ' order by equipment_type_id) as alternative_equipment_type_ids
    from bridge_exercise_equipment
    where requirement = 'alternative'
    group by exercise_id
),
also_needed as (
    select
        exercise_id,
        string_agg(equipment_type_id, '; ' order by equipment_type_id) as also_needed_equipment_type_ids
    from bridge_exercise_equipment
    where requirement = 'also needed'
    group by exercise_id
)
select
    f.exercise_id,
    e.name as exercise_name,
    e.movement_id,
    e.laterality,
    e.tier,
    p.equipment_type_id as primary_equipment_type_id,
    t.name as primary_equipment_type_name,
    t.category,
    coalesce(a.alternative_count, 0)::integer as alternative_count,
    a.alternative_equipment_type_ids,
    n.also_needed_equipment_type_ids,
    f.muscle_id,
    m.name as muscle_name,
    m.common_name,
    m.muscle_group_id,
    g.name as muscle_group_name,
    g.region,
    m.layer,
    m.part_of_muscle_id,
    m.shown_as_muscle_id,
    coalesce(m.shown_as_muscle_id, m.muscle_id) as map_muscle_id,
    m.view,
    f.role,
    f.involvement,
    f.evidence,
    f.source_id
from fact_exercise_muscle f
join dim_exercise e on e.exercise_id = f.exercise_id
join primary_type p on p.exercise_id = f.exercise_id
join dim_equipment_type t on t.equipment_type_id = p.equipment_type_id
left join alternatives a on a.exercise_id = f.exercise_id
left join also_needed n on n.exercise_id = f.exercise_id
join dim_muscle m on m.muscle_id = f.muscle_id
join dim_muscle_group g on g.muscle_group_id = m.muscle_group_id
order by f.exercise_id, f.muscle_id;
