"""Replay every number the How-To #5 guide states, from the data files alone.

    python tools/howto05_checks.py

Reads data/reference/body_layers.geojson, body_list_slots.csv, dim_muscle.csv and
dim_muscle_group.csv, replays the workbook's selection logic in Python (the pick string
|id|id|, the tick list's box states, the shown-as rule, the side switch, the roll-up to a
parent id) and prints one line per claim: a label, then the words the guide uses for it.
tests/test_howto05_checks.py asserts that each of those phrases is in
how-to/05-hex-body-map/GUIDE.md, so the guide and the data cannot drift apart.
"""
import csv
import json
import math
import re
import textwrap
from collections import Counter, defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REF = REPO_ROOT / "data" / "reference"
GROUND = "#f2f3ef"   # the page backdrop; an unpicked muscle is mixed toward it
DIM_T = 0.46         # how far, once anything is picked
GHOST = "#e4e5e1"    # the pale fill of the surface muscles in Deep mode
GHOST_T = 0.52       # a ghost outline is the group color mixed this far toward the fill
EMPTY = "|"          # the pick string with nothing in it
WRAP = 15            # characters per line of a callout label


def _rows(name):
    with open(REF / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _mix(a, b, t):
    a, b = [[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def _cap(s):
    return s[:1].upper() + s[1:]


def _shade(color, band):
    """the depth ramp: band 0 is 30% toward black, band 2 the group color, band 4 is 22% toward white"""
    t = band / 4
    return _mix(color, "#000000", 0.30 * (1 - t)) if t < 0.5 else _mix(color, "#ffffff", 0.22 * (t - 0.5) * 2)


def hex_band(depth):
    """Hex Band: MIN(4, INT([depth] * 5))"""
    return min(4, int(depth * 5))


def _q(s):
    return '"' + s.replace('"', '""') + '"'


def generated_formulas():
    """the long CASE formulas of the guide, written from the data files: name -> formula text"""
    muscles = _rows("dim_muscle.csv")
    groups = _rows("dim_muscle_group.csv")
    parts = row_parts(_rows("body_list_slots.csv"))
    callouts = sorted((f for f in json.loads((REF / "body_layers.geojson").read_text(encoding="utf-8"))["features"]
                       if f["properties"]["kind"] == "callout"),
                      key=lambda f: (f["properties"]["body"], f["properties"]["muscle_id"]))
    anchor = lambda f: "MAKEPOINT({1}, {0})".format(*f["geometry"]["coordinates"][0])       # latitude first
    wrapped = lambda t: " + CHAR(10) + ".join(_q(line) for line in textwrap.wrap(t, WRAP, break_long_words=False))
    case = lambda field, rows: "CASE " + field + "\n" + "\n".join(f"WHEN {_q(k)} THEN {v}" for k, v in rows) + "\nEND"
    return {
        "Common Name": case("[muscle_id]", [(m["muscle_id"], _q(_cap(m["common_name"]))) for m in muscles]),
        "Muscle Name": case("[muscle_id]", [(m["muscle_id"], _q(m["name"])) for m in muscles]),
        "Callout Common": case("[muscle_id]", [(m["muscle_id"], wrapped(_cap(m["common_name"]))) for m in muscles]),
        "Callout Name": case("[muscle_id]", [(m["muscle_id"], wrapped(m["name"])) for m in muscles]),
        "Group Name": case("[muscle_group_id]", [(g["muscle_group_id"], _q(_cap(g["name"]))) for g in groups]),
        "Geo Anchor": "IF [kind] = \"callout\" AND [p_Layer] = \"Surface\" AND [Is Picked] THEN\n"
                      + case("[body] + \":\" + [muscle_id]",
                             [(f["properties"]["body"] + ":" + f["properties"]["muscle_id"], anchor(f)) for f in callouts])
                      + "\nEND",
        "Row Parts": "CASE [layer] + \":\" + [select_id]\n"
                     + "\n".join(f"WHEN {_q(lay + ':' + sid)} THEN {_q(v)}" for (lay, sid), v in parts.items() if v != f"|{sid}|")
                     + "\nELSE \"|\" + [select_id] + \"|\"\nEND",
    }


# ---------------------------------------------------------------- the workbook's logic, replayed
def row_parts(slots):
    """(layer, select_id) -> |part|part| : a part row lists itself, a group or parent row the
    part rows under it (the rows that follow in its column with a larger indent)."""
    out = {}
    for layer in ("surface", "deep"):
        rows = sorted((r for r in slots if r["layer"] == layer and r["kind"] != "foot"),
                      key=lambda r: (int(r["list_column"]), int(r["slot"])))
        for i, r in enumerate(rows):
            if r["kind"] == "part":
                out[layer, r["select_id"]] = f"|{r['select_id']}|"
                continue
            parts = []
            for r2 in rows[i + 1:]:
                if r2["list_column"] != r["list_column"] or int(r2["indent"]) <= int(r["indent"]):
                    break
                if r2["kind"] == "part":
                    parts.append(r2["select_id"])
            out[layer, r["select_id"]] = "|" + "|".join(parts) + "|"
    return out


def row_rest(parts, pick):
    """Row Rest: the row's parts, pipes doubled, with every picked id taken out."""
    doubled = parts.replace("|", "||")
    if pick == EMPTY:
        return doubled
    return re.sub(r"\|(" + pick[1:-1] + r")\|", "", doubled)


def box_state(parts, pick):
    """Box State: 2 every part picked, 0 none, 1 some."""
    rest = row_rest(parts, pick)
    if rest == "||":
        return 2
    return 0 if rest == parts.replace("|", "||") else 1


def tick(parts, pick):
    """Pick Toggle of a list row: a full box removes its parts, any other box adds the missing ones."""
    if box_state(parts, pick) == 2:
        gone = re.sub(r"\|(" + parts[1:-1] + r")\|", "", pick.replace("|", "||"))
        return gone.replace("||", "|")
    return pick + row_rest(parts, pick).replace("||", "|")[1:]


def click(muscle_id, pick):
    """Pick Toggle of a map mark: add the id, or take it out."""
    token = f"|{muscle_id}|"
    return pick.replace(token, "|") if token in pick else pick + muscle_id + "|"


def selected_count(pick):
    return pick.count("|") - 1


def is_picked(props, pick, mode):
    """Is Picked: the id is in the string, or (Surface mode) a deep muscle shown as this one is."""
    if f"|{props['muscle_id']}|" in pick:
        return True
    pattern = props.get("deep_pattern") or ""
    return mode == "surface" and props["layer"] == "surface" and pattern != "" and re.search(pattern, pick) is not None


def lit(features, pick, mode, side="both"):
    """the muscle pieces of the active layer that light for this pick and side"""
    return [p for p in features if p["kind"] == "muscle" and p["layer"] == mode and is_picked(p, pick, mode)
            and (side == "both" or p["side"] in (side, "center"))]


# ---------------------------------------------------------------- the claims
def checks():
    """list of (label, the phrase the guide uses)"""
    gj = json.loads((REF / "body_layers.geojson").read_text(encoding="utf-8"))
    feats = [f["properties"] for f in gj["features"]]
    slots = _rows("body_list_slots.csv")
    muscles = {r["muscle_id"]: r for r in _rows("dim_muscle.csv")}
    groups = _rows("dim_muscle_group.csv")
    parts = row_parts(slots)
    name = lambda m: _cap(muscles[m]["common_name"])
    out = []
    add = lambda label, phrase: out.append((label, phrase))

    # --- the GeoJSON
    kinds = Counter(p["kind"] for p in feats)
    by = Counter((p["kind"], p["layer"]) for p in feats)
    fields = len({k for p in feats for k in p}) + 1                       # the properties plus Geometry
    add("GeoJSON on the Data Source page", f"{fields} fields {len(feats)} rows")
    add("GeoJSON features", f"{len(feats):,} features")
    add("features per kind", " · ".join(f"{k} {kinds[k]:,}" for k in ("body", "muscle", "hex", "popout", "shadow", "ghost", "callout")))
    add("body shapes", f"{kinds['body']} body shapes")
    bodies = Counter(p["body"] for p in feats if p["kind"] == "body")
    add("body shapes per body", f"{bodies['front']} on the front body and {bodies['back']} on the back")
    drawn = {lay: sorted({p["muscle_id"] for p in feats if p["kind"] == "muscle" and p["layer"] == lay}) for lay in ("surface", "deep")}
    add("surface muscles drawn", f"{len(drawn['surface'])} surface muscles in {by['muscle', 'surface']} pieces")
    add("deep muscles drawn", f"{len(drawn['deep'])} deep muscles in {by['muscle', 'deep']} pieces")
    add("drawn parts in all", f"{len(drawn['surface']) + len(drawn['deep'])} drawn parts")
    add("muscle pieces", f"{kinds['muscle']} muscle pieces")
    sides = Counter(p["side"] for p in feats if p["kind"] == "muscle")
    add("pieces per side", f"{sides['right']} right, {sides['left']} left and {sides['center']} center")
    centers = sorted(name(p["muscle_id"]).lower() for p in feats if p["kind"] == "muscle" and p["side"] == "center")
    add("center pieces", f"{len(centers)} center pieces ({', '.join(centers)})")
    front = {p["muscle_id"] for p in feats if p["kind"] == "muscle" and p["layer"] == "surface" and p["body"] == "front"}
    back = {p["muscle_id"] for p in feats if p["kind"] == "muscle" and p["layer"] == "surface" and p["body"] == "back"}
    add("surface muscles on both bodies", f"{len(front & back)} surface muscles are drawn on both bodies")
    add("ghost outlines", f"{kinds['ghost']} ghost outlines")
    add("pop-out and shadow copies", f"{kinds['popout']} pop-out copies and {kinds['shadow']} shadows")
    add("hexes", f"{kinds['hex']:,} hexes ({by['hex', 'surface']:,} surface and {by['hex', 'deep']:,} deep)")
    bare = sum(1 for p in feats if p["kind"] == "hex" and p["muscle_id"] is None)
    add("surface hexes with and without a muscle", f"{by['hex', 'surface'] - bare:,} belong to a muscle and {bare:,} to the rest of the body")
    depths = sorted({p["depth"] for p in feats if p["kind"] == "hex"})
    add("depth range", f"from {depths[0]} to {depths[-1]}")
    callouts = Counter(p["body"] for p in feats if p["kind"] == "callout")
    add("callouts", f"{kinds['callout']} callout lines ({callouts['front']} on the front body and {callouts['back']} on the back)")
    under = {p["muscle_id"] for p in feats if p["kind"] == "muscle" and p.get("deep_pattern")}
    add("surface muscles with a deep muscle under them", f"{len(under)} surface muscles carry a pattern")

    # --- the projection
    lats = []

    def walk(c):
        if isinstance(c[0], (int, float)):
            lats.append(c[1])
        else:
            for x in c:
                walk(x)
    for f in gj["features"]:
        if f["properties"]["kind"] in ("body", "muscle"):
            walk(f["geometry"]["coordinates"])
    top, bottom = max(lats), min(lats)
    add("latitude span", f"from {bottom:.2f}° to {top:.2f}°")
    add("stretch at the top without the correction", f"{(1 / math.cos(math.radians(top)) - 1) * 100:.1f}% taller")

    # --- the lookups
    layers = Counter(m["layer"] for m in muscles.values())
    add("dim_muscle rows", f"{len(muscles)} rows ({layers['surface']} surface and {layers['deep']} deep)")
    parents = sorted({m["part_of_muscle_id"] for m in muscles.values() if m["part_of_muscle_id"]})
    add("parents", f"{len(parents)} parents")
    add("groups", f"{len(groups)} groups")
    add("tick-box images", f"{len(groups) * 3} images")

    # --- the tick list
    kind = Counter((r["layer"], r["kind"]) for r in slots)
    per_layer = Counter(r["layer"] for r in slots)
    add("list rows", f"{len(slots)} rows")
    add("surface list rows", f"{per_layer['surface']} surface rows ({kind['surface', 'group']} groups, {kind['surface', 'parent']} parents and {kind['surface', 'part']} parts)")
    add("deep list rows", f"{per_layer['deep']} deep rows ({kind['deep', 'group']} groups, {kind['deep', 'parent']} parent, {kind['deep', 'part']} parts and the foot line)")
    add("deep rows shown", f"{per_layer['deep'] - kind['deep', 'foot']} rows in Deep, then the foot line")
    cols = Counter((r["layer"], r["list_column"]) for r in slots if r["kind"] != "foot")
    add("surface rows per column", " · ".join(str(cols["surface", c]) for c in "123"))
    add("deep rows per column", " · ".join(str(cols["deep", c]) for c in "123"))
    missing = [g["name"] for g in groups if not any(r["layer"] == "deep" and r["select_id"] == g["muscle_group_id"] for r in slots)]
    foot = next(r["label"] for r in slots if r["kind"] == "foot")
    assert foot == f"Not in the deep layer: {', '.join(missing)}."
    add("foot line", foot)
    listed = {lay: sum(1 for r in slots if r["layer"] == lay and r["kind"] in ("part", "parent")) for lay in ("surface", "deep")}
    add("names in the list", f"{listed['surface']} surface names and {listed['deep']} deep names")
    assert {r["select_id"] for r in slots if r["kind"] == "part" and r["layer"] == "surface"} == set(drawn["surface"])
    assert {r["select_id"] for r in slots if r["kind"] == "part" and r["layer"] == "deep"} == set(drawn["deep"])

    # --- Step 5: the tooltip
    g = muscles["mus_gastrocnemius"]
    gname = {x["muscle_group_id"]: _cap(x["name"]) for x in groups}
    add("tooltip, gastrocnemius", f"{name('mus_gastrocnemius')} · {g['name']} · {gname[g['muscle_group_id']]} · surface layer")

    # --- Step 6: clicks
    pick = click("mus_deltoid_anterior", EMPTY)
    add("click the front delt", f"`{pick}`")
    assert selected_count(pick) == 1 and click("mus_deltoid_anterior", pick) == EMPTY
    two = click("mus_deltoid_lateral", pick)
    add("then the side delt", f"`{two}`")
    add("after removing the front delt", f"`{click('mus_deltoid_anterior', two)}`")
    side_delt = lit(feats, click("mus_deltoid_lateral", EMPTY), "surface")
    add("side delt pieces", f"{len(side_delt)} pieces, {len({p['body'] for p in side_delt})} on each body")
    assert Counter(p["body"] for p in side_delt) == {"front": 2, "back": 2}

    # --- Step 8: ticks
    shoulders = tick(parts["surface", "grp_shoulders"], EMPTY)
    add("tick Shoulders", f"{selected_count(shoulders)} ids")
    add("the Shoulders string", f"`{shoulders}`")
    assert box_state(parts["surface", "grp_shoulders"], shoulders) == 2 and box_state(parts["surface", "mus_deltoid"], shoulders) == 2
    less = tick(parts["surface", "mus_deltoid_anterior"], shoulders)
    add("untick Front delt", f"{selected_count(less)} ids")
    states = [box_state(parts["surface", k], less) for k in ("grp_shoulders", "mus_deltoid", "mus_deltoid_anterior", "mus_deltoid_lateral")]
    assert states == [1, 1, 0, 2], states
    assert tick(parts["surface", "grp_shoulders"], less) == less + "mus_deltoid_anterior|"      # a dash box adds what is missing
    for (lay, sid), p in parts.items():                                                      # every row ticks on, then off again
        on = tick(p, EMPTY)
        assert box_state(p, on) == 2 and tick(p, on) == EMPTY, sid
    everything = EMPTY
    for r in slots:
        if r["layer"] == "surface" and r["kind"] == "group":
            everything = tick(parts["surface", r["select_id"]], everything)
    add("every surface group ticked", f"{selected_count(everything)} ids")
    assert all(box_state(parts["surface", r["select_id"]], everything) == 2 for r in slots if r["layer"] == "surface")
    deep_all = EMPTY
    for r in slots:
        if r["layer"] == "deep" and r["kind"] == "group":
            deep_all = tick(parts["deep", r["select_id"]], deep_all)
    add("every deep group ticked", f"{selected_count(deep_all)} ids in Deep")
    solo = [gname[r["select_id"]] for r in slots if r["layer"] == "surface" and r["kind"] == "group"
            and selected_count(parts["surface", r["select_id"]]) == 1]
    add("groups of one muscle", f"{' and '.join(solo)} hold one muscle each")
    one_each = "|" + "|".join(parts["surface", r["select_id"]].split("|")[1] for r in slots
                              if r["layer"] == "surface" and r["kind"] == "group") + "|"
    add("one muscle per group, for the dash boxes", one_each)
    dashes = sum(1 for r in slots if r["layer"] == "surface" and r["kind"] == "group"
                 and box_state(parts["surface", r["select_id"]], one_each) == 1)
    add("groups that show a dash for it", f"{dashes} groups show a dash")
    # the tick boxes are assigned in three passes (nothing picked, one muscle per group, then one deep pick): together
    # they must show every Box Shape value that any pick in either layer can produce
    group_rows = [r for r in slots if r["kind"] != "foot"]
    surface_rows = [r for r in group_rows if r["layer"] == "surface"]
    shape = lambda r, pick: f"{r['muscle_group_id']}_{box_state(parts[r['layer'], r['select_id']], pick)}"
    first_pass = {shape(r, EMPTY) for r in surface_rows}
    second_pass = {shape(r, one_each) for r in surface_rows} - first_pass
    possible = {f"{r['muscle_group_id']}_{st}" for r in group_rows for st in (0, 2)}
    possible |= {f"{r['muscle_group_id']}_1" for r in group_rows if r["kind"] != "part" and selected_count(parts[r["layer"], r["select_id"]]) > 1}
    deep_only = sorted(possible - first_pass - second_pass)
    deep_rows = [r for r in group_rows if r["layer"] == "deep"]
    third_pick = tick(parts["deep", "mus_quadratus_lumborum"], EMPTY)
    third_pass = {shape(r, third_pick) for r in deep_rows}
    assert set(deep_only) <= third_pass, deep_only
    add("tick boxes, first pass", f"the {len(first_pass)} values that end in `_0`")
    add("tick boxes, second pass", f"the {sum(v.endswith('_2') for v in second_pass)} values that end in `_2` (the check) and the "
                                   f"{sum(v.endswith('_1') for v in second_pass)} that end in `_1` (the dash)")
    add("tick boxes, deep-only values", " and ".join(f"`{v}`" for v in deep_only) + " only shows in Deep")
    add("tick boxes, all passes", f"{len(possible)} values in all over the three passes")
    with_parts = sum(1 for (lay, sid), v in parts.items() if v != f"|{sid}|")
    add("Row Parts lines", f"{with_parts} rows with parts under them")
    hip = tick(parts["deep", "mus_iliopsoas"], EMPTY)
    add("tick Hip flexors in Deep", f"`{hip}`")

    # --- the shown-as rule
    for deep_id in ("mus_rhomboids", "mus_supraspinatus", "mus_pectoralis_minor"):
        p = tick(parts["deep", deep_id], EMPTY)
        there = sorted({name(x["muscle_id"]).lower() for x in lit(feats, p, "deep")})
        shown = sorted({name(x["muscle_id"]).lower() for x in lit(feats, p, "surface")})
        assert there == [name(deep_id).lower()]
        add(f"{deep_id} in Surface mode", f"{name(deep_id)} lights {' and '.join(shown)}")
    rh = lit(feats, tick(parts["deep", "mus_rhomboids"], EMPTY), "deep")
    add("rhomboids pieces", f"{len(rh)} pieces of the rhomboids")
    shown = sorted({name(x["muscle_id"]).lower() for x in lit(feats, hip, "surface")})
    add("hip flexors in Surface mode", f"hip flexors light the {' and '.join(shown)}")
    placed = sum(1 for r in slots if r["second_line"].startswith("shown as"))
    add("placement-choice rows", f"{placed} rows say \"shown as\"")

    # --- Level 2: one side or both
    abs_pick = click("mus_rectus_abdominis", EMPTY)
    both = lit(feats, abs_pick, "surface")
    right = lit(feats, abs_pick, "surface", "right")
    left = lit(feats, abs_pick, "surface", "left")
    add("abs, both sides", f"{len(both)} pieces of the abs")
    add("abs, one side", f"{len(right)} pieces light with Right and {len(left)} with Left")
    assert {p["side"] for p in right} == {"right", "center"} and {p["side"] for p in left} == {"left", "center"}
    fd = click("mus_deltoid_anterior", EMPTY)
    add("front delt, one side", f"{len(lit(feats, fd, 'surface', 'left'))} piece of the front delt")

    # --- use it on your own data: a file keyed by a parent id
    key = lambda m: muscles[m]["part_of_muscle_id"] or m
    rolled = defaultdict(list)
    for m in drawn["surface"] + drawn["deep"]:
        rolled[key(m)].append(m)
    delt = sorted(rolled["mus_deltoid"])
    assert delt == ["mus_deltoid_anterior", "mus_deltoid_lateral", "mus_deltoid_posterior"]
    assert all(p["part_of_muscle_id"] == "mus_deltoid" for p in feats if p["kind"] == "muscle" and p["muscle_id"] in delt)
    add("a row keyed mus_deltoid", f"{len(delt)} parts ({', '.join(name(m).lower() for m in delt)})")
    add("roll-up keys", f"{len(rolled)} values of `Join Id`")
    add("rows with no roll-up key", f"the {bare:,} hexes outside a muscle")
    add("parents with drawn parts", " · ".join(f"{k} {len(v)}" for k, v in sorted(rolled.items()) if len(v) > 1))

    # --- Level 2: hex shading and callouts
    drawn_hex = Counter(p["layer"] for p in feats if p["kind"] == "hex" and p["muscle_id"])
    add("hexes drawn by Geo Hex", f"{drawn_hex['surface']:,} hexes in Surface and {drawn_hex['deep']:,} in Deep")
    bands = {(p["muscle_group_id"], hex_band(p["depth"])) for p in feats if p["kind"] == "hex" and p["muscle_id"]}
    add("bands", f"{len({b for _, b in bands})} bands")
    add("group and band pairs that occur", f"{len(bands)} of the {len(groups) * 5} pairs occur")
    four = EMPTY
    for m in ("mus_deltoid_anterior", "mus_rectus_abdominis", "mus_latissimus_dorsi", "mus_gastrocnemius"):
        four = click(m, four)
    lines = [p for p in feats if p["kind"] == "callout" and is_picked(p, four, "surface")]
    per_body = Counter(p["body"] for p in lines)
    add("callouts for four picks", f"{len(lines)} labels ({per_body['front']} beside the front body and {per_body['back']} beside the back)")
    supra = click("mus_supraspinatus", EMPTY)
    shown_lines = sorted({name(p["muscle_id"]) for p in feats if p["kind"] == "callout" and is_picked(p, supra, "surface")})
    add("callout for a deep pick in Surface mode", f"the label reads {' and '.join(shown_lines)}")
    with_pattern = Counter(p["kind"] for p in feats if p.get("deep_pattern"))
    add("callouts that carry a pattern", f"{with_pattern['callout']} of the {kinds['callout']} callouts carry a pattern")
    both_bodies = Counter(p["muscle_id"] for p in feats if p["kind"] == "callout")
    add("muscles with a callout on both bodies", f"{sum(1 for v in both_bodies.values() if v == 2)} muscles have a callout on each body")
    label_x = {b: sorted({p["label_lon"] for p in feats if p["kind"] == "callout" and p["body"] == b}) for b in ("front", "back")}
    assert all(len(v) == 1 for v in label_x.values())
    add("label longitudes", f"longitude {label_x['front'][0]} for the front body and {label_x['back'][0]} for the back")
    longest = max(len(line) for m in muscles.values() for t in (_cap(m["common_name"]), m["name"]) for line in textwrap.wrap(t, WRAP, break_long_words=False))
    add("callout line length", f"{WRAP} characters")
    assert longest <= WRAP + 3, longest      # a single long word may run past the wrap width
    joints = Counter(p["body"] for p in feats if p["kind"] == "body" and p["body_part"] in ("knee", "elbow", "wrist", "ankle", "spine"))
    add("joint shapes", f"{sum(joints.values())} of the {kinds['body']} body shapes are joints or the spine")

    # --- the deep list's second lines
    seconds = sum(1 for r in slots if r["layer"] == "deep" and r["second_line"])
    add("second lines", f"{seconds} second lines")

    # --- the colors: dim_muscle_group.color, its dimmed twin and its ghost outline
    for x in groups:
        add(f"color, {x['name']}", f"| `{x['muscle_group_id']}` | {_cap(x['name'])} | {x['color']} | {_mix(x['color'], GROUND, DIM_T)} "
                                   f"| {_mix(x['color'], GHOST, GHOST_T)} |")
    for x in groups:
        ramp = [_shade(x["color"], b) for b in range(5)]
        add(f"hex shades, {x['name']}", f"| `{x['muscle_group_id']}` | " + " | ".join(ramp) + " |")
        add(f"hex shades dimmed, {x['name']}", f"| `{x['muscle_group_id']} dim` | " + " | ".join(_mix(c, GROUND, DIM_T) for c in ramp) + " |")
    return out


def main():
    for label, phrase in checks():
        print(f"{label}: {phrase}")


if __name__ == "__main__":
    main()
