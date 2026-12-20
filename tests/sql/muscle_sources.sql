-- dim_muscle sources: source_id missing from ref_source, or a uberon_id that
-- is not shaped like UBERON:0001234.
select muscle_id, source_id, uberon_id
from dim_muscle
where source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
   or (uberon_id is not null and not regexp_full_match(uberon_id, 'UBERON:[0-9]{7}'))
