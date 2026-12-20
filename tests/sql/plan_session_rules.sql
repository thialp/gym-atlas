-- mart_plan_session rules, checked against the request, the schedule and the
-- gym's equipment rather than the model's own steps. A type is at a gym when
-- one of the gym's equipment names matched it and that name has a quantity
-- above 0. One failing row per row or day and rule.
--   1. plan_id is not gym_id__schedule_id__split_id, or the gym, schedule and
--      split are not a request
--   2. kind is not strength, cardio or none
--   3. a strength row whose exercise the gym's equipment does not allow
--      (int_gym_exercise_available), is a cardio exercise, is not a candidate
--      for the group it fills (int_session_candidates), or whose
--      equipment_type_id is not among the types the gym does it with
--   4. a day whose strength minutes pass the schedule's strength minutes
--   5. a cardio row in a plan with no cardio minutes, on a type that is not a
--      cardio type at the gym, with minutes other than the schedule's cardio
--      minutes, or with an empty met and no flag "no MET in the moderate range"
--   6. a cardio row that is not the day's last slot, or a second cardio row
--      in a day
--   7. a day whose slots are not 1 to the number of its rows
--   8. a day of a plan the request and the schedule call for has no row
--   9. two strength rows in a row with the same top prime mover (in the group
--      the row fills: highest involvement of the exercise, then muscle_id) in
--      a day of three or more strength rows,
--      or in a day of two with no flag "same prime mover in a row"
--  10. a day with cardio minutes, no cardio row and no flag "no cardio
--      machine"
--  11. a day with room for one more exercise and no flag "strength minutes
--      not filled"
--  12. the split flag of a row is not what the split and the schedule give:
--      none when they have the same days per week; "split does not match the
--      schedule" when they differ and dim_split_template has a full body
--      split with the schedule's days; else "no sourced split for this many
--      days"
--  13. a day holds an exercise of a minor group, or two of one group, while a
--      major group with a candidate at the gym has none (major: chest, upper
--      back, shoulders, front thigh, back thigh, glutes, core) and the day
--      has no flag "groups left out by a shared exercise"
--  14. a flag for groups left out ("groups left out by strength minutes" or
--      "groups left out by a shared exercise") is on a day that holds every
--      group with a candidate at the gym, or none is on a day that leaves
--      one out; or the shared-exercise flag is on a day where every group
--      left out has a candidate that is not tied and whose exercise is not in
--      the day
--  15. the same exercise twice in a day
--  16. muscle_group_id or pick is empty on a strength row or set on another
--      row; pick is not first or second; a group has two first or two second
--      rows in a day, or a second with no first; exercise_name or
--      equipment_name is not the name in dim_exercise or dim_equipment_type
with
at_gym as (
    select distinct m.gym_id, m.equipment_type_id
    from int_gym_equipment_match m
    where m.equipment_type_id is not null
      and exists (select 1 from input_gym_equipment e
                  where e.gym_id = m.gym_id and e.raw_name = m.raw_name and e.quantity > 0)
),
day as (
    select
        s.plan_id, s.gym_id, s.schedule_id, s.day_number,
        count(*) as row_count,
        count(distinct s.slot) as slots,
        min(s.slot) as first_slot,
        max(s.slot) as last_slot,
        count(*) filter (s.kind = 'strength') as strength_rows,
        count(*) filter (s.kind = 'cardio') as cardio_rows,
        coalesce(sum(s.minutes) filter (s.kind = 'strength'), 0) as strength_total,
        max(s.minutes) filter (s.kind = 'strength') as exercise_minutes,
        coalesce(string_agg(s.flag, '; '), '') as flags
    from mart_plan_session s
    group by s.plan_id, s.gym_id, s.schedule_id, s.day_number
),
gym_group as (
    select distinct gym_id, muscle_group_id,
           muscle_group_id in ('grp_chest', 'grp_upper_back', 'grp_shoulders', 'grp_front_thigh',
                               'grp_back_thigh', 'grp_glutes', 'grp_core') as is_major
    from int_session_candidates
    where kind = 'strength'
),
day_group as (
    -- the group each strength row fills
    select s.plan_id, s.gym_id, s.day_number, s.muscle_group_id, count(*) as exercises,
           count(*) filter (s.pick = 'first') as firsts,
           count(*) filter (s.pick = 'second') as seconds
    from mart_plan_session s
    where s.kind = 'strength'
    group by s.plan_id, s.gym_id, s.day_number, s.muscle_group_id
),
missing_group as (
    select d.plan_id, d.day_number, g.muscle_group_id, g.is_major
    from day d
    join gym_group g on g.gym_id = d.gym_id
    where not exists (select 1 from day_group x
                      where x.plan_id = d.plan_id and x.day_number = d.day_number
                        and x.muscle_group_id = g.muscle_group_id)
),
strength_muscle as (
    -- each strength row with its top prime mover and the one of the strength row before it
    select
        s.plan_id, s.day_number, s.slot, s.flag,
        (select min(f.muscle_id) from fact_exercise_muscle f
         join dim_muscle g on g.muscle_id = f.muscle_id
         where f.exercise_id = s.exercise_id and f.role = 'prime mover'
           and g.muscle_group_id = s.muscle_group_id
           and not exists (select 1 from fact_exercise_muscle x
                           where x.exercise_id = f.exercise_id and x.role = 'prime mover'
                             and x.involvement > f.involvement)
        ) as top_muscle_id
    from mart_plan_session s
    where s.kind = 'strength'
)
select s.plan_id, s.day_number, s.slot, 'plan_id is not a requested gym, schedule and split' as problem
from mart_plan_session s
where s.plan_id is distinct from s.gym_id || '__' || s.schedule_id || '__' || s.split_id
   or not exists (select 1 from input_plan_request r
                  where r.gym_id = s.gym_id and r.schedule_id = s.schedule_id
                    and r.split_id = s.split_id)
