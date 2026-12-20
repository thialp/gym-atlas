-- ref_source keys: source_id null, duplicated, or not starting with src_.
select source_id
from ref_source
where source_id is null
   or not starts_with(source_id, 'src_')
   or source_id in (
        select source_id from ref_source
        group by source_id having count(*) > 1
   )
