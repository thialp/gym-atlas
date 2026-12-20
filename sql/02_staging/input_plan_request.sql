-- input_plan_request: the plans to build, one row per gym, schedule and split,
-- read from __SAMPLES_DIR__/plan_requests.csv (data/samples by default). A
-- missing file gives an empty table with the same columns, so a samples
-- directory with no requests builds empty plan marts.
set variable has_plan_requests = (
    select count(*) > 0 from glob('__SAMPLES_DIR__/plan_requests.csv')
);

create or replace table input_plan_request as
select * from query(
    case when getvariable('has_plan_requests') then
        'select * from read_csv(''__SAMPLES_DIR__/plan_requests.csv'',
            header = true, delim = '','', quote = ''"'', escape = ''"'',
            encoding = ''utf-8'',
            columns = {''gym_id'': ''varchar'', ''schedule_id'': ''varchar'', ''split_id'': ''varchar''})'
    else
        'select null::varchar as gym_id, null::varchar as schedule_id, null::varchar as split_id
         where false'
    end
);
