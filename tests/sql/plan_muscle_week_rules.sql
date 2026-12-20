-- mart_plan_muscle_week rules, counted again here from mart_plan_session and
-- fact_exercise_muscle with scalar subqueries.
--   1. a plan in mart_plan_session has no row for a muscle group (a group
--      with no exercise at the gym is a flagged row, not a missing one)
--   2. a row whose plan is not in mart_plan_session, or the same plan and
--      group twice (every copy)
--   3. weekly_sets is not the sets of the plan's exercises whose top prime
--      mover (highest involvement, then muscle_id) is in the group
--   4. prime_mover_sets is not the sets of the plan's exercises with a prime
--      mover in the group, or sessions_with_group is not the number of days
--      with such an exercise
--   5. rule_low is not the rule_081 value or rule_high is not the rule_034
--      value
--   6. flag is not, joined by "; ": "no exercise available" when the gym has
--      no candidate in the group (int_session_candidates);
--      "below weekly minimum" when prime_mover_sets is under rule_081;
--      "under 2 sessions" when sessions_with_group is under the low value of
--      rule_055; when the split and the schedule differ in days per week, "split
--      does not match the schedule" if dim_split_template has a split with
--      the schedule's days, else "no sourced split for this many days"
with
plan as (
    select distinct gym_id, plan_id from mart_plan_session
),
strength as (
    select s.plan_id, s.day_number, s.slot, s.exercise_id, s.sets from mart_plan_session s
    where s.kind = 'strength'
),
top_group as (
    -- the group of each exercise's top prime mover
    select f.exercise_id, m.muscle_group_id
    from fact_exercise_muscle f
    join dim_muscle m on m.muscle_id = f.muscle_id
    where f.role = 'prime mover'
      and not exists (select 1 from fact_exercise_muscle x
                      where x.exercise_id = f.exercise_id and x.role = 'prime mover'
                        and (x.involvement > f.involvement
                             or (x.involvement = f.involvement and x.muscle_id < f.muscle_id)))
),
expected as (
    select
        w.plan_id, w.schedule_id, w.split_id, w.muscle_group_id, w.weekly_sets, w.prime_mover_sets, w.sessions_with_group,
        w.rule_low, w.rule_high, w.flag,
        (select coalesce(sum(s.sets), 0) from strength s
         join top_group t on t.exercise_id = s.exercise_id
         where s.plan_id = w.plan_id and t.muscle_group_id = w.muscle_group_id) as want_weekly,
        (select coalesce(sum(s.sets), 0) from strength s
         where s.plan_id = w.plan_id
           and exists (select 1 from fact_exercise_muscle f
                       join dim_muscle m on m.muscle_id = f.muscle_id
                       where f.exercise_id = s.exercise_id and f.role = 'prime mover'
                         and m.muscle_group_id = w.muscle_group_id)) as want_prime,
        (select count(distinct s.day_number) from strength s
         where s.plan_id = w.plan_id
           and exists (select 1 from fact_exercise_muscle f
                       join dim_muscle m on m.muscle_id = f.muscle_id
                       where f.exercise_id = s.exercise_id and f.role = 'prime mover'
                         and m.muscle_group_id = w.muscle_group_id)) as want_sessions,
        not exists (select 1 from int_session_candidates c
                    where c.gym_id = w.gym_id and c.kind = 'strength'
                      and c.muscle_group_id = w.muscle_group_id) as is_gap
    from mart_plan_muscle_week w
)
select p.plan_id, g.muscle_group_id, 'plan has no row for the muscle group' as problem
from plan p
cross join dim_muscle_group g
where not exists (select 1 from mart_plan_muscle_week w
                  where w.plan_id = p.plan_id and w.muscle_group_id = g.muscle_group_id)
union all
select w.plan_id, w.muscle_group_id, 'plan is not in mart_plan_session, or the row is there twice'
from mart_plan_muscle_week w
where not exists (select 1 from plan p where p.plan_id = w.plan_id and p.gym_id = w.gym_id)
   or (select count(*) from mart_plan_muscle_week x
       where x.plan_id = w.plan_id and x.muscle_group_id = w.muscle_group_id) > 1
union all
select plan_id, muscle_group_id, 'weekly_sets is not the count'
from expected
where weekly_sets is distinct from want_weekly
union all
select plan_id, muscle_group_id, 'prime_mover_sets or sessions_with_group is not the count'
from expected
where prime_mover_sets is distinct from want_prime or sessions_with_group is distinct from want_sessions
union all
select plan_id, muscle_group_id, 'rule_low or rule_high is not the rule value'
from expected
where rule_low is distinct from (select min(value_low) from ref_program_rule where rule_id = 'rule_081')
   or rule_high is distinct from (select min(value_low) from ref_program_rule where rule_id = 'rule_034')
union all
select plan_id, muscle_group_id, 'flag is not what the counts give'
from expected
where coalesce(flag, '') <> concat_ws('; ',
        case when is_gap then 'no exercise available' end,
        case when prime_mover_sets < (select min(value_low) from ref_program_rule where rule_id = 'rule_081')
             then 'below weekly minimum' end,
        case when sessions_with_group < (select min(value_low) from ref_program_rule where rule_id = 'rule_055')
             then 'under 2 sessions' end,
        case
            when (select min(c.days_per_week) from dim_schedule c where c.schedule_id = expected.schedule_id)
                 = (select count(*) from dim_split_template x where x.split_id = expected.split_id) then null
            when exists (select 1 from dim_split_template x
                         join dim_schedule c on c.days_per_week = x.days_per_week
                         where c.schedule_id = expected.schedule_id)
                then 'split does not match the schedule'
            else 'no sourced split for this many days' end);
