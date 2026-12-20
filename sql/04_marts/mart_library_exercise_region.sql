-- mart_library_exercise_region: one row per exercise, body map view and drawn
-- region it lights, from fact_exercise_muscle joined to int_muscle_region. Two
-- fact rows that land on one region (a deep muscle shown as a surface one, or
-- a parent beside a part in another view) give one row: level is the highest
-- involvement of the contributing rows, role the strongest of their roles
-- (prime mover, then synergist, then stabilizer), and contributing_muscle_ids
-- the contributing muscles, sorted and joined by "; ".
create or replace table mart_library_exercise_region as
with lit as (
    select
        f.exercise_id,
        r.view,
        r.region_muscle_id,
        max(f.involvement) as level,
        min(case f.role when 'prime mover' then 1 when 'synergist' then 2 else 3 end) as role_rank,
        string_agg(distinct f.muscle_id, '; ' order by f.muscle_id) as contributing_muscle_ids,
        count(distinct f.muscle_id) as contributing_count
    from fact_exercise_muscle f
    join int_muscle_region r on r.muscle_id = f.muscle_id
    group by f.exercise_id, r.view, r.region_muscle_id
)
select
    l.exercise_id,
    e.name as exercise_name,
    l.view,
    l.region_muscle_id,
    m.name as region_name,
    m.muscle_group_id,
    l.level,
    case l.role_rank when 1 then 'prime mover' when 2 then 'synergist' else 'stabilizer' end as role,
    l.contributing_muscle_ids,
    l.contributing_count::integer as contributing_count
from lit l
join dim_exercise e on e.exercise_id = l.exercise_id
join dim_muscle m on m.muscle_id = l.region_muscle_id
order by l.exercise_id, l.view, l.region_muscle_id;
