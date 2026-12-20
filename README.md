# Gym Atlas

Every machine, every muscle: an open library for gym beginners.

## What it is

Gym Atlas is an open, downloadable library of gym machines, the muscles of the body and the exercises that link them. It is for people starting at a gym who don't know how the machines work and are shy to ask.

Today it is three things: the reference library (muscles, equipment types and their aliases, a catalog of exercises), the matching SQL that maps a gym's own equipment names to equipment types, and two sample gyms that the matching runs on. There is no app or page for it yet; you build it and read the CSVs.

It states facts and does not coach. There are no tips, no motivation lines and no technique advice. It is not a substitute for a personal trainer, a physical therapist or a doctor.

What is in it today:

- 13 muscle groups, such as chest, upper back, front thigh and calves.
- 47 surface muscle entries: 39 whole muscles and 8 named parts (for example the three parts of the deltoid). Each has where it starts, where it attaches and what it does, in our own words from Gray's Anatomy (1918), and 42 of them carry an Uberon anatomy id. Muscle actions follow the 1918 text in modern words, and they get a read by someone outside the project before the first release.
- 90 equipment types, from seated leg press to rowing machine, in 7 categories.
- 1757 aliases: the common names, brand lines and placard text that gyms use for those types. Most brand lines are written without model numbers ("Selection Leg Press", "Insignia Chest Press", "Life Fitness Leg Press"), so a beginner can type what the placard says.
- 469 manufacturer products from the current catalogs of 14 manufacturers (product and line names only), each mapped to its equipment type.
- 185 exercises in the library's scope: 47 on guided machines, 61 on cable stations, 50 with dumbbells on a bench, 11 on bodyweight stations or lying or seated on a bench, and 16 on cardio machines. Each names the equipment type it is done on, any other type that does the same exercise, and any second item it needs (the bench for dumbbell work). An adjustable bench stands in for a flat or upright utility bench, and a utility bench for a flat bench (ref_equipment_substitute). 158 come from free-exercise-db and 27 from manufacturer product names; 96 more free-exercise-db entries were judged and left out, each with the reason, and 49 variants (a grip, attachment or one-arm version) point to the exercise they belong to (ref_exercise_variant).
- 897 catalog exercises from free-exercise-db, as published.
- 2 sample gyms, with their equipment types and counts.

What is coming:

- You write your gym's equipment in your own words, and the library tells you what each machine is.
- A full table of which muscles each exercise works, and in what role.
- A body map drawn as thousands of small hexagons, front and back, colored by muscle group.
- A plan generator: pick days per week and session length, and get a weekly plan from the machines your gym has.
- A Tableau Public How-To that teaches the hex body map.
- A Claude artifact where anyone can build their own plan.

## How it is built

The library is a small data warehouse in DuckDB. Hand-authored CSVs and one pinned public dataset go in; SQL files run in order; data tests check every rule; flat CSV marts come out.

| Layer | Folder | What it holds |
|---|---|---|
| macros | sql/00_macros.sql | normalize_name and singular_name, used by staging and matching |
| raw | sql/01_raw/ | free-exercise-db exercises.json as loaded, at a pinned commit |
| staging | sql/02_staging/ | reference tables from data/reference/, the cleaned catalog, the sample gyms from data/samples/ |
| intermediate | sql/03_intermediate/ | int_gym_equipment_match: each sample gym name matched to an equipment type |
| marts | sql/04_marts/ | mart_match_report, exported to marts/ |
| tests | tests/sql/ | one SELECT per data rule; it returns the rows that break the rule, and zero rows is a pass |

Every table and column is described in [docs/data_dictionary.md](docs/data_dictionary.md).

ref_source.csv is edited by hand. The muscle, equipment and exercise CSVs are written by scripts in tools/ (make_muscles.py, make_equipment.py, make_exercises.py), and the data dictionary by tools/make_data_dictionary.py. Tests check that each committed file equals the script's output.

### How to build

Python 3.12 or later.

```
pip install -e ".[dev]"
python -m gym_atlas.build
pytest -q
```

`python -m gym_atlas.build` builds the database in memory, runs every data test, prints one line per test and writes the marts to marts/. It exits with an error when any data test returns rows. pytest runs the unit tests, which also build the database with the test fixtures and check each data rule against rows made to break it. GitHub Actions runs both on every push and pull request.

The free-exercise-db file is committed in data/raw/free_exercise_db/. `python -m gym_atlas.fetch` downloads it from a pinned commit and checks its sha256, so an upstream change cannot alter the catalog without notice. Its images are never downloaded. data/raw/free_exercise_db/SOURCE.md has the commit and the refresh steps.

### How matching works

Each equipment name a gym lists goes through these steps, in order. A name is never dropped: if no step matches it, it stays in the table as unmatched.

