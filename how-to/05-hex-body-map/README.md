# How-To #5: a hex body map on Tableau map layers

Draw a human body in Tableau from 16,878 hexes placed on map layers, then make it something you can pick from. **Level 1:** two bodies (front and back) from one GeoJSON file, muscles in 13 group colors, a switch between the surface muscles and the deep ones under them, a click or a tick that adds a muscle to a selection, and a picked muscle that pops out with a shadow. **Level 2 (advanced):** a shade for every hex, a callout label for each picked muscle, one side of the body or both, and the finished page. Every step is a calculated field, a map layer or a click in Tableau. There is no SQL, no Tableau Prep and no extension.

In 2021, Thiago Alpoin's first public Tableau dashboard drew the United States as a tile map: one square per state, placed by a row and a column. This lesson does the same with hexes, and an AI agent (Claude) computed the geometry that once took GIS software.

[![The finished page on Tableau Public](images/finished.jpg)](https://public.tableau.com/app/profile/thialp/viz/HowTohexshapesplacedonTableaumaplayers/Thehexbodymap)

**[▶ Try it live on Tableau Public](https://public.tableau.com/app/profile/thialp/viz/HowTohexshapesplacedonTableaumaplayers/Thehexbodymap)**

## ⬇️ Download

**[Download everything (hex-body-map-files.zip)](https://github.com/thialp/gym-atlas/raw/main/how-to/05-hex-body-map/hex-body-map-files.zip)**: a folder `data` with the body (`body_layers.geojson`, 17,469 features), the tick list (`body_list_slots.csv`, 89 rows) and two lookups (`dim_muscle.csv`, `dim_muscle_group.csv`), and the images (folder `Hex body map`).

The finished workbook is **[Hex body map.twbx](Hex%20body%20map.twbx)**, in this folder: every step sheet and the page. It opens in Tableau 2026.2 or later and carries its own images.

## Get started

1. Unzip the file.
2. Move the folder **Hex body map** into `Documents/My Tableau Repository/Shapes/` (on Windows, `Documents\My Tableau Repository\Shapes\`), then restart Tableau: it loads shapes at launch.
3. Open a new Tableau workbook, connect to `body_layers.geojson` (**Connect > To a File > Spatial file**), and follow the steps.

## The steps

- **In Tableau:** open `Hex body map.twbx` (the workbook is in this folder), and open its tabs **Step 1** to **Step 14**. Each sheet's caption, on its left, has that step's instructions and every formula to paste.
- **On this page:** the same 14 steps, with the reasons behind them, are in the **[step-by-step guide](GUIDE.md)**.
- **Level 1** (Steps 1–10, about 90 minutes) is for everyone, and ends on a checkpoint sheet with a working body map. **Level 2** (Steps 11–14, about an hour) is advanced: do Level 1 first.

The workbook has one finished page, **The hex body map**: the shaded bodies, a Surface and Deep switch, a side switch, Reset and the tick list. It is built for desktop screens (1400 × 850) and has no phone layout.

## Use it on your own data

Bring any file with one row per muscle and a `muscle_id` from `dim_muscle.csv`, relate it to the body on `muscle_id`, and put your measure on Color. A file keyed by a parent, such as `mus_deltoid`, reaches its 3 parts (front delt, side delt, rear delt) through `part_of_muscle_id`. The [guide](GUIDE.md#use-it-on-your-own-data) has the details.

---

Muscle outlines drawn by Gym Atlas from Gray's Anatomy (1918, public domain); muscle ids from Uberon (CC BY 3.0). Built by a data analyst, not a physician or anatomist. This is a Tableau map-layers exercise; do not use it for medical, clinical or research work. Found a wrong name or shape? [Open an issue on GitHub](https://github.com/thialp/gym-atlas/issues).

Built by Thiago Alpoin · [LinkedIn](https://www.linkedin.com/in/thiagoalpoin) · Code under the MIT License, data under the repository's data license (CC BY 4.0).
