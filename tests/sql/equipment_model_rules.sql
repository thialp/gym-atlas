-- ref_equipment_model rules: every product row names a manufacturer and a
-- product, points to an equipment type in dim_equipment_type, has an http(s)
-- product_url, and cites one manufacturer catalog row of ref_source
-- (src_catalog_<manufacturer>). The same manufacturer, line and product twice
-- is a duplicate.
select manufacturer, product_name, 'equipment_type_id not in dim_equipment_type' as problem
from ref_equipment_model
where equipment_type_id is null
   or equipment_type_id not in (select equipment_type_id from dim_equipment_type
                                where equipment_type_id is not null)
union all
select manufacturer, product_name, 'source is not a manufacturer catalog row'
from ref_equipment_model
where source_id is null
   or not starts_with(source_id, 'src_catalog_')
   or source_id not in (select source_id from ref_source where source_id is not null)
union all
select manufacturer, product_name, 'manufacturer or product_name missing'
from ref_equipment_model
where trim(coalesce(manufacturer, '')) = '' or trim(coalesce(product_name, '')) = ''
union all
select manufacturer, product_name, 'product_url is not an http(s) address'
from ref_equipment_model
where not regexp_full_match(coalesce(product_url, ''), 'https?://\S+')
union all
select m.manufacturer, m.product_name, 'duplicate product row'
from ref_equipment_model m
join (select manufacturer, coalesce(product_line, '') as product_line, product_name
      from ref_equipment_model
      group by all having count(*) > 1) d
  on d.manufacturer = m.manufacturer and d.product_line = coalesce(m.product_line, '')
 and d.product_name = m.product_name
