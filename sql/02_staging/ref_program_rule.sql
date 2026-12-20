-- ref_program_rule: one row per program parameter and source (sets per
-- exercise, repetitions, rest, sessions per week, aerobic minutes), with the
-- value range as the source states it and where it was read. Stated Gym Atlas
-- assumptions (src_gym_atlas) fill values no source gives. Written by
-- tools/make_program_rules.py.
create or replace table ref_program_rule as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/ref_program_rule.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'rule_id': 'varchar',
        'parameter': 'varchar',
        'value_low': 'decimal(6,1)',
        'value_high': 'decimal(6,1)',
        'unit': 'varchar',
        'applies_to': 'varchar',
        'source_id': 'varchar',
        'location': 'varchar',
        'note': 'varchar'
    }
);

-- dim_split_template: one row per split and day of its week, with the body
-- focus of that day. Only splits a source names. Written by
-- tools/make_program_rules.py.
create or replace table dim_split_template as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/dim_split_template.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'split_id': 'varchar',
        'days_per_week': 'integer',
        'day_number': 'integer',
        'focus': 'varchar',
        'applies_to': 'varchar',
        'source_id': 'varchar',
        'location': 'varchar',
        'note': 'varchar'
    }
);

-- dim_schedule: one row per plan input a person can pick: days per week,
-- strength minutes and cardio minutes per day. Written by
-- tools/make_program_rules.py.
create or replace table dim_schedule as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/dim_schedule.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'schedule_id': 'varchar',
        'days_per_week': 'integer',
        'strength_minutes': 'integer',
        'cardio_minutes': 'integer'
    }
);
