# Gym Atlas

An open library of the machines at the gym and the muscles each one works, for people who are new to the gym. It has 90 machines, the names gyms use for them, a drawing of each, and 65 muscles.

[![Drawings of 24 of the 90 machines in the library](docs/images/equipment.png)](https://github.com/thialp/gym-atlas/raw/main/download/gym-atlas-library.zip)

## ⬇️ Download

**[Download everything (gym-atlas-library.zip)](https://github.com/thialp/gym-atlas/raw/main/download/gym-atlas-library.zip)**, under 1 MB: four files for Excel, Sheets or Tableau.

| File | What it holds |
|---|---|
| `gym-equipment.csv` | 90 machines, one per row, with the muscles they work (10 have none yet) |
| `gym-equipment-names.csv` | 1,758 names, each with its machine |
| `muscles.csv` | 65 muscles, with everyday and anatomical names |
| `my-gym-template.csv` | A one-column list for your own gym |

## Get started

1. Unzip the file.
2. Open `gym-equipment.csv` and find a machine.
3. Look up its `muscle_id` values in `muscles.csv`.

## Use it on your own gym

Replace the three examples in `my-gym-template.csv` with your equipment, one name per row, and find each name in `gym-equipment-names.csv`. A page that does this for you is coming.

## Go deeper

- **See the muscles on a body:** [How-To #5, the hex body map in Tableau](how-to/05-hex-body-map/)
- **Read more:** [how it is built](docs/how-it-works.md), [every table and column](docs/data_dictionary.md), [sources](docs/sources.md)
- **Add a name or a machine:** [the short steps](docs/add-equipment.md)

---

Gym Atlas states facts and does not coach. It does not replace a personal trainer, a physical therapist or a doctor. Built by Thiago Alpoin · [LinkedIn](https://www.linkedin.com/in/thiagoalpoin) · Code under the MIT License, data under CC BY 4.0.
