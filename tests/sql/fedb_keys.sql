-- stg_free_exercise_db keys: fedb_id null or duplicated.
select fedb_id, 'null or duplicate fedb_id' as problem
from stg_free_exercise_db
where fedb_id is null
   or fedb_id in (select fedb_id from stg_free_exercise_db
                  where fedb_id is not null group by fedb_id having count(*) > 1)
