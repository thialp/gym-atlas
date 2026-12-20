-- int_session_candidates: what a plan can pick from at each gym. One row per
-- gym and available strength exercise (kind strength), and one row per gym and
-- cardio equipment type at the gym (kind cardio).
--   Strength rows: the exercises of int_gym_exercise_available outside the
--   cardio tier.
--     top_muscle_id: the exercise's top prime mover, the prime mover row of
--     fact_exercise_muscle with the highest involvement, then the lowest
--     muscle_id. muscle_group_id is that muscle's group.
--     equipment_type_id: the type the gym does the exercise on, the primary
--     type when it is at the gym, else the alternative type at the gym with
--     the lowest id.
--     equipment_rank: 1 selectorized, 2 plate-loaded, 3 cable, 4 bodyweight
--     station, 5 bench or rack, 6 free weight (the category of
--     equipment_type_id).
--     candidate_rank: order within the gym and muscle group, by
--     equipment_rank, then involvement from high to low, then the number of
--     also-needed types, then exercise_id.
--   Cardio rows: a cardio type is at a gym when one of the gym's equipment
--   names matched it and that name has a quantity above 0.
--     candidate_rank: order within the gym by equipment_type_id.
--     met: the ref_cardio_met value of the type's moderate row, the row whose
--     description says "moderate effort" or "moderate pace" and names neither
--     light nor vigorous; the lowest compendium_code when there are several;
--     empty when the type has no such row.
-- Core SQL only; rows sorted by gym_id, kind, muscle_group_id, candidate_rank.
create or replace table int_session_candidates as
with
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
        t.muscle_id as top_muscle_id,
        t.involvement,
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
    join dim_muscle m on m.muscle_id = t.muscle_id
    join used_type u on u.gym_id = a.gym_id and u.exercise_id = a.exercise_id
    join dim_equipment_type q on q.equipment_type_id = u.equipment_type_id
    left join also_needed n on n.exercise_id = a.exercise_id
),
moderate_met as (
    select equipment_type_id, met
    from (
        select equipment_type_id, met,
               row_number() over (partition by equipment_type_id order by compendium_code) as rn
        from ref_cardio_met
        where (lower(activity_description) like '%moderate effort%'
               or lower(activity_description) like '%moderate pace%')
          and lower(activity_description) not like '%light%'
          and lower(activity_description) not like '%vigorous%'
    )
    where rn = 1
),
cardio as (
    select g.gym_id, g.equipment_type_id, q.guided, c.met
    from at_gym g
    join dim_equipment_type q on q.equipment_type_id = g.equipment_type_id and q.category = 'cardio'
    left join moderate_met c on c.equipment_type_id = g.equipment_type_id
),
both_kinds as (
    select
        gym_id,
        'strength' as kind,
        exercise_id,
        equipment_type_id,
        muscle_group_id,
        top_muscle_id,
        involvement,
        also_needed_types,
        equipment_rank,
        guided,
        row_number() over (partition by gym_id, muscle_group_id
                           order by equipment_rank, involvement desc, also_needed_types,
                                    exercise_id)::integer as candidate_rank,
        count(*) over (partition by gym_id, muscle_group_id)::integer as candidates,
        null::decimal(4,1) as met
    from strength
    union all
    select
        gym_id,
        'cardio',
        null,
        equipment_type_id,
        null,
        null,
        null,
        null,
        null,
        guided,
        row_number() over (partition by gym_id order by equipment_type_id)::integer,
        count(*) over (partition by gym_id)::integer,
        met
    from cardio
)
select
    gym_id, kind, exercise_id, equipment_type_id, muscle_group_id, top_muscle_id,
    involvement::integer as involvement,
    also_needed_types::integer as also_needed_types,
    equipment_rank::integer as equipment_rank,
    guided, candidate_rank, candidates, met
from both_kinds
order by gym_id, kind, muscle_group_id, candidate_rank;