union all
select s.plan_id, s.day_number, s.slot, 'kind is not strength, cardio or none'
from mart_plan_session s
where s.kind is null or s.kind not in ('strength', 'cardio', 'none')
union all
select s.plan_id, s.day_number, s.slot, 'strength exercise is not available at the gym'
from mart_plan_session s
where s.kind = 'strength'
  and (not exists (select 1 from int_gym_exercise_available a
                   where a.gym_id = s.gym_id and a.exercise_id = s.exercise_id
                     and list_contains(string_split(a.used_equipment_type_ids, '; '),
                                       s.equipment_type_id))
       or not exists (select 1 from int_session_candidates k
                      where k.gym_id = s.gym_id and k.kind = 'strength'
                        and k.exercise_id = s.exercise_id
                        and k.muscle_group_id = s.muscle_group_id)
       or exists (select 1 from dim_exercise e
                  where e.exercise_id = s.exercise_id and e.tier = 'cardio'))
union all
select d.plan_id, d.day_number, null, 'strength minutes pass the schedule'
from day d
join dim_schedule c on c.schedule_id = d.schedule_id
where d.strength_total > c.strength_minutes
union all
select s.plan_id, s.day_number, s.slot, 'cardio row breaks a cardio rule'
from mart_plan_session s
where s.kind = 'cardio'
  and (not exists (select 1 from dim_schedule c
                   where c.schedule_id = s.schedule_id and c.cardio_minutes > 0
                     and c.cardio_minutes = s.minutes)
       or not exists (select 1 from at_gym g
                      join dim_equipment_type q on q.equipment_type_id = g.equipment_type_id
                      where g.gym_id = s.gym_id and g.equipment_type_id = s.equipment_type_id
                        and q.category = 'cardio')
       or (s.met is null and coalesce(s.flag, '') not like '%no MET in the moderate range%'))
union all
select s.plan_id, s.day_number, s.slot, 'cardio row is not the last slot of the day'
from mart_plan_session s
join day d on d.plan_id = s.plan_id and d.day_number = s.day_number
where s.kind = 'cardio' and (s.slot <> d.last_slot or d.cardio_rows > 1)
union all
select d.plan_id, d.day_number, null, 'slots are not 1 to the number of rows'
from day d
where d.first_slot <> 1 or d.last_slot <> d.row_count or d.slots <> d.row_count
union all
select r.gym_id || '__' || r.schedule_id || '__' || r.split_id, t.day_number, null,
       'requested day has no row'
from input_plan_request r
join dim_schedule c on c.schedule_id = r.schedule_id
join (select distinct days_per_week as day_number from dim_schedule) t
  on t.day_number <= c.days_per_week
where exists (select 1 from input_gym g where g.gym_id = r.gym_id)
  and exists (select 1 from dim_split_template x where x.split_id = r.split_id)
  and not exists (select 1 from dim_split_template x
                  where x.split_id = r.split_id and x.focus <> 'full body')
  and not exists (select 1 from mart_plan_session s
                  where s.gym_id = r.gym_id and s.schedule_id = r.schedule_id
                    and s.split_id = r.split_id and s.day_number = t.day_number)
