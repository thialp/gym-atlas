# Add a name or a machine

Is a machine at your gym missing, or does it have a name the library doesn't know? You can tell us in an issue, or make the change yourself.

## Open an issue instead

You don't need to write code. [Open an issue](https://github.com/thialp/gym-atlas/issues/new) with:

1. The name on the machine or in your gym's list, as it is written.
2. The machine it is, from the `equipment_name` column of `gym-equipment.csv`. If none fits, say what the machine does in one sentence.
3. A link to the manufacturer's page, if you have one.

Leave out the name of your gym.

## Add a name

All names are written in one file, `tools/make_equipment.py`. The CSVs are its output, so don't edit them by hand.

1. Find the machine in the list `TYPES`. Each entry has five parts:

   | Part | Example | Goes to |
   |---|---|---|
   | id | `eqt_leg_extension` | `equipment_type_id` |
   | name | `leg extension` | `name` |
   | category | `selectorized` | `category` |
   | description | one plain sentence | `description` |
   | common names | `["leg extensions", "quad extension"]` | one row each in `ref_equipment_alias.csv` |

2. Add the new name to the common names. A brand's product name goes in the list `BRAND_LINES` instead, as `("Selection Leg Press", "eqt_leg_press_seated")`, without a model number.
3. Run the commands below.

A name can point to one machine only. If it could mean two, the script stops, and the name belongs in the list `AMBIGUOUS`.

## Add a machine

1. Add an entry to `TYPES` with the same five parts. The id starts with `eqt_`, then the movement or machine, then the form: `eqt_leg_press_seated`.
2. Add its drawing to a script in `tools/equipment_art/`. The style guide is [style.md](../tools/equipment_art/style.md). Every machine needs one, so if you can't draw it, open an issue.
3. To give it muscles, link it to an exercise in `tools/make_exercises.py`. Until then its muscle columns are blank.
4. Run the commands below.

## Run the commands

Python 3.12 or later, from the top folder of the repository:

```
pip install -e ".[dev]"
python tools/make_equipment.py
python -m gym_atlas.build
python tools/make_data_dictionary.py
python tools/make_library_download.py
pytest -q
```

If you added a machine, also run `python tools/make_equipment_picture.py` (it needs playwright), because the front-page picture states the number of machines. If you changed an exercise, run `python tools/make_exercises.py` after the second line. The tests name any count in the README, in `docs/` or in `tests/` that has to change. Update it and open a pull request with all the changed files. The full rules are in [how the library is built](how-it-works.md#how-to-contribute).
