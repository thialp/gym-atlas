-- dim_equipment_type / ref_equipment_alias keys: equipment_type_id null,
-- duplicated or not shaped like eqt_<lowercase words of letters and digits joined by single underscores>,
-- or containing the word machine (except eqt_smith_machine, where it is part of the name);
-- name, guided or description missing; category outside the allowed set;
-- source_id missing from ref_source. Alias rows: equipment_type_id missing from
-- dim_equipment_type, alias_kind outside the allowed set, source_id missing
-- from ref_source, or the same alias row twice.
select 'dim_equipment_type' as table_name, equipment_type_id as id, 'bad equipment_type_id' as problem
from dim_equipment_type
where equipment_type_id is null
   or not regexp_full_match(equipment_type_id, 'eqt_[a-z0-9]+(_[a-z0-9]+)*')
   or (regexp_matches(equipment_type_id, '(^|_)machine(_|$)') and equipment_type_id <> 'eqt_smith_machine')
   or equipment_type_id in (select equipment_type_id from dim_equipment_type
                            group by equipment_type_id having count(*) > 1)
union all
select 'dim_equipment_type', equipment_type_id, 'name, guided or description missing'
from dim_equipment_type
where trim(coalesce(name, '')) = '' or guided is null or trim(coalesce(description, '')) = ''
union all
select 'dim_equipment_type', equipment_type_id, 'category not allowed'
from dim_equipment_type
where category is null
   or category not in ('selectorized', 'plate-loaded', 'cable', 'cardio', 'free weight',
                       'bench or rack', 'bodyweight station')
union all
select 'dim_equipment_type', equipment_type_id, 'source_id not in ref_source'
from dim_equipment_type
where source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
union all
select 'ref_equipment_alias', alias, 'equipment_type_id not in dim_equipment_type'
from ref_equipment_alias
where equipment_type_id is null
   or equipment_type_id not in (select equipment_type_id from dim_equipment_type
                                where equipment_type_id is not null)
union all
select 'ref_equipment_alias', alias, 'alias_kind not allowed'
from ref_equipment_alias
where alias_kind is null
   or alias_kind not in ('common name', 'brand line', 'placard text', 'function')
union all
select 'ref_equipment_alias', alias, 'source_id not in ref_source'
from ref_equipment_alias
where source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
union all
select 'ref_equipment_alias', alias_normalized, 'duplicate alias row'
from ref_equipment_alias
group by alias_normalized, equipment_type_id
having count(*) > 1
