-- dim_body_hex joined to the muscle data. The drawing itself (sizes, pieces,
-- hex counts per view, one owner per hex) is tested in tests/test_body_outlines.py.
-- Returns: a hex whose muscle_id is not in dim_muscle; a hex drawn as a parent
-- muscle; an int_muscle_region row whose region has no hexes in its view; a
-- deep leaf with no deep_self row in its deep view; a fact_exercise_muscle row
-- that lights no region with hexes in a view where its muscle belongs (the
-- views of its side, all four for view both).
select h.view as key_a, h.muscle_id as key_b, null as key_c, 'hex muscle not in dim_muscle' as problem
from dim_body_hex h
where h.muscle_id is not null
  and h.muscle_id not in (select muscle_id from dim_muscle)
group by all
union all
select h.view, h.muscle_id, null, 'hex drawn as a parent muscle'
from dim_body_hex h
where h.muscle_id in (select part_of_muscle_id from dim_muscle where part_of_muscle_id is not null)
group by all
union all
select r.view, r.region_muscle_id, r.muscle_id, 'region has no hexes in its view'
from int_muscle_region r
where not exists (select 1 from dim_body_hex h
                  where h.view = r.view and h.muscle_id = r.region_muscle_id)
union all
select v.view, d.muscle_id, null, 'deep leaf without deep_self in its deep view'
from dim_muscle d
join (values ('deep_front', 'front'), ('deep_back', 'back')) v(view, side)
  on d.view in (v.side, 'both')
where d.layer = 'deep'
  and d.muscle_id not in (select part_of_muscle_id from dim_muscle where part_of_muscle_id is not null)
  and not exists (select 1 from int_muscle_region r
                  where r.muscle_id = d.muscle_id and r.view = v.view
                    and r.region_muscle_id = d.muscle_id and r.rule = 'deep_self')
union all
select f.exercise_id, f.muscle_id, v.view, 'fact row lights nothing in a view of its side'
from fact_exercise_muscle f
join dim_muscle d on d.muscle_id = f.muscle_id
join (values ('front', 'front'), ('back', 'back'), ('deep_front', 'front'), ('deep_back', 'back')) v(view, side)
  on d.view in (v.side, 'both')
where not exists (select 1 from int_muscle_region r
                  join dim_body_hex h on h.view = r.view and h.muscle_id = r.region_muscle_id
                  where r.muscle_id = f.muscle_id and r.view = v.view)
