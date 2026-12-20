-- dim_schedule rules: days_per_week 1 to 7, strength_minutes 30, 45, 60 or 90,
-- cardio_minutes 0, 15, 30 or 45; schedule_id spells its values
-- (sch_<days>d_<strength>s_<cardio>c) and is unique (every copy is returned).
select schedule_id, 'days_per_week outside 1 to 7' as problem
from dim_schedule
where days_per_week is null or days_per_week not between 1 and 7
union all
select schedule_id, 'strength_minutes outside 30, 45, 60, 90'
from dim_schedule
where strength_minutes is null or strength_minutes not in (30, 45, 60, 90)
union all
select schedule_id, 'cardio_minutes outside 0, 15, 30, 45'
from dim_schedule
where cardio_minutes is null or cardio_minutes not in (0, 15, 30, 45)
union all
select schedule_id, 'schedule_id does not spell its values'
from dim_schedule
where schedule_id is distinct from
      'sch_' || days_per_week || 'd_' || strength_minutes || 's_' || cardio_minutes || 'c'
union all
select schedule_id, 'schedule_id twice'
from dim_schedule
where schedule_id in (select schedule_id from dim_schedule group by schedule_id having count(*) > 1)
