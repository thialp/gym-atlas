-- alias_unique: an alias_normalized that points to more than one
-- equipment_type_id makes matching ambiguous.
select alias_normalized, count(distinct equipment_type_id) as type_count
from ref_equipment_alias
group by alias_normalized
having count(distinct equipment_type_id) > 1
