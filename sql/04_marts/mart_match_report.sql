-- mart_match_report: per gym and match method, how many distinct equipment
-- names (rows), how many units (quantity, summed from input_gym_equipment) and
-- the method's share of the gym's rows (shares sum to 1 per gym).
create or replace table mart_match_report as
with quantities as (
    select gym_id, raw_name, sum(quantity) as quantity
    from input_gym_equipment
    group by gym_id, raw_name
)
select
    m.gym_id,
    m.match_method,
    count(*) as "rows",
    sum(q.quantity)::bigint as quantity,
    count(*) / sum(count(*)) over (partition by m.gym_id) as share_of_rows
from int_gym_equipment_match m
left join quantities q using (gym_id, raw_name)
group by m.gym_id, m.match_method
order by m.gym_id, m.match_method;
