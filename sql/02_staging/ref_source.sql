-- ref_source: one row per source of data, facts or study. Hand-authored CSV.
create or replace table ref_source as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/ref_source.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'source_id': 'varchar',
        'title': 'varchar',
        'publisher': 'varchar',
        'url': 'varchar',
        'license': 'varchar',
        'accessed_on': 'date',
        'use': 'varchar'
    }
);
