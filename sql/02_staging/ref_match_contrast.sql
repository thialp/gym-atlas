-- ref_match_contrast: pairs of single normalized words whose swap changes the
-- machine (abductor / adductor, incline / decline). Written by
-- tools/make_equipment.py. Fuzzy matching rejects a candidate alias that
-- differs from the gym name by one of these swaps.
create or replace table ref_match_contrast as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/ref_match_contrast.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'token_a': 'varchar',
        'token_b': 'varchar',
        'source_id': 'varchar'
    }
);
