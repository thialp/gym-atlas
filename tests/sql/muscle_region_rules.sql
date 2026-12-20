-- int_muscle_region and mart_library_exercise_region rules. Rollup: a view or
-- rule outside the allowed sets; the same muscle, view and region twice; a
-- region that is a parent muscle, or a deep muscle in a surface view; a muscle
-- with no region in front or back. Mart: the same exercise, view and region
-- twice; a level outside 1 to 3; a role outside the allowed set; a contributor
-- count below 1. The allowed views and rules change together with the views
-- list and the rules in sql/03_intermediate/int_muscle_region.sql.
select muscle_id as key_a, view as key_b, region_muscle_id as key_c, 'view or rule outside allowed values' as problem
from int_muscle_region
where view not in ('front', 'back', 'deep_front', 'deep_back')
   or rule not in ('self', 'part', 'shown_as', 'deep_self', 'covered')
union all
select muscle_id, view, region_muscle_id, 'duplicate muscle, view and region'
from int_muscle_region
group by muscle_id, view, region_muscle_id
having count(*) > 1
union all
select r.muscle_id, r.view, r.region_muscle_id, 'region is a parent muscle'
from int_muscle_region r
where r.region_muscle_id in (select part_of_muscle_id from dim_muscle where part_of_muscle_id is not null)
union all
select r.muscle_id, r.view, r.region_muscle_id, 'deep region in a surface view'
from int_muscle_region r
join dim_muscle d on d.muscle_id = r.region_muscle_id
where d.layer = 'deep' and r.view in ('front', 'back')
union all
select d.muscle_id, null, null, 'muscle with no region in front or back'
from dim_muscle d
where not exists (select 1 from int_muscle_region r
                  where r.muscle_id = d.muscle_id and r.view in ('front', 'back'))
union all
select exercise_id, view, region_muscle_id, 'duplicate exercise, view and region'
from mart_library_exercise_region
group by exercise_id, view, region_muscle_id
having count(*) > 1
union all
select exercise_id, view, region_muscle_id, 'level, role or contributor count outside allowed values'
from mart_library_exercise_region
where level not between 1 and 3
   or role not in ('prime mover', 'synergist', 'stabilizer')
   or contributing_count < 1
