-- dim_muscle / dim_muscle_group keys: muscle_id null, duplicated or not
-- shaped like mus_<lowercase letters, digits, underscores>; muscle_group_id missing from dim_muscle_group;
-- part_of_muscle_id missing from dim_muscle or pointing at the row itself;
-- group ids null, duplicated or not shaped like grp_<same>.
select 'dim_muscle' as table_name, muscle_id as id, 'bad muscle_id' as problem
from dim_muscle
where muscle_id is null
   or not regexp_full_match(muscle_id, 'mus_[a-z0-9_]+')
   or muscle_id in (select muscle_id from dim_muscle group by muscle_id having count(*) > 1)
union all
select 'dim_muscle', muscle_id, 'muscle_group_id not in dim_muscle_group'
from dim_muscle
where muscle_group_id is null
   or muscle_group_id not in (select muscle_group_id from dim_muscle_group where muscle_group_id is not null)
union all
select 'dim_muscle', muscle_id, 'part_of_muscle_id not in dim_muscle'
from dim_muscle
where part_of_muscle_id is not null
  and (part_of_muscle_id = muscle_id
       or part_of_muscle_id not in (select muscle_id from dim_muscle where muscle_id is not null))
union all
select 'dim_muscle_group', muscle_group_id, 'bad muscle_group_id'
from dim_muscle_group
where muscle_group_id is null
   or not regexp_full_match(muscle_group_id, 'grp_[a-z0-9_]+')
   or muscle_group_id in (select muscle_group_id from dim_muscle_group group by muscle_group_id having count(*) > 1)
