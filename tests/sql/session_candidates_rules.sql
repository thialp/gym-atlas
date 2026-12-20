-- int_session_candidates rules, worked out here with exists and not exists
-- instead of the model's joins and window functions. A type is at a gym when
-- one of the gym's equipment names matched it and that name has a quantity
-- above 0.
--   1. a strength row whose exercise is not in int_gym_exercise_available for
--      the gym, or is a cardio exercise
--   2. an available exercise outside the cardio tier has no strength row in
--      a muscle group that holds one of its top prime movers (the prime
--      movers with its highest involvement), unless one of its top prime
--      movers is in the front thigh group and is not the quadriceps or one of
--      its heads
--   3. top_muscle_id is not a prime mover of the exercise in the row's group,
--      involvement is not its level, another prime mover of the exercise has
--      a higher level, or one in the row's group has the same level and a
--      lower muscle_id
--   4. equipment_type_id is not a primary or alternative type of the exercise
--      at the gym, or the primary type is at the gym and another type is used
--   5. a strength row comes before a row of its gym and group that sorts ahead
--      of it: guided first; in a major group, prime_mover_groups of 2 or more
--      and tied_groups of 1 first; then equipment_rank, involvement from high to low,
--      also_needed_types, exercise_id
--   6. candidate_rank is used twice within the gym, kind and group or cardio
--      family (every copy), or candidates is not the number of those rows
--   7. a cardio row whose type is not a cardio type at the gym
--   8. a cardio type at the gym has no cardio row
--   9. kind is not strength or cardio
--  10. a row of an exercise with a top prime mover in the front thigh group
--      that is not the quadriceps or one of its heads
--  11. group_tier and group_position are not the fixed plan order: major
--      chest 1, upper back 2, shoulders 3, front thigh 4, back thigh 5,
--      glutes 6, core 7; minor biceps and front arm 8, triceps 9, lower back
--      10, calves 11, inner thigh 12, forearms 13
--  12. prime_mover_groups is not the number of muscle groups with a prime
--      mover of the exercise, or guided is not the type's guided value
--  13. rotation_pool is not the guided rows of the gym and group when there
--      are two or more, else all its rows
--  15. the same gym, exercise and group twice; tied_groups is not the number
--      of the exercise's rows at the gym; tie_day is outside 1 to tied_groups;
--      or two rows of one exercise at a gym share a tie_day (so the exercise
--      could be in a day twice)
--  14. cardio_family is not the family of the type, family_position is not
--      its order among the gym's families (treadmill, elliptical, bike,
--      rower, climber, ski erg, other), or families is not their number
with
at_gym as (
    select distinct m.gym_id, m.equipment_type_id
    from int_gym_equipment_match m
    where m.equipment_type_id is not null
      and exists (select 1 from input_gym_equipment e
                  where e.gym_id = m.gym_id and e.raw_name = m.raw_name and e.quantity > 0)
),
strength as (
    select * from int_session_candidates where kind = 'strength'
),
cardio as (
    select * from int_session_candidates where kind = 'cardio'
),
plan_order (muscle_group_id, group_tier, group_position) as (
    values ('grp_chest', 'major', 1), ('grp_upper_back', 'major', 2), ('grp_shoulders', 'major', 3),
           ('grp_front_thigh', 'major', 4), ('grp_back_thigh', 'major', 5), ('grp_glutes', 'major', 6),
           ('grp_core', 'major', 7), ('grp_biceps_front_arm', 'minor', 8), ('grp_triceps', 'minor', 9),
           ('grp_lower_back', 'minor', 10), ('grp_calves', 'minor', 11),
           ('grp_inner_thigh', 'minor', 12), ('grp_forearms', 'minor', 13)
),
family (equipment_type_id, cardio_family, family_order) as (
    values ('eqt_treadmill', 'treadmill', 1), ('eqt_treadmill_curved', 'treadmill', 1),
           ('eqt_elliptical', 'elliptical', 2),
           ('eqt_bike_upright', 'bike', 3), ('eqt_bike_recumbent', 'bike', 3),
           ('eqt_bike_indoor_cycle', 'bike', 3), ('eqt_bike_air', 'bike', 3),
           ('eqt_rower', 'rower', 4),
           ('eqt_stair_climber', 'climber', 5), ('eqt_vertical_climber', 'climber', 5),
           ('eqt_ski_erg', 'ski erg', 6)
),
cardio_family as (
    select c.gym_id, c.equipment_type_id, c.cardio_family, c.family_position, c.families,
           coalesce(f.cardio_family, 'other') as want_family,
           coalesce(f.family_order, 7) as family_order
    from cardio c
    left join family f on f.equipment_type_id = c.equipment_type_id
),
top_level as (
    -- each exercise's prime mover rows at its highest prime mover level
    select f.exercise_id, f.muscle_id, f.involvement, m.muscle_group_id, m.part_of_muscle_id
    from fact_exercise_muscle f
    join dim_muscle m on m.muscle_id = f.muscle_id
    where f.role = 'prime mover'
      and not exists (select 1 from fact_exercise_muscle x
                      where x.exercise_id = f.exercise_id and x.role = 'prime mover'
                        and x.involvement > f.involvement)
),
not_quad_led as (
    -- exercises with a top prime mover in the front thigh group that is not a quadriceps head
    select distinct exercise_id
    from top_level
    where muscle_group_id = 'grp_front_thigh'
      and muscle_id <> 'mus_quadriceps_femoris'
      and part_of_muscle_id is distinct from 'mus_quadriceps_femoris'
)
select c.gym_id, c.exercise_id as subject, 'exercise is not available at the gym' as problem
from strength c
where not exists (select 1 from int_gym_exercise_available a
                  where a.gym_id = c.gym_id and a.exercise_id = c.exercise_id)
   or exists (select 1 from dim_exercise e where e.exercise_id = c.exercise_id and e.tier = 'cardio')
