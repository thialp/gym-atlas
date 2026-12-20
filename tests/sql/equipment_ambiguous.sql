-- ref_equipment_ambiguous: a name recorded as ambiguous must never also be an
-- alias (it would match one type with false confidence); name_normalized must
-- equal normalize_name(name) and not be empty; source_id must be in ref_source.
select name, name_normalized, 'also an alias' as problem
from ref_equipment_ambiguous
where name_normalized in (select alias_normalized from ref_equipment_alias
                          where alias_normalized is not null)
union all
select name, name_normalized, 'bad name_normalized'
from ref_equipment_ambiguous
where name_normalized is distinct from normalize_name(name)
   or coalesce(name_normalized, '') = ''
union all
select name, name_normalized, 'source_id not in ref_source'
from ref_equipment_ambiguous
where source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
