-- ref_equipment_substitute: one row per equipment type and a type that can stand
-- in for it when an exercise lists it as also needed (an adjustable bench set
-- flat replaces a flat bench). Written by tools/make_equipment.py.
create or replace table ref_equipment_substitute as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/ref_equipment_substitute.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'equipment_type_id': 'varchar',
        'substitute_type_id': 'varchar',
        'source_id': 'varchar'
    }
);