union all
select distinct a.gym_id, a.exercise_id, 'available exercise has no row in a group of its top prime movers'
from int_gym_exercise_available a
join top_level t on t.exercise_id = a.exercise_id
where exists (select 1 from dim_exercise e where e.exercise_id = a.exercise_id and e.tier <> 'cardio')
  and not exists (select 1 from not_quad_led n where n.exercise_id = a.exercise_id)
  and not exists (select 1 from strength c
                  where c.gym_id = a.gym_id and c.exercise_id = a.exercise_id
                    and c.muscle_group_id = t.muscle_group_id)
union all
select c.gym_id, c.exercise_id, 'top prime mover or its group is wrong'
from strength c
where not exists (select 1 from top_level t
                  where t.exercise_id = c.exercise_id and t.muscle_id = c.top_muscle_id
                    and t.muscle_group_id = c.muscle_group_id and t.involvement = c.involvement)
   or exists (select 1 from top_level t
              where t.exercise_id = c.exercise_id and t.muscle_group_id = c.muscle_group_id
                and t.muscle_id < c.top_muscle_id)
union all
select c.gym_id, c.exercise_id, 'equipment type is not the one the gym does the exercise on'
from strength c
where not exists (select 1 from bridge_exercise_equipment b
                  join at_gym g on g.equipment_type_id = b.equipment_type_id
                  where g.gym_id = c.gym_id and b.exercise_id = c.exercise_id
                    and b.equipment_type_id = c.equipment_type_id
                    and b.requirement in ('primary', 'alternative'))
   or exists (select 1 from bridge_exercise_equipment b
              join at_gym g on g.equipment_type_id = b.equipment_type_id
              where g.gym_id = c.gym_id and b.exercise_id = c.exercise_id
                and b.requirement = 'primary' and b.equipment_type_id <> c.equipment_type_id)
union all
select c.gym_id, c.exercise_id, 'rank is out of order'
from strength c
where exists (select 1 from strength x
              where x.gym_id = c.gym_id and x.muscle_group_id = c.muscle_group_id
                and x.candidate_rank > c.candidate_rank
                and row(not x.guided, not (x.group_tier = 'major' and x.prime_mover_groups >= 2
                                           and x.tied_groups = 1),
                        x.equipment_rank, -x.involvement, x.also_needed_types, x.exercise_id)
                  < row(not c.guided, not (c.group_tier = 'major' and c.prime_mover_groups >= 2
                                           and c.tied_groups = 1),
                        c.equipment_rank, -c.involvement, c.also_needed_types, c.exercise_id))
