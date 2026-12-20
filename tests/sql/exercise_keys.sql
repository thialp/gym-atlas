-- dim_exercise / bridge_exercise_equipment keys: exercise_id null, duplicated or
-- not shaped like ex_<lowercase words of letters and digits joined by single
-- underscores>; name missing or entered twice; laterality (empty only on
-- out-of-scope rows), tier or in_scope outside the allowed set; fedb_id missing from stg_free_exercise_db or used
-- twice; source_id missing from ref_source; a row with a fedb_id that does not
-- cite src_free_exercise_db, or a row without one that does not cite a
-- manufacturer catalog row (src_catalog_<maker>). Bridge rows: exercise or
-- equipment type unknown, requirement outside the allowed set, or the same
-- exercise and type twice.
select 'dim_exercise' as table_name, exercise_id as id, 'bad exercise_id' as problem
from dim_exercise
where exercise_id is null
   or not regexp_full_match(exercise_id, 'ex_[a-z0-9]+(_[a-z0-9]+)*')
   or exercise_id in (select exercise_id from dim_exercise group by exercise_id having count(*) > 1)
union all
select 'dim_exercise', exercise_id, 'name missing or entered twice'
from dim_exercise
where trim(coalesce(name, '')) = ''
   or lower(name) in (select lower(name) from dim_exercise group by lower(name) having count(*) > 1)
union all
select 'dim_exercise', exercise_id, 'laterality, tier or in_scope not allowed'
from dim_exercise
where (laterality is null and in_scope) or laterality not in ('both', 'one side')
   or tier is null
   or tier not in ('machine guided', 'cable', 'basic free weight', 'bodyweight station', 'cardio')
   or in_scope is null
union all
select 'dim_exercise', exercise_id, 'fedb_id not in stg_free_exercise_db'
from dim_exercise
where fedb_id is not null
  and fedb_id not in (select fedb_id from stg_free_exercise_db)
union all
select 'dim_exercise', min(exercise_id), 'fedb_id used twice'
from dim_exercise
where fedb_id is not null
group by fedb_id
having count(*) > 1
union all
select 'dim_exercise', exercise_id, 'source_id not in ref_source'
from dim_exercise
where source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
union all
select 'dim_exercise', exercise_id, 'source does not fit fedb_id'
from dim_exercise
where (fedb_id is not null and source_id <> 'src_free_exercise_db')
   or (fedb_id is null and not starts_with(coalesce(source_id, ''), 'src_catalog_'))
union all
select 'bridge_exercise_equipment', exercise_id, 'exercise_id not in dim_exercise'
from bridge_exercise_equipment
where exercise_id is null
   or exercise_id not in (select exercise_id from dim_exercise where exercise_id is not null)
union all
select 'bridge_exercise_equipment', exercise_id, 'equipment_type_id not in dim_equipment_type'
from bridge_exercise_equipment
where equipment_type_id is null
   or equipment_type_id not in (select equipment_type_id from dim_equipment_type
                                where equipment_type_id is not null)
union all
select 'bridge_exercise_equipment', exercise_id, 'requirement not allowed'
from bridge_exercise_equipment
where requirement is null
   or requirement not in ('primary', 'alternative', 'also needed', 'optional')
union all
select 'bridge_exercise_equipment', exercise_id, 'exercise and type entered twice'
from bridge_exercise_equipment
group by exercise_id, equipment_type_id
having count(*) > 1