1. Normalize: accents are removed ("Élliptique" becomes "elliptique"), letters are lowercased, and every run of characters other than letters and digits becomes one space ("Leg-Press" becomes "leg press").
2. Exact alias: the normalized name equals a normalized alias. Score 1.0.
3. Ambiguous name: the name is in ref_equipment_ambiguous (for example "multi station" or "press"), so it could mean more than one type. It is left unmatched instead of guessed. The check uses singular forms on both sides, so "Rows" is as ambiguous as "row".
4. Fuzzy: both sides are reduced to singular forms (one trailing "s" is dropped from each word longer than 3 characters, so "curls" becomes "curl" and "abs" stays), then scored with Jaro-Winkler similarity. An alias is not a candidate when the two names differ by a contrast pair from ref_match_contrast, such as abductor and adductor or incline and decline. It is also not a candidate unless every word on each side has a close counterpart on the other side (Jaro-Winkler at least 0.88 word to word, the word "machine" ignored): "Seated Leg Extension" is never matched to "seated back extension", because "leg" has no counterpart. The best type needs a score of at least 0.90, and it must beat the best other qualifying type by at least 0.02. When two types are that close, the name is left unmatched.
5. Otherwise unmatched, with the best score that was left after the contrast filter and the word check.

An alias that points to two types would make matching ambiguous, so the build fails when that happens. A name listed as ambiguous can never also be an alias.

### Sources and licenses

From data/reference/ref_source.csv. "Studied only" sources were read to check coverage and supply no rows, text or structure.

