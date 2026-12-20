-- int_session_candidates rules, worked out here with exists and not exists
-- instead of the model's joins and window functions. A type is at a gym when
-- one of the gym's equipment names matched it and that name has a quantity
-- above 0.
--   1. a strength row whose exercise is not in int_gym_exercise_available for
--      the gym, or is a cardio exercise
--   2. an available exercise outside the cardio tier has no strength row
--   3. top_muscle_id is not a prime mover of the exercise, another prime mover
--      of the exercise comes before it (higher involvement, or the same and a
--      lower muscle_id), or muscle_group_id is not that muscle's group
--   4. equipment_type_id is not a primary or alternative type of the exercise
--      at the gym, or the primary type is at the gym and another type is used
--   5. a strength row comes before a row of its gym and group that sorts ahead
--      of it (equipment_rank, involvement from high to low, also_needed_types,
--      exercise_id)
--   6. candidate_rank is used twice within the gym, kind and group (every
--      copy), or candidates is not the number of rows of the gym, kind and
--      group
--   7. a cardio row whose type is not a cardio type at the gym
--   8. a cardio type at the gym has no cardio row
--   9. kind is not strength or cardio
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
)
select c.gym_id, c.exercise_id as subject, 'exercise is not available at the gym' as problem
from strength c
where not exists (select 1 from int_gym_exercise_available a
                  where a.gym_id = c.gym_id and a.exercise_id = c.exercise_id)
   or exists (select 1 from dim_exercise e where e.exercise_id = c.exercise_id and e.tier = 'cardio')
union all
select a.gym_id, a.exercise_id, 'available exercise has no row'
from int_gym_exercise_available a
where exists (select 1 from dim_exercise e where e.exercise_id = a.exercise_id and e.tier <> 'cardio')
  and not exists (select 1 from strength c
                  where c.gym_id = a.gym_id and c.exercise_id = a.exercise_id)
union all
select c.gym_id, c.exercise_id, 'top prime mover or its group is wrong'
from strength c
where not exists (select 1 from fact_exercise_muscle f
                  where f.exercise_id = c.exercise_id and f.muscle_id = c.top_muscle_id
                    and f.role = 'prime mover' and f.involvement = c.involvement)
   or exists (select 1 from fact_exercise_muscle f
              where f.exercise_id = c.exercise_id and f.role = 'prime mover'
                and (f.involvement > c.involvement
                     or (f.involvement = c.involvement and f.muscle_id < c.top_muscle_id)))
   or not exists (select 1 from dim_muscle m
                  where m.muscle_id = c.top_muscle_id and m.muscle_group_id = c.muscle_group_id)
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
                and (x.equipment_rank < c.equipment_rank
                     or (x.equipment_rank = c.equipment_rank and x.involvement > c.involvement)
                     or (x.equipment_rank = c.equipment_rank and x.involvement = c.involvement
                         and x.also_needed_types < c.also_needed_types)
                     or (x.equipment_rank = c.equipment_rank and x.involvement = c.involvement
                         and x.also_needed_types = c.also_needed_types
                         and x.exercise_id < c.exercise_id)))
union all
select c.gym_id, coalesce(c.exercise_id, c.equipment_type_id), 'rank used twice or candidates is wrong'
from int_session_candidates c
where (select count(*) from int_session_candidates x
       where x.gym_id = c.gym_id and x.kind = c.kind
         and x.muscle_group_id is not distinct from c.muscle_group_id
         and x.candidate_rank = c.candidate_rank) > 1
   or c.candidates <> (select count(*) from int_session_candidates x
                       where x.gym_id = c.gym_id and x.kind = c.kind
                         and x.muscle_group_id is not distinct from c.muscle_group_id)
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
where c.kind is null or c.kind not in ('strength', 'cardio');
