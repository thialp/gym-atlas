-- ref_equipment_substitute: a type or substitute missing from
-- dim_equipment_type, a type listed as its own substitute, the same pair twice,
-- or source_id missing from ref_source.
select equipment_type_id as id, 'type or substitute not in dim_equipment_type' as problem
from ref_equipment_substitute
where equipment_type_id is null or substitute_type_id is null
   or equipment_type_id not in (select equipment_type_id from dim_equipment_type
                                where equipment_type_id is not null)
   or substitute_type_id not in (select equipment_type_id from dim_equipment_type
                                 where equipment_type_id is not null)
union all
select equipment_type_id, 'type is its own substitute'
from ref_equipment_substitute
where equipment_type_id = substitute_type_id
union all
select equipment_type_id, 'pair entered twice'
from ref_equipment_substitute
group by equipment_type_id, substitute_type_id
having count(*) > 1
union all
select equipment_type_id, 'source_id not in ref_source'
from ref_equipment_substitute
where source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
