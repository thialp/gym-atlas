-- int_gym_exercise_available rules, worked out again here with not exists
-- instead of the model's joins. A type is at a gym when one of the gym's
-- equipment names matched it and that name has a quantity above 0.
--   1. the exercise is not in scope (or not in dim_exercise)
--   2. primary_equipment_type_id is not the exercise's primary type
--   3. the gym has neither the primary type nor an alternative type
--   4. an also-needed type is at the gym neither itself nor as a substitute
--   5. used_equipment_type_ids is not the sorted list of the primary and
--      alternative types at the gym, plus each also-needed type (or, when it
--      is missing, its substitutes at the gym)
--   6. via is not primary or alternative (primary when the primary type is at
--      the gym), followed by " and substitute" when a substitute filled an
--      also-needed type
--   7. a gym and in-scope exercise that the equipment allows has no row
--   8. the same gym and exercise twice (every copy)
with
at_gym as (
    select distinct m.gym_id, m.equipment_type_id
    from int_gym_equipment_match m
    where m.equipment_type_id is not null
      and exists (select 1 from input_gym_equipment e
                  where e.gym_id = m.gym_id and e.raw_name = m.raw_name and e.quantity > 0)
),
pairs as (
    select g.gym_id, x.exercise_id
    from (select distinct gym_id from at_gym) g
    cross join (select exercise_id from dim_exercise where in_scope) x
),
allowed as (
    select p.gym_id, p.exercise_id
    from pairs p
    where exists (select 1 from bridge_exercise_equipment b
                  join at_gym t on t.gym_id = p.gym_id and t.equipment_type_id = b.equipment_type_id
                  where b.exercise_id = p.exercise_id and b.requirement in ('primary', 'alternative'))
      and not exists (
          select 1 from bridge_exercise_equipment n
          where n.exercise_id = p.exercise_id and n.requirement = 'also needed'
            and not exists (select 1 from at_gym t
                            where t.gym_id = p.gym_id and t.equipment_type_id = n.equipment_type_id)
            and not exists (select 1 from ref_equipment_substitute s
                            join at_gym t on t.gym_id = p.gym_id
                                         and t.equipment_type_id = s.substitute_type_id
                            where s.equipment_type_id = n.equipment_type_id))
),
expected_used as (
    select a.gym_id, a.exercise_id, b.equipment_type_id, false as is_substitute
    from allowed a
    join bridge_exercise_equipment b on b.exercise_id = a.exercise_id
    where b.requirement in ('primary', 'alternative', 'also needed')
      and exists (select 1 from at_gym t
                  where t.gym_id = a.gym_id and t.equipment_type_id = b.equipment_type_id)
    union
    select a.gym_id, a.exercise_id, s.substitute_type_id, true
    from allowed a
    join bridge_exercise_equipment n on n.exercise_id = a.exercise_id and n.requirement = 'also needed'
    join ref_equipment_substitute s on s.equipment_type_id = n.equipment_type_id
    where not exists (select 1 from at_gym t
                      where t.gym_id = a.gym_id and t.equipment_type_id = n.equipment_type_id)
      and exists (select 1 from at_gym t
                  where t.gym_id = a.gym_id and t.equipment_type_id = s.substitute_type_id)
),
expected as (
    select a.gym_id, a.exercise_id,
        (select string_agg(distinct u.equipment_type_id, '; ' order by u.equipment_type_id)
         from expected_used u where u.gym_id = a.gym_id and u.exercise_id = a.exercise_id) as used_ids,
        case when exists (select 1 from bridge_exercise_equipment b
                          join at_gym t on t.gym_id = a.gym_id and t.equipment_type_id = b.equipment_type_id
                          where b.exercise_id = a.exercise_id and b.requirement = 'primary')
             then 'primary' else 'alternative' end
        || case when exists (select 1 from expected_used u
                             where u.gym_id = a.gym_id and u.exercise_id = a.exercise_id and u.is_substitute)
                then ' and substitute' else '' end as via
    from allowed a
),
in_scope_rows as (
    select r.* from int_gym_exercise_available r
    where exists (select 1 from dim_exercise e where e.exercise_id = r.exercise_id and e.in_scope)
)
select gym_id, exercise_id, 'exercise not in scope' as problem
from int_gym_exercise_available r
where not exists (select 1 from dim_exercise e where e.exercise_id = r.exercise_id and e.in_scope)
union all
select r.gym_id, r.exercise_id, 'primary_equipment_type_id is not the primary type'
from in_scope_rows r
where not exists (select 1 from bridge_exercise_equipment b
                  where b.exercise_id = r.exercise_id and b.requirement = 'primary'
                    and b.equipment_type_id = r.primary_equipment_type_id)
union all
select r.gym_id, r.exercise_id, 'no primary or alternative type at the gym'
from in_scope_rows r
where not exists (select 1 from bridge_exercise_equipment b
                  join at_gym t on t.gym_id = r.gym_id and t.equipment_type_id = b.equipment_type_id
                  where b.exercise_id = r.exercise_id and b.requirement in ('primary', 'alternative'))
union all
select r.gym_id, r.exercise_id, 'an also-needed type and its substitutes are missing'
from in_scope_rows r
where exists (
    select 1 from bridge_exercise_equipment n
    where n.exercise_id = r.exercise_id and n.requirement = 'also needed'
      and not exists (select 1 from at_gym t
                      where t.gym_id = r.gym_id and t.equipment_type_id = n.equipment_type_id)
      and not exists (select 1 from ref_equipment_substitute s
                      join at_gym t on t.gym_id = r.gym_id and t.equipment_type_id = s.substitute_type_id
                      where s.equipment_type_id = n.equipment_type_id))
union all
select r.gym_id, r.exercise_id, 'used_equipment_type_ids differ'
from in_scope_rows r
join expected x on x.gym_id = r.gym_id and x.exercise_id = r.exercise_id
where r.used_equipment_type_ids is distinct from x.used_ids
union all
select r.gym_id, r.exercise_id, 'via differs'
from in_scope_rows r
join expected x on x.gym_id = r.gym_id and x.exercise_id = r.exercise_id
where r.via is distinct from x.via
union all
select a.gym_id, a.exercise_id, 'allowed exercise has no row'
from allowed a
where not exists (select 1 from int_gym_exercise_available r
                  where r.gym_id = a.gym_id and r.exercise_id = a.exercise_id)
union all
select r.gym_id, r.exercise_id, 'gym and exercise twice'
from int_gym_exercise_available r
where (r.gym_id, r.exercise_id) in (
    select (gym_id, exercise_id) from int_gym_exercise_available group by all having count(*) > 1)
