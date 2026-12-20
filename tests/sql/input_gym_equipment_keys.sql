-- input_gym_equipment_keys: sample equipment rows have a gym_id and a
-- raw_name, (gym_id, raw_name) is unique, and every gym_id is in input_gym.
select gym_id, raw_name, 'null gym_id or raw_name' as problem
from input_gym_equipment
where gym_id is null or raw_name is null
union all
select gym_id, raw_name, 'appears ' || count(*) || ' times' as problem
from input_gym_equipment
where gym_id is not null and raw_name is not null
group by gym_id, raw_name
having count(*) > 1
union all
select e.gym_id, e.raw_name, 'gym_id not in input_gym' as problem
from input_gym_equipment e
where e.gym_id is not null
  and not exists (select 1 from input_gym g where g.gym_id = e.gym_id);