union all
select c.gym_id, coalesce(c.exercise_id, c.equipment_type_id), 'rank used twice or candidates is wrong'
from int_session_candidates c
where (select count(*) from int_session_candidates x
       where x.gym_id = c.gym_id and x.kind = c.kind
         and x.muscle_group_id is not distinct from c.muscle_group_id
         and x.cardio_family is not distinct from c.cardio_family
         and x.candidate_rank = c.candidate_rank) > 1
   or c.candidates <> (select count(*) from int_session_candidates x
                       where x.gym_id = c.gym_id and x.kind = c.kind
                         and x.muscle_group_id is not distinct from c.muscle_group_id
                         and x.cardio_family is not distinct from c.cardio_family)
union all
select c.gym_id, c.equipment_type_id, 'cardio type is not a cardio type at the gym'
from cardio c
where not exists (select 1 from at_gym g
                  join dim_equipment_type q on q.equipment_type_id = g.equipment_type_id
                  where g.gym_id = c.gym_id and g.equipment_type_id = c.equipment_type_id
                    and q.category = 'cardio')
union all
select g.gym_id, g.equipment_type_id, 'cardio type at the gym has no row'
from at_gym g
where exists (select 1 from dim_equipment_type q
              where q.equipment_type_id = g.equipment_type_id and q.category = 'cardio')
  and not exists (select 1 from cardio c
                  where c.gym_id = g.gym_id and c.equipment_type_id = g.equipment_type_id)
union all
select c.gym_id, coalesce(c.exercise_id, c.equipment_type_id), 'kind is not strength or cardio'
from int_session_candidates c
where c.kind is null or c.kind not in ('strength', 'cardio')
union all
select c.gym_id, c.exercise_id, 'exercise has a top prime mover in the front thigh that is not the quadriceps'
from strength c
where exists (select 1 from not_quad_led n where n.exercise_id = c.exercise_id)
union all
select c.gym_id, c.exercise_id, 'group tier or position is not the plan order'
from strength c
where not exists (select 1 from plan_order p
                  where p.muscle_group_id = c.muscle_group_id and p.group_tier = c.group_tier
                    and p.group_position = c.group_position)
union all
select c.gym_id, c.exercise_id, 'prime_mover_groups or guided is wrong'
from strength c
where c.prime_mover_groups is distinct from (
          select count(distinct m.muscle_group_id) from fact_exercise_muscle f
          join dim_muscle m on m.muscle_id = f.muscle_id
          where f.exercise_id = c.exercise_id and f.role = 'prime mover')
   or not exists (select 1 from dim_equipment_type q
                  where q.equipment_type_id = c.equipment_type_id and q.guided = c.guided)
union all
select c.gym_id, c.exercise_id, 'rotation_pool is wrong'
from strength c
where c.rotation_pool is distinct from (
          select case when count(*) filter (x.guided) >= 2 then count(*) filter (x.guided)
                      else count(*) end
          from strength x
          where x.gym_id = c.gym_id and x.muscle_group_id = c.muscle_group_id)
union all
select c.gym_id, c.equipment_type_id, 'cardio family, its position or the family count is wrong'
from cardio_family c
where c.cardio_family is distinct from c.want_family
   or c.family_position is distinct from (
          select count(distinct x.family_order) from cardio_family x
          where x.gym_id = c.gym_id and x.family_order <= c.family_order)
   or c.families is distinct from (
          select count(distinct x.family_order) from cardio_family x where x.gym_id = c.gym_id)
union all
select c.gym_id, c.exercise_id, 'tie columns are wrong'
from strength c
where (select count(*) from strength x
       where x.gym_id = c.gym_id and x.exercise_id = c.exercise_id
         and x.muscle_group_id = c.muscle_group_id) > 1
   or c.tied_groups is distinct from (select count(*) from strength x
                                      where x.gym_id = c.gym_id and x.exercise_id = c.exercise_id)
   or c.tie_day is null or c.tie_day < 1 or c.tie_day > c.tied_groups
   or (select count(*) from strength x
       where x.gym_id = c.gym_id and x.exercise_id = c.exercise_id and x.tie_day = c.tie_day) > 1;
