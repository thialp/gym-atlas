-- input_gym_keys: every sample gym has a non-null, unique gym_id and a kind
-- in the allowed list ('sample real', 'test fixture').
select gym_id, 'null gym_id' as problem
from input_gym
where gym_id is null
union all
select gym_id, 'appears ' || count(*) || ' times' as problem
from input_gym
where gym_id is not null
group by gym_id
having count(*) > 1
union all
select gym_id, 'bad kind ' || coalesce(kind, 'null') as problem
from input_gym
where kind is null or kind not in ('sample real', 'test fixture');
