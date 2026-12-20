-- match_complete: every distinct (gym_id, raw_name) in input_gym_equipment has
-- exactly one row in int_gym_equipment_match (an unknown name
-- must stay as unmatched, never disappear). Also catches match rows with no
-- input row and match_method values outside the allowed list.
with
input_names as (select distinct gym_id, raw_name from input_gym_equipment),
match_counts as (
    select gym_id, raw_name, count(*) as n
    from int_gym_equipment_match
    group by gym_id, raw_name
)
select i.gym_id, i.raw_name, 'missing from match table' as problem
from input_names i
left join match_counts m using (gym_id, raw_name)
where m.n is null
union all
select gym_id, raw_name, 'appears ' || n || ' times' as problem
from match_counts
where n > 1
union all
select m.gym_id, m.raw_name, 'no input row' as problem
from match_counts m
anti join input_names i using (gym_id, raw_name)
union all
select gym_id, raw_name, 'bad match_method ' || coalesce(match_method, 'null') as problem
from int_gym_equipment_match
where match_method is null
   or match_method not in ('exact alias', 'fuzzy', 'unmatched')
union all
select gym_id, raw_name, 'match_method and equipment_type_id disagree' as problem
from int_gym_equipment_match
where (match_method = 'unmatched') <> (equipment_type_id is null)