union all
select m.plan_id, m.day_number, m.slot, 'same top prime mover as the exercise before'
from strength_muscle m
join day d on d.plan_id = m.plan_id and d.day_number = m.day_number
where m.top_muscle_id in (select p.top_muscle_id from strength_muscle p
                         where p.plan_id = m.plan_id and p.day_number = m.day_number
                           and p.slot = (select max(x.slot) from strength_muscle x
                                         where x.plan_id = m.plan_id and x.day_number = m.day_number
                                           and x.slot < m.slot))
  and (d.strength_rows >= 3 or coalesce(m.flag, '') not like '%same prime mover in a row%')
union all
select d.plan_id, d.day_number, null, 'cardio minutes, no cardio row and no flag'
from day d
join dim_schedule c on c.schedule_id = d.schedule_id
where c.cardio_minutes > 0 and d.cardio_rows = 0 and d.flags not like '%no cardio machine%'
union all
select d.plan_id, d.day_number, null, 'room for one more exercise and no flag'
from day d
join dim_schedule c on c.schedule_id = d.schedule_id
where d.flags not like '%strength minutes not filled%'
  and (d.strength_rows = 0 or c.strength_minutes - d.strength_total >= d.exercise_minutes)
union all
select s.plan_id, s.day_number, s.slot, 'split flag does not match the split and the schedule'
from mart_plan_session s
where exists (select 1 from dim_schedule c where c.schedule_id = s.schedule_id)
  and case when coalesce(s.flag, '') like '%split does not match the schedule%' then 'other split' else '' end
      || case when coalesce(s.flag, '') like '%no sourced split for this many days%' then 'no split' else '' end
      <> case
           when (select min(c.days_per_week) from dim_schedule c where c.schedule_id = s.schedule_id)
                = (select count(*) from dim_split_template x where x.split_id = s.split_id) then ''
           when exists (select 1 from dim_split_template x
                        join dim_schedule c on c.days_per_week = x.days_per_week
                        where c.schedule_id = s.schedule_id
                          and not exists (select 1 from dim_split_template y
                                          where y.split_id = x.split_id and y.focus <> 'full body'))
               then 'other split'
           else 'no split' end
union all
select m.plan_id, m.day_number, null, 'major group left out while a minor group or a second exercise is in'
from missing_group m
where m.is_major
  and exists (select 1 from day_group x
              join gym_group g on g.gym_id = x.gym_id and g.muscle_group_id = x.muscle_group_id
              where x.plan_id = m.plan_id and x.day_number = m.day_number
                and (not g.is_major or x.exercises > 1))
  and not exists (select 1 from day d
                  where d.plan_id = m.plan_id and d.day_number = m.day_number
                    and d.flags like '%groups left out by a shared exercise%')
union all
select d.plan_id, d.day_number, null, 'flag for groups left out does not match the day'
from day d
where (d.flags like '%groups left out by strength minutes%'
       or d.flags like '%groups left out by a shared exercise%')
      <> exists (select 1 from missing_group m
                 where m.plan_id = d.plan_id and m.day_number = d.day_number)
   or (d.flags like '%groups left out by a shared exercise%'
       and not exists (
           -- a group left out with no free candidate: each is in the day or tied
           select 1 from missing_group m
           where m.plan_id = d.plan_id and m.day_number = d.day_number
             and not exists (select 1 from int_session_candidates c
                             where c.gym_id = d.gym_id and c.kind = 'strength'
                               and c.muscle_group_id = m.muscle_group_id
                               and c.tied_groups = 1
                               and not exists (select 1 from mart_plan_session s
                                               where s.plan_id = d.plan_id
                                                 and s.day_number = d.day_number
                                                 and s.exercise_id = c.exercise_id))))
union all
select s.plan_id, s.day_number, null, 'same exercise twice in a day'
from mart_plan_session s
where s.kind = 'strength'
group by s.plan_id, s.day_number, s.exercise_id
having count(*) > 1
union all
select s.plan_id, s.day_number, s.slot, 'group, pick or a name is wrong'
from mart_plan_session s
where (s.kind = 'strength') <> (s.muscle_group_id is not null)
   or (s.kind = 'strength') <> (s.pick is not null)
   or s.pick not in ('first', 'second')
   or s.exercise_name is distinct from (select min(e.name) from dim_exercise e
                                        where e.exercise_id = s.exercise_id)
   or s.equipment_name is distinct from (select min(q.name) from dim_equipment_type q
                                         where q.equipment_type_id = s.equipment_type_id)
union all
select d.plan_id, d.day_number, null, 'group has two first or two second rows, or a second with no first'
from day_group d
where d.firsts > 1 or d.seconds > 1 or (d.seconds = 1 and d.firsts = 0);
