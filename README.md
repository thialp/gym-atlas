# Gym Atlas

Every machine, every muscle: an open library for gym beginners.

## What it is

Gym Atlas is an open, downloadable library of gym machines, the muscles of the body and the exercises that link them. It is for people starting at a gym who don't know how the machines work and are shy to ask.

Today it holds the reference library (muscles, joint movements, equipment types with their aliases and products, a catalog of exercises), a table of which muscles each exercise works and how hard, the data for a hex body map that shows those muscles on the body, a drawing of every equipment type, the matching SQL that maps a gym's own equipment names to equipment types, program rules from cited sources with a plan builder that turns a gym's equipment and a schedule into a weekly plan, and two sample gyms that the matching and the plan builder run on. There is no public app or page for it yet; you build it and read the CSVs.

It states facts and does not coach. There are no tips, no motivation lines and no technique advice. It is not a substitute for a personal trainer, a physical therapist or a doctor.

## What is in the library today

- 13 muscle groups, such as chest, upper back, front thigh and calves.
- 65 muscle entries: 47 surface entries (39 whole muscles and 8 named parts, for example the three parts of the deltoid) and 18 deep entries (15 whole muscles and 3 named parts), such as the rotator cuff and the deep hip rotators. The front and back views of the body map cannot show a deep muscle, so each deep entry names the surface muscle over it, which those views light in its place; the deep views draw it where it lies. Each entry has where the muscle starts, where it attaches and what it does, in our own words from Gray's Anatomy (1918), and 59 carry an Uberon anatomy id. Muscle actions follow the 1918 text in modern words, and they get a read by someone outside the project before the first release.
- 41 joint movements, such as shoulder flexion and knee extension, and 141 movement-to-muscle rows that say which muscles produce each movement, as prime mover or synergist. A named part has the movements of its own rows and of its parent's rows.
- 90 equipment types, from seated leg press to rowing machine, in 7 categories.
- 90 equipment drawings, one per equipment type, at data/reference/images/equipment/<equipment_type_id>.svg. They are our own drawings of a generic machine of each type, with no brand and no text, written by the scripts in tools/equipment_art/. They sit under data/, so DATA_LICENSE covers them: CC BY 4.0.
- 1758 aliases: the common names, brand lines and placard text that gyms use for those types. Most brand lines are written without model numbers ("Selection Leg Press", "Insignia Chest Press", "Life Fitness Leg Press"), so a beginner can type what the placard says.
- 469 manufacturer products from the current catalogs of 14 manufacturers (product and line names only), each mapped to its equipment type (ref_equipment_model).
- 185 exercises in the library's scope: 47 on guided machines, 61 on cable stations, 50 with dumbbells on a bench, 11 on bodyweight stations or lying or seated on a bench, and 16 on cardio machines. Each names its primary equipment type, any alternative type that does the same exercise, and any second item it also needs (the bench for dumbbell work). An adjustable bench stands in for a flat bench or an upright utility bench (ref_equipment_substitute); a utility bench, a seat with a fixed back, does not replace a flat bench. 158 come from free-exercise-db and 27 from manufacturer product names; 96 more free-exercise-db entries were judged and left out, each with the reason, and 49 variants (a grip, attachment or one-arm version) point to the exercise they belong to (ref_exercise_variant).
- 1086 exercise-to-muscle rows (fact_exercise_muscle) for the 185 exercises: 420 prime mover, 557 synergist and 109 stabilizer rows. Involvement is 3 on 163 rows, 2 on 362 and 1 on 561. 461 rows rest on EMG (86 from systematic reviews and 375 from single studies) and 625 on anatomy; 139 of the 185 exercises have at least one EMG row.
- 1070 readings in data/reference/sources/exercise_muscle_evidence.csv, the public file the exercise-to-muscle rows are worked out from. A reading is one exercise, muscle and source, with the number the source reports and our one-line finding.
- 60 cited papers, each its own row in ref_source with a DOI or PubMed Central link. 53 of them have EMG readings in the evidence file, 2 (Macintosh 1986, Neumann 2010) are the source of muscle actions, and 5 are the source of program rules. 51 of the papers with readings are the source of at least one exercise-to-muscle row; the readings of the other 4 lost to a stronger reading for the same exercise and muscle, and they stay in the evidence file.
- 49 cardio MET values from the 2024 Compendium of Physical Activities (ref_cardio_met) for 10 of the 15 cardio machine types, by speed, watts or effort, with each value exactly as published. The other 5 (recumbent bike, recumbent stepper, vertical climber, rope trainer, pedal stepper) have no Compendium row that names them.
- 897 catalog exercises from free-exercise-db, as published.
- 2 sample gyms, with their equipment types and counts.
- 65 program rules (ref_program_rule) for the plan builder: sets, repetitions, rest, sessions per week and aerobic minutes, each with the range its source gives and where in the source it was read. 63 rows cite 6 sources (ACSM position stands, the US physical activity guidelines, a meta-analysis and a review), and 2 are stated Gym Atlas assumptions for values no source gives: the seconds a repetition takes and the changeover time between exercises. The table holds parameters, not advice.
- 3 split templates that a source names (dim_split_template) and 112 schedules a person can pick (dim_schedule): days per week, strength minutes and cardio minutes per day.
- The exercises each sample gym's equipment allows (int_gym_exercise_available): 77 at Sample club A and 52 at Sample club B. A gym with no bench gets no exercise that needs one.
- A hex body map (dim_body_hex) in 4 views of 7174 hexes each, with 27 drawn muscles in front, 24 in back, 35 in deep_front and 32 in deep_back. mart_library_exercise_region has 2392 rows, one per exercise, view and drawn region it lights.
- Three library marts for Tableau and the coming artifact, plus the body table: marts/mart_library_exercise_muscle.csv, marts/mart_library_coverage.csv, marts/mart_library_exercise_region.csv and data/reference/dim_body_hex.csv.

