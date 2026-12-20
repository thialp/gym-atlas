-- ref_exercise_variant: variant_name empty, entered twice or equal to an
-- exercise name; fedb_id missing from stg_free_exercise_db, entered twice, or
-- also the fedb_id of a dim_exercise row; exercise_id missing from
-- dim_exercise; source_id not src_free_exercise_db.
select variant_name as id, 'variant_name empty, twice or an exercise name' as problem
from ref_exercise_variant
where trim(coalesce(variant_name, '')) = ''
   or lower(variant_name) in (select lower(variant_name) from ref_exercise_variant
                              group by lower(variant_name) having count(*) > 1)
   or lower(variant_name) in (select lower(name) from dim_exercise where name is not null)
union all
select variant_name, 'fedb_id unknown, twice or already an exercise row'
from ref_exercise_variant
where fedb_id is null
   or fedb_id not in (select fedb_id from stg_free_exercise_db)
   or fedb_id in (select fedb_id from ref_exercise_variant group by fedb_id having count(*) > 1)
   or fedb_id in (select fedb_id from dim_exercise where fedb_id is not null)
union all
select variant_name, 'exercise_id not in dim_exercise'
from ref_exercise_variant
where exercise_id is null
   or exercise_id not in (select exercise_id from dim_exercise where exercise_id is not null)
union all
select variant_name, 'source_id not src_free_exercise_db'
from ref_exercise_variant
where source_id is null or source_id <> 'src_free_exercise_db'
