-- dim_movement keys: movement_id null, duplicated or not shaped like
-- mov_<lowercase words of letters and digits joined by single underscores>;
-- joint or action missing; the same joint and action entered twice; plane
-- outside the allowed set; source_id missing from ref_source.
select movement_id as id, 'bad movement_id' as problem
from dim_movement
where movement_id is null
   or not regexp_full_match(movement_id, 'mov_[a-z0-9]+(_[a-z0-9]+)*')
   or movement_id in (select movement_id from dim_movement group by movement_id having count(*) > 1)
union all
select movement_id, 'joint or action missing'
from dim_movement
where trim(coalesce(joint, '')) = '' or trim(coalesce(action, '')) = ''
union all
select min(movement_id), 'joint and action entered twice'
from dim_movement
group by joint, action
having count(*) > 1
union all
select movement_id, 'plane not allowed'
from dim_movement
where plane is null or plane not in ('sagittal', 'frontal', 'transverse')
union all
select movement_id, 'source_id not in ref_source'
from dim_movement
where source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