## How the exercise-to-muscle levels are derived

Each row of fact_exercise_muscle gives a muscle a role in an exercise (prime mover, synergist or stabilizer) and an involvement level: 1 low, 2 moderate, 3 high. The levels are never typed by hand. tools/make_exercise_muscle.py works them out from the readings in the evidence file, by these rules in this order.

1. Bands. Most EMG studies report a muscle's activity as a share of its maximal voluntary contraction (%MVIC). 60% or more is level 3, 30 to 59% is level 2, under 30% is level 1. When a source gives a range, the reading holds the midpoint; when it pools several studies, the mean.
2. Ranks. Some sources only rank the muscles they recorded. The top-ranked muscle gets 3, the second 2, the rest 1. When the studies in a review disagree by a band or more and the review ranks the muscle, the rank is used.
3. Loaded lifts. The top-ranked prime mover of a loaded gym exercise (a repetition-maximum load, or 60% of one-repetition maximum and above) gets 3, when the source recorded at least two muscles. At a light test load, a study's top-ranked prime mover still gets at least 2.
4. Caps. A lab measurement of the joint movement, and a cardio machine at a light steady effort, give at most 2. A study of an unassisted exercise used for an assisted machine drops one level, never below 1. A stabilizer always sits below the exercise's highest prime mover, and never below 1.
5. Evidence order. When two sources cover the same exercise and muscle, the table keeps one row: a systematic review of EMG studies first, then a single EMG study, then anatomy. At equal evidence the higher level wins. A study of the loaded gym exercise outranks a review reading of an unloaded version.
6. Parts. An exercise never lists a parent muscle beside one of its parts. A part (a deltoid head, one quadriceps muscle) is used when a study names it, otherwise the parent.
7. Consistency groups. Exercises that are the same movement on equivalent equipment, such as the flat, seated, decline and cable chest presses, or the fly, pec deck and cable crossover, take the same role and level for every muscle they share, from the row with the stronger evidence. No muscle is added to an exercise this way.
8. Anatomy. A muscle with no study for an exercise gets its role from the movement-to-muscle rows and at most level 2 as a prime mover and 1 as a synergist or stabilizer, never above the exercise's highest EMG level. Twins: when a study recorded one muscle of a pair that does the same work in the exercise and not the other, the other muscle keeps its anatomy role and is filed with twin_of naming the measured muscle. It takes the measured muscle's level when that is lower, and never a higher one. Twins are used for the hamstrings (semimembranosus beside a measured semitendinosus, and on the machine leg curls both beside a measured biceps femoris) and on the stair climber for rectus femoris and vastus intermedius beside a measured vastus lateralis. On the cable pull-through, the elliptical, the upright bike and the indoor cycle the measured hamstring is at 1, so the twin prime movers there are at 1 too, below the anatomy level of 2.

The levels describe the loads the studies used. They are not a measure for one person, and they are not advice on what to train.

A level comes from the readings cited for that exercise, so it compares the muscles inside one exercise. It is not a ranking across exercises. Two exercises compare only when both rows rest on the same kind of evidence: the machine leg curls show the hamstrings at 2 from a review of one muscle, while the kickbacks show biceps femoris at 3 from a study of several muscles, and that gap reflects the sources, not the exercises.

## How to read a row

This is one row of marts/mart_library_exercise_muscle.csv, cut to the main columns:

| exercise_name | primary_equipment_type_name | muscle_name | muscle_group_name | role | involvement | evidence | source_id |
|---|---|---|---|---|---|---|---|
| Seated leg press | seated leg press | vastus lateralis | front thigh | prime mover | 3 | emg review | src_martin_fuentes_2020_leg_press |

It reads: on the seated leg press, the vastus lateralis (the outer quad, a part of the quadriceps) is a prime mover at level 3 (high). A systematic review of leg press EMG studies set the level, and its DOI is in ref_source. The full row also has the alternative and also-needed equipment types, the muscle's layer and view, and map_muscle_id, the surface muscle a body map lights for the row. The exercise is available at a gym that has its primary type or any alternative, and every also-needed item or one of its substitutes.

mart_library_coverage counts, for every equipment type, muscle and source, how many exercises or rows it has, zero included. A muscle with no exercise yet shows 0 in its three role rows.

## Hex body map

dim_body_hex (data/reference/dim_body_hex.csv) is the human body drawn as small hexagons, one row per hex. It has four views on one shared grid:

| view | What it shows |
|---|---|
| front | the surface muscles seen from the front |
| back | the surface muscles seen from behind |
| deep_front | the deep muscles of the front where they lie (vastus intermedius, pectoralis minor, psoas major and iliacus, among others), and the front surface muscles everywhere else |
| deep_back | the deep muscles of the back where they lie (the rhomboids, supraspinatus, multifidus, gluteus minimus, among others), and the back surface muscles everywhere else |

Each hex belongs to one drawn muscle (muscle_id) or to one non-muscle part (body_part: body, head, neck, hand, foot, knee, elbow, wrist, ankle or spine). Only leaf muscles are drawn: the deltoid shows as its three heads, the pectoralis major as its two heads and the quadriceps as its four muscles. The person's right half is drawn and mirrored, so side is left, right or center and the two halves always match. depth runs from just above 0 at the edge of a muscle or body part to 1 in its middle, so a map can shade each muscle lighter in its middle and darker at its edge.

How a beginner reads it: pick an exercise and a view. The hexes of the muscles the exercise works are filled with their group color, and the higher the level, the stronger the fill (1 low, 2 moderate, 3 high). The rest of the body stays gray. The front view faces you, so the person's right side is on your left; the back view shows the person from behind. A deep view shows what lies under the surface muscles.

