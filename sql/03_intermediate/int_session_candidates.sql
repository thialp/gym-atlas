-- int_session_candidates: what a plan can pick from at each gym. One row per
-- gym and candidate strength exercise (kind strength), and one row per gym and
-- cardio equipment type at the gym (kind cardio).
--   Strength rows: the exercises of int_gym_exercise_available outside the
--   cardio tier.
--     top_muscle_id: the exercise's top prime mover, the prime mover row of
--     fact_exercise_muscle with the highest involvement, then the lowest
--     muscle_id. muscle_group_id is that muscle's group.
--     Front thigh: only an exercise whose top prime mover is the quadriceps
--     or one of its heads is a candidate. An exercise led by the iliopsoas or
--     the sartorius (a leg raise) is not a candidate; it stays in
--     int_gym_exercise_available.
--     group_tier, group_position: major groups first, in the order chest,
--     upper back, shoulders, front thigh, back thigh, glutes, core
--     (positions 1 to 7), then the minor groups biceps and front arm,
--     triceps, lower back, calves, inner thigh, forearms (8 to 13). Large
--     muscle groups before small ones is ref_program_rule rule_014.
--     equipment_type_id: the type the gym does the exercise on, the primary
--     type when it is at the gym, else the alternative type at the gym with
--     the lowest id.
--     prime_mover_groups: the number of muscle groups with a prime mover of
--     the exercise. Two or more stands for a multi-joint exercise
--     (rule_015, multi-joint before single-joint).
--     equipment_rank: 1 selectorized, 2 plate-loaded, 3 cable, 4 bodyweight
--     station, 5 bench or rack, 6 free weight (the category of
--     equipment_type_id).
--     candidate_rank: order within the gym and muscle group: guided
--     equipment first; in a major group, exercises with prime_mover_groups of
--     2 or more next; then equipment_rank, involvement from high to low, the
--     number of also-needed types, exercise_id.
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
--     met: the ref_cardio_met value of the type's moderate row. An exact row
--     comes first, one whose description says "moderate effort" or "moderate
--     pace" and names no range (no "light", "slow", "vigorous" or "to
--     moderate"); else a range row that includes moderate (any other row with
--     the word, such as "light to moderate" or "slow to moderate"); the
--     lowest compendium_code when there are several; empty when the type has
--     neither.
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
top_mover as (
    select exercise_id, muscle_id, involvement
    from (
        select exercise_id, muscle_id, involvement,
               row_number() over (partition by exercise_id
                                  order by involvement desc, muscle_id) as rn
        from fact_exercise_muscle
        where role = 'prime mover'
    )
    where rn = 1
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
        m.muscle_group_id,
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
    join dim_muscle m on m.muscle_id = t.muscle_id
    join plan_group p on p.muscle_group_id = m.muscle_group_id
    join used_type u on u.gym_id = a.gym_id and u.exercise_id = a.exercise_id
    join dim_equipment_type q on q.equipment_type_id = u.equipment_type_id
    left join also_needed n on n.exercise_id = a.exercise_id
    where m.muscle_group_id <> 'grp_front_thigh'
       or m.muscle_id = 'mus_quadriceps_femoris'
       or m.part_of_muscle_id = 'mus_quadriceps_femoris'
),
ranked as (
    select *,
        row_number() over (partition by gym_id, muscle_group_id
                           order by case when guided then 0 else 1 end,
                                    case when group_tier = 'major' and prime_mover_groups < 2
                                         then 1 else 0 end,
                                    equipment_rank, involvement desc, also_needed_types,
                                    exercise_id) as candidate_rank,
        count(*) over (partition by gym_id, muscle_group_id) as candidates,
        count(*) filter (guided) over (partition by gym_id, muscle_group_id) as guided_candidates
    from strength
),
moderate_met as (
    select equipment_type_id, met
    from (
        select equipment_type_id, met,
               row_number() over (
                   partition by equipment_type_id
                   order by case when (lower(activity_description) like '%moderate effort%'
                                       or lower(activity_description) like '%moderate pace%')
                                      and lower(activity_description) not like '%light%'
                                      and lower(activity_description) not like '%slow%'
                                      and lower(activity_description) not like '%vigorous%'
                                      and lower(activity_description) not like '%to moderate%'
                                 then 0 else 1 end,
                            compendium_code) as rn
        from ref_cardio_met
        where lower(activity_description) like '%moderate%'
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
        null as met
    from ranked
    union all
    select
        gym_id, 'cardio', null, equipment_type_id, null, null,
        null, null, null, null, null,
        null, guided, candidate_rank, candidates,
        candidates,
        cardio_family, family_position,
        max(family_position) over (partition by gym_id),
        met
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
    met::decimal(4,1) as met
from both_kinds
order by gym_id, kind, group_position, family_position, candidate_rank;
