-- dim_body_hex: one row per hex of the hex body map, per view (front, back,
-- deep_front, deep_back). Written by tools/make_body_hex.py from the outlines in
-- data/reference/sources/body_outlines.json. Each hex has one muscle_id (a
-- drawn leaf muscle) or one body_part. Tableau draws a hex at
-- x = col + 0.5 * (row % 2), y = -row * 0.866. depth runs from just above 0 at
-- the edge of a muscle or body part to 1 in its middle, so a map can shade it.
create or replace table dim_body_hex as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/dim_body_hex.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'view': 'varchar',
        'hex_id': 'varchar',
        'col': 'integer',
        'row': 'integer',
        'side': 'varchar',
        'muscle_id': 'varchar',
        'body_part': 'varchar',
        'is_outline': 'boolean',
        'depth': 'double'
    }
);
