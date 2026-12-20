-- samples_allow_list: the public sample files hold only allowed values, so
-- nothing else (a club name, a place, an inventory id, a raw machine name)
-- can enter them. Each rule is an allow-list, not a blocklist.
--   1. input_gym.name is 'Sample club X' or 'Sample club X, a large US club
--      chain', X one capital letter;
--   2. every gym_id, in input_gym and input_gym_equipment, is gym_sample_x
--      (x one lowercase letter) or exactly 'gym_fixture';
--   3. every input_gym_equipment raw_name is exactly a dim_equipment_type.name.
-- Rules 1 and 3 do not apply to the test fixture gym (gym_id 'gym_fixture'
-- with kind 'test fixture'), which holds made-up names on purpose.
with
fixture as (
    select gym_id from input_gym
    where gym_id = 'gym_fixture' and kind = 'test fixture'
)
select gym_id, 'input_gym' as source_table, 'name is not a sample club name' as problem
from input_gym
where gym_id not in (select gym_id from fixture)
  and not regexp_full_match(coalesce(name, ''), 'Sample club [A-Z](, a large US club chain)?')
union all
select gym_id, 'input_gym', 'gym_id is not an allowed sample id'
from input_gym
where not regexp_full_match(coalesce(gym_id, ''), 'gym_sample_[a-z]|gym_fixture')
union all
select gym_id, 'input_gym_equipment', 'gym_id is not an allowed sample id'
from input_gym_equipment
where not regexp_full_match(coalesce(gym_id, ''), 'gym_sample_[a-z]|gym_fixture')
union all
select e.gym_id, 'input_gym_equipment', 'raw_name is not an equipment type name'
from input_gym_equipment e
where coalesce(e.gym_id, '') not in (select gym_id from fixture)
  and not exists (
      select 1 from dim_equipment_type t where t.name = e.raw_name
  );
