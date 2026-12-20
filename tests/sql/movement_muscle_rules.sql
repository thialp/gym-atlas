-- bridge_movement_muscle rules: movement_id missing from dim_movement;
-- muscle_id missing from dim_muscle; role outside (prime mover, synergist);
-- source_id missing from ref_source; the same movement and muscle twice;
-- a movement in dim_movement with no prime mover. Named parts: a part's
-- movements are its own rows plus all of its parent's rows, so every part
-- must have a parent in dim_muscle and that union must not be empty.
select movement_id, muscle_id, 'movement_id not in dim_movement' as problem
from bridge_movement_muscle
where movement_id is null
   or movement_id not in (select movement_id from dim_movement where movement_id is not null)
union all
select movement_id, muscle_id, 'muscle_id not in dim_muscle'
from bridge_movement_muscle
where muscle_id is null
   or muscle_id not in (select muscle_id from dim_muscle where muscle_id is not null)
union all
select movement_id, muscle_id, 'role not allowed'
from bridge_movement_muscle
where role is null or role not in ('prime mover', 'synergist')
union all
select movement_id, muscle_id, 'source_id not in ref_source'
from bridge_movement_muscle
where source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
union all
select movement_id, muscle_id, 'movement and muscle entered twice'
from bridge_movement_muscle
group by movement_id, muscle_id
having count(*) > 1
union all
select movement_id, null, 'movement without a prime mover'
from dim_movement
where movement_id not in (select movement_id from bridge_movement_muscle
                          where role = 'prime mover' and movement_id is not null)
union all
select null, muscle_id, 'part whose parent is not in dim_muscle'
from dim_muscle
where part_of_muscle_id is not null
  and part_of_muscle_id not in (select muscle_id from dim_muscle where muscle_id is not null)
union all
select null, muscle_id, 'part with no movement of its own or from its parent'
from dim_muscle
where part_of_muscle_id is not null
  and part_of_muscle_id in (select muscle_id from dim_muscle where muscle_id is not null)
  and muscle_id not in (select muscle_id from bridge_movement_muscle where muscle_id is not null)
  and part_of_muscle_id not in (select muscle_id from bridge_movement_muscle where muscle_id is not null)
