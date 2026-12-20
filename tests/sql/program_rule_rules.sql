-- ref_program_rule rules: rule_id is rule_ and three digits and unique;
-- parameter and unit are not empty; applies_to is novice or all; value_low is
-- not above value_high; the source is in ref_source and the row says where in
-- the source the value is; a Gym Atlas row (src_gym_atlas) is a stated
-- assumption and its note says so.
select rule_id, 'rule_id is not rule_ and three digits' as problem
from ref_program_rule
where not regexp_full_match(coalesce(rule_id, ''), 'rule_[0-9]{3}')
union all
select rule_id, 'rule_id twice'
from ref_program_rule
where rule_id in (select rule_id from ref_program_rule group by rule_id having count(*) > 1)
union all
select rule_id, 'parameter or unit empty'
from ref_program_rule
where trim(coalesce(parameter, '')) = '' or trim(coalesce(unit, '')) = ''
union all
select rule_id, 'applies_to is not novice or all'
from ref_program_rule
where applies_to is null or applies_to not in ('novice', 'all')
union all
select rule_id, 'value_low above value_high'
from ref_program_rule
where value_low > value_high
union all
select rule_id, 'source_id not in ref_source'
from ref_program_rule
where source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
union all
select rule_id, 'location empty'
from ref_program_rule
where trim(coalesce(location, '')) = ''
union all
select rule_id, 'Gym Atlas row not marked as an assumption'
from ref_program_rule
where source_id = 'src_gym_atlas'
  and not starts_with(coalesce(note, ''), 'Assumption, no source found.')
