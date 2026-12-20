-- ref_cardio_met: MET values for the cardio equipment types, one row per
-- type and 2024 Compendium of Physical Activities code (several codes per type
-- for speeds, watts or effort levels). Written by tools/make_cardio_met.py;
-- MET values exactly as published; is_estimated marks the values the
-- Compendium shows as estimated.
create or replace table ref_cardio_met as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/ref_cardio_met.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'equipment_type_id': 'varchar',
        'compendium_code': 'varchar',
        'activity_description': 'varchar',
        'met': 'decimal(4,1)',
        'is_estimated': 'boolean',
        'exercise_id': 'varchar',
        'source_id': 'varchar'
    }
);
