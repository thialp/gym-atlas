-- dim_muscle_group: the 13 gym-facing muscle groups. Hand-authored CSV.
-- color is the group's hex body map color, written by tools/make_muscles.py.
create or replace table dim_muscle_group as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/dim_muscle_group.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'muscle_group_id': 'varchar',
        'name': 'varchar',
        'region': 'varchar',
        'display_order': 'integer',
        'color': 'varchar'
    }
);

-- dim_muscle: one row per muscle or named part of a muscle. Hand-authored CSV.
-- part_of_muscle_id points a named part (a head, a fiber group) at its parent
-- row. layer is surface or deep; a deep muscle names in shown_as_muscle_id the
-- surface muscle it is drawn under. Empty CSV cells load as NULL.
create or replace table dim_muscle as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/dim_muscle.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'muscle_id': 'varchar',
        'name': 'varchar',
        'common_name': 'varchar',
        'muscle_group_id': 'varchar',
        'part_of_muscle_id': 'varchar',
        'layer': 'varchar',
        'shown_as_muscle_id': 'varchar',
        'view': 'varchar',
        'uberon_id': 'varchar',
        'origin': 'varchar',
        'insertion': 'varchar',
        'action': 'varchar',
        'source_id': 'varchar'
    }
);
