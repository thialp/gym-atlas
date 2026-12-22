# How-To #5: a hex body map on Tableau map layers

In 2021, Thiago Alpoin's first public Tableau dashboard drew the United States as a tile map: one square per state, placed by a row and a column. This lesson does the same with 16,878 hexes that form a human body on Tableau map layers, and an AI agent (Claude) computed the geometry that once took GIS software.

The lesson has two parts and ends on one finished page. In **Level 1** you connect one GeoJSON file and build a body you can read and pick from: a front and a back view, muscles colored by group, a switch between the surface muscles and the deep ones under them, a click or a tick that adds a muscle to a selection, and a picked muscle that pops out with a shadow. In **Level 2** every hex gets its own shade, each picked muscle gets a label at the edge of the page, and a switch lights one side of the body or both; its last step puts everything on the page. Every step is a calculated field, a map layer or a click in Tableau. There is no SQL, no Tableau Prep and no extension.

[![The finished page on Tableau Public](images/finished.jpg)](https://public.tableau.com/app/profile/thialp/viz/HowTohexshapesplacedonTableaumaplayers/Thehexbodymap)

**[▶ Try it live on Tableau Public](https://public.tableau.com/app/profile/thialp/viz/HowTohexshapesplacedonTableaumaplayers/Thehexbodymap)**

The finished workbook is also in this folder: [Hex body map.twbx](Hex%20body%20map.twbx).

> Muscle outlines drawn by Gym Atlas from Gray's Anatomy (1918, public domain); muscle ids from Uberon (CC BY 3.0). Built by a data analyst, not a physician or anatomist. This is a Tableau map-layers exercise; do not use it for medical, clinical or research work. Found a wrong name or shape? Open an issue on GitHub.

The issue list is at [github.com/thialp/gym-atlas/issues](https://github.com/thialp/gym-atlas/issues).

**Who it's for.** **Level 1 is for everyone**, even if you have never made a map in Tableau: section 0.4 explains the moves you'll repeat, and every step says exactly where to click. **Level 2 is advanced**: do Level 1 first, because Level 2 draws on its fields. Level 1 ends on a checkpoint, a worksheet with a working body map, so you can stop there and still have something that works.

**What you need:** Tableau Desktop or Tableau Public (the free app), version 2020.4 or later, the first version with map layers. The workbook was built and checked in version 2026.2: the downloaded workbook opens in 2026.2 or later, and on an older version you build your own and skip the corner radius of Step 14. Plan on about **90 minutes for Level 1** (Steps 1–10) and **an hour for Level 2** (Steps 11–14).

**How the lesson works.** Each step ends with something you can see or click. Problems show up first and get fixed next: in Step 1 the body turns into a row of dots when the background map goes off, and the same step fixes it; in Step 2 every muscle is the same gray, and Step 3 colors them; in Step 6 a clicked muscle stays highlighted, and the same step clears it. The downloadable workbook has a sheet per step, named **Step 1 · Connect** to **Step 14 · Finished page**; each sheet's caption (on its left) holds that step's instructions and every formula to paste. The sheets named **Page · …** belong to the finished page, **The hex body map**.

**What you'll learn**

| Steps | Technique | Used for |
|---|---|---|
| 1 | A spatial file, a calculated geometry, a washed-out background map | Two bodies drawn from polygons |
| 2–3 | Map layers, one Marks card per layer | Muscles on top of the body, in 13 group colors |
| 4 | A parameter inside a geometry calculation | A switch that shows a layer and moves the clicks to it |
| 5 | Tooltips per layer | The common name and the anatomical name on hover |
| 6 | A toggle string in a parameter, a parameter action, the deselect trick | Click to add a muscle, click again to remove it |
| 7 | Precomputed scaled copies on their own layers | A picked muscle that pops out, with a shadow |
| 8 | A second data source that shares the parameters, shapes as tick boxes on pixel axes, regular expressions | A tick list of groups, muscles and parts |
| 9–10 | Several parameter actions on one button | Reset, and the Level 1 checkpoint |
| 11 | A see-through layer that still takes clicks | A shade per hex under the click layer |
| 12 | `MAKEPOINT`, line and point layers, labels on blank shapes | Callout labels for the picked muscles |
| 13 | One more parameter in the pick test | One side or both |
| 14 | A dashboard of floating sheets, switches made of shapes | The finished page |

---

## Contents

- [0. Get ready](#0-get-ready)
- [Part 1: Level 1, a body you can read and pick from](#part-1-level-1-a-body-you-can-read-and-pick-from)
   - [Step 1: two bodies from one file](#step-1-two-bodies-from-one-file)
   - [Step 2: muscles on their own layer](#step-2-muscles-on-their-own-layer)
   - [Step 3: one color per muscle group](#step-3-one-color-per-muscle-group)
   - [Step 4: surface or deep](#step-4-surface-or-deep)
   - [Step 5: a tooltip with both names](#step-5-a-tooltip-with-both-names)
   - [Step 6: click to pick, click again to drop](#step-6-click-to-pick-click-again-to-drop)
   - [Step 7: a picked muscle pops out](#step-7-a-picked-muscle-pops-out)
   - [Step 8: a list you can tick](#step-8-a-list-you-can-tick)
   - [Step 9: reset](#step-9-reset)
   - [Step 10: the Level 1 checkpoint](#step-10-the-level-1-checkpoint)
- [Part 2: Level 2, shading, callouts and sides](#part-2-level-2-shading-callouts-and-sides)
   - [Step 11: a shade for every hex](#step-11-a-shade-for-every-hex)
   - [Step 12: callout labels](#step-12-callout-labels)
   - [Step 13: one side or both](#step-13-one-side-or-both)
   - [Step 14: the finished page](#step-14-the-finished-page)
- [Use it on your own data](#use-it-on-your-own-data)
- [Checks](#checks)
- [Why it works this way](#why-it-works-this-way)
- [Files in this folder](#files-in-this-folder)

---

## 0. Get ready

### 0.1 Download the files

Download **[hex-body-map-files.zip](https://github.com/thialp/gym-atlas/raw/main/how-to/05-hex-body-map/hex-body-map-files.zip)** from [this lesson's folder on GitHub](https://github.com/thialp/gym-atlas/tree/main/how-to/05-hex-body-map) and unzip it (double-click it on a Mac; on Windows right-click > **Extract All**). You get a folder `data` with the four data files, and the folder `Hex body map`:

| File | What it is |
|---|---|
| `body_layers.geojson` | The body as shapes: 17,469 features, each tagged with the layer it belongs to |
| `body_list_slots.csv` | The tick list: 89 rows, one per line of the list |
| `dim_muscle.csv` | The muscles: 65 rows (47 surface and 18 deep), with names, group and parent |
| `dim_muscle_group.csv` | The 13 groups with their colors |
| Folder `Hex body map` | The images, 47 files: 39 tick boxes, a blank, five pill buttons and two icons |

The columns are described at the end of this page. `body_layers.geojson` holds seven kinds of features, and the property `kind` says which one a feature is:

| `kind` | Features | What it draws |
|---|---|---|
| `body` | 19 | The parts of the body that are not a muscle: head, neck, hands, feet, joints |
| `muscle` | 139 | One piece per body, layer, muscle and side |
| `hex` | 16,878 | Every hex on its own, with a depth (Level 2) |
| `popout` | 139 | Each muscle piece again, 10% larger |
| `shadow` | 139 | Each pop-out again, moved down and to the right |
| `ghost` | 104 | The outline hexes of each surface muscle, for the deep view |
| `callout` | 51 | A line from a muscle to a label point at the edge (Level 2) |

In one line, for the Checks table: body 19 · muscle 139 · hex 16,878 · popout 139 · shadow 139 · ghost 104 · callout 51.

The 139 muscle pieces are 44 surface muscles in 104 pieces and 17 deep muscles in 35 pieces: 61 drawn parts in all, split into 68 right, 68 left and 3 center pieces. A drawn part is the unit of a click: the front delt is a part, and the delts are its parent.

### 0.2 Install the shapes

Move the folder **Hex body map** into:

- Windows: `Documents\My Tableau Repository\Shapes\`
- Mac: `Documents/My Tableau Repository/Shapes/`

| Files | Size (px) | What they draw |
|---|---|---|
| `grp_chest_0.png` to `grp_upper_back_2.png` | 32 × 32 | 39 images: for each of the 13 groups an empty box (`_0`), a box with a dash (`_1`) and a filled box with a check (`_2`), in the group's color |
| `blank.png` | 32 × 32 | Nothing: a mark you can't see, which still carries a label (Steps 8 and 12) |
| `pill_on.png`, `pill_off.png`, `pill_back.png` | 120 × 40 | The dark and the white half of the layer switch, and the outlined "‹ Surface" button (Step 14) |
| `pill_on_wide.png`, `pill_off_wide.png` | 150 × 40 | The same two halves, 25% wider, for the side switch, so "Both sides" fits (Step 14) |
| `icon_github.png`, `icon_linkedin.png` | 64 × 64 | The credit icons of the finished page |

Restart Tableau after installing shapes, since Tableau loads shapes at launch. Until you do, a sheet that uses one of these images shows an X in its place.

### 0.3 Connect the data

1. Open Tableau. On the start page, under **Connect > To a File**, click **Spatial file**, and pick `body_layers.geojson`.
2. Tableau shows the Data Source page. Above the preview of the rows it says **14 fields 17469 rows**: 13 properties plus `Geometry`, and one row per feature.
3. At the bottom left, click **Sheet 1**, then **File > Save As**, and name it `My hex body map.twbx` (Tableau Public saves to your profile instead; that's fine).

**You should see** the **Data pane** on the left of Sheet 1, with fields such as `Kind`, `Layer`, `Muscle Id` and `Side`, and `Geometry` with a small globe icon.

The second file, `body_list_slots.csv`, joins the workbook in Step 8. `dim_muscle.csv` and `dim_muscle_group.csv` are lookups for you to read: the workbook carries their names and colors inside its formulas, so it does not connect to them.

### 0.4 The moves you'll repeat

**Make a calculated field.** Every formula box in this guide starts with a `//` line: that's the field's name.

1. Top menu **Analysis > Create Calculated Field**.
2. In the box at the top of the window (it says "Calculation1"), type the name from the `//` line, for example `Geo Body`.
3. Click in the big box below, delete anything there, and paste the formula: everything after the `//` line. (Pasting the `//` line too is harmless: Tableau treats it as a comment.)
4. Check the message at the bottom: **The calculation is valid.** If it says something else, a name is misspelled: a name in square brackets is the column name as the file writes it, or the name of a field or parameter you made.
5. Click **OK**. The new field appears in the Data pane.

The Data pane shows the file's columns with capitals and spaces, such as `Muscle Id`; in formulas they read `[muscle_id]`, the name in the file. It's the same field, and Tableau takes the file's name in a formula. To change a calculation later, right-click it in the Data pane > **Edit**.

**Make a parameter.** A parameter is a value you can change on the page, like a switch or a setting.

1. In the Data pane, click the small arrow (▾) at the top right, next to the search box, and pick **Create Parameter**.
2. Type the **Name**, choose the **Data type**, set the **Current value**, and for a list of values pick **Allowable values: List** and type each value on its own line.
3. Click **OK**. Parameters show at the bottom of the Data pane, under **Parameters**. To see and change one on a sheet, right-click it > **Show Parameter**.

**Add a map layer.** A map in Tableau can hold several layers, each with its own geometry and its own Marks card.

1. Drag a geometry field (one with the globe icon) from the Data pane onto the map. A drop target named **Add a Marks Layer** appears at the top left of the map: drop the field on it.
2. The Marks card now has one section per layer, named after its geometry field. Click a layer's name to open its section: **Color**, **Detail**, **Tooltip** and the rest belong to that layer only.
3. Tableau puts a new layer on top of the others, and the Marks card lists the layers from top to bottom. To move a layer, drag its name up or down in the Marks card.

**Turn selection off for a layer.** In the Marks card, click the small arrow (▾) on the layer's name > **Disable Selection**. The layer still draws, but it has no hover highlight, no tooltip and no click, and a click on it goes to the layer under it.

**Set a layer's color.** Open the layer's section, click **Color**, then **More colors**. On Windows, type the hex code in the **HTML** box. On a Mac, the system Colors window opens: pick its sliders tab, choose **RGB Sliders** in the list, and type the hex code in the **Hex Color #** box. In the same **Color** menu, set **Opacity** to 100% and **Border** to **None** unless a step says otherwise: the gap between the hexes is part of the shapes, so no border is needed.

**Set a color per value.** When a field sits on **Color**, click **Color** > **Edit Colors**. For each value under **Select Data Item**, double-click it and type its hex code in the color picker, as above.

**Add a parameter action.** On a worksheet: top menu **Worksheet > Actions**. On a dashboard: **Dashboard > Actions**. Click **Add Action** > **Change Parameter**. A window opens: give it a name, tick the source sheet, pick what triggers it (**Select** means a click), pick the **Target Parameter** and the **Source Field** whose value it writes, and under **Clearing the selection will** pick **Keep current value**. Click **OK**, then **OK** again to close the list of actions.

**The deselect trick.** A clicked mark stays selected, so the rest of the sheet fades and a second click on the same mark only clears the selection. Two fields and one action drop the selection right after each click:

```
// zzTrue
TRUE
```

```
// zzFalse
FALSE
```

1. Drag `zzTrue` and `zzFalse` onto **Detail** of the layer (or the sheet) that takes the click. Each has one value, so they don't split the marks.
2. **Add Action > Filter**:
    - **Source Sheets:** the sheet that takes the click only; **Run action on:** Select
    - **Target Sheets:** the same sheet only
    - **Clearing the selection will:** Show all values
    - **Filter:** Selected Fields, then the pair **zzTrue** (source) → **zzFalse** (target)

Each click asks for rows where TRUE equals FALSE. There are none, so the selection drops at once, and because the action clears to "Show all values", no mark disappears.

---

## Part 1: Level 1, a body you can read and pick from

The file holds every shape of the lesson in one column, `Geometry`. The idea that carries all of Level 1 is small: a map layer draws a calculated field that returns the geometry for the rows it wants and nothing for the rest. One formula per layer, and a layer whose formula returns nothing is gone, clicks included.

### Step 1: two bodies from one file

**Why.** Start with the parts of the body that are not muscles. They sit at the bottom of the stack and never take a click. This step also settles the background: Tableau draws the shapes of a spatial file only on a map, so the map stays on and gets washed out to white.

**Do.**

```
// Geo Body
IF [kind] = "body" THEN [Geometry] END
```

```
// Body Tone
IF [body_part] = "knee" OR [body_part] = "elbow" OR [body_part] = "wrist" OR [body_part] = "ankle" OR [body_part] = "spine"
THEN "joint" ELSE "body" END
```

How to read them: `Geo Body` hands the map the geometry of the 19 body shapes and Null for every other row. `Body Tone` splits them in two shades, the joints and the spine a little darker.

1. Rename **Sheet 1** to **Step 1 · Connect** (double-click its tab).
2. Create `Geo Body`, then drag it onto **Detail**. Tableau puts `Longitude (generated)` on **Columns** and `Latitude (generated)` on **Rows**, and draws a map with two gray figures on it.
3. Top menu **Map > Background Maps > None**. The bodies collapse into plain axes with two dots: without a background map Tableau draws one point per shape. Put it back: **Map > Background Maps > Light**.
4. Top menu **Map > Background Layers**. In the panel that opens on the left, drag **Washout** to 100%. The map under the bodies turns white. Close the panel with its ×.
5. Create `Body Tone` and drag it onto **Color**. Click **Color** > **Edit Colors** and set `body` to #d4d4d4 and `joint` to #c5c6c3. Set **Opacity** 100% and **Border** None.
6. In the Marks card, click the arrow (▾) on the layer's name, **Geo Body** > **Disable Selection**.

**You should see** two gray figures side by side on a white page, the front view on the left and the back view on the right: 9 on the front body and 10 on the back make the 19 body shapes, and 9 of the 19 body shapes are joints or the spine, in the darker gray. The chest, arms and legs are empty, because the muscles are not drawn yet.

**Try it.** Hover a hand: nothing lights up and no tooltip opens, because selection is off for this layer. Then look at one hex up close (scroll to zoom, and click the **home** icon in the toolbar at the map's top left to come back). Every hex is regular, at the head and at the feet. The file's latitudes were bent on purpose to cancel the map's own stretch; "Why it works this way" has the numbers.

---

### Step 2: muscles on their own layer

**Why.** The muscles need their own Marks card: later they get colors, tooltips and clicks that the body under them must not have. A second map layer gives them one.

**Do.**

```
// Geo Surface Muscle
IF [kind] = "muscle" AND [layer] = "surface" THEN [Geometry] END
```

1. Right-click the **Step 1 · Connect** tab > **Duplicate**, and rename the copy **Step 2 · Muscle layer**.
2. Create `Geo Surface Muscle`. Drag it onto the map and drop it on **Add a Marks Layer** (section 0.4).
3. The Marks card now lists **Geo Surface Muscle** above **Geo Body**. Open **Geo Surface Muscle** and drag `Muscle Id` onto its **Detail**: one mark per muscle.
4. Set the layer's color to #a9aba6, **Opacity** 100%, **Border** None.
5. Turn selection off for this layer too (▾ > **Disable Selection**). Clicks arrive in Step 6.

**You should see** the muscles in darker gray on top of the two bodies: 44 surface muscles in 104 pieces. Most muscles have a right and a left piece; the abs and the traps also have a center piece on the midline.

**Try it.** In the Marks card, drag **Geo Body** above **Geo Surface Muscle**. Nothing seems to change, because the body shapes and the muscle shapes never overlap. Drag it back down anyway: the order starts to matter in Step 4, when layers do overlap.

---

### Step 3: one color per muscle group

**Why.** Gray muscles can't be told apart. Each muscle belongs to one of 13 groups, and each group has a color in `dim_muscle_group.csv`.

**Do.**

1. Duplicate **Step 2 · Muscle layer**, rename the copy **Step 3 · Group colors**.
2. Open the **Geo Surface Muscle** layer and drag `Muscle Group Id` onto its **Color**.
3. Click **Color** > **Edit Colors** and give each of the 13 values the color in the **Color** column below (the other two columns come back in Steps 4 and 6):

    | Value | Group | Color | Dimmed (Step 6) | Ghost (Step 4) |
    |---|---|---|---|---|
    | `grp_chest` | Chest | #b33d6e | #d091a9 | #cc94aa |
    | `grp_upper_back` | Upper back | #1f6ec9 | #80abda | #85acd5 |
    | `grp_lower_back` | Lower back | #ad5109 | #cd9c73 | #ca9e79 |
    | `grp_shoulders` | Shoulders | #7c3301 | #b28b6e | #b29075 |
    | `grp_biceps_front_arm` | Biceps and front arm | #4a3d8e | #9791bb | #9a94b9 |
    | `grp_triceps` | Triceps | #01546e | #709da9 | #779faa |
    | `grp_forearms` | Forearms | #028544 | #70b893 | #78b796 |
    | `grp_core` | Core | #524f09 | #9c9a73 | #9e9d79 |
    | `grp_glutes` | Glutes | #7b275a | #b2859f | #b28aa0 |
    | `grp_front_thigh` | Front thigh | #8750b6 | #b89bd0 | #b79dcc |
    | `grp_back_thigh` | Back thigh | #7d7009 | #b3ac73 | #b3ad79 |
    | `grp_inner_thigh` | Inner thigh | #0b7e87 | #75b4b7 | #7cb4b6 |
    | `grp_calves` | Calves | #025b42 | #70a192 | #78a395 |

4. Tableau adds a color legend on the right. Leave it for now: it is a quick way to check the 13 colors.

**You should see** both bodies in color: 13 groups, the chest in rose, the upper back in blue, the calves in dark green. The hex pattern shows inside each muscle because every muscle is made of its hexes, each drawn a little smaller than its cell.

**Try it.** Compare the two views: 7 surface muscles are drawn on both bodies, the side delt and the calves among them. Find the side delt at the outer edge of each shoulder, in the same brown in the front view and in the back view. One id, two bodies: in Step 6 one click lights both.

---

### Step 4: surface or deep

**Why.** Under the surface muscles sit 17 more that the surface view hides. A parameter decides which set is drawn. The trick is where the parameter goes: inside each layer's geometry formula. A layer whose formula returns Null for every row draws nothing and takes no clicks, so one switch shows a layer and moves the clicks to it in the same move. In Deep mode the surface muscles stay as a pale fill with a colored outline, the ghost, so you still see what lies on top.

**Do.**

1. Create a parameter: **Name** `p_Layer`, **Data type** String, **Allowable values** List with the two values `Surface` and `Deep`, **Current value** `Surface`.
2. Create the fields:

```
// Geo Surface Layer
IF [p_Layer] = "Surface" THEN [Geo Surface Muscle] END
```

```
// Geo Deep Layer
IF [p_Layer] = "Deep" AND [kind] = "muscle" AND [layer] = "deep" THEN [Geometry] END
```

```
// Geo Ghost Fill
IF [p_Layer] = "Deep" THEN [Geo Surface Muscle] END
```

```
// Geo Ghost
IF [p_Layer] = "Deep" AND [kind] = "ghost" THEN [Geometry] END
```

```
// Ghost Color
[muscle_group_id] + " ghost"
```

How to read them: `Geo Surface Layer` is the muscle geometry of Step 2 while the switch says Surface, and Null otherwise. `Geo Deep Layer` is the same idea for the deep muscles. `Geo Ghost Fill` is the surface muscles again, this time only in Deep mode, to be painted pale. `Geo Ghost` is the 104 ghost outlines, the hexes on the edge of each surface muscle. `Ghost Color` names a paler twin of each group color.

3. Duplicate **Step 3 · Group colors**, rename the copy **Step 4 · Surface or deep**. Right-click `p_Layer` in the Data pane > **Show Parameter**.
4. Open the **Geo Surface Muscle** layer. Drag `Geo Surface Layer` from the Data pane and drop it on top of the `COLLECT(Geo Surface Muscle)` pill on **Detail**: it replaces the geometry, and the layer is now named **Geo Surface Layer**.
5. Add three layers (drop each on **Add a Marks Layer**), and set each one up:

    | Layer | Detail | Color | Selection |
    |---|---|---|---|
    | Geo Ghost Fill | (nothing more) | #e4e5e1 | Disabled |
    | Geo Deep Layer | `Muscle Id` | `Muscle Group Id` | Disabled for now |
    | Geo Ghost | (nothing more) | `Ghost Color` | Disabled |

    All three: **Opacity** 100%, **Border** None.
6. Order the layers in the Marks card, top to bottom: **Geo Ghost**, **Geo Deep Layer**, **Geo Surface Layer**, **Geo Ghost Fill**, **Geo Body**.
7. Switch `p_Layer` to **Deep** so the ghost shows, open **Geo Ghost** > **Color** > **Edit Colors**, and give the 13 values (`grp_chest ghost` and so on) the colors in the **Ghost** column of the Step 3 table.

**You should see**, with `p_Layer` on Deep: 17 deep muscles in 35 pieces in full color, and around them the surface muscles as pale shapes with a soft colored outline. Back on Surface: the picture of Step 3.

**Try it.** In Deep mode, look at the forearms, the back of the upper arms and the back of the thighs: no deep muscle there, only the ghost. Three groups have no deep muscle on this map (triceps, forearms, back thigh), so the deep list of Step 8 ends with the line "Not in the deep layer: triceps, forearms, back thigh."

---

### Step 5: a tooltip with both names

**Why.** A muscle has an id, a common name and an anatomical name: `mus_gastrocnemius`, "calves (gastrocnemius)", "gastrocnemius". The file carries only the id, so three fields translate it, and a fourth says which layer is on. The names come from `dim_muscle.csv` and `dim_muscle_group.csv`, written out as one `WHEN` line per muscle so the workbook needs no join.

**Do.**

Create the four fields. The first two are long, one line for each of the 65 rows of `dim_muscle.csv`; copy them whole.

<details>
<summary>Common Name (65 lines)</summary>

```
// Common Name
CASE [muscle_id]
WHEN "mus_pectoralis_major" THEN "Pecs"
WHEN "mus_pectoralis_major_clavicular" THEN "Upper chest"
WHEN "mus_pectoralis_major_sternal" THEN "Mid and lower chest"
WHEN "mus_serratus_anterior" THEN "Serratus"
WHEN "mus_trapezius" THEN "Traps"
WHEN "mus_latissimus_dorsi" THEN "Lats"
WHEN "mus_teres_major" THEN "Teres major"
WHEN "mus_erector_spinae" THEN "Lower back muscles"
WHEN "mus_deltoid" THEN "Delts"
WHEN "mus_deltoid_anterior" THEN "Front delt"
WHEN "mus_deltoid_lateral" THEN "Side delt"
WHEN "mus_deltoid_posterior" THEN "Rear delt"
WHEN "mus_infraspinatus" THEN "Rotator cuff (infraspinatus)"
WHEN "mus_teres_minor" THEN "Rotator cuff (teres minor)"
WHEN "mus_biceps_brachii" THEN "Biceps"
WHEN "mus_brachialis" THEN "Brachialis"
WHEN "mus_triceps_brachii" THEN "Triceps"
WHEN "mus_brachioradialis" THEN "Brachioradialis"
WHEN "mus_pronator_teres" THEN "Pronator teres"
WHEN "mus_flexor_carpi_radialis" THEN "Wrist flexor (thumb side)"
WHEN "mus_palmaris_longus" THEN "Palmaris longus"
WHEN "mus_flexor_carpi_ulnaris" THEN "Wrist flexor (pinky side)"
WHEN "mus_extensor_carpi_radialis_longus" THEN "Wrist extensor (long, thumb side)"
WHEN "mus_extensor_carpi_radialis_brevis" THEN "Wrist extensor (short, thumb side)"
WHEN "mus_extensor_digitorum" THEN "Finger extensor"
WHEN "mus_extensor_carpi_ulnaris" THEN "Wrist extensor (pinky side)"
WHEN "mus_rectus_abdominis" THEN "Abs"
WHEN "mus_external_oblique" THEN "Obliques"
WHEN "mus_gluteus_maximus" THEN "Glutes"
WHEN "mus_gluteus_medius" THEN "Side glutes"
WHEN "mus_tensor_fasciae_latae" THEN "TFL"
WHEN "mus_quadriceps_femoris" THEN "Quads"
WHEN "mus_rectus_femoris" THEN "Quads (rectus femoris)"
WHEN "mus_vastus_lateralis" THEN "Outer quad"
WHEN "mus_vastus_medialis" THEN "Inner quad (teardrop)"
WHEN "mus_sartorius" THEN "Sartorius"
WHEN "mus_biceps_femoris" THEN "Hamstrings (outer)"
WHEN "mus_semitendinosus" THEN "Hamstrings (inner, cord-like)"
WHEN "mus_semimembranosus" THEN "Hamstrings (inner, broad)"
WHEN "mus_adductor_longus" THEN "Adductors (long)"
WHEN "mus_adductor_magnus" THEN "Adductors (large)"
WHEN "mus_gracilis" THEN "Gracilis"
WHEN "mus_pectineus" THEN "Pectineus"
WHEN "mus_gastrocnemius" THEN "Calves (gastrocnemius)"
WHEN "mus_soleus" THEN "Calves (soleus)"
WHEN "mus_tibialis_anterior" THEN "Shin muscle"
WHEN "mus_fibularis_longus" THEN "Outer calf (peroneals)"
WHEN "mus_rhomboids" THEN "Rhomboids"
WHEN "mus_levator_scapulae" THEN "Levator scapulae"
WHEN "mus_pectoralis_minor" THEN "Pec minor"
WHEN "mus_supraspinatus" THEN "Rotator cuff (supraspinatus)"
WHEN "mus_subscapularis" THEN "Rotator cuff (subscapularis)"
WHEN "mus_coracobrachialis" THEN "Coracobrachialis"
WHEN "mus_internal_oblique" THEN "Deep obliques"
WHEN "mus_transversus_abdominis" THEN "Deep abs (TVA)"
WHEN "mus_quadratus_lumborum" THEN "QL"
WHEN "mus_multifidus" THEN "Multifidus"
WHEN "mus_gluteus_minimus" THEN "Deep side glutes"
WHEN "mus_piriformis" THEN "Piriformis"
WHEN "mus_vastus_intermedius" THEN "Deep quad"
WHEN "mus_iliopsoas" THEN "Hip flexors"
WHEN "mus_psoas_major" THEN "Hip flexors (psoas)"
WHEN "mus_iliacus" THEN "Hip flexors (iliacus)"
WHEN "mus_adductor_brevis" THEN "Adductors (short)"
WHEN "mus_tibialis_posterior" THEN "Deep calf (tibialis posterior)"
END
```

</details>

<details>
<summary>Muscle Name (65 lines)</summary>

```
// Muscle Name
CASE [muscle_id]
WHEN "mus_pectoralis_major" THEN "pectoralis major"
WHEN "mus_pectoralis_major_clavicular" THEN "pectoralis major, clavicular head"
WHEN "mus_pectoralis_major_sternal" THEN "pectoralis major, sternocostal head"
WHEN "mus_serratus_anterior" THEN "serratus anterior"
WHEN "mus_trapezius" THEN "trapezius"
WHEN "mus_latissimus_dorsi" THEN "latissimus dorsi"
WHEN "mus_teres_major" THEN "teres major"
WHEN "mus_erector_spinae" THEN "erector spinae"
WHEN "mus_deltoid" THEN "deltoid"
WHEN "mus_deltoid_anterior" THEN "deltoid, anterior (clavicular) part"
WHEN "mus_deltoid_lateral" THEN "deltoid, lateral (acromial) part"
WHEN "mus_deltoid_posterior" THEN "deltoid, posterior (spinal) part"
WHEN "mus_infraspinatus" THEN "infraspinatus"
WHEN "mus_teres_minor" THEN "teres minor"
WHEN "mus_biceps_brachii" THEN "biceps brachii"
WHEN "mus_brachialis" THEN "brachialis"
WHEN "mus_triceps_brachii" THEN "triceps brachii"
WHEN "mus_brachioradialis" THEN "brachioradialis"
WHEN "mus_pronator_teres" THEN "pronator teres"
WHEN "mus_flexor_carpi_radialis" THEN "flexor carpi radialis"
WHEN "mus_palmaris_longus" THEN "palmaris longus"
WHEN "mus_flexor_carpi_ulnaris" THEN "flexor carpi ulnaris"
WHEN "mus_extensor_carpi_radialis_longus" THEN "extensor carpi radialis longus"
WHEN "mus_extensor_carpi_radialis_brevis" THEN "extensor carpi radialis brevis"
WHEN "mus_extensor_digitorum" THEN "extensor digitorum"
WHEN "mus_extensor_carpi_ulnaris" THEN "extensor carpi ulnaris"
WHEN "mus_rectus_abdominis" THEN "rectus abdominis"
WHEN "mus_external_oblique" THEN "external oblique"
WHEN "mus_gluteus_maximus" THEN "gluteus maximus"
WHEN "mus_gluteus_medius" THEN "gluteus medius"
WHEN "mus_tensor_fasciae_latae" THEN "tensor fasciae latae"
WHEN "mus_quadriceps_femoris" THEN "quadriceps femoris"
WHEN "mus_rectus_femoris" THEN "rectus femoris"
WHEN "mus_vastus_lateralis" THEN "vastus lateralis"
WHEN "mus_vastus_medialis" THEN "vastus medialis"
WHEN "mus_sartorius" THEN "sartorius"
WHEN "mus_biceps_femoris" THEN "biceps femoris"
WHEN "mus_semitendinosus" THEN "semitendinosus"
WHEN "mus_semimembranosus" THEN "semimembranosus"
WHEN "mus_adductor_longus" THEN "adductor longus"
WHEN "mus_adductor_magnus" THEN "adductor magnus"
WHEN "mus_gracilis" THEN "gracilis"
WHEN "mus_pectineus" THEN "pectineus"
WHEN "mus_gastrocnemius" THEN "gastrocnemius"
WHEN "mus_soleus" THEN "soleus"
WHEN "mus_tibialis_anterior" THEN "tibialis anterior"
WHEN "mus_fibularis_longus" THEN "fibularis longus"
WHEN "mus_rhomboids" THEN "rhomboids"
WHEN "mus_levator_scapulae" THEN "levator scapulae"
WHEN "mus_pectoralis_minor" THEN "pectoralis minor"
WHEN "mus_supraspinatus" THEN "supraspinatus"
WHEN "mus_subscapularis" THEN "subscapularis"
WHEN "mus_coracobrachialis" THEN "coracobrachialis"
WHEN "mus_internal_oblique" THEN "internal oblique"
WHEN "mus_transversus_abdominis" THEN "transversus abdominis"
WHEN "mus_quadratus_lumborum" THEN "quadratus lumborum"
WHEN "mus_multifidus" THEN "multifidus"
WHEN "mus_gluteus_minimus" THEN "gluteus minimus"
WHEN "mus_piriformis" THEN "piriformis"
WHEN "mus_vastus_intermedius" THEN "vastus intermedius"
WHEN "mus_iliopsoas" THEN "iliopsoas"
WHEN "mus_psoas_major" THEN "psoas major"
WHEN "mus_iliacus" THEN "iliacus"
WHEN "mus_adductor_brevis" THEN "adductor brevis"
WHEN "mus_tibialis_posterior" THEN "tibialis posterior"
END
```

</details>

```
// Group Name
CASE [muscle_group_id]
WHEN "grp_chest" THEN "Chest"
WHEN "grp_upper_back" THEN "Upper back"
WHEN "grp_lower_back" THEN "Lower back"
WHEN "grp_shoulders" THEN "Shoulders"
WHEN "grp_biceps_front_arm" THEN "Biceps and front arm"
WHEN "grp_triceps" THEN "Triceps"
WHEN "grp_forearms" THEN "Forearms"
WHEN "grp_core" THEN "Core"
WHEN "grp_glutes" THEN "Glutes"
WHEN "grp_front_thigh" THEN "Front thigh"
WHEN "grp_back_thigh" THEN "Back thigh"
WHEN "grp_inner_thigh" THEN "Inner thigh"
WHEN "grp_calves" THEN "Calves"
END
```

```
// Layer Word
LOWER([p_Layer]) + " layer"
```

`Layer Word` reads the parameter and no column of the file. Only the active layer draws, so the switch itself says which layer the pointer is on.

1. Duplicate **Step 4 · Surface or deep**, rename the copy **Step 5 · Tooltip**.
2. Open the **Geo Surface Layer** layer. Drag `Common Name`, `Muscle Name`, `Group Name` and `Layer Word` onto its **Tooltip**. A dimension dropped on Tooltip becomes an Attribute by itself: one value per mark, which is true here because each mark is one muscle.
3. Click **Tooltip**. Delete the text in the box and build three lines with **Insert**:

    ```text
    <ATTR(Common Name)>
    <ATTR(Muscle Name)>
    <ATTR(Group Name)> · <ATTR(Layer Word)>
    ```

    Make the first line bold and the second italic. Untick **Include command buttons**, then **OK**.
4. Do the same on the **Geo Deep Layer** layer: the same four fields and the same three lines.
5. Selection is still disabled on both layers, and a layer without selection shows no tooltip. Turn it back on for these two: ▾ > untick **Disable Selection** on **Geo Surface Layer** and on **Geo Deep Layer**.

**You should see**, with the pointer on a calf in Surface mode: Calves (gastrocnemius) · gastrocnemius · Calves · surface layer, on three lines.

**Try it.** Switch to Deep and hover the muscle between the shoulder blades: "Rhomboids", "rhomboids", "Upper back · deep layer". Then hover the pale shape around it. No tooltip: the ghost has selection off, and the pointer goes through it.

---

### Step 6: click to pick, click again to drop

**Why.** A selection of several muscles has to live somewhere. A parameter holds one value, so the value is a string with every picked id between pipes: `|mus_deltoid_anterior|mus_deltoid_lateral|`. Each muscle computes what the string would become if it were clicked: itself added, or itself taken out. A parameter action writes that string back. The pipes on both sides matter: `|mus_deltoid|` can't be mistaken for the start of `|mus_deltoid_anterior|`.

**Do.**

1. Create a parameter: **Name** `p_Pick`, **Data type** String, **Allowable values** All, **Current value** `|` (one pipe: nothing picked).
2. Create the fields:

```
// Is Picked
CONTAINS([p_Pick], "|" + [muscle_id] + "|") OR ([p_Layer] = "Surface" AND [layer] = "surface" AND IFNULL([deep_pattern], "") <> ""
    AND REGEXP_MATCH([p_Pick], [deep_pattern]))
```

```
// Pick Toggle
IF CONTAINS([p_Pick], "|" + [muscle_id] + "|")
THEN REPLACE([p_Pick], "|" + [muscle_id] + "|", "|")
ELSE [p_Pick] + [muscle_id] + "|"
END
```

```
// Any Picked
CONTAINS([p_Pick], "mus_")
```

```
// Muscle Color
IF [Any Picked] AND NOT [Is Picked] THEN [muscle_group_id] + " dim" ELSE [muscle_group_id] END
```

How to read them:

- `Is Picked` is true when the muscle's id is in the string. The second half is the shown-as rule: in Surface mode, a surface muscle also counts as picked when a deep muscle under it is in the string. The file's `deep_pattern` holds the deep ids shown as each surface muscle (those under it, and four that are placed on the nearest drawn muscle, see Step 8), written as a search pattern such as `\|(mus_levator_scapulae|mus_rhomboids|mus_supraspinatus)\|` on the traps; 13 surface muscles carry a pattern and the others have an empty one, which the formula skips.
- `Pick Toggle` is the string after a click on this muscle: without its id if it was picked, with its id at the end if it was not.
- `Any Picked` is true once the string holds an id.
- `Muscle Color` is the group, or the group plus the word `dim` for a muscle that is not picked while others are. The dimmed color is the group color mixed 46% toward the page color #f2f3ef.

3. Duplicate **Step 5 · Tooltip**, rename the copy **Step 6 · Click to pick**. Show the `p_Pick` parameter (right-click > **Show Parameter**).
4. On the **Geo Surface Layer** layer: drag `Muscle Color` onto **Color** in place of `Muscle Group Id` (drop it on the Color pill). Drag `Pick Toggle`, `zzTrue` and `zzFalse` onto **Detail** (section 0.4 has the two zz fields). Do the same on the **Geo Deep Layer** layer.
5. Colors for `Muscle Color`, in two passes. With `p_Pick` at `|`, click **Color** > **Edit Colors** and give the 13 group values the **Color** column of the Step 3 table. Then type `|mus_deltoid_anterior|` into the `p_Pick` box and press Enter: every other muscle now carries a `dim` value. Open **Edit Colors** again and give the 13 values that end in `dim` the **Dimmed** column. Set `p_Pick` back to `|`.
6. **Worksheet > Actions > Add Action > Change Parameter**:

    | Name | Source sheet | Run action on | Target parameter | Source field | Clearing the selection will |
    |---|---|---|---|---|---|
    | Pick (Step 6 · Click to pick) | Step 6 · Click to pick | Select | p_Pick | Pick Toggle | Keep current value |

7. Click the front of a shoulder. The muscle is picked, but it also stays selected in Tableau's own sense: a second click on it clears that selection and writes nothing. Add the deselect trick of section 0.4: **Add Action > Filter**, name `Deselect Step 6 · Click to pick`, source and target **Step 6 · Click to pick**, **Show all values**, zzTrue → zzFalse.

**You should see**, after one click on the front delt: `p_Pick` reads `|mus_deltoid_anterior|`, the front delt keeps its color on both shoulders and every other muscle fades.

**Try it.**

| Do | `p_Pick` | The body |
|---|---|---|
| Click the side delt, next to it | `\|mus_deltoid_anterior\|mus_deltoid_lateral\|` | The side delt lights too: 4 pieces, 2 on each body, from one click |
| Click the front delt again | `\|mus_deltoid_lateral\|` | The front delt fades |
| Click the side delt again | `\|` | Every muscle is back in full color |
| Switch to Deep, click the rhomboids, switch to Surface | `\|mus_rhomboids\|` | In Deep, 3 pieces of the rhomboids light. In Surface the traps light in their place: Rhomboids lights traps, the muscle drawn over them. The pick survives the switch |

Set `p_Pick` back to `|` and `p_Layer` to Surface before you go on.

---

### Step 7: a picked muscle pops out

**Why.** A picked muscle differs from the rest only because the others fade. It should also rise off the body: a copy 10% larger, with a soft shadow under it. Tableau's Size control does not resize polygons, so the file brings the larger copies ready-made: 139 pop-out copies and 139 shadows, one of each per muscle piece. Two more layers draw the ones that are picked.

**Do.**

```
// Geo Shadow
IF [kind] = "shadow" AND [layer] = LOWER([p_Layer]) AND [Is Picked] THEN [Geometry] END
```

```
// Geo Popout
IF [kind] = "popout" AND [layer] = LOWER([p_Layer]) AND [Is Picked] THEN [Geometry] END
```

How to read them: each one keeps the copies of the active layer (`LOWER([p_Layer])` turns "Surface" into the file's `surface`) whose muscle is picked. With nothing picked both are Null everywhere, and the two layers are empty.

1. Duplicate **Step 6 · Click to pick**, rename the copy **Step 7 · Pop-out**.
2. Add the layer **Geo Shadow**: color #161a1e, **Opacity** 34%, **Border** None, selection disabled.
3. Add the layer **Geo Popout** on top of it: `Muscle Id` on **Detail** and `Muscle Group Id` on **Color** (it takes the 13 colors of Step 3 by itself), **Opacity** 100%, **Border** None. Drag `Pick Toggle`, `zzTrue` and `zzFalse` onto its **Detail**, so a click on the pop-out removes the pick. Give it the tooltip of Step 5: the same four fields and the same three lines.
4. Order, top to bottom: **Geo Popout**, **Geo Shadow**, **Geo Ghost**, **Geo Deep Layer**, **Geo Surface Layer**, **Geo Ghost Fill**, **Geo Body**.
5. The two actions of Step 6 belong to that sheet. Add both again here, with this sheet as source and target: `Pick (Step 7 · Pop-out)` and `Deselect Step 7 · Pop-out`.

**You should see**, after a click on the front delt: the muscle a little larger than before on both shoulders, in full color, with a dark soft edge down and to the right of it.

**Try it.** Click the pop-out itself: the pick is removed, because the pop-out carries the same `Pick Toggle` as the muscle under it. Then pick the rhomboids in Deep and switch to Surface: the traps pop out, shadow included, since the surface copies carry the same `deep_pattern`.

---

### Step 8: a list you can tick

**Why.** Small muscles are hard to hit, and nobody wants 5 clicks for the shoulders. A list on the side offers every name with a box to tick: 47 surface names and 18 deep names, under their groups. A tick on a group or on a parent (pecs, delts, quads, hip flexors) picks all its parts at once. The list writes into the same `p_Pick` as the clicks, so the body and the list always agree. A parameter belongs to the workbook, so a second data source can read and write it with no join between the two.

Each row of `body_list_slots.csv` is one line of the list: 89 rows, of which 60 surface rows (13 groups, 3 parents and 44 parts) and 29 deep rows (10 groups, 1 parent, 17 parts and the foot line). `list_column` and `slot` say where the line goes.

**Do.**

1. Top menu **Data > New Data Source > Text file**, pick `body_list_slots.csv`. Go back to a new worksheet, name it **Step 8 · Tick list**, and click **body_list_slots** at the top of the Data pane, so the new fields are made in that source.
2. Create the fields. `Row Parts` first: for a group or a parent row it lists the parts under it, and for a part row the part itself.

<details>
<summary>Row Parts (27 rows with parts under them)</summary>

```
// Row Parts
CASE [layer] + ":" + [select_id]
WHEN "surface:grp_chest" THEN "|mus_pectoralis_major_clavicular|mus_pectoralis_major_sternal|mus_serratus_anterior|"
WHEN "surface:mus_pectoralis_major" THEN "|mus_pectoralis_major_clavicular|mus_pectoralis_major_sternal|"
WHEN "surface:grp_upper_back" THEN "|mus_trapezius|mus_latissimus_dorsi|mus_teres_major|"
WHEN "surface:grp_lower_back" THEN "|mus_erector_spinae|"
WHEN "surface:grp_shoulders" THEN "|mus_deltoid_anterior|mus_deltoid_lateral|mus_deltoid_posterior|mus_infraspinatus|mus_teres_minor|"
WHEN "surface:mus_deltoid" THEN "|mus_deltoid_anterior|mus_deltoid_lateral|mus_deltoid_posterior|"
WHEN "surface:grp_biceps_front_arm" THEN "|mus_biceps_brachii|mus_brachialis|"
WHEN "surface:grp_triceps" THEN "|mus_triceps_brachii|"
WHEN "surface:grp_forearms" THEN "|mus_brachioradialis|mus_pronator_teres|mus_flexor_carpi_radialis|mus_palmaris_longus|mus_flexor_carpi_ulnaris|mus_extensor_carpi_radialis_longus|mus_extensor_carpi_radialis_brevis|mus_extensor_digitorum|mus_extensor_carpi_ulnaris|"
WHEN "surface:grp_core" THEN "|mus_rectus_abdominis|mus_external_oblique|"
WHEN "surface:grp_glutes" THEN "|mus_gluteus_maximus|mus_gluteus_medius|mus_tensor_fasciae_latae|"
WHEN "surface:grp_front_thigh" THEN "|mus_rectus_femoris|mus_vastus_lateralis|mus_vastus_medialis|mus_sartorius|"
WHEN "surface:mus_quadriceps_femoris" THEN "|mus_rectus_femoris|mus_vastus_lateralis|mus_vastus_medialis|"
WHEN "surface:grp_back_thigh" THEN "|mus_biceps_femoris|mus_semitendinosus|mus_semimembranosus|"
WHEN "surface:grp_inner_thigh" THEN "|mus_adductor_longus|mus_adductor_magnus|mus_gracilis|mus_pectineus|"
WHEN "surface:grp_calves" THEN "|mus_gastrocnemius|mus_soleus|mus_tibialis_anterior|mus_fibularis_longus|"
WHEN "deep:grp_chest" THEN "|mus_pectoralis_minor|"
WHEN "deep:grp_upper_back" THEN "|mus_rhomboids|mus_levator_scapulae|"
WHEN "deep:grp_lower_back" THEN "|mus_quadratus_lumborum|mus_multifidus|"
WHEN "deep:grp_shoulders" THEN "|mus_supraspinatus|mus_subscapularis|"
WHEN "deep:grp_biceps_front_arm" THEN "|mus_coracobrachialis|"
WHEN "deep:grp_core" THEN "|mus_internal_oblique|mus_transversus_abdominis|"
WHEN "deep:grp_glutes" THEN "|mus_gluteus_minimus|mus_piriformis|"
WHEN "deep:grp_front_thigh" THEN "|mus_vastus_intermedius|mus_psoas_major|mus_iliacus|"
WHEN "deep:mus_iliopsoas" THEN "|mus_psoas_major|mus_iliacus|"
WHEN "deep:grp_inner_thigh" THEN "|mus_adductor_brevis|"
WHEN "deep:grp_calves" THEN "|mus_tibialis_posterior|"
ELSE "|" + [select_id] + "|"
END
```

</details>

```
// Show In List
[layer] = LOWER([p_Layer])
```

```
// Pick Pattern
"\|(" + MID([p_Pick], 2, LEN([p_Pick]) - 2) + ")\|"
```

```
// Row Rest
IF [p_Pick] = "|" THEN REPLACE([Row Parts], "|", "||")
ELSE REGEXP_REPLACE(REPLACE([Row Parts], "|", "||"), [Pick Pattern], "")
END
```

```
// Box State
IF [Row Rest] = "||" THEN 2
ELSEIF [Row Rest] = REPLACE([Row Parts], "|", "||") THEN 0
ELSE 1
END
```

```
// Pick Toggle
IF [Box State] = 2
THEN REPLACE(REGEXP_REPLACE(REPLACE([p_Pick], "|", "||"), "\|(" + MID([Row Parts], 2, LEN([Row Parts]) - 2) + ")\|", ""), "||", "|")
ELSE [p_Pick] + MID(REPLACE([Row Rest], "||", "|"), 2)
END
```

```
// Box Shape
IF [kind] = "foot" THEN "blank" ELSE [muscle_group_id] + "_" + STR([Box State]) END
```

```
// Blank Shape
"blank"
```

```
// Group Label
IF [kind] = "group" THEN UPPER(LEFT([label], 1)) + MID([label], 2) ELSE "" END
```

```
// Name Indent
IF [indent] > 1 THEN CHAR(160) + CHAR(160) + CHAR(160) + CHAR(160) ELSE "" END
```

```
// Item Name
[Name Indent] + UPPER(LEFT([label], 1)) + MID([label], 2)
```

```
// Item Bold
IF ([kind] = "part" OR [kind] = "parent") AND [Box State] = 2 THEN [Item Name] ELSE "" END
```

```
// Item Plain
IF ([kind] = "part" OR [kind] = "parent") AND [Box State] <> 2 THEN [Item Name] ELSE "" END
```

```
// Foot Label
IF [kind] = "foot" THEN [label] ELSE "" END
```

```
// Sub Line
[Name Indent] + IFNULL([second_line], "")
```

```
// Box X
CASE [list_column] WHEN 1 THEN 7 WHEN 2 THEN 179 ELSE 401 END
```

<details>
<summary>Row Y (89 lines)</summary>

```
// Row Y
CASE [layer] + ":" + STR([list_column]) + ":" + STR([slot])
WHEN "surface:1:1" THEN 12
WHEN "surface:1:2" THEN 38
WHEN "surface:1:3" THEN 58
WHEN "surface:1:4" THEN 78
WHEN "surface:1:5" THEN 98
WHEN "surface:1:6" THEN 134
WHEN "surface:1:7" THEN 160
WHEN "surface:1:8" THEN 180
WHEN "surface:1:9" THEN 200
WHEN "surface:1:10" THEN 236
WHEN "surface:1:11" THEN 262
WHEN "surface:1:12" THEN 298
WHEN "surface:1:13" THEN 324
WHEN "surface:1:14" THEN 344
WHEN "surface:1:15" THEN 364
WHEN "surface:1:16" THEN 384
WHEN "surface:1:17" THEN 404
WHEN "surface:1:18" THEN 424
WHEN "surface:2:1" THEN 12
WHEN "surface:2:2" THEN 38
WHEN "surface:2:3" THEN 58
WHEN "surface:2:4" THEN 94
WHEN "surface:2:5" THEN 120
WHEN "surface:2:6" THEN 156
WHEN "surface:2:7" THEN 182
WHEN "surface:2:8" THEN 202
WHEN "surface:2:9" THEN 222
WHEN "surface:2:10" THEN 242
WHEN "surface:2:11" THEN 262
WHEN "surface:2:12" THEN 282
WHEN "surface:2:13" THEN 302
WHEN "surface:2:14" THEN 322
WHEN "surface:2:15" THEN 342
WHEN "surface:2:16" THEN 378
WHEN "surface:2:17" THEN 404
WHEN "surface:2:18" THEN 424
WHEN "surface:2:19" THEN 460
WHEN "surface:2:20" THEN 486
WHEN "surface:2:21" THEN 506
WHEN "surface:2:22" THEN 526
WHEN "surface:3:1" THEN 12
WHEN "surface:3:2" THEN 38
WHEN "surface:3:3" THEN 58
WHEN "surface:3:4" THEN 78
WHEN "surface:3:5" THEN 98
WHEN "surface:3:6" THEN 118
WHEN "surface:3:7" THEN 154
WHEN "surface:3:8" THEN 180
WHEN "surface:3:9" THEN 200
WHEN "surface:3:10" THEN 220
WHEN "surface:3:11" THEN 256
WHEN "surface:3:12" THEN 282
WHEN "surface:3:13" THEN 302
WHEN "surface:3:14" THEN 322
WHEN "surface:3:15" THEN 342
WHEN "surface:3:16" THEN 378
WHEN "surface:3:17" THEN 404
WHEN "surface:3:18" THEN 424
WHEN "surface:3:19" THEN 444
WHEN "surface:3:20" THEN 464
WHEN "deep:1:1" THEN 12
WHEN "deep:1:2" THEN 36
WHEN "deep:1:3" THEN 94
WHEN "deep:1:4" THEN 118
WHEN "deep:1:5" THEN 152
WHEN "deep:1:6" THEN 210
WHEN "deep:1:7" THEN 234
WHEN "deep:1:8" THEN 268
WHEN "deep:1:9" THEN 326
WHEN "deep:1:10" THEN 350
WHEN "deep:1:11" THEN 384
WHEN "deep:2:1" THEN 12
WHEN "deep:2:2" THEN 36
WHEN "deep:2:3" THEN 94
WHEN "deep:2:4" THEN 118
WHEN "deep:2:5" THEN 152
WHEN "deep:2:6" THEN 210
WHEN "deep:2:7" THEN 234
WHEN "deep:2:8" THEN 268
WHEN "deep:3:1" THEN 12
WHEN "deep:3:2" THEN 36
WHEN "deep:3:3" THEN 70
WHEN "deep:3:4" THEN 104
WHEN "deep:3:5" THEN 138
WHEN "deep:3:6" THEN 196
WHEN "deep:3:7" THEN 220
WHEN "deep:3:8" THEN 278
WHEN "deep:3:9" THEN 302
WHEN "deep:1:12" THEN 432
END
```

</details>

```
// Second Y
CASE [layer] + ":" + STR([list_column]) + ":" + STR([slot])
WHEN "deep:1:2" THEN 50
WHEN "deep:1:4" THEN 132
WHEN "deep:1:5" THEN 166
WHEN "deep:1:7" THEN 248
WHEN "deep:1:8" THEN 282
WHEN "deep:1:10" THEN 364
WHEN "deep:1:11" THEN 398
WHEN "deep:2:2" THEN 50
WHEN "deep:2:4" THEN 132
WHEN "deep:2:5" THEN 166
WHEN "deep:2:7" THEN 248
WHEN "deep:2:8" THEN 282
WHEN "deep:3:2" THEN 50
WHEN "deep:3:3" THEN 84
WHEN "deep:3:4" THEN 118
WHEN "deep:3:5" THEN 152
WHEN "deep:3:7" THEN 234
WHEN "deep:3:9" THEN 316
END
```

Create `zzTrue` and `zzFalse` in this source too (section 0.4): a calculated field belongs to one data source.

How to read them:

- `Row Rest` answers "which of this row's parts are not picked yet?". It doubles the pipes of `Row Parts` so every id has its own pair (`||a||b||`), then deletes each picked id together with its pair. `Pick Pattern` is the pick string turned into a search pattern: `|a|b|` becomes `\|(a|b)\|`, "a or b, between pipes".
- `Box State` reads the answer: nothing left (`||`) is 2, a full box; nothing removed is 0, an empty box; anything else is 1, a dash.
- `Pick Toggle` is the string after a click on the row. A full box removes all the row's parts from the string. An empty box or a dash adds the parts that are missing.
- `Box Shape` names the image: the group and the state, such as `grp_shoulders_1`.
- `Box X` and `Row Y` place the box of each row, in pixels from the left and from the top of the list. The three columns start at 0, 172 and 394 pixels, and a box is 13 pixels wide, so its middle sits 7 further: 7, 179 and 401. `Row Y` has one line per row of the file: 20 pixels from one name to the next in Surface, 34 in Deep where every name has a second line, and a wider gap before each group. `Second Y` is where that second line goes, 14 pixels under its name.
- `Group Label`, `Item Bold`, `Item Plain` and `Foot Label` are four ways to write the row's text, and each row fills one of them: a group name, a ticked name (drawn in bold), a name that is not ticked, or the closing line of the deep list. One label can't change its font by itself, so each font gets its own field.
- `Name Indent` is four no-break spaces (`CHAR(160)`) for a part under a parent. Plain spaces at the start of a label get dropped; these stay. The box stays on the column line and only the name moves in.
- `Sub Line` is the file's `second_line` with the same indent. The field is called `Name Indent` and not `Indent` because the file already has a column that shows as `Indent` in the Data pane.

3. Drag `Show In List` to **Filters**, keep **True**. The list now follows `p_Layer`.
4. Right-click `List Column` and `Slot` in the Data pane > **Convert to Dimension**.
5. Drag `Box X` to **Columns**, then right-click its pill > **Measure > Minimum**. Drag `Row Y` to **Rows**, **Measure > Minimum**. Drag `Second Y` to **Rows**, right of it, **Measure > Minimum**, then right-click that pill > **Dual Axis**.
6. Fix the axes, so a pixel in the formulas is a pixel on the page. Right-click each axis > **Edit Axis**:

    | Axis | Range | Scale |
    |---|---|---|
    | Min. Box X | Fixed, 0 to 582 | |
    | Min. Row Y | Fixed, 0 to 548 | Reversed |
    | Min. Second Y | Fixed, 0 to 548 | Reversed |

    Then right-click each axis and untick **Show Header**. On the worksheet the list stretches with the window; in Step 14 its zone is 582 × 548 and every row lands on its pixel.
7. The Marks card has three sections: **All**, **MIN(Row Y)** and **MIN(Second Y)**. Open **MIN(Row Y)**: mark type **Shape**. Drag `Box Shape` onto **Shape**. Drag `Select Id`, `List Column`, `Slot`, `Pick Toggle`, `zzTrue` and `zzFalse` onto **Detail**. Drag `Group Label`, `Item Bold`, `Item Plain` and `Foot Label` onto **Label**; click **Label**, tick **Allow labels to overlap other marks**, pick **Marks to Label: All**, set **Alignment** to horizontal **Right** (the text sits right of the box), and in the text editor (**…**) put the four fields on one line with no space between them: `<Group Label>` and `<Item Bold>` in bold, `<Item Plain>` plain, `<Foot Label>` in gray. Drag the **Size** slider until a box is about as tall as a line of text.
8. Open **MIN(Second Y)**: mark type **Shape**. Drag `Blank Shape` onto **Shape**, the same six fields onto **Detail**, and `Sub Line` onto **Label**, with the same alignment, in a smaller gray font. Click **Shape** and give the value `blank` the image `blank.png` from the palette **Hex body map**.
9. Assign the tick boxes, in two passes, because no single pick puts every image on screen. First pass, with `p_Pick` at `|`: every box is empty, so the 13 values that end in `_0` are listed. Open **MIN(Row Y)** > **Shape**, pick the palette **Hex body map** under **Select Shape Palette**, and give each `_0` value its empty box. Second pass: type this into `p_Pick` (show the parameter first). It picks one muscle in each group.

    ```text
    |mus_pectoralis_major_clavicular|mus_trapezius|mus_erector_spinae|mus_deltoid_anterior|mus_biceps_brachii|mus_triceps_brachii|mus_brachioradialis|mus_rectus_abdominis|mus_gluteus_maximus|mus_rectus_femoris|mus_biceps_femoris|mus_adductor_longus|mus_gastrocnemius|
    ```

    Open **Shape** again and assign the 13 values that end in `_2` (the check) and the 11 that end in `_1` (the dash). The palette shows the images in file-name order: the blank first, then three per group (empty, dash, check), with the groups in the same alphabetical order as the values on the left. Click a value, then its image: `grp_back_thigh_0` gets the empty olive box, `grp_back_thigh_1` the dash, `grp_back_thigh_2` the check, and so on down the list. With this pick, 11 groups show a dash; Lower back and Triceps hold one muscle each in Surface, so their dash images don't appear yet. Third pass, in Deep: switch `p_Layer` to Deep and type `|mus_quadratus_lumborum|` into `p_Pick` (it ticks QL). Lower back has two deep muscles, QL and multifidus, so its box shows a dash: give `grp_lower_back_1` its dash image. `grp_lower_back_1` only shows in Deep, and Triceps has no deep muscle, so its dash never appears. That makes 38 values in all over the three passes. While in Deep, give the value `blank` (the foot line) the image `blank.png`, or Tableau draws a circle there. Set `p_Pick` back to `|` and `p_Layer` to Surface.
10. If a small gray pill at the bottom right says some values are null (the rows with no second line), right-click it > **Hide Indicator**. Top menu **Format > Lines**, set **Grid Lines** and **Zero Lines** to **None** on the **Sheet** tab.
11. **Worksheet > Actions**: a **Change Parameter** action named `Tick (Step 8 · Tick list)`, source this sheet, **Select**, target `p_Pick`, source field `Pick Toggle`, **Keep current value**; and the deselect trick, `Deselect Step 8 · Tick list`.

**You should see** three columns of empty boxes with names on their right, group names in bold: 18 · 22 · 20 rows in the three columns, 60 in all. Switch `p_Layer` to Deep: 28 rows in Deep, then the foot line, in columns of 11 · 8 · 9, each name with a gray line under it such as "under traps", 18 second lines.

**Try it.**

| Do | The list | `p_Pick` |
|---|---|---|
| Tick **Shoulders** | Shoulders and the six names under it show a check, and the names turn bold | 5 ids: `\|mus_deltoid_anterior\|mus_deltoid_lateral\|mus_deltoid_posterior\|mus_infraspinatus\|mus_teres_minor\|` |
| Untick **Front delt** | Front delt is empty; Shoulders and Delts turn to a dash | 4 ids |
| Tick **Shoulders** again | The dash adds what is missing: all checks again | 5 ids |
| Tick **Shoulders** once more | All seven boxes are empty | `\|` |
| In Deep, tick **Hip flexors** | The parent and its two parts show a check | `\|mus_psoas_major\|mus_iliacus\|` |

Go to **Step 7 · Pop-out** after any of these: the body shows the same pick, because both sheets read one parameter. Tick every surface group: 44 ids, every drawn surface muscle. Do the same in Deep mode: 17 ids in Deep.

Four deep rows have a different second line: 4 rows say "shown as", for example "shown as sartorius on this map". Those four are not under a muscle of the surface view: the subscapularis sits on the front of the shoulder blade, behind the ribs seen from the front, and the hip flexors sit against the spine and inside the pelvis. The map still has to light something in Surface mode, so it lights the nearest drawn muscle and says so: the hip flexors light the sartorius.

---

### Step 9: reset

**Why.** A dashboard opens in the state it was saved in. Save it with five muscles picked in Deep mode and every visitor starts there. One button puts everything back: nothing picked, Surface layer. A click can run several parameter actions, one per parameter.

**Do.**

```
// Reset Pick
"|"
```

```
// Reset Layer
"Surface"
```

```
// Reset Label
"Reset"
```

1. New worksheet **Step 9 · Reset**, in the **body_list_slots** source. Mark type **Text**. Drag `Reset Label` onto **Text**, and `Reset Pick`, `Reset Layer`, `zzTrue` and `zzFalse` onto **Detail**.
2. **Worksheet > Actions**, two **Change Parameter** actions and the deselect trick:

    | Name | Source sheet | Run action on | Target parameter | Source field | Clearing the selection will |
    |---|---|---|---|---|---|
    | Reset pick (Step 9 · Reset) | Step 9 · Reset | Select | p_Pick | Reset Pick | Keep current value |
    | Reset layer (Step 9 · Reset) | Step 9 · Reset | Select | p_Layer | Reset Layer | Keep current value |

    Then `Deselect Step 9 · Reset`: a **Filter** action from this sheet to itself, **Show all values**, zzTrue → zzFalse.

**You should see** the word "Reset" on an empty sheet.

**Try it.** Show both parameters on this sheet. Set `p_Layer` to Deep, type `|mus_rhomboids|` into `p_Pick`, then click Reset: `p_Layer` says Surface and `p_Pick` says `|`. Click it twice: the second click works too, because nothing stays highlighted.

The downloaded workbook's Reset carries one more field, `Reset Side`, for the side switch of Step 13. The list and the reset meet the body on the finished page, in Step 14.

---

### Step 10: the Level 1 checkpoint

**Why.** Level 1 is complete: a body in two views, group colors, a surface and a deep layer, tooltips, a click that picks and a pick that pops out, with a list and a reset that write to the same two parameters. This step gathers the map on one sheet and runs every check on it. If you stop here, this sheet is a working body map. If you go on, Level 2 starts from a known good state.

**Do.**

1. Duplicate **Step 7 · Pop-out**, rename the copy **Step 10 · Level 1 checkpoint**. Show `p_Layer` and `p_Pick` on it.
2. Actions belong to the sheet they were made on, so add the two for this one: **Worksheet > Actions**, a **Change Parameter** action named `Pick (Step 10 · Level 1 checkpoint)` (source this sheet, **Select**, target `p_Pick`, source field `Pick Toggle`, **Keep current value**), and the deselect trick, `Deselect Step 10 · Level 1 checkpoint`.
3. Check the layers in the Marks card, top to bottom: **Geo Popout**, **Geo Shadow**, **Geo Ghost**, **Geo Deep Layer**, **Geo Surface Layer**, **Geo Ghost Fill**, **Geo Body**. Selection is on for three of them (Geo Popout, Geo Deep Layer, Geo Surface Layer) and off for the other four.

**You should see** the two bodies in the 13 group colors, with `p_Layer` on Surface and `p_Pick` at `|`.

**Try it.** Run Level 1 from end to end:

| Do | The sheet |
|---|---|
| Click the side delt | It pops out on both bodies with a shadow, and every other muscle fades |
| Click it again | Every muscle is back in full color |
| Set `p_Layer` to Deep | 17 deep muscles in color, the surface as a ghost |
| Click the rhomboids, then set `p_Layer` to Surface | The rhomboids pop out in Deep; in Surface the traps pop out in their place |
| Go to **Step 8 · Tick list** and tick **Shoulders**, then come back | Five muscles are up: the list and the map share `p_Pick` |
| Go to **Step 9 · Reset**, click Reset, then come back | Surface, nothing picked |

Level 1 is done: one file of shapes, drawn as a body you can read and pick from. The map, the list and the reset are three sheets that agree because they read the same parameters. Level 2 improves the look of the map, then Step 14 puts the three on one page.

---

## Part 2: Level 2, shading, callouts and sides

Level 2 adds three things to the body of Level 1, then builds the finished page. Every hex gets its own shade, darker at the rim of a muscle and lighter toward its middle, so the muscles look rounded. Each picked muscle gets a label at the edge of the page, joined to it by a line. And a switch lights the left side, the right side or both. The shading reads the file's 16,878 hexes (14,348 surface and 2,530 deep). Level 2 uses the data sources and the fields of Level 1, so do Level 1 first.

One idea is new. In Level 1 the muscle layer did two jobs: it showed the color and it took the click. Level 2 splits them. The 16,878 hexes show the color, on a layer with selection off, and the muscle shapes sit on top of them, see-through, and take the click.

### Step 11: a shade for every hex

**Why.** A muscle drawn in one flat color looks like a sticker. The file has every hex as its own feature, with a `depth` from 0.1 to 1.0: low at the rim of the muscle, high in its middle. Five bands of depth, each with its own shade of the group color, are enough to round the muscle. A hex is too small to be the unit of a click, and 16,878 marks that react to the pointer would be slow, so the hex layer gets no selection. The muscle layers of Level 1 stay on top as the click layer, with their opacity near zero.

**Do.**

```
// Geo Hex
IF [kind] = "hex" AND [layer] = LOWER([p_Layer]) AND NOT ISNULL([muscle_id]) THEN [Geometry] END
```

```
// Hex Band
MIN(4, INT([depth] * 5))
```

```
// Hex Color
[muscle_group_id] + " " + STR([Hex Band]) + IIF([Any Picked] AND NOT [Is Picked], " dim", "")
```

How to read them: `Geo Hex` keeps the hexes of the active layer that belong to a muscle, 11,750 hexes in Surface and 2,530 in Deep. Of the 14,348 surface hexes in the file, 11,750 belong to a muscle and 2,598 to the rest of the body, which the body layer already draws. `Hex Band` turns the depth into 5 bands, 0 to 4. `Hex Color` names the color: the group, the band and, as in Step 6, the word `dim` when other muscles are picked and this one is not. The hexes carry the `deep_pattern` of their muscle, so a deep pick shades the surface muscle over it too.

1. Duplicate **Step 7 · Pop-out**, rename the copy **Step 11 · Hex shading**. Click **body_layers** at the top of the Data pane, so the new fields are made in that source. Right-click `Hex Band` in the Data pane > **Convert to Dimension**.
2. Add the layer **Geo Hex**: `Hex Color` on **Color**, **Opacity** 100%, **Border** None, selection disabled. No field goes on Detail: one mark per color is enough, and far faster than one per hex.
3. Move **Geo Hex** down in the Marks card, right above **Geo Ghost Fill**. Top to bottom: **Geo Popout**, **Geo Shadow**, **Geo Ghost**, **Geo Deep Layer**, **Geo Surface Layer**, **Geo Hex**, **Geo Ghost Fill**, **Geo Body**.
4. Make the two muscle layers see-through. On **Geo Surface Layer** and on **Geo Deep Layer**: remove `Muscle Color` from **Color**, set the color to #1c2126 and **Opacity** to 1%, the lowest value above 0. Keep `Muscle Id`, `Pick Toggle`, `zzTrue` and `zzFalse` on **Detail**, and the tooltip. At 0% Tableau may stop treating the shape as something to click, so stay at 1%.
5. Colors for `Hex Color`. The values that occur are a group, a space and a band (`grp_chest 0` to `grp_chest 4`), and the same with `dim` at the end: 54 of the 65 pairs occur, since not every group reaches every depth. Use the two tables below; the first is for the plain values, the second for the `dim` ones. As in Step 6, the `dim` values show in **Edit Colors** only while something is picked, and a few values show only in Deep mode, so open **Edit Colors** once in each state.

    | Value starts with | Band 0 | Band 1 | Band 2 | Band 3 | Band 4 |
    |---|---|---|---|---|---|
    | `grp_chest` | #7d2b4d | #8b2f55 | #b33d6e | #bb527e | #c4688e |
    | `grp_upper_back` | #164d8d | #18559c | #1f6ec9 | #387ecf | #508ed5 |
    | `grp_lower_back` | #793906 | #863f07 | #ad5109 | #b66424 | #bf773f |
    | `grp_shoulders` | #572401 | #602801 | #7c3301 | #8a491d | #996039 |
    | `grp_biceps_front_arm` | #342b63 | #392f6e | #4a3d8e | #5e529a | #7268a7 |
    | `grp_triceps` | #013b4d | #014155 | #01546e | #1d677e | #397a8e |
    | `grp_forearms` | #015d30 | #026735 | #028544 | #1e9259 | #3aa06d |
    | `grp_core` | #393706 | #403d07 | #524f09 | #656224 | #78763f |
    | `grp_glutes` | #561b3f | #5f1e46 | #7b275a | #8a3f6c | #98577e |
    | `grp_front_thigh` | #5e387f | #693e8d | #8750b6 | #9463be | #a176c6 |
    | `grp_back_thigh` | #584e06 | #615707 | #7d7009 | #8b8024 | #9a8f3f |
    | `grp_inner_thigh` | #08585e | #096269 | #0b7e87 | #268c94 | #419aa1 |
    | `grp_calves` | #01402e | #024733 | #025b42 | #1e6d57 | #3a7f6c |

    | Value | Band 0 | Band 1 | Band 2 | Band 3 | Band 4 |
    |---|---|---|---|---|---|
    | `grp_chest dim` | #b38798 | #ba899c | #d091a9 | #d49cb2 | #d9a8bb |
    | `grp_upper_back dim` | #7b99ba | #7c9ec2 | #80abda | #8eb4de | #9bbce1 |
    | `grp_lower_back dim` | #b18f71 | #b89272 | #cd9c73 | #d2a681 | #d6b090 |
    | `grp_shoulders dim` | #9e836e | #a3856e | #b28b6e | #ba977e | #c2a48d |
    | `grp_biceps_front_arm dim` | #8b87a3 | #8e89a9 | #9791bb | #a29cc1 | #ada8c8 |
    | `grp_triceps dim` | #709098 | #70939c | #709da9 | #7fa7b2 | #8eb2bb |
    | `grp_forearms dim` | #70a288 | #70a78b | #70b893 | #80bf9e | #8fc6a9 |
    | `grp_core dim` | #8e8d71 | #929172 | #9c9a73 | #a6a581 | #b0b090 |
    | `grp_glutes dim` | #9e7e90 | #a38094 | #b2859f | #ba92a8 | #c19fb2 |
    | `grp_front_thigh dim` | #a28eb3 | #a891ba | #b89bd0 | #bfa5d5 | #c6b0d9 |
    | `grp_back_thigh dim` | #9f9a71 | #a49f72 | #b3ac73 | #bab581 | #c2bd90 |
    | `grp_inner_thigh dim` | #749fa1 | #74a5a7 | #75b4b7 | #84bbbe | #92c3c5 |
    | `grp_calves dim` | #709287 | #709689 | #70a192 | #80ab9d | #8fb4a8 |

    Band 2 is the group color itself. Band 0 is 30% of the way to black and band 4 is 22% of the way to white; the dimmed table is the first one mixed toward the page color, as in Step 6. In the downloaded workbook the field already carries all of these colors, so a sheet made there needs none of this work.
6. Add the two actions for this sheet: `Pick (Step 11 · Hex shading)` and `Deselect Step 11 · Hex shading`.

**You should see** the muscles with a darker rim and a lighter middle, hex by hex. Hover a muscle: the whole muscle answers with its tooltip, though what you see is the hex layer under it.

**Try it.** Click the lats: every other muscle fades, hex shades included, and the lats pop out in flat color. Click a single hex at the rim of the calf: the whole calf is picked. The unit of a click is still the muscle.

---

### Step 12: callout labels

**Why.** A picked muscle pops out, but the page does not say its name unless the pointer is on it. A callout does: a thin line from the muscle to the edge, a dot where the line starts, and the name where it ends. The file has 51 callout lines (27 on the front body and 24 on the back), one per surface muscle and body, each with the point where its label goes, `label_lon` and `label_lat`. The label points of one body share one longitude, longitude 1.1 for the front body and 17.03 for the back, just outside the outer edge of each body, and they are spaced so two labels never touch. The lines draw as they are. The dots and the labels need a point each, and `MAKEPOINT` makes a point from a latitude and a longitude.

**Do.**

```
// Geo Callout Line
IF [kind] = "callout" AND [p_Layer] = "Surface" AND [Is Picked] THEN [Geometry] END
```

```
// Geo Callout Front
IF [kind] = "callout" AND [body] = "front" AND [p_Layer] = "Surface" AND [Is Picked]
THEN MAKEPOINT([label_lat], [label_lon]) END
```

```
// Geo Callout Back
IF [kind] = "callout" AND [body] = "back" AND [p_Layer] = "Surface" AND [Is Picked]
THEN MAKEPOINT([label_lat], [label_lon]) END
```

<details>
<summary>Geo Anchor (51 lines)</summary>

```
// Geo Anchor
IF [kind] = "callout" AND [p_Layer] = "Surface" AND [Is Picked] THEN
CASE [body] + ":" + [muscle_id]
WHEN "back:mus_adductor_magnus" THEN MAKEPOINT(-0.1931468, 13.6072917)
WHEN "back:mus_biceps_femoris" THEN MAKEPOINT(-1.0338209, 14.448583)
WHEN "back:mus_brachioradialis" THEN MAKEPOINT(3.87078, 16.0393939)
WHEN "back:mus_deltoid_lateral" THEN MAKEPOINT(7.2027875, 15.5689474)
WHEN "back:mus_deltoid_posterior" THEN MAKEPOINT(7.2500786, 15.0663717)
WHEN "back:mus_erector_spinae" THEN MAKEPOINT(4.2104889, 13.4211538)
WHEN "back:mus_extensor_carpi_radialis_brevis" THEN MAKEPOINT(2.0901702, 16.24)
WHEN "back:mus_extensor_carpi_radialis_longus" THEN MAKEPOINT(3.0609811, 16.1142857)
WHEN "back:mus_extensor_carpi_ulnaris" THEN MAKEPOINT(2.9374327, 15.6910714)
WHEN "back:mus_extensor_digitorum" THEN MAKEPOINT(2.9001278, 15.8894231)
WHEN "back:mus_fibularis_longus" THEN MAKEPOINT(-4.707926, 14.3207143)
WHEN "back:mus_gastrocnemius" THEN MAKEPOINT(-4.2831923, 13.7952632)
WHEN "back:mus_gluteus_maximus" THEN MAKEPOINT(1.5424652, 14.0361596)
WHEN "back:mus_gluteus_medius" THEN MAKEPOINT(2.8657054, 14.3758475)
WHEN "back:mus_gracilis" THEN MAKEPOINT(-0.730847, 13.3971264)
WHEN "back:mus_infraspinatus" THEN MAKEPOINT(7.0173455, 14.0473684)
WHEN "back:mus_latissimus_dorsi" THEN MAKEPOINT(4.9722808, 14.1304954)
WHEN "back:mus_semimembranosus" THEN MAKEPOINT(-2.1506212, 13.6481481)
WHEN "back:mus_semitendinosus" THEN MAKEPOINT(-1.1039322, 13.9284615)
WHEN "back:mus_soleus" THEN MAKEPOINT(-5.7608141, 13.8461538)
WHEN "back:mus_teres_major" THEN MAKEPOINT(6.4444113, 14.4085366)
WHEN "back:mus_teres_minor" THEN MAKEPOINT(6.8322822, 14.3828947)
WHEN "back:mus_trapezius" THEN MAKEPOINT(7.6528847, 13.6288889)
WHEN "back:mus_triceps_brachii" THEN MAKEPOINT(5.4065349, 15.5023684)
WHEN "front:mus_adductor_longus" THEN MAKEPOINT(1.0055301, 4.5753731)
WHEN "front:mus_adductor_magnus" THEN MAKEPOINT(-0.2335333, 4.5769231)
WHEN "front:mus_biceps_brachii" THEN MAKEPOINT(5.5870401, 2.7885906)
WHEN "front:mus_brachialis" THEN MAKEPOINT(4.84929, 2.4228814)
WHEN "front:mus_brachioradialis" THEN MAKEPOINT(3.0509887, 2.0257353)
WHEN "front:mus_deltoid_anterior" THEN MAKEPOINT(7.3551809, 3.1073171)
WHEN "front:mus_deltoid_lateral" THEN MAKEPOINT(7.2484042, 2.6255952)
WHEN "front:mus_external_oblique" THEN MAKEPOINT(3.8587982, 4.0929348)
WHEN "front:mus_fibularis_longus" THEN MAKEPOINT(-4.8413242, 3.8926667)
WHEN "front:mus_flexor_carpi_radialis" THEN MAKEPOINT(2.4191358, 2.1212121)
WHEN "front:mus_flexor_carpi_ulnaris" THEN MAKEPOINT(2.526539, 2.3946429)
WHEN "front:mus_gastrocnemius" THEN MAKEPOINT(-4.5723869, 4.6788136)
WHEN "front:mus_gracilis" THEN MAKEPOINT(-0.2427625, 4.8255208)
WHEN "front:mus_palmaris_longus" THEN MAKEPOINT(3.2709804, 2.4727273)
WHEN "front:mus_pectineus" THEN MAKEPOINT(1.7729687, 4.4287037)
WHEN "front:mus_pectoralis_major_clavicular" THEN MAKEPOINT(7.7807002, 4.1375)
WHEN "front:mus_pectoralis_major_sternal" THEN MAKEPOINT(6.7792705, 4.304943)
WHEN "front:mus_pronator_teres" THEN MAKEPOINT(3.7319971, 2.4233333)
WHEN "front:mus_rectus_abdominis" THEN MAKEPOINT(4.1264673, 4.7644951)
WHEN "front:mus_rectus_femoris" THEN MAKEPOINT(-0.2242694, 3.9950521)
WHEN "front:mus_sartorius" THEN MAKEPOINT(0.8451506, 4.1442708)
WHEN "front:mus_serratus_anterior" THEN MAKEPOINT(5.6506973, 3.6884615)
WHEN "front:mus_soleus" THEN MAKEPOINT(-6.0012675, 4.6071429)
WHEN "front:mus_tensor_fasciae_latae" THEN MAKEPOINT(1.9211902, 3.4783133)
WHEN "front:mus_tibialis_anterior" THEN MAKEPOINT(-5.0811969, 4.1367816)
WHEN "front:mus_vastus_lateralis" THEN MAKEPOINT(-0.8012003, 3.6328042)
WHEN "front:mus_vastus_medialis" THEN MAKEPOINT(-2.0754783, 4.4903409)
END
END
```

</details>

Create `Blank Shape` again, this time in **body_layers**: a calculated field belongs to one data source, and the one from Step 8 lives in body_list_slots.

```
// Blank Shape
"blank"
```

```
// Geo Extent
IF [kind] = "body" AND [body_part] = "body"
THEN MAKEPOINT(1.4, IIF([body] = "front", -2.147, 20.277)) END
```

The label text is the two names of Step 5, broken into lines of about 15 characters so a long name fits beside the body: `CHAR(10)` is a line break.

<details>
<summary>Callout Common (65 lines)</summary>

```
// Callout Common
CASE [muscle_id]
WHEN "mus_pectoralis_major" THEN "Pecs"
WHEN "mus_pectoralis_major_clavicular" THEN "Upper chest"
WHEN "mus_pectoralis_major_sternal" THEN "Mid and lower" + CHAR(10) + "chest"
WHEN "mus_serratus_anterior" THEN "Serratus"
WHEN "mus_trapezius" THEN "Traps"
WHEN "mus_latissimus_dorsi" THEN "Lats"
WHEN "mus_teres_major" THEN "Teres major"
WHEN "mus_erector_spinae" THEN "Lower back" + CHAR(10) + "muscles"
WHEN "mus_deltoid" THEN "Delts"
WHEN "mus_deltoid_anterior" THEN "Front delt"
WHEN "mus_deltoid_lateral" THEN "Side delt"
WHEN "mus_deltoid_posterior" THEN "Rear delt"
WHEN "mus_infraspinatus" THEN "Rotator cuff" + CHAR(10) + "(infraspinatus)"
WHEN "mus_teres_minor" THEN "Rotator cuff" + CHAR(10) + "(teres minor)"
WHEN "mus_biceps_brachii" THEN "Biceps"
WHEN "mus_brachialis" THEN "Brachialis"
WHEN "mus_triceps_brachii" THEN "Triceps"
WHEN "mus_brachioradialis" THEN "Brachioradialis"
WHEN "mus_pronator_teres" THEN "Pronator teres"
WHEN "mus_flexor_carpi_radialis" THEN "Wrist flexor" + CHAR(10) + "(thumb side)"
WHEN "mus_palmaris_longus" THEN "Palmaris longus"
WHEN "mus_flexor_carpi_ulnaris" THEN "Wrist flexor" + CHAR(10) + "(pinky side)"
WHEN "mus_extensor_carpi_radialis_longus" THEN "Wrist extensor" + CHAR(10) + "(long, thumb" + CHAR(10) + "side)"
WHEN "mus_extensor_carpi_radialis_brevis" THEN "Wrist extensor" + CHAR(10) + "(short, thumb" + CHAR(10) + "side)"
WHEN "mus_extensor_digitorum" THEN "Finger extensor"
WHEN "mus_extensor_carpi_ulnaris" THEN "Wrist extensor" + CHAR(10) + "(pinky side)"
WHEN "mus_rectus_abdominis" THEN "Abs"
WHEN "mus_external_oblique" THEN "Obliques"
WHEN "mus_gluteus_maximus" THEN "Glutes"
WHEN "mus_gluteus_medius" THEN "Side glutes"
WHEN "mus_tensor_fasciae_latae" THEN "TFL"
WHEN "mus_quadriceps_femoris" THEN "Quads"
WHEN "mus_rectus_femoris" THEN "Quads (rectus" + CHAR(10) + "femoris)"
WHEN "mus_vastus_lateralis" THEN "Outer quad"
WHEN "mus_vastus_medialis" THEN "Inner quad" + CHAR(10) + "(teardrop)"
WHEN "mus_sartorius" THEN "Sartorius"
WHEN "mus_biceps_femoris" THEN "Hamstrings" + CHAR(10) + "(outer)"
WHEN "mus_semitendinosus" THEN "Hamstrings" + CHAR(10) + "(inner, cord-" + CHAR(10) + "like)"
WHEN "mus_semimembranosus" THEN "Hamstrings" + CHAR(10) + "(inner, broad)"
WHEN "mus_adductor_longus" THEN "Adductors" + CHAR(10) + "(long)"
WHEN "mus_adductor_magnus" THEN "Adductors" + CHAR(10) + "(large)"
WHEN "mus_gracilis" THEN "Gracilis"
WHEN "mus_pectineus" THEN "Pectineus"
WHEN "mus_gastrocnemius" THEN "Calves" + CHAR(10) + "(gastrocnemius)"
WHEN "mus_soleus" THEN "Calves (soleus)"
WHEN "mus_tibialis_anterior" THEN "Shin muscle"
WHEN "mus_fibularis_longus" THEN "Outer calf" + CHAR(10) + "(peroneals)"
WHEN "mus_rhomboids" THEN "Rhomboids"
WHEN "mus_levator_scapulae" THEN "Levator" + CHAR(10) + "scapulae"
WHEN "mus_pectoralis_minor" THEN "Pec minor"
WHEN "mus_supraspinatus" THEN "Rotator cuff" + CHAR(10) + "(supraspinatus)"
WHEN "mus_subscapularis" THEN "Rotator cuff" + CHAR(10) + "(subscapularis)"
WHEN "mus_coracobrachialis" THEN "Coracobrachialis"
WHEN "mus_internal_oblique" THEN "Deep obliques"
WHEN "mus_transversus_abdominis" THEN "Deep abs (TVA)"
WHEN "mus_quadratus_lumborum" THEN "QL"
WHEN "mus_multifidus" THEN "Multifidus"
WHEN "mus_gluteus_minimus" THEN "Deep side" + CHAR(10) + "glutes"
WHEN "mus_piriformis" THEN "Piriformis"
WHEN "mus_vastus_intermedius" THEN "Deep quad"
WHEN "mus_iliopsoas" THEN "Hip flexors"
WHEN "mus_psoas_major" THEN "Hip flexors" + CHAR(10) + "(psoas)"
WHEN "mus_iliacus" THEN "Hip flexors" + CHAR(10) + "(iliacus)"
WHEN "mus_adductor_brevis" THEN "Adductors" + CHAR(10) + "(short)"
WHEN "mus_tibialis_posterior" THEN "Deep calf" + CHAR(10) + "(tibialis" + CHAR(10) + "posterior)"
END
```

</details>

<details>
<summary>Callout Name (65 lines)</summary>

```
// Callout Name
CASE [muscle_id]
WHEN "mus_pectoralis_major" THEN "pectoralis" + CHAR(10) + "major"
WHEN "mus_pectoralis_major_clavicular" THEN "pectoralis" + CHAR(10) + "major," + CHAR(10) + "clavicular head"
WHEN "mus_pectoralis_major_sternal" THEN "pectoralis" + CHAR(10) + "major," + CHAR(10) + "sternocostal" + CHAR(10) + "head"
WHEN "mus_serratus_anterior" THEN "serratus" + CHAR(10) + "anterior"
WHEN "mus_trapezius" THEN "trapezius"
WHEN "mus_latissimus_dorsi" THEN "latissimus" + CHAR(10) + "dorsi"
WHEN "mus_teres_major" THEN "teres major"
WHEN "mus_erector_spinae" THEN "erector spinae"
WHEN "mus_deltoid" THEN "deltoid"
WHEN "mus_deltoid_anterior" THEN "deltoid," + CHAR(10) + "anterior" + CHAR(10) + "(clavicular)" + CHAR(10) + "part"
WHEN "mus_deltoid_lateral" THEN "deltoid," + CHAR(10) + "lateral" + CHAR(10) + "(acromial) part"
WHEN "mus_deltoid_posterior" THEN "deltoid," + CHAR(10) + "posterior" + CHAR(10) + "(spinal) part"
WHEN "mus_infraspinatus" THEN "infraspinatus"
WHEN "mus_teres_minor" THEN "teres minor"
WHEN "mus_biceps_brachii" THEN "biceps brachii"
WHEN "mus_brachialis" THEN "brachialis"
WHEN "mus_triceps_brachii" THEN "triceps brachii"
WHEN "mus_brachioradialis" THEN "brachioradialis"
WHEN "mus_pronator_teres" THEN "pronator teres"
WHEN "mus_flexor_carpi_radialis" THEN "flexor carpi" + CHAR(10) + "radialis"
WHEN "mus_palmaris_longus" THEN "palmaris longus"
WHEN "mus_flexor_carpi_ulnaris" THEN "flexor carpi" + CHAR(10) + "ulnaris"
WHEN "mus_extensor_carpi_radialis_longus" THEN "extensor carpi" + CHAR(10) + "radialis longus"
WHEN "mus_extensor_carpi_radialis_brevis" THEN "extensor carpi" + CHAR(10) + "radialis brevis"
WHEN "mus_extensor_digitorum" THEN "extensor" + CHAR(10) + "digitorum"
WHEN "mus_extensor_carpi_ulnaris" THEN "extensor carpi" + CHAR(10) + "ulnaris"
WHEN "mus_rectus_abdominis" THEN "rectus" + CHAR(10) + "abdominis"
WHEN "mus_external_oblique" THEN "external" + CHAR(10) + "oblique"
WHEN "mus_gluteus_maximus" THEN "gluteus maximus"
WHEN "mus_gluteus_medius" THEN "gluteus medius"
WHEN "mus_tensor_fasciae_latae" THEN "tensor fasciae" + CHAR(10) + "latae"
WHEN "mus_quadriceps_femoris" THEN "quadriceps" + CHAR(10) + "femoris"
WHEN "mus_rectus_femoris" THEN "rectus femoris"
WHEN "mus_vastus_lateralis" THEN "vastus" + CHAR(10) + "lateralis"
WHEN "mus_vastus_medialis" THEN "vastus medialis"
WHEN "mus_sartorius" THEN "sartorius"
WHEN "mus_biceps_femoris" THEN "biceps femoris"
WHEN "mus_semitendinosus" THEN "semitendinosus"
WHEN "mus_semimembranosus" THEN "semimembranosus"
WHEN "mus_adductor_longus" THEN "adductor longus"
WHEN "mus_adductor_magnus" THEN "adductor magnus"
WHEN "mus_gracilis" THEN "gracilis"
WHEN "mus_pectineus" THEN "pectineus"
WHEN "mus_gastrocnemius" THEN "gastrocnemius"
WHEN "mus_soleus" THEN "soleus"
WHEN "mus_tibialis_anterior" THEN "tibialis" + CHAR(10) + "anterior"
WHEN "mus_fibularis_longus" THEN "fibularis" + CHAR(10) + "longus"
WHEN "mus_rhomboids" THEN "rhomboids"
WHEN "mus_levator_scapulae" THEN "levator" + CHAR(10) + "scapulae"
WHEN "mus_pectoralis_minor" THEN "pectoralis" + CHAR(10) + "minor"
WHEN "mus_supraspinatus" THEN "supraspinatus"
WHEN "mus_subscapularis" THEN "subscapularis"
WHEN "mus_coracobrachialis" THEN "coracobrachialis"
WHEN "mus_internal_oblique" THEN "internal" + CHAR(10) + "oblique"
WHEN "mus_transversus_abdominis" THEN "transversus" + CHAR(10) + "abdominis"
WHEN "mus_quadratus_lumborum" THEN "quadratus" + CHAR(10) + "lumborum"
WHEN "mus_multifidus" THEN "multifidus"
WHEN "mus_gluteus_minimus" THEN "gluteus minimus"
WHEN "mus_piriformis" THEN "piriformis"
WHEN "mus_vastus_intermedius" THEN "vastus" + CHAR(10) + "intermedius"
WHEN "mus_iliopsoas" THEN "iliopsoas"
WHEN "mus_psoas_major" THEN "psoas major"
WHEN "mus_iliacus" THEN "iliacus"
WHEN "mus_adductor_brevis" THEN "adductor brevis"
WHEN "mus_tibialis_posterior" THEN "tibialis" + CHAR(10) + "posterior"
END
```

</details>

How to read them: the first four geometry fields keep the callouts of picked muscles, in Surface mode only. `Geo Anchor` is the first point of each line, written out per body and muscle, because a formula can't read a point out of a line. Front and back are two fields because their labels grow in opposite directions: the front labels sit left of the front body and end at the line, the back labels sit right of the back body and start at it. `Blank Shape` names an image with nothing in it: a mark that holds a label and shows nothing else. `Geo Extent` makes two points, one far left and one far right of the bodies. Tableau fits a map to everything on it, so these two keep room at the sides for the labels, and the bodies keep one size whether labels show or not.

1. Duplicate **Step 11 · Hex shading**, rename the copy **Step 12 · Callouts**. Click **body_layers** at the top of the Data pane, so the new fields are made in that source.
2. Add five layers on top of the others, in this order from the bottom: **Geo Callout Line**, **Geo Anchor**, **Geo Callout Front**, **Geo Callout Back**, **Geo Extent**. All five with selection disabled.

    | Layer | Mark type | Detail | Look | Label |
    |---|---|---|---|---|
    | Geo Callout Line | Automatic | `Muscle Id` | #555555, Size near the left end: a thin line | |
    | Geo Anchor | Circle | `Muscle Id` and `Body` | #ffffff with a #1d242b border, small | |
    | Geo Callout Front | Shape | `Muscle Id` | `Blank Shape` on Shape (`blank.png`) | `Callout Common` in bold over `Callout Name` in gray italic; **Alignment** horizontal **Left**, and the text itself right-justified |
    | Geo Callout Back | Shape | `Muscle Id` | `Blank Shape` on Shape (`blank.png`) | The same two lines; **Alignment** horizontal **Right**, and the text left-justified |
    | Geo Extent | Shape | `Body` | `Blank Shape` on Shape (`blank.png`), Size all the way left | |

    For both label layers, drag the two fields onto **Label**, click **Label**, tick **Allow labels to overlap other marks**, under **Marks to Label** pick **All**, and set **Halo** to **None** (the name Tableau 2026.2 shows in the **Label** menu; without it each label sits on a gray box). A label on a blank shape has no mark to run into, so the line stops where the text begins.
3. `Body` on the Detail of **Geo Anchor** matters. Without it a muscle drawn on both bodies is one mark that holds two points, and Tableau draws one dot halfway between them, in the gap between the bodies. With it each body gets its own dot.
4. Add the two actions for this sheet: `Pick (Step 12 · Callouts)` and `Deselect Step 12 · Callouts`.

**You should see** the bodies a little smaller than in Step 11, with room on both sides, and nothing else new until you pick. Click the front delt, the abs, the lats and a calf: 5 labels (3 beside the front body and 2 beside the back), each with the common name in bold and the anatomical name under it, a line to its muscle and a white dot on the muscle. The calf has two, because it is drawn on both bodies: 7 muscles have a callout on each body.

**Try it.** Switch to Deep: the lines and the labels are gone, since the callouts belong to the surface layer. Now pick the supraspinatus (click it on the back body in Deep mode, at the top of the shoulder blade, or tick **Rotator cuff (supraspinatus)** on **Step 8 · Tick list**) and switch back to Surface: the traps pop out through the shown-as rule, and the label reads Traps. A callout carries the `deep_pattern` of its muscle (14 of the 51 callouts carry a pattern), so it answers a deep pick the same way the muscle does, and the label names what is drawn.

---

### Step 13: one side or both

**Why.** So far a pick lights a muscle on both sides. A third parameter narrows it to one. Every muscle piece carries a `side`: right, left or center, the person's own right and left, so on the front body the right side is on your left, and on the back body it is on your right. The center pieces light with either side: the abs have a center column, and leaving it dark would cut a gap down the middle. The pick string does not change. Only the test "is this piece lit?" gets a second condition.

**Do.**

1. Create a parameter: **Name** `p_Side`, **Data type** String, **Allowable values** List with the values `Both`, `Left` and `Right`, **Current value** `Both`.
2. Create the fields, in the **body_layers** source:

```
// Side OK
[p_Side] = "Both" OR [side] = "center" OR [side] = LOWER([p_Side])
```

```
// Is Lit
[Is Picked] AND [Side OK]
```

```
// Hex Color Side
[muscle_group_id] + " " + STR([Hex Band]) + IIF([Any Picked] AND NOT [Is Lit], " dim", "")
```

```
// Geo Shadow Side
IF [kind] = "shadow" AND [layer] = LOWER([p_Layer]) AND [Is Lit] THEN [Geometry] END
```

```
// Geo Popout Side
IF [kind] = "popout" AND [layer] = LOWER([p_Layer]) AND [Is Lit] THEN [Geometry] END
```

And one in the **body_list_slots** source, for the reset:

```
// Reset Side
"Both"
```

How to read them: `Side OK` is true for every piece while the switch says Both, and otherwise for the center pieces and the pieces of the chosen side. `Is Lit` is `Is Picked` with that condition added. The last three are `Hex Color`, `Geo Shadow` and `Geo Popout` again, with `Is Lit` in place of `Is Picked`.

3. Duplicate **Step 12 · Callouts**, rename the copy **Step 13 · One side or both**. Show the `p_Side` parameter.
4. Swap three fields, each by dropping the new one on the old pill: `Hex Color Side` for `Hex Color` on the **Geo Hex** layer's Color; `Geo Shadow Side` for the geometry of the **Geo Shadow** layer; `Geo Popout Side` for the geometry of the **Geo Popout** layer. `Hex Color Side` has the same values as `Hex Color` and needs the same colors (Step 11).
5. Add the two actions for this sheet: `Pick (Step 13 · One side or both)` and `Deselect Step 13 · One side or both`.
6. Reset has to put the side back as well. On **Step 9 · Reset**, drag `Reset Side` onto **Detail** and add a third **Change Parameter** action, `Reset side (Step 9 · Reset)`: target `p_Side`, source field `Reset Side`.

**You should see**, with the abs picked: 3 pieces of the abs pop out with `p_Side` on Both. Set it to **Right**: the right piece (on your left in the front view) and the center column stay up and the left piece goes dim. 2 pieces light with Right and 2 with Left, and the center column is one of the two each time.

**Try it.** Pick the front delt and set `p_Side` to Left: 1 piece of the front delt is lit, on the right of the front view. The list still shows its box ticked, because the side is a property of the page and the pick is a property of the muscle. The label and its dot stay where they were too: callouts follow `Is Picked` and not the side switch, and every line starts on a right or a center piece. Set `p_Side` back to Both.

---

### Step 14: the finished page

**Why.** The body, the list and the reset come together on one page, with three controls: Surface or Deep, one side or both, and Reset. The actions of the earlier steps were made on worksheets and stay there; a dashboard needs its own. So the page gets its own copies of three sheets, and the step sheets stay as they are.

**Do.**

1. Duplicate three sheets and rename the copies: **Step 13 · One side or both** → **Page · Body**, **Step 8 · Tick list** → **Page · List**, **Step 9 · Reset** → **Page · Reset**.
2. The layer switch. In the **body_list_slots** source, create:

```
// Layer Label
IF [layer] = "surface" THEN "Surface" ELSE "Deep" END
```

```
// Layer On Text
IIF([Layer Label] = [p_Layer], [Layer Label], "")
```

```
// Layer Off Text
IIF([Layer Label] = [p_Layer], "", [Layer Label])
```

```
// Layer Pill
IIF([Layer Label] = [p_Layer], "pill_on", "pill_off")
```

New worksheet **Page · Layer**. Drag `Layer Label` to **Columns**; right-click its pill > **Sort** > **Manual**, and put Surface before Deep; right-click the header > untick **Show Header**. Mark type **Shape**. Drag `Layer Pill` onto **Shape** and give `pill_on` and `pill_off` their images from the palette **Hex body map**. Drag `Layer On Text` and `Layer Off Text` onto **Label**: in the text editor put both on one line, `<Layer On Text>` in white bold and `<Layer Off Text>` in dark gray; **Alignment** center. Drag `zzTrue` and `zzFalse` onto **Detail**. Drag the **Size** slider right until the two pills touch.
3. The side switch, in the **body_layers** source:

```
// Side Value
CASE [side] WHEN "center" THEN "Both" WHEN "left" THEN "Left" WHEN "right" THEN "Right" END
```

```
// Side On Text
IIF([Side Value] = [p_Side], IIF([Side Value] = "Both", "Both sides", [Side Value]), "")
```

```
// Side Off Text
IIF([Side Value] = [p_Side], "", IIF([Side Value] = "Both", "Both sides", [Side Value]))
```

```
// Side Pill
IIF([Side Value] = [p_Side], "pill_on_wide", "pill_off_wide")
```

New worksheet **Page · Side**, built like **Page · Layer**: drag `Kind` to **Filters** and keep `muscle`; `Side Value` on **Columns**, sorted by hand as Both, Left, Right, header hidden; mark type **Shape** with `Side Pill` on **Shape** (give `pill_on_wide` and `pill_off_wide` their images: the wider pair, so "Both sides" fits); `Side On Text` and `Side Off Text` on **Label**; `zzTrue` and `zzFalse` on **Detail**. The three buttons come from the three values of `side` in the data: the center pieces stand in for "Both".
4. A way back from the deep view, in the **body_list_slots** source:

```
// Back Shape
IIF([p_Layer] = "Deep", "pill_back", "blank")
```

```
// Back Text
IIF([p_Layer] = "Deep", "‹ Surface", "")
```

New worksheet **Page · Back**: mark type **Shape**, `Back Shape` on **Shape** (give `pill_back` and `blank` their images), `Back Text` on **Label** in bold, **Alignment** center, and `Reset Layer`, `zzTrue` and `zzFalse` on **Detail**. In Deep it draws an outlined pill that says "‹ Surface"; in Surface it draws the blank image and no text, so the button is there only when it has something to do.
5. Create a dashboard: the **New Dashboard** icon at the bottom. Name its tab **The hex body map**. Under **Size**, pick **Fixed size**, 1400 × 850. The page is for desktop screens: if Tableau lists a **Phone** layout under **Device Preview**, remove it. Top menu **Dashboard > Format**, and set the dashboard shading to #f2f3ef.
6. Every object on this page floats, so each one sits on its exact pixel. Drag each sheet onto the dashboard, click its ▾ menu > **Floating**, right-click its title > **Hide Title**, set the ▾ menu > **Fit > Entire View**, and set **Position** and **Size** in the **Layout** tab:

    | Sheet | x | y | w | h |
    |---|---|---|---|---|
    | Page · Body | 28 | 76 | 720 | 712 |
    | Page · Back | 28 | 88 | 92 | 32 |
    | Page · Layer | 838 | 105 | 155 | 32 |
    | Page · Side | 1003 | 105 | 268 | 32 |
    | Page · Reset | 1280 | 105 | 71 | 32 |
    | Page · List | 785 | 192 | 582 | 548 |

    **Page · Body** keeps the default fit. Add **Page · Back** after **Page · Body**, so it sits on top of the map. Remove the legends Tableau adds (click each one, then its ×).
7. The map card. A washed-out map is white, and the page is #f2f3ef, so the map gets a card of its own. Click the **Page · Body** zone and, in the **Layout** tab, set **Background** to #ffffff, **Border** to a thin solid line in #c9cdc6 and the corner radius to 12.
8. Text objects (drag **Text** from **Objects**, make each one floating): the title "The hex body map" at x 28, y 8, 720 wide and 36 high; under it, at x 28, y 44, 1344 wide and 20 high, the intro on one line in a small gray font: "How-To session: hex shapes on Tableau map layers. Click a muscle or tick a name to pick it." Both fit above the map card, which starts at y 76. At x 28, y 796 goes the footnote, word for word:

    ```text
    Muscle outlines drawn by Gym Atlas from Gray's Anatomy (1918, public domain); muscle ids from Uberon (CC BY 3.0). Built by a data analyst, not a physician or anatomist. This is a Tableau map-layers exercise; do not use it for medical, clinical or research work. Found a wrong name or shape? Open an issue on GitHub.
    ```

9. **Dashboard > Actions**. For each action pick the dashboard **The hex body map** as the source and tick one sheet:

    | Name | Source sheet | Type | Target | Source field |
    |---|---|---|---|---|
    | Pick (Page · Body) | Page · Body | Change Parameter | p_Pick | Pick Toggle |
    | Tick (Page · List) | Page · List | Change Parameter | p_Pick | Pick Toggle |
    | Reset pick (Page · Reset) | Page · Reset | Change Parameter | p_Pick | Reset Pick |
    | Reset layer (Page · Reset) | Page · Reset | Change Parameter | p_Layer | Reset Layer |
    | Reset side (Page · Reset) | Page · Reset | Change Parameter | p_Side | Reset Side |
    | Layer switch (Page · Layer) | Page · Layer | Change Parameter | p_Layer | Layer Label |
    | Side switch | Page · Side | Change Parameter | p_Side | Side Value |
    | Back to surface (Page · Back) | Page · Back | Change Parameter | p_Layer | Reset Layer |

    All eight: **Select**, **Keep current value**. Then the deselect trick six times, one **Filter** action per sheet, from the sheet to itself: Page · Body, Page · List, Page · Reset, Page · Layer, Page · Side and Page · Back.
10. Fix the map. Click the map on the dashboard, then top menu **Map > Map Options**: untick **Show Map Search**, **Show View Toolbar**, **Show Map Scale** and **Allow Pan and Zoom**, then close the window. The body is a picture, and a picture should stay where it is. Do this on the dashboard only: the step sheets keep their map controls, and with them their clicks and tooltips. One small **Layers** button still appears at the map's top left on hover. It is Tableau's own control for a map with layers, and Map Options has no switch for it: leave it.
11. Test in **Presentation Mode** (the screen icon in the toolbar, or F7). While you edit a dashboard, the first click on a zone only selects the zone, so a click on a muscle seems to do nothing. In Presentation Mode every click goes to the sheet.
12. Before you publish: top menu **Format > Animations** and set workbook animations to **Off**, so a pick redraws at once; hide the sheets that are on the dashboard (right-click the dashboard tab > **Hide All Sheets**); and click **Reset**.

**You should see** the page (in the downloaded workbook the sheet **Step 14 · Finished page** holds only this step's caption: the page is the dashboard): shaded bodies on a white card on the left, and in the panel a layer switch with its **Surface** half dark, a side switch that reads **Both sides · Left · Right**, Reset and the list.

**Try it.**

| Do | The page |
|---|---|
| Click the side delt on the body | It pops out on both bodies with a label beside each, its name in the list turns bold with a check, and Shoulders and Delts show a dash |
| Tick **Abs**, then click **Right** | The abs pop out with a label and a dot; on Right the person's right half and the center column stay lit |
| Click **Deep** | The deep muscles and the ghost; the list shows the deep names and its foot line; "‹ Surface" appears at the top left of the map |
| Tick **Deep quad**, click **Left** | One deep quad is lit, the one on the right of the front view; no label, since callouts are for the surface layer |
| Click **‹ Surface** | The surface again, with every pick kept; the button is gone |
| Click **Deep**, click **Right**, then click **Reset** | From Deep with Right on and muscles picked: Surface, Both sides, nothing picked. No sheet is empty in any of these states |

Click Reset before you save. Level 2 is done, and so is the page.

The finished workbook dresses the page further: a rounded card behind the list (x 764, y 86, 608 × 700), a title line and a hint line above it (`Preselect Title`, `Preselect Hint`), the word LAYER left of the switch, two thin rules (under the title row and under the controls), a white fill with a dark border and round corners on the three control zones (without them Reset is bare text), the tooltip "Surface layer, both sides, nothing selected" on Reset, the words FRONT and BACK under the bodies, and two credit icons at the bottom right that open GitHub and LinkedIn through URL actions. Its sheets named **Page · …** and **Credit · …** show how each is made.

---

## Use it on your own data

The lesson's page shows no numbers on purpose: it is a template. To color the body by something of your own (sets per muscle, soreness after a session, a count from any table), bring a file with one row per muscle and a column named `muscle_id` that uses the ids of `dim_muscle.csv`.

**A file at the level of the drawn parts.** The 61 drawn parts are the ids on the body, such as `mus_deltoid_anterior`.

1. On the **Data Source** page of **body_layers**, click **Add** next to **Connections**, pick your file, and drag it next to `body_layers.geojson`. In the relationship window, match `Muscle Id` with your `muscle_id`.
2. Duplicate **Step 3 · Group colors**. On the muscle layer, drop your measure on **Color** in place of `Muscle Group Id`, and pick a palette.

**A file at the level of a parent.** `dim_muscle.csv` has 4 parents with no shape of their own: pecs, delts, quads and hip flexors. A file that says `mus_deltoid` matches nothing on the body, because the body has the three delts. Every feature carries the answer in `part_of_muscle_id`: the parent of the part, or empty when the muscle has no parent. One formula rolls a part up to the id your file uses:

```
// Join Id
IFNULL([part_of_muscle_id], [muscle_id])
```

In the relationship window, open the field list on the **body_layers** side, pick **Create Relationship Calculation**, and paste the formula (the line after `//`); match it with your `muscle_id`. A row keyed `mus_deltoid` now reaches 3 parts (front delt, side delt, rear delt), and all three take its value. To check the roll-up, create `Join Id` as a calculated field and drag it to **Rows** on an empty sheet: 54 values of `Join Id`, plus one Null for the body shapes and the 2,598 hexes outside a muscle. The four parents with their drawn parts: mus_deltoid 3 · mus_iliopsoas 2 · mus_pectoralis_major 2 · mus_quadriceps_femoris 4. The quads count 4 because the deep quad is one of their parts.

Three things to know. A file that mixes both levels (a row for `mus_deltoid` and a row for `mus_deltoid_anterior`) needs a choice from you first: roll everything up, or split the parent's value over its parts. Ids are compared as text, so `Mus_Deltoid` and `mus_deltoid` are different. And a deep muscle keeps its own id in your data: the shown-as rule of Step 6 is about what lights on the surface, and it changes no join.

The selection keeps working on your version: `p_Pick` holds part ids whatever is on Color. To filter your own chart by the picked muscles, add this to your source and keep True:

```
// Picked In My Data
CONTAINS([p_Pick], "|" + [muscle_id] + "|")
```

To draw a different figure (a floor plan, a seating chart, a machine), the method is the same: one feature per clickable thing, a `kind` property per layer, a scaled copy for the pop-out, and latitudes passed through the inverse Mercator formula below. `tools/make_body_geojson.py` in this repository is the generator for the body.

## Checks

Every number below is printed by `tools/howto05_checks.py` from the data files, and a test fails if this guide and the data disagree.

| Check | Value |
|---|---|
| `body_layers.geojson` on the Data Source page (0.3) | 14 fields 17469 rows |
| Features per kind (0.1) | body 19 · muscle 139 · hex 16,878 · popout 139 · shadow 139 · ghost 104 · callout 51 |
| Body shapes (Step 1) | 19 body shapes, 9 on the front body and 10 on the back |
| Surface muscles (Step 2) | 44 surface muscles in 104 pieces |
| Deep muscles (Step 4) | 17 deep muscles in 35 pieces |
| Pieces per side (0.1) | 68 right, 68 left and 3 center |
| Center pieces (Step 13) | 3 center pieces (abs, rhomboids, traps) |
| Groups (Step 3) | 13 groups |
| Tooltip on a calf (Step 5) | Calves (gastrocnemius) · gastrocnemius · Calves · surface layer |
| One click on the front delt (Step 6) | `\|mus_deltoid_anterior\|` |
| Side delt (Step 6) | 4 pieces, 2 on each body |
| Rhomboids, Deep then Surface (Step 6) | Rhomboids lights traps |
| Supraspinatus in Surface mode | Rotator cuff (supraspinatus) lights traps |
| Pec minor in Surface mode | Pec minor lights mid and lower chest and upper chest |
| Rows of `body_list_slots.csv` (Step 8) | 89 rows |
| List rows shown (Step 8) | 60 surface rows (13 groups, 3 parents and 44 parts); 28 rows in Deep, then the foot line |
| Tick Shoulders, untick Front delt (Step 8) | 5 ids, then 4 ids |
| Every group ticked (Step 8) | 44 ids; 17 ids in Deep |
| Hexes drawn (Step 11) | 11,750 hexes in Surface and 2,530 in Deep |
| Callouts for four picks (Step 12) | 5 labels (3 beside the front body and 2 beside the back) |
| Supraspinatus picked, Surface mode (Step 12) | the label reads Traps |
| Abs with one side (Step 13) | 2 pieces light with Right and 2 with Left |
| A parent-level row (Use it on your own data) | 3 parts (front delt, side delt, rear delt) |

Reset from any state gives the Surface layer, both sides and `|` in `p_Pick`. The workbook has one dashboard, The hex body map, and 14 step sheets.

## Why it works this way

- **The map is the canvas.** Tableau draws filled polygons from a file only on a map, and only in the Web Mercator projection. So the body is given longitudes and latitudes near the equator, and the map behind it is washed out. With **Background Maps > None** Tableau drops to plain axes and one dot per shape, which is why the lesson keeps **Light** and sets the washout to 100%.
- **The latitudes are bent on purpose.** Mercator stretches the map more the farther a point is from the equator. A body laid out in plain degrees would get taller toward the head: the body runs from -8.44° to 11.22°, and at the top a hex would come out 1.9% taller than at the equator. The generator lays the hexes out flat first, as x and y, and turns each y into the latitude that Mercator will draw at exactly that height: latitude = atan(sinh(y)), with y in radians. This is the inverse Mercator formula. The map then stretches each latitude back to where it started, and every hex is regular.
- **The geometry is computed before Tableau.** A hex is six corners, a muscle is hundreds of hexes, and the file has 17,469 features. Tableau can place a point (`MAKEPOINT`) and join two (`MAKELINE`), but it has no function that builds a hexagon, or any polygon with corners you choose. So a script builds every shape from one table of hexes, and Tableau only chooses which ones to show. The script is plain Python with no GIS library; an AI agent wrote it from a description of the grid.
- **Polygons do not resize.** The Size control changes points, lines and shapes, and leaves a filled polygon as it is. A muscle that grows when picked is therefore a second polygon, 10% larger around its own center, on a layer of its own. The shadow is the same copy moved 0.03 degrees right and 0.03 down.
- **A Null geometry is a layer switched off.** Each layer draws a calculated field that returns `[Geometry]` or nothing. When it returns nothing for every row, the layer has no marks: nothing to see, nothing to hover, nothing to click. One parameter inside those formulas does what would otherwise take a filter per layer, and filters can't differ per layer on one sheet.
- **The muscle is the mark, the hex is the look.** One feature per muscle piece, made of its hexes as separate rings, gives a click that picks a whole muscle and a hex pattern for free. The hex layer under it adds shading without adding 16,878 things to click.
- **One string holds the whole selection.** A parameter keeps one value. `|id|id|` packs many into it, the pipes make each id findable without mistaking it for part of a longer one, and a parameter action can write the next string because every mark has it ready in `Pick Toggle`. The body and the list are two sources that never join: they meet in the parameter.
- **The list finds its state with one replace.** For a group row, `Row Rest` deletes every picked id from the row's own list. What is left says everything: nothing left is a check, nothing removed is an empty box, anything between is a dash. The doubled pipes are there so that two ids next to each other don't share a pipe and both get found.
- **A deep pick lights the muscle over it.** `p_Pick` keeps the deep id. In Surface mode the surface muscle asks "is one of the deep muscles shown as me in the string?" through its `deep_pattern`. Its pop-out, shadow, hexes and callout carry the same pattern, so they all answer together. That is why a pick survives the switch between the layers, and why it reads the same in both.
- **Pick and side are separate.** The pick string never holds a side. `p_Side` only changes which pieces of a picked muscle light, so the list, the count and a join on `muscle_id` are the same whatever the side.
- **The page is laid out in pixels.** Every object on the page floats at a set position, and the list's axes run from 0 to 582 and 0 to 548, the size of its zone. A box at 179 in the data is a box 179 pixels into the list, so the columns line up without a container.
- **Every click sheet clears itself.** A selected mark would keep the others faded, and Tableau would treat the next click on it as "clear the selection" and write nothing. The zzTrue → zzFalse filter drops the selection after each click, so the same muscle can be clicked twice in a row.

---

## Files in this folder

| Path | What it is |
|---|---|
| `hex-body-map-files.zip` | Everything you need: a folder `data` with the GeoJSON and the three CSVs, and the folder `Hex body map` with the images |
| `Hex body map.twbx` | The finished workbook, with every step sheet and the page |
| `data/` | The three CSV files on their own, to read on GitHub; the GeoJSON is [data/reference/body_layers.geojson](../../data/reference/body_layers.geojson) in this repository (14.9 MB, also in the zip) |
| `images/finished.jpg` | The finished page, The hex body map |
| `GUIDE.md` | This guide |
| `README.md` | The short version, with the download |

The three CSVs in `data/`, the zip's `data/` folder and the workbook's data are copies of the files in `data/reference/` of this repository, and a test keeps them byte for byte equal. `tools/make_body_geojson.py` writes the GeoJSON from `dim_body_hex.csv`, and `tools/make_body_list.py` writes the list from `dim_muscle.csv` and `dim_muscle_group.csv`; you don't need either for the lesson.

### The data, column by column

`body_layers.geojson`, one row per feature:

| Column | Example | Notes |
|---|---|---|
| `kind` | muscle | body, muscle, hex, popout, shadow, ghost or callout: which layer the feature is for |
| `body` | front | front or back |
| `layer` | surface | surface or deep; none on the body shapes |
| `muscle_id` | mus_deltoid_anterior | The drawn part; empty on the body shapes and on hexes outside a muscle |
| `part_of_muscle_id` | mus_deltoid | The parent, when the part has one |
| `muscle_group_id` | grp_shoulders | One of the 13 groups |
| `side` | right | right, left or center: the person's own right and left |
| `body_part` | hand | On `body` features only |
| `hex_id` | deep_back-033-0105 | On `hex` features only |
| `depth` | 0.5 | On `hex` features only, from 0.1 to 1.0: low at the rim of a muscle, 1.0 in its middle |
| `deep_pattern` | (a search pattern, see Step 6) | On surface muscle, popout, shadow, ghost, hex and callout features: the deep muscles shown as this one; empty when there are none |
| `label_lon`, `label_lat` | 1.1, 7.3551809 | On `callout` features only: where the label goes |
| `Geometry` | | The shape: polygons, or a line for a callout |

`body_list_slots.csv`, one row per line of the tick list:

| Column | Example | Notes |
|---|---|---|
| `layer` | surface | Which list the row belongs to |
| `list_column` | 1 | 1 to 3: the column of the panel |
| `slot` | 14 | The line within the column, from the top |
| `kind` | part | group, parent, part or foot (the one closing line of the deep list) |
| `select_id` | mus_deltoid_anterior | A group id, a parent id or a part id |
| `muscle_group_id` | grp_shoulders | The group, which sets the box color |
| `label` | front delt | The name as stored, in lower case |
| `second_line` | under traps | Deep names only: "under X" when the muscle lies under X, "shown as X on this map" when X is only the nearest drawn muscle |
| `indent` | 2 | 0 for a group, 1 for a name, 2 for a part under a parent |
| `shown_as_muscle_id` | mus_trapezius | Deep names only: the id behind `second_line` |

`dim_muscle.csv` (65 rows) has `muscle_id`, `name`, `common_name`, `muscle_group_id`, `part_of_muscle_id`, `layer`, `shown_as_muscle_id`, `view`, `uberon_id`, `origin`, `insertion`, `action` and `source_id`. `dim_muscle_group.csv` (13 rows) has `muscle_group_id`, `name`, `region`, `display_order` and `color`.

---

Muscle outlines drawn by Gym Atlas from Gray's Anatomy (1918, public domain); muscle ids from Uberon (CC BY 3.0). Built by a data analyst, not a physician or anatomist. This is a Tableau map-layers exercise; do not use it for medical, clinical or research work. Found a wrong name or shape? [Open an issue on GitHub](https://github.com/thialp/gym-atlas/issues).
