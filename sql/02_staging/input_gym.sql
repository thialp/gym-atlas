-- input_gym, input_gym_equipment: the sample gyms and their equipment names,
-- read from __SAMPLES_DIR__ (data/samples by default; tests point it at
-- tests/fixtures/samples). A missing file gives an empty table with the same
-- columns and types, so the build passes before any sample exists: glob()
-- says whether the file is there, and query() runs either the read or an
-- empty select.
set variable has_input_gym = (
    select count(*) > 0 from glob('__SAMPLES_DIR__/input_gym.csv')
);
set variable has_input_gym_equipment = (
    select count(*) > 0 from glob('__SAMPLES_DIR__/input_gym_equipment.csv')
);

create or replace table input_gym as
select * from query(
    case when getvariable('has_input_gym') then
        'select * from read_csv(''__SAMPLES_DIR__/input_gym.csv'',
            header = true, delim = '','', quote = ''"'', escape = ''"'',
            encoding = ''utf-8'',
            columns = {''gym_id'': ''varchar'', ''name'': ''varchar'', ''kind'': ''varchar''})'
    else
        'select null::varchar as gym_id, null::varchar as name, null::varchar as kind
         where false'
    end
);

create or replace table input_gym_equipment as
select * from query(
    case when getvariable('has_input_gym_equipment') then
        'select * from read_csv(''__SAMPLES_DIR__/input_gym_equipment.csv'',
            header = true, delim = '','', quote = ''"'', escape = ''"'',
            encoding = ''utf-8'',
            columns = {''gym_id'': ''varchar'', ''raw_name'': ''varchar'', ''quantity'': ''integer''})'
    else
        'select null::varchar as gym_id, null::varchar as raw_name, null::integer as quantity
         where false'
    end
);