mart_library_exercise_region lights the map. It has one row per exercise, view and drawn region, with the highest level and the strongest role of the exercise-to-muscle rows that land on that region. int_muscle_region holds the five rules that map each muscle to the regions it lights in each view (self, deep_self, shown_as, covered and part, described in the [data dictionary](docs/data_dictionary.md#int_muscle_region)). A deep muscle in a front or back view lights the surface muscle over it. In deep_front, rectus femoris has no hexes of its own, because vastus intermedius is drawn over all of it, so a rectus femoris row lights vastus intermedius there.

Colors: dim_muscle_group.color holds one color per group, 13 in all. Draw every body_part hex in the body gray #d4d4d4; every group color has at least 3:1 contrast against it. Groups whose hexes touch on the body differ by at least 8 (OKLab delta E x 100) under simulated protan, deutan and tritan vision, and by at least 15 in normal vision. Some pairs that never touch are closer, so legends and tooltips show the group name. dim_muscle_group.color is the same in the deep views, and a deep muscle takes its group's color. A darker shade where dim_muscle.layer is deep is an optional display choice that Tableau and the artifact may use to tell deep regions apart.

### How to draw it in Tableau

1. Connect to data/reference/dim_body_hex.csv and marts/mart_library_exercise_region.csv. Relate them on view = view and muscle_id = region_muscle_id, so every hex stays and only the lit ones get a level. Add data/reference/dim_muscle.csv on muscle_id and data/reference/dim_muscle_group.csv on muscle_group_id for the group and its color.
2. Make two calculated fields: x = col + 0.5 * (row % 2) and y = -row * 0.866. In Tableau they read [col] + 0.5 * ([row] % 2) and -[row] * 0.866. Odd rows sit half a hex to the right, and rows are 0.866 hex widths apart.
3. Put x on Columns and y on Rows as continuous (green) pills, as dimensions. Set the mark type to Shape and use a pointy-top hexagon image as a custom shape (in My Tableau Repository, Shapes). A custom shape takes the mark color only when it is a solid single-color PNG with a transparent background. Size the marks until neighbors just touch.
4. Fix both axes (Edit Axis, Fixed) to the same range in every view, so the body keeps its proportions and does not jump when the view or the exercise changes.
5. Put hex_id on Detail and view (from dim_body_hex) on Filters, one value at a time. Pick the exercise with a parameter, not a filter: a filter on exercise_name drops the hexes the exercise does not light. Make a field lit level = MAX(IF [exercise_name] = [Exercise] THEN [level] END), where [Exercise] is the parameter.
6. Tableau does not read hex codes from the data, so the gray needs a calculated field and the colors are set by hand. Make a field color key = IF ISNULL([lit level]) THEN "none" ELSE ATTR([muscle_group_id]) END (lit level is an aggregate, so the group needs ATTR), put it on Color, and in Edit Colors give each group its dim_muscle_group.color and "none" the body gray #d4d4d4 (or load the colors as a .tps palette in Preferences.tps).
7. Show the level through the color key too: color key = IF ISNULL([lit level]) THEN "none" ELSE ATTR([muscle_group_id]) + " " + STR([lit level]) END gives each group three keys, one per level. In Edit Colors give each group three shades of its color, light for 1 and the full dim_muscle_group.color for 3. When the map shows one muscle or one group, a sequential palette on lit level works as well.

These steps are written from the Tableau documentation. The How-To below draws the body another way, from a GeoJSON file on Tableau map layers.

How-To #5 builds this body on Tableau map layers: [how-to/05-hex-body-map/README.md](how-to/05-hex-body-map/README.md).

data/reference/body_layers.geojson holds the same body as shapes for Tableau map layers, in longitude and latitude: every hex, each muscle piece per side, the body parts, a pop-out and a shadow of each piece, the outline of each surface muscle for the deep view and a callout line per side, built by tools/make_body_geojson.py from dim_body_hex.

The outlines are our own drawing, with Gray's Anatomy (1918, public domain in the US) as the anatomical reference; no copyrighted figure was traced. tools/make_body_hex.py fills the grid from data/reference/sources/body_outlines.json, and tools/body/outline_format.md describes the outline format. The counts in the library section above are tested, and so is the drawing: every hex has one owner, each drawn muscle has at least 12 hexes per side (8 for deep and forearm muscles), each view holds 3,000 to 15,000 hexes, every deep muscle has hexes in its deep view, and every exercise-to-muscle row lights a drawn region in each view of its side.

## Weekly plans for the sample gyms

The plan builder turns the exercises a gym's equipment allows and a schedule into a week that repeats. The plans to build are listed in data/samples/plan_requests.csv, one row per gym, schedule and split. It holds 4 requests, 2 for each sample gym: 3 days a week with 45 strength minutes and 30 cardio minutes a day, and 2 days a week with 60 strength minutes and no cardio. The tables hold what the rules give, not advice.

- Rule values come from ref_program_rule. A strength row has 2 sets of 8 to 12 repetitions with 90 seconds of rest. One exercise takes 5.0 minutes: 2 sets of 10 repetitions at 3 seconds each, the rest after each set, and 60 seconds to change over. Minutes are rounded down to 0.1. A day never holds more exercises than its strength minutes allow, so a 45-minute day has 9 and a 60-minute day has 12.
- int_session_candidates has 139 rows: 135 strength rows and 4 cardio machines. A strength row is an exercise and a muscle group it can fill. The group is the one that holds the exercise's top prime mover, the prime mover with the highest involvement. When the top prime movers sit in two groups, the exercise is a candidate in both: the seated leg press has the gluteus maximus and two vastus muscles at level 3, so it is a front thigh candidate and a glutes candidate. A front thigh candidate is led by the quadriceps; a leg raise or a reverse crunch, led by the hip flexors, stays in int_gym_exercise_available and is not picked.
- Within a group the order is: guided equipment first; in a major group, exercises with prime movers in two or more muscle groups, which stands for multi-joint (an exercise tied between two groups does not count here); then selectorized, plate-loaded and cable machines, bodyweight stations, benches and free weights; then the higher involvement, fewer also-needed items and the exercise id. Guided first is a Gym Atlas choice for beginners: the ACSM stand states no preference between machines and free weights (rule_017), and one review says machines may suit inexperienced lifters (rule_085). A group with two or more guided candidates rotates among those only.
- Every day is a full body day. The 7 major groups go in every day, in this order: chest, upper back, shoulders, front thigh, back thigh, glutes, core. The 6 minor groups (biceps and front arm, triceps, lower back, calves, inner thigh, forearms) take the slots left, and each day starts at the minor group after the last one of the day before. Major before minor follows the ACSM rule of large muscle groups before small ones (rule_014), and the candidate order follows multi-joint before single-joint (rule_015); the order inside each tier is ours. A day that leaves out a group the gym has an exercise for carries the flag "groups left out by strength minutes". When exercises still fit, groups get a second exercise.
- The rotation, exactly: a group's first exercise moves one candidate on each day, round its rotation, and comes back after as many of the group's days as the rotation has candidates. A rotation of 2 candidates in a 3-day week has the same exercise on days 1 and 3. The start is the first, second or third candidate, by the group's place in the order, so the groups do not all change on the same day. A second exercise starts as many places further on as the plan has days when the rotation has more candidates than that, else at the next one, so an exercise can come back the next day as a first or a second.
- No exercise is twice in a day. When two groups point at the same tied exercise on one day, the group with fewer candidates keeps it and the other takes its next candidate. A group left with no candidate that day has no exercise, and the day carries the flag "groups left out by a shared exercise".
- Within a day, guided equipment comes before benches and free weights. Two exercises in a row never share their top prime mover when the day has three or more exercises, and this rule wins over the guided-first order when the two conflict.
- A cardio row closes each day of a schedule with cardio minutes. Cardio machines are in families (treadmill, elliptical, bike, rower, climber, ski erg, other), and every family at the gym has its turn before one comes back. The MET follows the moderate range of the US guidelines in ref_program_rule (rule_074, 3.0 to 5.9 METs): among the machine's Compendium rows in that range, a row that says moderate effort or moderate pace comes first, else the row with the lowest Compendium code. A machine with no row in the range has the flag "no MET in the moderate range". A gym with no cardio machine gets no cardio row and the flag "no cardio machine".
- mart_plan_session has 108 rows: 102 strength rows and 6 cardio rows. Each row has the muscle group it fills, whether it is the group's first or second exercise, and the exercise and equipment names. All 6 cardio rows are on machines with no MET in the moderate range.
- mart_plan_muscle_week has 52 rows, one per plan and muscle group, with the weekly sets counted from fact_exercise_muscle. A group the gym has no exercise for keeps its row with the flag "no exercise available": 4 rows, the forearms in each plan. The other flags are "below weekly minimum" (under 4 sets a week) and "under 2 sessions".
- dim_split_template has full body splits of 2 and 3 days. A request whose split has other days than its schedule is built as full body days too, and every row of that plan carries a flag: "split does not match the schedule" when a full body split with the schedule's days exists, else "no sourced split for this many days" (1, 4, 5, 6 or 7 days).
- A gym with no bench gets no exercise that needs one, a day the gym cannot fill carries "strength minutes not filled", and two builds give the same files byte for byte. Tests cover each of these.

## What is coming

- You write your gym's equipment in your own words, and the library tells you what each machine is and which exercises it does.
- The hex body map drawn in Tableau and in the artifact, colored by muscle group and by how hard each exercise works each muscle. The data for it is in the library today (see Hex body map).
- The plan generator for your own gym: pick days per week and session length, and get a weekly plan from the machines your gym has. It runs on the sample gyms today (see Weekly plans for the sample gyms).
- The How-To's live page on Tableau Public.
- A Claude artifact where anyone can build their own plan.

## How it is built

The library is a small data warehouse in DuckDB. Hand-authored CSVs and one pinned public dataset go in; SQL files run in order; data tests check every rule; flat CSV marts come out.

| Layer | Folder | What it holds |
|---|---|---|
| macros | sql/00_macros.sql | normalize_name and singular_name, used by staging and matching |
| raw | sql/01_raw/ | free-exercise-db exercises.json as loaded, at a pinned commit |
| staging | sql/02_staging/ | reference tables from data/reference/, the cleaned catalog, the sample gyms and the plan requests from data/samples/ |
| intermediate | sql/03_intermediate/ | int_gym_equipment_match: each sample gym name matched to an equipment type; int_muscle_region: the drawn regions each muscle lights in each body map view; int_gym_exercise_available: the exercises each sample gym's equipment allows; int_session_candidates: those exercises ranked within each muscle group, and the gym's cardio machines |
| marts | sql/04_marts/ | mart_library_exercise_muscle, mart_library_coverage, mart_library_exercise_region, mart_match_report, mart_plan_session and mart_plan_muscle_week, exported to marts/ |
| tests | tests/sql/ | one SELECT per data rule; it returns the rows that break the rule, and zero rows is a pass |

Every table and column is described in [docs/data_dictionary.md](docs/data_dictionary.md). The reference tables in data/reference/ are:

| Table | What it holds |
|---|---|
| dim_muscle_group, dim_muscle | muscle groups, and the surface and deep muscles and their named parts |
| dim_movement, bridge_movement_muscle | joint movements, and the muscles that produce each one |
| dim_equipment_type, ref_equipment_alias | equipment types, and the names gyms and placards use for them |
| ref_equipment_model | manufacturer products, each mapped to its equipment type |
| ref_equipment_substitute | types that stand in for another when an exercise also needs it (an adjustable bench for a flat bench) |
| ref_equipment_ambiguous, ref_match_contrast | names that could mean more than one type, and word pairs that change the machine |
| dim_exercise, bridge_exercise_equipment | exercises in and out of scope, and the primary, alternative, also-needed and optional equipment of each |
| ref_exercise_variant | free-exercise-db variants merged into a base exercise |
| fact_exercise_muscle | the muscles each exercise works, with role, involvement, evidence and source |
| dim_body_hex | the hexes of the hex body map, each owned by one drawn muscle or one body part |
| ref_cardio_met | cardio MET values from the 2024 Compendium of Physical Activities |
| ref_program_rule | program parameters (sets, repetitions, rest, sessions per week, aerobic minutes) with the range each source gives |
| dim_split_template, dim_schedule | the split templates a source names, and the schedules a person can pick for a plan |
| ref_source | every source, with its license and how it is used |

data/reference/sources/exercise_muscle_evidence.csv is the public source file for fact_exercise_muscle: one reading per exercise, muscle and source, with the %MVIC value or rank the source reports and our finding. It holds numbers, never levels.

ref_source.csv and the evidence file are edited by hand. The muscle, movement, equipment, exercise, exercise-to-muscle, cardio MET and program rule CSVs are written by scripts in tools/ (make_muscles.py, make_equipment.py, make_exercises.py, make_exercise_muscle.py, make_cardio_met.py, make_program_rules.py), the body map hexes by tools/make_body_hex.py from data/reference/sources/body_outlines.json, the equipment drawings by the build scripts in tools/equipment_art/ (style.md there is the style guide), and the data dictionary by tools/make_data_dictionary.py. Tests check that each committed file equals the script's output, and that every count in this README equals the build.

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

There are 86 sources in ref_source: 3 copied, 79 facts cited and 4 studied only. The table lists them as data/reference/ref_source.csv has them. Each cited study has its own row, named src_ with the first author, year and topic, and a DOI or PubMed Central link; Gym Atlas cites its facts and copies none of its text. "Studied only" sources were read to check coverage and supply no rows, text or structure.

| source_id | Source | License or terms | Use |
|---|---|---|---|
| src_free_exercise_db | [free-exercise-db: open public domain exercise dataset](https://github.com/yuhonas/free-exercise-db) | Unlicense | copied |
| src_grays_anatomy_1918 | [Anatomy of the Human Body (Gray's Anatomy, 20th edition, 1918)](https://archive.org/details/anatomyofhumanbo1918gray) | Public domain in the US | facts cited |
| src_uberon | [Uberon multi-species anatomy ontology](https://uberon.github.io/) | CC BY 3.0 (LICENSE file in github.com/obophenotype/uberon) | facts cited |
| src_compendium_2024 | [2024 Compendium of Physical Activities](https://pacompendium.com/) | Free to use; MET values must not be changed; cite the Compendium website or publication | facts cited |
| src_acsm_2026 | [American College of Sports Medicine Position Stand. Resistance Training Prescription for Muscle Function, Hypertrophy, and Physical Performance in Healthy Adults: An Overview of Reviews (Currier et al., 2026)](https://doi.org/10.1249/MSS.0000000000003897) | CC BY-NC-ND 4.0 (stated on the PubMed Central page); facts cited only | facts cited |
| src_acsm_2009_progression | [American College of Sports Medicine position stand. Progression models in resistance training for healthy adults (ACSM, 2009)](https://doi.org/10.1249/MSS.0b013e3181915670) | not stated; facts cited | facts cited |
| src_garber_2011_quantity_quality | [American College of Sports Medicine position stand. Quantity and quality of exercise for developing and maintaining cardiorespiratory, musculoskeletal, and neuromotor fitness in apparently healthy adults: guidance for prescribing exercise (Garber et al., 2011)](https://doi.org/10.1249/MSS.0b013e318213fefb) | not stated; facts cited | facts cited |
| src_hhs_2018_activity_guidelines | [Physical Activity Guidelines for Americans, 2nd edition (2018)](https://odphp.health.gov/sites/default/files/2019-09/Physical_Activity_Guidelines_2nd_edition.pdf) | not stated; facts cited | facts cited |
| src_schoenfeld_2017_weekly_volume | [Dose-response relationship between weekly resistance training volume and increases in muscle mass: A systematic review and meta-analysis (Schoenfeld et al., 2017)](https://doi.org/10.1080/02640414.2016.1210197) | not stated; facts cited | facts cited |
| src_iversen_2021_time_efficient | [No Time to Lift? Designing Time-Efficient Training Programs for Strength and Hypertrophy: A Narrative Review (Iversen et al., 2021)](https://doi.org/10.1007/s40279-021-01490-1) | CC BY 4.0 | facts cited |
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
| src_macintosh_1986_multifidus | [The biomechanics of the lumbar multifidus (Macintosh and Bogduk, 1986)](https://doi.org/10.1016/0268-0033(86)90147-6) | not stated; facts cited | facts cited |
| src_neumann_2010_hip | [Kinesiology of the hip: a focus on muscular actions (Neumann, 2010)](https://doi.org/10.2519/jospt.2010.3025) | not stated; facts cited | facts cited |
| src_catalog_concept2 | [Concept2 product catalog: SkiErg](https://concept2.com/skierg/concept2-skierg) | Product names cited as facts | facts cited |
| src_catalog_versaclimber | [VersaClimber product catalog: SM Sport Model](https://versaclimber.com/product/sm-sport-model) | Product names cited as facts | facts cited |
| src_catalog_marpo | [Marpo Kinetics product catalog: VMX rope trainer](https://marpofitness.com/vmx) | Product names cited as facts | facts cited |
| src_catalog_scifit | [SciFit product catalog: StepOne recumbent stepper](https://www.lifefitness.com/en-us/catalog/cardio/stair-climbers-stepper-machines/stepone-recumbent-stepper) | Product names cited as facts | facts cited |
| src_alizadehkhaiyat_2015_external_rotation | [Electromyographic Analysis of the Shoulder Girdle Musculature During External Rotation Exercises (Alizadehkhaiyat et al., 2015)](https://doi.org/10.1177/2325967115613988) | CC BY-NC-ND 3.0 | facts cited |
| src_bergquist_2018_single_joint | [Muscle Activity in Upper-Body Single-Joint Resistance Exercises with Elastic Resistance Bands vs. Free Weights (Bergquist et al., 2018)](https://doi.org/10.1515/hukin-2017-0137) | not stated; facts cited | facts cited |
| src_bouillon_2016_stationary_devices | [Comparison of Trunk and Lower Extremity Muscle Activity among Four Stationary Equipment Devices: Upright Bike, Recumbent Bike, Treadmill, and ElliptiGO (Bouillon et al., 2016)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4827362/) | not stated; facts cited | facts cited |
| src_brandt_2013_hip_machines | [Perceived loading and muscle activity during hip strengthening exercises: comparison of elastic resistance and machine exercises (Brandt et al., 2013)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3867074/) | not stated; facts cited | facts cited |
| src_buonsenso_2025_lat_pulldown | [Electromyographic Analysis of Back Muscle Activation During Lat Pulldown Exercise: Effects of Grip Variations and Forearm Orientation (Buonsenso et al., 2025)](https://doi.org/10.3390/jfmk10030345) | CC BY 4.0 | facts cited |
| src_campos_2017_pullover | [The use of barbell or dumbbell does not affect muscle activation during pullover exercise (Campos et al., 2017)](https://doi.org/10.1590/1517-869220172305166571) | CC BY 4.0 | facts cited |
| src_campos_2020_deltoid | [Different Shoulder Exercises Affect the Activation of Deltoid Portions in Resistance-Trained Individuals (Campos et al., 2020)](https://doi.org/10.2478/hukin-2020-0033) | CC BY-NC-ND 3.0 | facts cited |
| src_coratella_2020_lateral_raise | [An Electromyographic Analysis of Lateral Raise Variations and Frontal Raise in Competitive Bodybuilders (Coratella et al., 2020)](https://doi.org/10.3390/ijerph17176015) | CC BY 4.0 | facts cited |
| src_coratella_2022_overhead_press | [Front vs Back and Barbell vs Machine Overhead Press: An Electromyographic Analysis and Implications For Resistance Training (Coratella et al., 2022)](https://doi.org/10.3389/fphys.2022.825880) | CC BY | facts cited |
| src_coratella_2023_biceps_curl | [Biceps Brachii and Brachioradialis Excitation in Biceps Curl Exercise: Different Handgrips, Different Synergy (Coratella et al., 2023)](https://doi.org/10.3390/sports11030064) | CC BY 4.0 | facts cited |
| src_date_2021_brachialis | [Brachialis Muscle Activity Can Be Measured With Surface Electromyography: A Comparative Study Using Surface and Fine-Wire Electrodes (Date et al., 2021)](https://doi.org/10.3389/fphys.2021.809422) | CC BY | facts cited |
| src_de_ridder_2013_extension | [Posterior muscle chain activity during various extension exercises: an observational study (De Ridder et al., 2013)](https://doi.org/10.1186/1471-2474-14-204) | CC BY 2.0 | facts cited |
| src_dicus_2018_overhead_press | [Stability of Resistance Training Implement alters EMG Activity during the Overhead Press (Dicus et al., 2018)](https://doi.org/10.70252/CUDK5288) | not stated; facts cited | facts cited |
| src_dicus_2023_hinge | [A Comparison of Muscle Recruitment Across Three Straight-Legged, Hinge-Pattern Resistance Training Exercises (Dicus et al., 2023)](https://doi.org/10.70252/ZAOJ6139) | not stated; facts cited | facts cited |
| src_fujita_2022_seated_row | [The Pre-Exhaustion Method Does Not Increase Muscle Activity in Target Muscle During Strength Training in Untrained Individuals (Fujita et al., 2022)](https://doi.org/10.2478/hukin-2022-0027) | CC BY-NC-ND 3.0 | facts cited |
| src_guruhan_2021_hamstring | [Muscle Activation Differences During Eccentric Hamstring Exercises (Guruhan et al., 2021)](https://doi.org/10.1177/1941738120938649) | not stated; facts cited | facts cited |
| src_hussain_2020_triceps_pushdown | [Muscle Fatigue in the Three Heads of Triceps Brachii During Intensity and Speed Variations of Triceps Push-Down Exercise (Hussain et al., 2020)](https://doi.org/10.3389/fphys.2020.00112) | CC BY | facts cited |
| src_ikeda_2025_wrist | [Effects of forearm rotation on wrist flexor and extensor muscle activities (Ikeda et al., 2025)](https://doi.org/10.1186/s13018-024-05363-x) | CC BY-NC-ND 4.0 | facts cited |
| src_kholinne_2018_triceps | [The different role of each head of the triceps brachii muscle in elbow extension (Kholinne et al., 2018)](https://doi.org/10.1016/j.aott.2018.02.005) | CC BY-NC-ND 4.0 | facts cited |
| src_kovacs_2024_plantarflexion | [Knee position affects medial gastrocnemius and soleus activation during dynamic plantarflexion: no evidence for an inter-muscle compensation in healthy young adults (Kovács et al., 2024)](https://doi.org/10.1242/bio.061810) | CC BY 4.0 | facts cited |
| src_lehman_2004_lat_exercises | [Variations in muscle activation levels during traditional latissimus dorsi weight training exercises: An experimental study (Lehman et al., 2004)](https://doi.org/10.1186/1476-5918-3-4) | BioMed Central open access: verbatim copying and redistribution permitted with the notice and URL kept | facts cited |
| src_llurda_almuzara_2021_biceps_femoris | [Biceps Femoris Activation during Hamstring Strength Exercises: A Systematic Review (Llurda-Almuzara et al., 2021)](https://doi.org/10.3390/ijerph18168733) | CC BY 4.0 | facts cited |
| src_lopes_2014_ergometer | [Electromyography during pedaling on upright and recumbent ergometer (Lopes et al., 2014)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3924611/) | not stated; facts cited | facts cited |
| src_lu_2026_lat_pulldown | [Effects of Attachment Type on Phase-Specific Surface Electromyographic Amplitude During The Front Lat Pulldown: A Randomized Crossover Study (Lu et al., 2026)](https://doi.org/10.52082/jssm.2026.934) | not stated; facts cited | facts cited |
| src_luczak_2013_dumbbell_press | [Shoulder Muscle Activation of Novice and Resistance Trained Women during Variations of Dumbbell Press Exercises (Luczak et al., 2013)](https://doi.org/10.1155/2013/612650) | CC BY | facts cited |
| src_macadam_2015_hip_abduction | [An Examination of the Gluteal Muscle Activity Associated with Dynamic Hip Abduction and Hip External Rotation Exercise: A Systematic Review (Macadam et al., 2015)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4595911/) | not stated; facts cited | facts cited |
| src_marcolin_2018_curl | [Differences in electromyographic activity of biceps brachii and brachioradialis while performing three variants of curl (Marcolin et al., 2018)](https://doi.org/10.7717/peerj.5165) | CC BY 4.0 | facts cited |
| src_marshall_2020_quadriceps | [Quadriceps muscle electromyography activity during physical activities and resistance exercise modes in younger and older adults (Marshall et al., 2020)](https://doi.org/10.1016/j.exger.2020.110965) | CC BY 4.0 | facts cited |
| src_martin_fuentes_2020_deadlift | [Electromyographic activity in deadlift exercise and its variants. A systematic review (Martín-Fuentes et al., 2020)](https://doi.org/10.1371/journal.pone.0229507) | CC BY 4.0 | facts cited |
| src_martin_fuentes_2020_leg_press | [Evaluation of the Lower Limb Muscles' Electromyographic Activity during the Leg Press Exercise and Its Variants: A Systematic Review (Martín-Fuentes et al., 2020)](https://doi.org/10.3390/ijerph17134626) | CC BY 4.0 | facts cited |
| src_mckenzie_2022_dips | [Bench, Bar, and Ring Dips: Do Kinematics and Muscle Activity Differ? (McKenzie et al., 2022)](https://doi.org/10.3390/ijerph192013211) | CC BY 4.0 | facts cited |
| src_muyor_2022_pullover | [Comparison of Electromyographic Activity during Barbell Pullover and Straight Arm Pulldown Exercises (Muyor et al., 2022)](https://doi.org/10.3390/app122111138) | CC BY 4.0 | facts cited |
| src_muyor_2023_chest_press | [Comparison of Muscle Activity between the Horizontal Bench Press and the Seated Chest Press Exercises Using Several Grips (Muyor et al., 2023)](https://doi.org/10.5114/jhk/161468) | CC BY 4.0 | facts cited |
| src_neto_2019_hip_thrust | [Barbell Hip Thrust, Muscular Activation and Performance: A Systematic Review (Neto et al., 2019)](https://pmc.ncbi.nlm.nih.gov/articles/PMC6544005/) | not stated; facts cited | facts cited |
| src_neto_2020_gluteus_maximus | [Gluteus Maximus Activation during Common Strength and Hypertrophy Exercises: A Systematic Review (Neto et al., 2020)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7039033/) | not stated; facts cited | facts cited |
| src_oliva_lozano_2020_core | [Core Muscle Activity During Physical Fitness Exercises: A Systematic Review (Oliva-Lozano and Muyor, 2020)](https://doi.org/10.3390/ijerph17124306) | CC BY 4.0 | facts cited |
| src_oliveira_2009_dumbbell_curl | [Effect of the shoulder position on the biceps brachii emg in different dumbbell curls (Oliveira et al., 2009)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3737788/) | not stated; facts cited | facts cited |
| src_padovan_2025_seated_row | [High-Density Surface Electromyography Excitation of Prime Movers Across Scapular Positions in the Seated Row (Padovan et al., 2025)](https://doi.org/10.3390/jfmk11010006) | CC BY 4.0 | facts cited |
| src_prosser_2011_elliptical | [Comparison of elliptical training, stationary cycling, treadmill walking and overground walking. Electromyographic patterns (Prosser et al., 2011)](https://doi.org/10.1016/j.gaitpost.2010.11.013) | not stated; facts cited | facts cited |
| src_rocha_junior_2007_pec_deck | [Comparison among the EMG activity of the pectoralis major, anterior deltoidis and triceps brachii during the bench press and peck deck exercises (Rocha Júnior et al., 2007)](https://doi.org/10.1590/S1517-86922007000100012) | CC BY-NC 4.0 | facts cited |
| src_rodriguez_ridao_2020_bench_incline | [Effect of Five Bench Inclinations on the Electromyographic Activity of the Pectoralis Major, Anterior Deltoid, and Triceps Brachii during the Bench Press Exercise (Rodríguez-Ridao et al., 2020)](https://doi.org/10.3390/ijerph17197339) | CC BY 4.0 | facts cited |
| src_saeterbakken_2021_grip_width | [The Effect of Grip Width on Muscle Strength and Electromyographic Activity in Bench Press among Novice- and Resistance-Trained Men (Saeterbakken et al., 2021)](https://doi.org/10.3390/ijerph18126444) | CC BY 4.0 | facts cited |
| src_schory_2016_scapular | [A Systematic Review of the Exercises that Produce Optimal Muscle Ratios of the Scapular Stabilizers in Normal Shoulders (Schory et al., 2016)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4886800/) | not stated; facts cited | facts cited |
| src_seo_2008_wrist | [Wrist strength is dependent on simultaneous power grip intensity (Seo et al., 2008)](https://doi.org/10.1080/00140130802216925) | not stated; facts cited | facts cited |
| src_sha_2026_rowing | [Surface Electromyography-Based Evaluation of Neuromuscular Recruitment Under Different Resistance Conditions During Water-Resistance Rowing (Sha and Chiu, 2026)](https://doi.org/10.3390/s26144546) | CC BY 4.0 | facts cited |
| src_shaharudin_2014_rowing | [Muscle Synergies of Untrained Subjects during 6 min Maximal Rowing on Slides and Fixed Ergometer (Shaharudin et al., 2014)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4234948/) | not stated; facts cited | facts cited |
| src_snarr_2017_pull_up | [Electromyographical Comparison of a Traditional, Suspension Device, and Towel Pull-Up (Snarr et al., 2017)](https://doi.org/10.1515/hukin-2017-0068) | not stated; facts cited | facts cited |
| src_solstad_2020_dumbbell_fly | [A Comparison of Muscle Activation between Barbell Bench Press and Dumbbell Flyes in Resistance-Trained Males (Solstad et al., 2020)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7675616/) | not stated; facts cited | facts cited |
| src_soncin_2014_exercise_order | [Influence of exercise order on electromyographic activity during upper body resistance training (Soncin et al., 2014)](https://doi.org/10.2478/hukin-2014-0127) | CC BY 3.0 | facts cited |
| src_stastny_2017_bench_press | [A systematic review of surface electromyography analyses of the bench press movement task (Stastny et al., 2017)](https://doi.org/10.1371/journal.pone.0171632) | CC BY 4.0 | facts cited |
| src_stien_2021_lower_limb | [Electromyographic Comparison of Five Lower-Limb Muscles between Single- and Multi-Joint Exercises among Trained Men (Stien et al., 2021)](https://doi.org/10.52082/jssm.2021.56) | not stated; facts cited | facts cited |
| src_sundstrup_2012_crunch | [Swiss ball abdominal crunch with added elastic resistance is an effective alternative to training machines (Sundstrup et al., 2012)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3414069/) | not stated; facts cited | facts cited |
| src_vinstrup_2015_core | [Core Muscle Activity, Exercise Preference, and Perceived Exertion during Core Exercise with Elastic Resistance versus Machine (Vinstrup et al., 2015)](https://doi.org/10.1155/2015/403068) | CC BY | facts cited |

### Sample gyms

The two sample gyms are two US gym clubs, published only as "Sample club A" and "Sample club B, a large US club chain". The files in data/samples/ hold equipment type names and unit counts, nothing else: no club names, no raw machine names, no photos, positions or visit data. Only units that were confirmed in person are listed, so the samples are partial: they are not a full list of either club's equipment.

The sample files are checked by allow-lists, not by lists of forbidden words: a gym_id must be gym_sample_ and one lowercase letter (or the test fixture's gym_fixture), a gym name must be "Sample club" and one capital letter, optionally followed by ", a large US club chain", and every equipment name must be exactly an equipment type name. A data test fails the build if any sample row breaks one of these rules.

Because the sample files use type names, every sample row matches by exact alias today (marts/mart_match_report.csv: Sample club A has 24 equipment types and 38 units, Sample club B has 12 types and 12 units). The fuzzy and unmatched steps are tested with made-up names in tests/fixtures/samples/.

### How to contribute

Open a pull request. Every new row needs a source_id that is in ref_source, and that source needs a license; CI checks both and fails the build otherwise. A new alias must point to one equipment type only and must not be a name listed as ambiguous. For muscles, equipment and exercises, edit the lists in tools/make_muscles.py, tools/make_equipment.py or tools/make_exercises.py and run the script. For an exercise-to-muscle reading, add a row to data/reference/sources/exercise_muscle_evidence.csv with the number the study reports (never a level) and run tools/make_exercise_muscle.py. For a new source, add a row to data/reference/ref_source.csv. Then run the build and the tests, run tools/make_data_dictionary.py if a table or column changed, and update the counts in this README if the tests say they drifted.

Maintainers also run tools/check_private_terms.py before every push. It reads a private list of words that must never be published (kept outside the repo, given with --terms or the GYM_ATLAS_PRIVATE_TERMS_FILE variable), scans every tracked file and every commit message, and prints only counts and file paths. Without a terms file it skips. The pinned upstream data/raw/free_exercise_db/exercises.json is passed with --exclude, because its ordinary English text contains one listed term inside a longer word; that file is pinned by sha256 and never edited here.

### Licenses

- Code: MIT, see [LICENSE](LICENSE).
- Data under data/ and marts/: CC BY 4.0, see [DATA_LICENSE](DATA_LICENSE). Third-party material keeps its own license, recorded in ref_source.
- Uberon ids are from the Uberon anatomy ontology (github.com/obophenotype/uberon), licensed CC BY 3.0.
- The exercise catalog is from free-exercise-db by yuhonas (github.com/yuhonas/free-exercise-db), released under the Unlicense, which adapts and reworks wrkout/exercises.json (github.com/wrkout/exercises.json).
- Muscle origin, insertion and action are written from Gray's Anatomy of the Human Body, 20th edition (1918), which is in the public domain in the US.

The authored reference tables and the code were generated with Claude Code from rules designed by Thiago Alpoin, and checked by tests and review.
