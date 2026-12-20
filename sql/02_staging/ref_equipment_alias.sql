-- ref_equipment_alias: names people and placards use for each equipment type.
-- Written by tools/make_equipment.py. alias_normalized is computed here with
-- normalize_name (sql/00_macros.sql), never typed by hand; matching joins on it.
create or replace table ref_equipment_alias as
select
    alias,
    normalize_name(alias) as alias_normalized,
    equipment_type_id,
    alias_kind,
    source_id
from read_csv(
    '__REPO_ROOT__/data/reference/ref_equipment_alias.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'alias': 'varchar',
        'equipment_type_id': 'varchar',
        'alias_kind': 'varchar',
        'source_id': 'varchar'
    }
);
