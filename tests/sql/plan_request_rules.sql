-- input_plan_request rules. A request that breaks one gives no plan, so each
-- is a failing row here instead of a plan that is silently missing. A split
-- with other days per week than the schedule is not a failure: the plan is
-- built and every row is flagged "no sourced split for this many days".
--   1. gym_id is not in input_gym
--   2. schedule_id is not in dim_schedule
--   3. split_id is not in dim_split_template
--   4. the split has a day that is not full body (the builder plans full body
--      days only)
--   5. the same gym, schedule and split twice (every copy)
select r.gym_id, r.schedule_id, r.split_id, 'gym_id is not in input_gym' as problem
from input_plan_request r
where not exists (select 1 from input_gym g where g.gym_id = r.gym_id)
union all
select r.gym_id, r.schedule_id, r.split_id, 'schedule_id is not in dim_schedule'
from input_plan_request r
where not exists (select 1 from dim_schedule s where s.schedule_id = r.schedule_id)
union all
select r.gym_id, r.schedule_id, r.split_id, 'split_id is not in dim_split_template'
from input_plan_request r
where not exists (select 1 from dim_split_template t where t.split_id = r.split_id)
union all
select r.gym_id, r.schedule_id, r.split_id, 'split has a day that is not full body'
from input_plan_request r
where exists (select 1 from dim_split_template t
              where t.split_id = r.split_id and t.focus <> 'full body')
union all
select r.gym_id, r.schedule_id, r.split_id, 'request listed twice'
from input_plan_request r
where (select count(*) from input_plan_request x
       where x.gym_id = r.gym_id and x.schedule_id = r.schedule_id and x.split_id = r.split_id) > 1;
