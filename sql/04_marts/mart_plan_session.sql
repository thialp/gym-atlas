-- mart_plan_session: the repeating week of each requested plan, one row per
-- plan, day and slot; exported to marts/mart_plan_session.csv. A plan is one
-- input_plan_request row whose split is full body on every day.
-- plan_id = gym_id__schedule_id__split_id. The plan has the schedule's days
-- per week, each a full body day. When the split's days differ from the
-- schedule's, every row of the plan carries a flag: "split does not match the
-- schedule" when dim_split_template has a full body split with the schedule's
-- days (2 or 3), else "no sourced split for this many days" (1, 4, 5, 6, 7).
--   Values from ref_program_rule: sets (default_sets), repetition range
--   (repetitions_per_set for novices), rest (default_rest_seconds), and the
--   time of one exercise:
--     sets x (default_reps x seconds_per_rep + rest) + changeover_seconds
--   minutes is that time in minutes, rounded down to 0.1. A day holds
--   floor(strength seconds / seconds of one exercise) exercises.
--   Strength, per day (group order and tiers are in int_session_candidates;
--   large groups before small ones is rule_014, multi-joint before
--   single-joint rule_015):
--     1. one exercise per major group that has a candidate at the gym, in
--        group order.
--     2. one exercise per minor group in the slots left. When they do not
--        hold every minor group with a candidate, day 1 starts at the first
--        one and each later day starts at the minor group after the last one
--        of the day before.
--        A day that leaves out a group with a candidate carries the flag
--        "groups left out by strength minutes".
--     3. when exercises still fit, a second exercise for the groups that
--        have another candidate to use, in group order.
--     A group's target on day d is the rank
--       ((d - 1 + (group_position - 1) mod 3) mod rotation_pool) + 1
--     so its first exercise moves one candidate on each day, round its
--     rotation pool; the groups do not all change on the same day, and each
--     one starts the week within its first three candidates. A pool with
--     fewer candidates than the group has days in the week repeats an
--     exercise.
--     An exercise tied between two groups (int_session_candidates) can be the
--     target of both on one day. The group with fewer candidates keeps it,
--     then the group whose tie_day it is; the other group takes its next
--     candidate round the pool that no group points at that day and that is
--     not tied, or is tied with this as its tie_day. So no exercise is twice
--     in a day. A group left with no candidate has no exercise that day and
--     the day carries the flag "groups left out by a shared exercise".
--     The target of the second exercise is days_per_week ranks further on
--     when the pool is larger than days_per_week, else the next rank; the
--     group takes the nearest candidate from there that is not a first
--     exercise of the day and is not tied, or is tied with this as its
--     tie_day.
--     4. order within the day: guided equipment first, then first exercises
--        before second ones, then group order. An exercise whose top prime
--        mover is the one of the exercise before it trades places with the
--        exercise after it; when the last two exercises still share theirs,
--        the two before the last trade places. This rule wins over the
--        guided-first order. A day of two exercises with one top prime mover
--        keeps the flag "same prime mover in a row".
--   Cardio: when the schedule has cardio minutes, one cardio row closes each
--   day. Day d takes the gym's cardio family at position
--   ((d - 1) mod families) + 1, and within the family the type at rank
--   (floor((d - 1) / families) mod types of the family) + 1, so every family
--   has its turn before one comes back. met comes from
--   int_session_candidates; a type with none has the flag "no MET in the
--   moderate range". A gym with no cardio type gets no cardio row and the day flag "no
--   cardio machine".
--   Day flags sit on the day's first row: "strength minutes not filled" (the
--   gym has fewer exercises to give than the day holds), "groups left out by
--   strength minutes", "groups left out by a shared exercise", "no cardio
--   machine", "no exercise available" (no
--   strength exercise at all). A day with nothing to do gets one row of kind
--   none, so its flags are kept.
--   muscle_group_id is the group the row fills, pick is first or second, and
--   exercise_name and equipment_name are the names from dim_exercise and
--   dim_equipment_type, so the mart reads on its own.
-- Core SQL only; rows sorted by plan_id, day_number, slot.
create or replace table mart_plan_session as
with
param as (
    select
        (select value_low from ref_program_rule where parameter = 'default_sets')::integer as sets,
        (select value_low from ref_program_rule where parameter = 'default_reps')::integer as reps,
        (select value_low from ref_program_rule
         where parameter = 'repetitions_per_set' and applies_to = 'novice')::integer as reps_low,
        (select value_high from ref_program_rule
         where parameter = 'repetitions_per_set' and applies_to = 'novice')::integer as reps_high,
        (select value_low from ref_program_rule
         where parameter = 'default_rest_seconds')::integer as rest_seconds,
        (select value_low from ref_program_rule
         where parameter = 'changeover_seconds')::integer as changeover_seconds,
        (select value_low from ref_program_rule where parameter = 'seconds_per_rep')::integer as seconds_per_rep
),
timing as (
    select *, sets * (reps * seconds_per_rep + rest_seconds) + changeover_seconds as exercise_seconds
    from param
),
full_body_split as (
    select split_id, min(days_per_week) as days_per_week
    from dim_split_template
    group by split_id
    having bool_and(focus = 'full body')
),
plan as (
    select distinct
        r.gym_id, r.schedule_id, r.split_id,
        r.gym_id || '__' || r.schedule_id || '__' || r.split_id as plan_id,
        s.days_per_week, s.strength_minutes, s.cardio_minutes,
        case when f.days_per_week = s.days_per_week then null
             when exists (select 1 from full_body_split x where x.days_per_week = s.days_per_week)
                 then 'split does not match the schedule'
             else 'no sourced split for this many days' end as split_flag,
        floor(s.strength_minutes * 60 / t.exercise_seconds)::integer as capacity
    from input_plan_request r
    join input_gym g on g.gym_id = r.gym_id
    join dim_schedule s on s.schedule_id = r.schedule_id
    join full_body_split f on f.split_id = r.split_id
    cross join timing t
),
plan_day as (
    select p.*, d.day_number::integer as day_number
    from plan p
    join range(1, 8) d(day_number) on d.day_number <= p.days_per_week
),
gym_group as (
    select
        gym_id, muscle_group_id, group_tier, group_position, rotation_pool,
        row_number() over (partition by gym_id, group_tier order by group_position)::integer as tier_position,
        count(*) filter (group_tier = 'major') over (partition by gym_id)::integer as majors_at_gym,
        count(*) filter (group_tier = 'minor') over (partition by gym_id)::integer as minors_at_gym,
        count(*) over (partition by gym_id)::integer as groups_at_gym
    from (select distinct gym_id, muscle_group_id, group_tier, group_position, rotation_pool
          from int_session_candidates where kind = 'strength')
),
day_group as (
    -- the groups of each day, with the rank the group's rotation points at
    -- (minor_room: the slots the major groups leave)
    select plan_id, gym_id, day_number, days_per_week, capacity, muscle_group_id, group_position,
           rotation_pool,
           (day_number - 1 + (group_position - 1) % 3) as turn
    from (
        select d.plan_id, d.day_number, d.days_per_week, d.capacity, g.*,
               d.capacity - least(g.majors_at_gym, d.capacity) as minor_room
        from plan_day d
        join gym_group g on g.gym_id = d.gym_id
    )
    where (group_tier = 'major' and tier_position <= capacity)
       or (group_tier = 'minor'
           and (minors_at_gym <= minor_room
                or (tier_position - 1 - ((day_number - 1) * minor_room) % minors_at_gym
                    + minors_at_gym) % minors_at_gym < minor_room))
),
candidate as (
    -- every candidate of the day's groups, with its distance from the group's target rank:
    -- round the pool first, then the candidates beyond the pool. distance_2 is the same
    -- from the target of a second exercise. owns_today: the exercise is not tied, or this
    -- is the tied group whose day it is.
    select g.*, c.exercise_id, c.equipment_type_id, c.top_muscle_id, c.guided, c.candidate_rank,
           c.candidates,
           c.tie_day = ((g.day_number - 1) % c.tied_groups) + 1 as owns_today,
           case when c.candidate_rank <= g.rotation_pool
                then (c.candidate_rank - 1 - g.turn % g.rotation_pool + g.rotation_pool)
                     % g.rotation_pool
                else c.candidate_rank end
           + case when c.candidate_rank <= g.rotation_pool then 0 else 1000 end as distance_1,
           case when c.candidate_rank <= g.rotation_pool
                then (c.candidate_rank - 1
                      - (g.turn + case when g.rotation_pool > g.days_per_week
                                       then g.days_per_week else 1 end) % g.rotation_pool
                      + g.rotation_pool) % g.rotation_pool
                else c.candidate_rank end
           + case when c.candidate_rank <= g.rotation_pool then 0 else 1000 end as distance_2
    from day_group g
    join int_session_candidates c
      on c.gym_id = g.gym_id and c.kind = 'strength' and c.muscle_group_id = g.muscle_group_id
),
target_pick as (
    -- each group's candidate at its target rank
    select * from candidate where distance_1 = 0
),
kept as (
    -- two groups can point at one exercise (tied between them): the group with fewer
    -- candidates keeps it, then the group whose day it is
    select * exclude (rn)
    from (
        select *,
               row_number() over (partition by plan_id, day_number, exercise_id
                                  order by candidates, case when owns_today then 0 else 1 end,
                                           group_position) as rn
        from target_pick
    )
    where rn = 1
),
replacement as (
    -- the other group takes its next candidate that no group points at that day and that
    -- it owns that day
    select * exclude (rn)
    from (
        select c.*,
               row_number() over (partition by c.plan_id, c.day_number, c.muscle_group_id
                                  order by c.distance_1) as rn
        from candidate c
        where c.owns_today
          and not exists (select 1 from kept k
                          where k.plan_id = c.plan_id and k.day_number = c.day_number
                            and k.muscle_group_id = c.muscle_group_id)
          and not exists (select 1 from target_pick t
                          where t.plan_id = c.plan_id and t.day_number = c.day_number
                            and t.exercise_id = c.exercise_id)
    )
    where rn = 1
),
first_pick as (
    select *, 1 as pass from kept
    union all
    select *, 1 as pass from replacement
),
second_choice as (
    -- per group with a first exercise, the candidate a second exercise would be: the
    -- nearest one to its target that is not a first exercise of the day and that the
    -- group owns that day
    select * exclude (rn)
    from (
        select c.*, 2 as pass,
               row_number() over (partition by c.plan_id, c.day_number, c.muscle_group_id
                                  order by c.distance_2) as rn
        from candidate c
        where c.owns_today
          and exists (select 1 from first_pick f
                      where f.plan_id = c.plan_id and f.day_number = c.day_number
                        and f.muscle_group_id = c.muscle_group_id)
          and not exists (select 1 from first_pick f
                          where f.plan_id = c.plan_id and f.day_number = c.day_number
                            and f.exercise_id = c.exercise_id)
    )
    where rn = 1
),
second_pick as (
    -- second exercises in group order while the day has room
    select * exclude (rn, room)
    from (
        select c.*,
               c.capacity - (select count(*) from first_pick f
                             where f.plan_id = c.plan_id and f.day_number = c.day_number) as room,
               row_number() over (partition by c.plan_id, c.day_number order by c.group_position) as rn
        from second_choice c
    )
    where rn <= room
),
picked as (
    select
        k.plan_id, k.day_number, k.exercise_id, k.equipment_type_id, k.top_muscle_id,
        k.muscle_group_id,
        case k.pass when 1 then 'first' else 'second' end as pick,
        row_number() over (partition by k.plan_id, k.day_number
                           order by case when k.guided then 0 else 1 end, k.pass,
                                    k.group_position) as position_0,
        count(*) over (partition by k.plan_id, k.day_number) as exercises
    from (select * from first_pick union all select * from second_pick) k
),
-- an exercise that follows its own top prime mover trades places with the next one
repeat_0 as (
    select *,
           position_0 < exercises
           and top_muscle_id = lag(top_muscle_id) over (partition by plan_id, day_number
                                                        order by position_0) as moves_back
    from picked
),
swap_1 as (
    select *,
           case when moves_back then position_0 + 1
                when lag(moves_back) over (partition by plan_id, day_number order by position_0)
                    then position_0 - 1
                else position_0 end as position_1
    from repeat_0
),
-- the last two may still share theirs: the two before the last trade places
repeat_1 as (
    select *,
           position_1 = exercises
           and top_muscle_id = lag(top_muscle_id) over (partition by plan_id, day_number
                                                        order by position_1) as last_repeats
    from swap_1
),
swap_2 as (
    select *,
           case when exercises >= 3
                     and bool_or(last_repeats) over (partition by plan_id, day_number)
                then case position_1
                         when exercises - 2 then exercises - 1
                         when exercises - 1 then exercises - 2
                         else position_1 end
                else position_1 end as slot
    from repeat_1
),
strength as (
    select
        plan_id, day_number, slot::integer as slot, exercise_id, equipment_type_id, exercises,
        muscle_group_id, pick,
        case when top_muscle_id = lag(top_muscle_id) over (partition by plan_id, day_number order by slot)
             then 'same prime mover in a row' end as row_flag
    from swap_2
),
cardio as (
    select
        d.plan_id, d.day_number, c.equipment_type_id, c.met,
        case when c.met is null then 'no MET in the moderate range' end as row_flag
    from plan_day d
    join int_session_candidates c
      on c.gym_id = d.gym_id and c.kind = 'cardio'
     and c.family_position = ((d.day_number - 1) % c.families) + 1
     and c.candidate_rank = (((d.day_number - 1) // c.families) % c.candidates) + 1
    where d.cardio_minutes > 0
),
day_count as (
    select
        d.plan_id, d.day_number,
        (select count(*) from strength s
         where s.plan_id = d.plan_id and s.day_number = d.day_number)::integer as exercises,
        exists (select 1 from gym_group g
                where g.gym_id = d.gym_id
                  and not exists (select 1 from day_group x
                                  where x.plan_id = d.plan_id and x.day_number = d.day_number
                                    and x.muscle_group_id = g.muscle_group_id)) as group_left_out,
        exists (select 1 from day_group x
                where x.plan_id = d.plan_id and x.day_number = d.day_number
                  and not exists (select 1 from strength s
                                  where s.plan_id = d.plan_id and s.day_number = d.day_number
                                    and s.muscle_group_id = x.muscle_group_id)) as group_shares,
        exists (select 1 from cardio c
                where c.plan_id = d.plan_id and c.day_number = d.day_number) as has_cardio
    from plan_day d
),
day_flag as (
    select
        d.plan_id, d.day_number, n.exercises, n.has_cardio,
        nullif(concat_ws('; ',
            case when n.exercises = 0 then 'no exercise available' end,
            case when n.exercises < d.capacity then 'strength minutes not filled' end,
            case when n.group_left_out then 'groups left out by strength minutes' end,
            case when n.group_shares then 'groups left out by a shared exercise' end,
            case when d.cardio_minutes > 0 and not n.has_cardio then 'no cardio machine' end
        ), '') as day_flag
    from plan_day d
    join day_count n on n.plan_id = d.plan_id and n.day_number = d.day_number
),
session_row as (
    select
        s.plan_id, s.day_number, s.slot, 'strength' as kind, s.exercise_id, s.equipment_type_id,
        t.sets, t.reps_low, t.reps_high, t.rest_seconds,
        (t.exercise_seconds * 10 // 60) / 10.0 as minutes,
        null::decimal(4,1) as met, s.row_flag, s.muscle_group_id, s.pick
    from strength s
    cross join timing t
    union all
    select
        c.plan_id, c.day_number, f.exercises + 1, 'cardio', null, c.equipment_type_id,
        null, null, null, null, d.cardio_minutes, c.met, c.row_flag, null, null
    from cardio c
    join day_flag f on f.plan_id = c.plan_id and f.day_number = c.day_number
    join plan_day d on d.plan_id = c.plan_id and d.day_number = c.day_number
    union all
    select
        f.plan_id, f.day_number, 1, 'none', null, null,
        null, null, null, null, 0, null, null, null, null
    from day_flag f
    where f.exercises = 0 and not f.has_cardio
)
select
    d.gym_id,
    d.schedule_id,
    d.split_id,
    d.plan_id,
    d.day_number,
    r.slot::integer as slot,
    r.kind,
    r.exercise_id,
    r.equipment_type_id,
    r.sets::integer as sets,
    r.reps_low::integer as reps_low,
    r.reps_high::integer as reps_high,
    r.rest_seconds::integer as rest_seconds,
    r.minutes::decimal(5,1) as minutes,
    r.met::decimal(4,1) as met,
    nullif(concat_ws('; ', r.row_flag, case when r.slot = 1 then f.day_flag end, d.split_flag), '') as flag,
    r.muscle_group_id,
    r.pick,
    e.name as exercise_name,
    q.name as equipment_name
from session_row r
join plan_day d on d.plan_id = r.plan_id and d.day_number = r.day_number
join day_flag f on f.plan_id = r.plan_id and f.day_number = r.day_number
left join dim_exercise e on e.exercise_id = r.exercise_id
left join dim_equipment_type q on q.equipment_type_id = r.equipment_type_id
order by d.plan_id, d.day_number, r.slot;

-- mart_plan_muscle_week (in this file because it reads mart_plan_session and
-- files run in name order): the sets each muscle group gets in one week of a
-- plan, one row per plan and muscle group; exported to
-- marts/mart_plan_muscle_week.csv. Every plan has a row for every group, also
-- for a group the gym has no exercise for. Counted from mart_plan_session and
-- fact_exercise_muscle, never from the region mart.
--   weekly_sets: sets of the exercises that fill the group's slot
--   (mart_plan_session.muscle_group_id). An exercise tied between two groups
--   counts to the one it fills.
--   prime_mover_sets: sets of the exercises with any prime mover in the group;
--   one set counts once per group.
--   sessions_with_group: days with an exercise that has a prime mover in the
--   group.
--   rule_low: the weekly minimum of sets per muscle group
--   (weekly_sets_per_muscle_group_minimum); rule_high: the weekly sets a
--   source names for muscle growth (weekly_sets_per_muscle_group_hypertrophy).
--   flag, joined by "; ":
--     no exercise available: the gym has no candidate in the group
--     below weekly minimum: prime_mover_sets under rule_low
--     under 2 sessions: sessions_with_group under the low value of
--     sessions_per_week_per_muscle_group
--     split does not match the schedule, or no sourced split for this many
--     days: on every row of a plan whose split and schedule differ in days
--     per week, as in mart_plan_session
-- Core SQL only; rows sorted by plan_id, then group display order.
create or replace table mart_plan_muscle_week as
with
rule as (
    select
        (select value_low from ref_program_rule
         where parameter = 'weekly_sets_per_muscle_group_minimum')::integer as rule_low,
        (select value_low from ref_program_rule
         where parameter = 'weekly_sets_per_muscle_group_hypertrophy')::integer as rule_high,
        (select value_low from ref_program_rule
         where parameter = 'sessions_per_week_per_muscle_group')::integer as sessions_low
),
plan as (
    select gym_id, schedule_id, split_id, plan_id,
           case when bool_or(flag like '%no sourced split for this many days%')
                    then 'no sourced split for this many days'
                when bool_or(flag like '%split does not match the schedule%')
                    then 'split does not match the schedule' end as split_flag
    from mart_plan_session
    group by gym_id, schedule_id, split_id, plan_id
),
strength as (
    select plan_id, day_number, slot, exercise_id, sets, muscle_group_id
    from mart_plan_session
    where kind = 'strength'
),
top_group as (
    select plan_id, muscle_group_id, sum(sets) as weekly_sets
    from strength
    group by plan_id, muscle_group_id
),
prime_group as (
    -- one row per session row and group with a prime mover of the exercise
    select distinct s.plan_id, s.day_number, s.slot, s.sets, m.muscle_group_id
    from strength s
    join fact_exercise_muscle f on f.exercise_id = s.exercise_id and f.role = 'prime mover'
    join dim_muscle m on m.muscle_id = f.muscle_id
),
prime_total as (
    select plan_id, muscle_group_id, sum(sets) as prime_mover_sets,
           count(distinct day_number) as sessions_with_group
    from prime_group
    group by plan_id, muscle_group_id
),
gym_group as (
    select distinct gym_id, muscle_group_id
    from int_session_candidates
    where kind = 'strength'
),
counted as (
    select
        p.gym_id, p.schedule_id, p.split_id, p.plan_id, p.split_flag, g.muscle_group_id, g.display_order,
        coalesce(t.weekly_sets, 0)::integer as weekly_sets,
        coalesce(a.prime_mover_sets, 0)::integer as prime_mover_sets,
        coalesce(a.sessions_with_group, 0)::integer as sessions_with_group,
        h.muscle_group_id is not null as has_exercise
    from plan p
    cross join dim_muscle_group g
    left join top_group t on t.plan_id = p.plan_id and t.muscle_group_id = g.muscle_group_id
    left join prime_total a on a.plan_id = p.plan_id and a.muscle_group_id = g.muscle_group_id
    left join gym_group h on h.gym_id = p.gym_id and h.muscle_group_id = g.muscle_group_id
)
select
    c.gym_id,
    c.schedule_id,
    c.split_id,
    c.plan_id,
    c.muscle_group_id,
    c.weekly_sets,
    c.prime_mover_sets,
    c.sessions_with_group,
    r.rule_low,
    r.rule_high,
    nullif(concat_ws('; ',
        case when not c.has_exercise then 'no exercise available' end,
        case when c.prime_mover_sets < r.rule_low then 'below weekly minimum' end,
        case when c.sessions_with_group < r.sessions_low then 'under 2 sessions' end,
        c.split_flag
    ), '') as flag
from counted c
cross join rule r
order by c.plan_id, c.display_order;
