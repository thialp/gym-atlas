-- dim_equipment_type: one row per generic, functional equipment type (not a
-- brand model). Written by tools/make_equipment.py. category is the form the
-- type most often takes in gyms; guided is true when the machine sets the path
-- of the movement (pads, lever arms, pulleys, pedals, a belt).
create or replace table dim_equipment_type as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/dim_equipment_type.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'equipment_type_id': 'varchar',
        'name': 'varchar',
        'category': 'varchar',
        'guided': 'boolean',
        'description': 'varchar',
        'source_id': 'varchar'
    }
);