| source_id | Source | License or terms | Use |
|---|---|---|---|
| src_free_exercise_db | [free-exercise-db: open public domain exercise dataset](https://github.com/yuhonas/free-exercise-db) | Unlicense | copied |
| src_grays_anatomy_1918 | [Anatomy of the Human Body (Gray's Anatomy, 20th edition, 1918)](https://archive.org/details/anatomyofhumanbo1918gray) | Public domain in the US | facts cited |
| src_uberon | [Uberon multi-species anatomy ontology](https://uberon.github.io/) | CC BY 3.0 (LICENSE file in github.com/obophenotype/uberon) | facts cited |
| src_compendium_2024 | [2024 Compendium of Physical Activities](https://pacompendium.com/) | Free to use; MET values must not be changed; cite the Compendium website or publication | facts cited |
| src_acsm_2026 | [ACSM 2026 position stand on resistance training prescription for healthy adults](https://acsm.org/resistance-training-guideline/) | (c) ACSM, all rights reserved; facts cited only | facts cited |
| src_manufacturer_catalogs | Manufacturer product catalogs | Manufacturer copyright; product names used as facts only | facts cited |
| src_sample_gym_survey | Sample gym equipment survey | CC BY 4.0 | copied |
| src_gym_atlas | Gym Atlas authored rows | CC BY 4.0 | copied |
| src_wger | [wger workout manager](https://wger.de) | Code AGPL-3.0-or-later; exercise data Creative Commons per entry (README at github.com/wger-project/wger) | studied only |
| src_exrx | [ExRx.net exercise and muscle directory](https://exrx.net/Notes/Legal) | All rights reserved; no modification or republishing without written permission | studied only |
| src_exercisedb | [ExerciseDB API](https://exercisedb.notion.site/ExerciseDB-API-Terms-of-Use-226983b728ca8090bf7be79564e4b356) | Proprietary API terms of use (terms page did not render); API code AGPL-3.0 (github.com/exercisedb/exercisedb-api) | studied only |
| src_musclewiki | [MuscleWiki API](https://musclewiki.com/api-terms) | All rights reserved; limited revocable API license, no redistribution (api.musclewiki.com/api-terms) | studied only |
| src_catalog_technogym | [Technogym product catalog: Selection 900, Biostrength, Pure Strength, cable stations, Skill and Excite+ lines](https://www.technogym.com/en-IN/category/selection-900/) | Product names cited as facts | facts cited |
| src_catalog_life_fitness | [Life Fitness product catalog: Insignia, Axiom, plate-loaded and cardio lines](https://www.lifefitness.com/en-gb/catalog/strength-training/selectorized/insignia-series) | Product names cited as facts | facts cited |
| src_catalog_hammer_strength | [Hammer Strength product catalog: plate-loaded and Hammer Strength Select lines](https://www.lifefitness.com/en-gb/catalog/strength-training/plate-loaded) | Product names cited as facts | facts cited |
| src_catalog_cybex | [Cybex product catalog: Eagle NX and Arc Trainer](https://www.lifefitness.com/en-us/cybex) | Product names cited as facts | facts cited |
| src_catalog_hoist | [Hoist Fitness product catalog: ROC-IT selectorized, ROC-IT plate loaded and HD dual lines](https://www.hoistfitness.com/collections/roc-it-selectorized) | Product names cited as facts | facts cited |
| src_catalog_matrix | [Matrix Fitness product catalog: Aura, Magnum, Go, Versa and cardio lines](https://us.matrixfitness.com/eng/strength/catalog) | Product names cited as facts | facts cited |
| src_catalog_precor | [Precor product catalog: Resolute, Vitality, Discovery, cable stations and cardio](https://www.precor.com/strength/selectorized) | Product names cited as facts | facts cited |
| src_catalog_nautilus | [Nautilus product catalog: Leverage, Instinct, Inspiration and plate-loaded lines](https://corehandf.com/collections/strength-training) | Product names cited as facts | facts cited |
| src_catalog_freemotion | [Freemotion product catalog: GENESIS, GENESIS DS, EPIC Selectorized and EPIC Plate Loaded](https://www.freemotionfitness.com/strength/) | Product names cited as facts | facts cited |
| src_catalog_star_trac | [Star Trac product catalog: cardio](https://corehandf.com/collections/star-trac) | Product names cited as facts | facts cited |
| src_macintosh_1986_multifidus | [The biomechanics of the lumbar multifidus (Macintosh and Bogduk, 1986)](https://doi.org/10.1016/0268-0033(86)90147-6) | Facts cited | facts cited |
| src_neumann_2010_hip | [Kinesiology of the hip: a focus on muscular actions (Neumann, 2010)](https://doi.org/10.2519/jospt.2010.3025) | Facts cited | facts cited |
| src_catalog_concept2 | [Concept2 product catalog: SkiErg](https://concept2.com/skierg/concept2-skierg) | Product names cited as facts | facts cited |
| src_catalog_versaclimber | [VersaClimber product catalog: SM Sport Model](https://versaclimber.com/product/sm-sport-model) | Product names cited as facts | facts cited |
| src_catalog_marpo | [Marpo Kinetics product catalog: VMX rope trainer](https://marpofitness.com/vmx) | Product names cited as facts | facts cited |
| src_catalog_scifit | [SciFit product catalog: StepOne recumbent stepper](https://www.lifefitness.com/en-us/catalog/cardio/stair-climbers-stepper-machines/stepone-recumbent-stepper) | Product names cited as facts | facts cited |

### Sample gyms

The two sample gyms are two US gym clubs, published only as "Sample club A" and "Sample club B, a large US club chain". The files in data/samples/ hold equipment type names and unit counts, nothing else: no club names, no raw machine names, no photos, positions or visit data. Only units that were confirmed in person are listed, so the samples are partial: they are not a full list of either club's equipment.

The sample files are checked by allow-lists, not by lists of forbidden words: a gym_id must be gym_sample_ and one lowercase letter (or the test fixture's gym_fixture), a gym name must be "Sample club" and one capital letter, optionally followed by ", a large US club chain", and every equipment name must be exactly an equipment type name. A data test fails the build if any sample row breaks one of these rules.

Because the sample files use type names, every sample row matches by exact alias today (marts/mart_match_report.csv: Sample club A has 24 equipment types and 38 units, Sample club B has 12 types and 12 units). The fuzzy and unmatched steps are tested with made-up names in tests/fixtures/samples/.

### How to contribute

Open a pull request. Every new row needs a source_id that is in ref_source, and that source needs a license; CI checks both and fails the build otherwise. A new alias must point to one equipment type only and must not be a name listed as ambiguous. For muscles, equipment and exercises, edit the lists in tools/make_muscles.py, tools/make_equipment.py or tools/make_exercises.py and run the script; for a new source, add a row to data/reference/ref_source.csv. Then run the build and the tests, and run tools/make_data_dictionary.py if a table or column changed.

Maintainers also run tools/check_private_terms.py before every push. It reads a private list of words that must never be published (kept outside the repo, given with --terms or the GYM_ATLAS_PRIVATE_TERMS_FILE variable), scans every tracked file and every commit message, and prints only counts and file paths. Without a terms file it skips. The pinned upstream data/raw/free_exercise_db/exercises.json is passed with --exclude, because its ordinary English text contains one listed term inside a longer word; that file is pinned by sha256 and never edited here.

### Licenses

- Code: MIT, see [LICENSE](LICENSE).
- Data under data/ and marts/: CC BY 4.0, see [DATA_LICENSE](DATA_LICENSE). Third-party material keeps its own license, recorded in ref_source.
- Uberon ids are from the Uberon anatomy ontology (github.com/obophenotype/uberon), licensed CC BY 3.0.
- The exercise catalog is from free-exercise-db by yuhonas (github.com/yuhonas/free-exercise-db), released under the Unlicense, which adapts and reworks wrkout/exercises.json (github.com/wrkout/exercises.json).
- Muscle origin, insertion and action are written from Gray's Anatomy of the Human Body, 20th edition (1918), which is in the public domain in the US.

The authored reference tables and the code were generated with Claude Code from rules designed by Thiago Alpoin, and checked by tests and review.
