-- alias_normalized: must equal normalize_name(alias) and must not be empty
-- (an alias of only punctuation would match every other empty name).
select alias, alias_normalized
from ref_equipment_alias
where alias_normalized is distinct from normalize_name(alias)
   or coalesce(alias_normalized, '') = ''
