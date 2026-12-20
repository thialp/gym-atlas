-- ref_equipment_ambiguous: names that could mean more than one equipment type
-- (or none). Written by tools/make_equipment.py. They are never aliases; a gym
-- name equal to one is reported as ambiguous instead of being fuzzy-matched.
-- name_normalized is computed here with normalize_name.
create or replace table ref_equipment_ambiguous as
select
    name,
    normalize_name(name) as name_normalized,
    reason,
    source_id
from read_csv(
    '__REPO_ROOT__/data/reference/ref_equipment_ambiguous.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'name': 'varchar',
        'reason': 'varchar',
        'source_id': 'varchar'
    }
);
