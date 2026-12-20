-- ref_cardio_met rules: every row points to a cardio equipment type, has a
-- 5-digit Compendium code and a MET above 0, cites the 2024 Compendium, and
-- has a description and an is_estimated flag. When exercise_id is set it is a cardio exercise whose
-- primary equipment type is the row's type. One code appears once per type.
select equipment_type_id, compendium_code, 'equipment_type_id is not a cardio type' as problem
from ref_cardio_met
where equipment_type_id is null
   or equipment_type_id not in (select equipment_type_id from dim_equipment_type
                                where category = 'cardio' and equipment_type_id is not null)
union all
select equipment_type_id, compendium_code, 'compendium_code is not 5 digits'
from ref_cardio_met
where not regexp_full_match(coalesce(compendium_code, ''), '[0-9]{5}')
union all
select equipment_type_id, compendium_code, 'met missing or not above 0'
from ref_cardio_met
where met is null or met <= 0
union all
select equipment_type_id, compendium_code, 'source is not the 2024 Compendium'
from ref_cardio_met
where coalesce(source_id, '') <> 'src_compendium_2024'
   or source_id not in (select source_id from ref_source where source_id is not null)
union all
select equipment_type_id, compendium_code, 'is_estimated missing'
from ref_cardio_met
where is_estimated is null
union all
select equipment_type_id, compendium_code, 'activity_description missing'
from ref_cardio_met
where trim(coalesce(activity_description, '')) = ''
union all
select c.equipment_type_id, c.compendium_code, 'exercise_id is not a cardio exercise done on this type'
from ref_cardio_met c
where c.exercise_id is not null
  and not exists (select 1 from dim_exercise e
                  join bridge_exercise_equipment b
                    on b.exercise_id = e.exercise_id and b.requirement = 'primary'
                  where e.exercise_id = c.exercise_id and e.tier = 'cardio'
                    and b.equipment_type_id = c.equipment_type_id)
union all
select c.equipment_type_id, c.compendium_code, 'duplicate type and code'
from ref_cardio_met c
join (select equipment_type_id, compendium_code from ref_cardio_met
      group by all having count(*) > 1) d
  on d.equipment_type_id = c.equipment_type_id and d.compendium_code = c.compendium_code
