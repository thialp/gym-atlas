-- int_gym_exercise_available: one row per gym and in-scope exercise that the
-- gym's equipment allows.
--   A type is at a gym when one of the gym's equipment names matched it
--   (int_gym_equipment_match) and that name has a quantity above 0.
--   An exercise is available when its primary type or one of its alternative
--   types is at the gym, and every also-needed type is at the gym itself or
--   through one of its substitutes (ref_equipment_substitute: an adjustable
--   bench for a flat bench).
--   used_equipment_type_ids: the primary and alternative types at the gym,
--   plus each also-needed type, or its substitutes at the gym when the type
--   itself is missing; sorted, joined by "; ".
--   via: primary when the primary type is at the gym, else alternative;
--   " and substitute" is added when a substitute filled an also-needed type.
-- Core SQL only (no lambdas); rows sorted by gym_id, exercise_id.
create or replace table int_gym_exercise_available as
with
at_gym as (
    select distinct m.gym_id, m.equipment_type_id
    from int_gym_equipment_match m
    join input_gym_equipment e on e.gym_id = m.gym_id and e.raw_name = m.raw_name
    where m.equipment_type_id is not null and e.quantity > 0
),
in_scope as (
    select exercise_id from dim_exercise where in_scope
),
main_used as (
    -- primary and alternative types of each exercise that are at the gym
    select g.gym_id, b.exercise_id, b.equipment_type_id, b.requirement
    from bridge_exercise_equipment b
    join in_scope using (exercise_id)
    join at_gym g on g.equipment_type_id = b.equipment_type_id
    where b.requirement in ('primary', 'alternative')
),
main as (
    select gym_id, exercise_id, bool_or(requirement = 'primary') as has_primary
    from main_used
    group by gym_id, exercise_id
),
needed as (
    select b.exercise_id, b.equipment_type_id as needed_type_id
    from bridge_exercise_equipment b
    join in_scope using (exercise_id)
    where b.requirement = 'also needed'
),
needed_options as (
    -- each also-needed type and the types that can fill it: itself, then its substitutes
    select exercise_id, needed_type_id, needed_type_id as option_type_id, false as is_substitute
    from needed
    union all
    select n.exercise_id, n.needed_type_id, s.substitute_type_id, true
    from needed n
    join ref_equipment_substitute s on s.equipment_type_id = n.needed_type_id
),
needed_at_gym as (
    select g.gym_id, o.exercise_id, o.needed_type_id, o.option_type_id, o.is_substitute
    from needed_options o
    join at_gym g on g.equipment_type_id = o.option_type_id
),
needed_status as (
    -- one row per gym, exercise and also-needed type that is filled; direct when the type itself is there
    select gym_id, exercise_id, needed_type_id, bool_or(not is_substitute) as direct
    from needed_at_gym
    group by gym_id, exercise_id, needed_type_id
),
unmet as (
    select m.gym_id, m.exercise_id
    from main m
    join needed n using (exercise_id)
    anti join needed_status s
      on s.gym_id = m.gym_id and s.exercise_id = m.exercise_id and s.needed_type_id = n.needed_type_id
),
available as (
    select gym_id, exercise_id, has_primary
    from main
    anti join unmet using (gym_id, exercise_id)
),
used as (
    select gym_id, exercise_id, equipment_type_id from main_used
    union
    select f.gym_id, f.exercise_id, f.option_type_id
    from needed_at_gym f
    join needed_status s using (gym_id, exercise_id, needed_type_id)
    where f.is_substitute = not s.direct
),
used_list as (
    select gym_id, exercise_id,
           string_agg(equipment_type_id, '; ' order by equipment_type_id) as used_equipment_type_ids
    from used
    group by gym_id, exercise_id
),
substituted as (
    select distinct gym_id, exercise_id from needed_status where not direct
)
select
    a.gym_id,
    a.exercise_id,
    p.equipment_type_id as primary_equipment_type_id,
    u.used_equipment_type_ids,
    case when a.has_primary then 'primary' else 'alternative' end
        || case when s.exercise_id is not null then ' and substitute' else '' end as via
from available a
join bridge_exercise_equipment p on p.exercise_id = a.exercise_id and p.requirement = 'primary'
join used_list u on u.gym_id = a.gym_id and u.exercise_id = a.exercise_id
left join substituted s on s.gym_id = a.gym_id and s.exercise_id = a.exercise_id
order by a.gym_id, a.exercise_id;
