-- dim_movement: one row per joint movement (shoulder flexion, knee extension).
-- Written by tools/make_muscles.py. movement_id is mov_<joint>_<action>.
create or replace table dim_movement as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/dim_movement.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'movement_id': 'varchar',
        'joint': 'varchar',
        'action': 'varchar',
        'plane': 'varchar',
        'source_id': 'varchar'
    }
);

-- bridge_movement_muscle: one row per joint movement and muscle that produces
-- it, read off the action text of dim_muscle. role is prime mover or synergist.
create or replace table bridge_movement_muscle as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/bridge_movement_muscle.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'movement_id': 'varchar',
        'muscle_id': 'varchar',
        'role': 'varchar',
        'source_id': 'varchar'
    }
);
