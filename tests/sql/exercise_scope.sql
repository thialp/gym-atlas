-- dim_exercise scope rules. In-scope rows: movement_id missing from
-- dim_movement; not exactly one primary equipment type; a bench as primary type
-- outside the bodyweight-on-a-bench reasons, or one of those reasons without a
-- bench; a primary type with no exercises in this release (Smith machine, 4-way
-- neck, grip, stretch trainer); tier not the one its primary type's category
-- gives; start or end position empty or over 160 characters; name or tier
-- naming an out-of-scope lift (barbell, kettlebell, lunge, Romanian, swing,
-- snatch, clean, jump); scope_reason not one of the in-scope clauses. Out-of-scope rows:
-- scope_reason not starting "out: ", or any bridge_exercise_equipment row.
with primary_type as (
    select b.exercise_id, b.equipment_type_id, t.category
    from bridge_exercise_equipment b
    join dim_equipment_type t using (equipment_type_id)
    where b.requirement = 'primary'
),
in_scope as (
    select * from dim_exercise where in_scope
)
select exercise_id as id, 'movement_id not in dim_movement' as problem
from in_scope
where movement_id is null
   or movement_id not in (select movement_id from dim_movement where movement_id is not null)
union all
select e.exercise_id, 'not exactly one primary type'
from in_scope e
left join primary_type p using (exercise_id)
group by e.exercise_id
having count(p.equipment_type_id) <> 1
union all
select p.exercise_id, 'bench primary outside bodyweight-on-a-bench, or a type with no exercises'
from primary_type p
join in_scope e using (exercise_id)
where (p.category = 'bench or rack') <> starts_with(e.scope_reason, 'in: bodyweight, ')
   or p.equipment_type_id in ('eqt_smith_machine', 'eqt_neck_4_way', 'eqt_grip', 'eqt_stretch_trainer')
union all
select e.exercise_id, 'tier does not follow the primary type'
from in_scope e
join primary_type p using (exercise_id)
where e.tier <> case p.category
        when 'selectorized' then 'machine guided'
        when 'plate-loaded' then 'machine guided'
        when 'cable' then 'cable'
        when 'cardio' then 'cardio'
        when 'free weight' then 'basic free weight'
        when 'bodyweight station' then 'bodyweight station'
        when 'bench or rack' then 'bodyweight station'
    end
union all
select exercise_id, 'start or end position empty or too long'
from in_scope
where trim(coalesce(start_position, '')) = '' or trim(coalesce(end_position, '')) = ''
   or length(start_position) > 160 or length(end_position) > 160
union all
select exercise_id, 'name or tier names an out-of-scope lift'
from in_scope
where regexp_matches(name || ' ' || tier,
                     '\b(barbell|kettlebell|lunge|lunges|romanian|swing|swings|snatch|clean|jump|jumps)\b', 'i')
union all
select exercise_id, 'in-scope reason not an allowed clause'
from in_scope
where scope_reason is null
   or scope_reason not in ('in: machine guides the path', 'in: cable guides the path',
                           'in: dumbbell, seated', 'in: dumbbell, lying on a bench',
                           'in: dumbbell, supported', 'in: dumbbell, supported (upper back on a bench)',
                           'in: bodyweight station, supported', 'in: bodyweight, lying on a bench',
                           'in: bodyweight, seated on a bench')
union all
select exercise_id, 'out-of-scope reason does not start with "out: "'
from dim_exercise
where not in_scope and not starts_with(coalesce(scope_reason, ''), 'out: ')
union all
select b.exercise_id, 'out-of-scope exercise has equipment rows'
from bridge_exercise_equipment b
join dim_exercise e using (exercise_id)
where not e.in_scope
