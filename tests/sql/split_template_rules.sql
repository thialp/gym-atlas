-- dim_split_template rules: day_number runs from 1 to days_per_week; focus is
-- full body, upper body or lower body; applies_to is novice or intermediate;
-- the source is in ref_source; a split has one row per day (every copy of a
-- repeated day is returned).
select split_id, day_number, 'day_number outside 1 to days_per_week' as problem
from dim_split_template
where day_number is null or days_per_week is null or day_number < 1 or day_number > days_per_week
union all
select split_id, day_number, 'focus outside the list'
from dim_split_template
where focus is null or focus not in ('full body', 'upper body', 'lower body')
union all
select split_id, day_number, 'applies_to is not novice or intermediate'
from dim_split_template
where applies_to is null or applies_to not in ('novice', 'intermediate')
union all
select split_id, day_number, 'source_id not in ref_source'
from dim_split_template
where source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
union all
select split_id, day_number, 'day twice'
from dim_split_template
where (split_id, day_number) in (
    select (split_id, day_number) from dim_split_template group by all having count(*) > 1)
