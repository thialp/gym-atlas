-- int_session_candidates: what a plan can pick from at each gym. One row per
-- gym, candidate strength exercise and muscle group it can fill (kind
-- strength), and one row per gym and cardio equipment type at the gym (kind
-- cardio).
--   Strength rows: the exercises of int_gym_exercise_available outside the
--   cardio tier.
--     An exercise's top prime movers are its prime mover rows in
--     fact_exercise_muscle with the highest involvement. It has one row for
--     each muscle group that holds one of them. When they sit in two groups
--     (the seated leg press: gluteus maximus and two vastus muscles at 3),
--     the exercise is a candidate in both. tied_groups is the number of such
--     groups.
--     top_muscle_id: the top prime mover in the row's group with the lowest
--     muscle_id. involvement: the level of the top prime movers.
--     Front thigh: the row's top prime mover is the quadriceps or one of its
--     heads. An exercise with the iliopsoas or the sartorius among its top
--     prime movers (a leg raise, a reverse crunch) is not a candidate in any
--     group; it stays in int_gym_exercise_available.
--     tie_day: settles which group has a tied exercise when two groups
--     want it on one day (mart_plan_session), so no plan holds it twice in a
--     day: on day d the row with tie_day = ((d - 1) mod tied_groups) + 1.
--     The tied groups take the days in group order; exercises tied between
--     the same groups at a gym start one day apart, in exercise_id order.
--     1 for an exercise that is not tied.
--     group_tier, group_position: major groups first, in the order chest,
--     upper back, shoulders, front thigh, back thigh, glutes, core
--     (positions 1 to 7), then the minor groups biceps and front arm,
--     triceps, lower back, calves, inner thigh, forearms (8 to 13). Large
--     muscle groups before small ones is ref_program_rule rule_014; the order
--     inside a tier is ours.
--     equipment_type_id: the type the gym does the exercise on, the primary
--     type when it is at the gym, else the alternative type at the gym with
--     the lowest id.
--     prime_mover_groups: the number of muscle groups with a prime mover of
--     the exercise. Two or more stands for a multi-joint exercise
--     (rule_015, multi-joint before single-joint), except for a tied
--     exercise: its second group is the tie itself, so it ranks with the
--     single-group exercises.
--     equipment_rank: 1 selectorized, 2 plate-loaded, 3 cable, 4 bodyweight
--     station, 5 bench or rack, 6 free weight (the category of
--     equipment_type_id).
--     candidate_rank: order within the gym and muscle group: guided
--     equipment first (a Gym Atlas choice; rule_017 states no preference);
--     in a major group, untied exercises with prime_mover_groups of 2 or
--     more next;
--     then equipment_rank, involvement from high to low, the number of
--     also-needed types, exercise_id.
--     rotation_pool: the candidates a plan rotates through, ranks 1 to
--     rotation_pool: the guided candidates when the group has two or more of
--     them, else all candidates.
--   Cardio rows: a cardio type is at a gym when one of the gym's equipment
--   names matched it and that name has a quantity above 0.
--     cardio_family: treadmill (also curved), elliptical, bike (upright,
--     recumbent, indoor cycle, air), rower, climber (stair climber, vertical
--     climber), ski erg, other. family_position: order of the family among
--     the gym's families, in that order; families: their number.
--     candidate_rank: order within the gym and family by equipment_type_id;
--     candidates: types of the family at the gym.
--     met: a ref_cardio_met value of the type inside the moderate range of
--     ref_program_rule (aerobic_intensity_moderate_met, rule_074: 3.0 to 5.9
--     METs). Among the type's rows in the range, a row whose description
--     says "moderate effort" or "moderate pace" and names no range (no
--     "light", "slow", "vigorous" or "to moderate") comes first, then the
--     lowest compendium_code. Empty when the type has no row in the range.
-- Core SQL only; rows sorted by gym_id, kind, group_position, family_position,
-- candidate_rank.
create or replace table int_session_candidates as
with
plan_group (muscle_group_id, group_tier, group_position) as (
    values
        ('grp_chest', 'major', 1),
        ('grp_upper_back', 'major', 2),
        ('grp_shoulders', 'major', 3),
        ('grp_front_thigh', 'major', 4),
        ('grp_back_thigh', 'major', 5),
        ('grp_glutes', 'major', 6),
        ('grp_core', 'major', 7),
        ('grp_biceps_front_arm', 'minor', 8),
        ('grp_triceps', 'minor', 9),
        ('grp_lower_back', 'minor', 10),
        ('grp_calves', 'minor', 11),
        ('grp_inner_thigh', 'minor', 12),
        ('grp_forearms', 'minor', 13)
),
at_gym as (
    select distinct m.gym_id, m.equipment_type_id
    from int_gym_equipment_match m
    join input_gym_equipment e on e.gym_id = m.gym_id and e.raw_name = m.raw_name
    where m.equipment_type_id is not null and e.quantity > 0
),
prime as (
    -- prime mover rows with the exercise's highest prime mover level
    select f.exercise_id, f.muscle_id, f.involvement, m.muscle_group_id,
           m.muscle_id = 'mus_quadriceps_femoris'
               or coalesce(m.part_of_muscle_id, '') = 'mus_quadriceps_femoris' as is_quad,
           max(f.involvement) over (partition by f.exercise_id) as top_involvement
    from fact_exercise_muscle f
    join dim_muscle m on m.muscle_id = f.muscle_id
    where f.role = 'prime mover'
),
not_led_by_quads as (
    -- a top prime mover in the front thigh group that is not a quadriceps head
    select distinct exercise_id
    from prime
    where involvement = top_involvement and muscle_group_id = 'grp_front_thigh' and not is_quad
),
top_mover as (
    -- one row per exercise and group that holds a top prime mover
    select
        exercise_id, muscle_group_id, min(muscle_id) as muscle_id, min(involvement) as involvement
    from prime
    where involvement = top_involvement
      and exercise_id not in (select exercise_id from not_led_by_quads)
    group by exercise_id, muscle_group_id
),
mover_groups as (
    select f.exercise_id, count(distinct m.muscle_group_id) as n
    from fact_exercise_muscle f
    join dim_muscle m on m.muscle_id = f.muscle_id
    where f.role = 'prime mover'
    group by f.exercise_id
),
used_type as (
    -- the type the gym does the exercise on: primary first, then the lowest alternative id
    select gym_id, exercise_id, equipment_type_id
    from (
        select g.gym_id, b.exercise_id, b.equipment_type_id,
               row_number() over (partition by g.gym_id, b.exercise_id
                                  order by case when b.requirement = 'primary' then 0 else 1 end,
                                           b.equipment_type_id) as rn
        from bridge_exercise_equipment b
        join at_gym g on g.equipment_type_id = b.equipment_type_id
        where b.requirement in ('primary', 'alternative')
    )
    where rn = 1
),
also_needed as (
    select exercise_id, count(*) as n
    from bridge_exercise_equipment
    where requirement = 'also needed'
    group by exercise_id
),
strength as (
    select
        a.gym_id,
        a.exercise_id,
        u.equipment_type_id,
        t.muscle_group_id,
        p.group_tier,
        p.group_position,
        t.muscle_id as top_muscle_id,
        t.involvement,
        k.n as prime_mover_groups,
        coalesce(n.n, 0) as also_needed_types,
        case q.category
            when 'selectorized' then 1
            when 'plate-loaded' then 2
            when 'cable' then 3
            when 'bodyweight station' then 4
            when 'bench or rack' then 5
            else 6
        end as equipment_rank,
        q.guided
    from int_gym_exercise_available a
    join dim_exercise e on e.exercise_id = a.exercise_id and e.tier <> 'cardio'
    join top_mover t on t.exercise_id = a.exercise_id
    join mover_groups k on k.exercise_id = a.exercise_id
    join plan_group p on p.muscle_group_id = t.muscle_group_id
    join used_type u on u.gym_id = a.gym_id and u.exercise_id = a.exercise_id
    join dim_equipment_type q on q.equipment_type_id = u.equipment_type_id
    left join also_needed n on n.exercise_id = a.exercise_id
),
tie as (
    -- tied_groups, each row's place among the tied groups, and the groups as one key
    select gym_id, exercise_id, muscle_group_id,
           count(*) over (partition by gym_id, exercise_id) as tied_groups,
           row_number() over (partition by gym_id, exercise_id order by group_position) as tie_place,
           string_agg(muscle_group_id, ' ') over (
               partition by gym_id, exercise_id order by group_position
               rows between unbounded preceding and unbounded following) as tie_key
    from strength
),
tie_turn as (
    -- exercises tied between the same groups at a gym, numbered from 0 in exercise_id order
    select gym_id, exercise_id,
           row_number() over (partition by gym_id, tie_key order by exercise_id) - 1 as turn
    from (select distinct gym_id, exercise_id, tie_key from tie)
),
ranked as (
    select *,
        row_number() over (partition by gym_id, muscle_group_id
                           order by case when guided then 0 else 1 end,
                                    case when group_tier = 'major' and prime_mover_groups >= 2
                                              and tied_groups = 1
                                         then 0 else 1 end,
                                    equipment_rank, involvement desc, also_needed_types,
                                    exercise_id) as candidate_rank,
        count(*) over (partition by gym_id, muscle_group_id) as candidates,
        count(*) filter (guided) over (partition by gym_id, muscle_group_id) as guided_candidates
    from (select *, count(*) over (partition by gym_id, exercise_id) as tied_groups from strength)
),
ranked_tie as (
    select r.*,
           ((t.tie_place - 1 - u.turn) % t.tied_groups + t.tied_groups) % t.tied_groups + 1 as tie_day
    from ranked r
    join tie t on t.gym_id = r.gym_id and t.exercise_id = r.exercise_id
              and t.muscle_group_id = r.muscle_group_id
    join tie_turn u on u.gym_id = r.gym_id and u.exercise_id = r.exercise_id
),
moderate_range as (
    select value_low as met_low, value_high as met_high
    from ref_program_rule
    where parameter = 'aerobic_intensity_moderate_met'
),
moderate_met as (
    select equipment_type_id, met
    from (
        select c.equipment_type_id, c.met,
               row_number() over (
                   partition by c.equipment_type_id
                   order by case when (lower(c.activity_description) like '%moderate effort%'
                                       or lower(c.activity_description) like '%moderate pace%')
                                      and lower(c.activity_description) not like '%light%'
                                      and lower(c.activity_description) not like '%slow%'
                                      and lower(c.activity_description) not like '%vigorous%'
                                      and lower(c.activity_description) not like '%to moderate%'
                                 then 0 else 1 end,
                            c.compendium_code) as rn
        from ref_cardio_met c
        cross join moderate_range r
        where c.met between r.met_low and r.met_high
    )
    where rn = 1
),
cardio as (
    select
        g.gym_id, g.equipment_type_id, q.guided, c.met,
        case
            when g.equipment_type_id like 'eqt_treadmill%' then 1
            when g.equipment_type_id = 'eqt_elliptical' then 2
            when g.equipment_type_id like 'eqt_bike_%' then 3
            when g.equipment_type_id = 'eqt_rower' then 4
            when g.equipment_type_id in ('eqt_stair_climber', 'eqt_vertical_climber') then 5
            when g.equipment_type_id = 'eqt_ski_erg' then 6
            else 7
        end as family_order
    from at_gym g
    join dim_equipment_type q on q.equipment_type_id = g.equipment_type_id and q.category = 'cardio'
    left join moderate_met c on c.equipment_type_id = g.equipment_type_id
),
cardio_ranked as (
    select *,
        case family_order
            when 1 then 'treadmill' when 2 then 'elliptical' when 3 then 'bike' when 4 then 'rower'
            when 5 then 'climber' when 6 then 'ski erg' else 'other'
        end as cardio_family,
        dense_rank() over (partition by gym_id order by family_order) as family_position,
        row_number() over (partition by gym_id, family_order order by equipment_type_id) as candidate_rank,
        count(*) over (partition by gym_id, family_order) as candidates
    from cardio
),
both_kinds as (
    select
        gym_id, 'strength' as kind, exercise_id, equipment_type_id, muscle_group_id, group_tier,
        group_position, top_muscle_id, involvement, prime_mover_groups, also_needed_types,
        equipment_rank, guided, candidate_rank, candidates,
        case when guided_candidates >= 2 then guided_candidates else candidates end as rotation_pool,
        null as cardio_family, null as family_position, null as families,
        null as met, tied_groups, tie_day
    from ranked_tie
    union all
    select
        gym_id, 'cardio', null, equipment_type_id, null, null,
        null, null, null, null, null,
        null, guided, candidate_rank, candidates,
        candidates,
        cardio_family, family_position,
        max(family_position) over (partition by gym_id),
        met, null, null
    from cardio_ranked
)
select
    gym_id, kind, exercise_id, equipment_type_id, muscle_group_id, group_tier,
    group_position::integer as group_position,
    top_muscle_id,
    involvement::integer as involvement,
    prime_mover_groups::integer as prime_mover_groups,
    also_needed_types::integer as also_needed_types,
    equipment_rank::integer as equipment_rank,
    guided,
    candidate_rank::integer as candidate_rank,
    candidates::integer as candidates,
    rotation_pool::integer as rotation_pool,
    cardio_family::varchar as cardio_family,
    family_position::integer as family_position,
    families::integer as families,
    met::decimal(4,1) as met,
    tied_groups::integer as tied_groups,
    tie_day::integer as tie_day
from both_kinds
order by gym_id, kind, group_position, family_position, candidate_rank;
