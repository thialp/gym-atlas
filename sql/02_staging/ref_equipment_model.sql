-- ref_equipment_model: one row per manufacturer product, mapped to the
-- equipment type it is. Written by tools/make_equipment.py from current
-- manufacturer catalog pages (product and line names only).
create or replace table ref_equipment_model as
select *
from read_csv(
    '__REPO_ROOT__/data/reference/ref_equipment_model.csv',
    header = true,
    delim = ',',
    quote = '"',
    escape = '"',
    encoding = 'utf-8',
    columns = {
        'manufacturer': 'varchar',
        'product_line': 'varchar',
        'product_name': 'varchar',
        'equipment_type_id': 'varchar',
        'product_url': 'varchar',
        'source_id': 'varchar'
    }
);
