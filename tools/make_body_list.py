"""Build the tick-list scaffold for the hex body map in Tableau.

    python tools/make_body_list.py
        reads data/reference/dim_muscle.csv, dim_muscle_group.csv and dim_body_hex.csv and
        writes data/reference/body_list_slots.csv
    python tools/make_body_list.py --out PATH

One row per line of the selection panel, per layer (surface, deep). The 13 groups sit in three
columns in body order (4, 5 and 4 groups). Under each group heading come its names for that
layer, in dim_muscle row order, where a parent row is followed directly by its parts.

A name is listed in a layer when it is drawn there (it has hexes in the front and back views for
surface, or in the deep_front and deep_back views for a deep muscle), or when it is a parent of
that layer with a drawn part in it. A part whose parent belongs to the other layer sits at
indent 1 with no parent row (the deep quad). Rows pack per column from slot 1. A group with no
row in a layer is left out of that layer's columns and named once in a foot row, placed in
column 1 one slot below the longest column so it spans the panel under all three.

Columns: layer, list_column, slot, kind (group, parent, part, foot), select_id (group id or
muscle_id; empty for foot), muscle_group_id, label (group name as stored, or the muscle's
common_name), second_line (deep names only: "under " + common name of shown_as_muscle_id, or
"shown as <common name> on this map" for the names in PLACED), indent (0 group, 1 name without a
parent row, 2 part under its parent), shown_as_muscle_id.

PLACED holds the deep muscles whose shown_as muscle does not lie over them in the body. The
subscapularis sits on the front of the shoulder blade, behind the rib cage. The psoas and the
iliacus sit against the spine and the inside of the pelvis, behind the abdominal wall. Each one
lights the nearest drawn surface muscle in Surface mode, so its second line says "shown as" and
not "under".
"""
import argparse
import csv
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / "data" / "reference"
MUSCLE_CSV = REF / "dim_muscle.csv"
GROUP_CSV = REF / "dim_muscle_group.csv"
HEX_CSV = REF / "dim_body_hex.csv"
DEFAULT_OUT = REF / "body_list_slots.csv"

COLUMNS = [
    "layer", "list_column", "slot", "kind", "select_id", "muscle_group_id",
    "label", "second_line", "indent", "shown_as_muscle_id",
]
LAYERS = ("surface", "deep")
LAYER_VIEWS = {"surface": ("front", "back"), "deep": ("deep_front", "deep_back")}
GROUP_COLUMNS = (
    ("grp_chest", "grp_upper_back", "grp_lower_back", "grp_shoulders"),
    ("grp_biceps_front_arm", "grp_triceps", "grp_forearms", "grp_core", "grp_glutes"),
    ("grp_front_thigh", "grp_back_thigh", "grp_inner_thigh", "grp_calves"),
)
PLACED = frozenset({"mus_subscapularis", "mus_iliopsoas", "mus_psoas_major", "mus_iliacus"})


def _read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def drawn_ids(hex_rows, muscles):
    """muscle_ids with hexes per layer; the deep layer counts deep muscles only."""
    out = {layer: set() for layer in LAYERS}
    for r in hex_rows:
        m = r["muscle_id"]
        if not m:
            continue
        for layer, views in LAYER_VIEWS.items():
            if r["view"] in views and muscles[m]["layer"] == layer:
                out[layer].add(m)
    return out


def group_names(muscle_rows, muscles, drawn, group_id, layer):
    """(muscle row, kind, indent) for one group in one layer, in dim_muscle row order."""
    kids = {}
    for m in muscle_rows:
        if m["part_of_muscle_id"]:
            kids.setdefault(m["part_of_muscle_id"], []).append(m)
    listed = []
    for m in muscle_rows:
        if m["muscle_group_id"] != group_id or m["layer"] != layer:
            continue
        mid, parent = m["muscle_id"], m["part_of_muscle_id"]
        if parent and muscles[parent]["layer"] == layer:
            continue  # listed right after its parent
        own = [k for k in kids.get(mid, []) if k["layer"] == layer and k["muscle_id"] in drawn]
        if own:
            listed.append((m, "parent", 1))
            listed.extend((k, "part", 2) for k in own)
        elif mid in drawn:
            listed.append((m, "part", 1))
    return listed


def second_line(muscle_id, shown_as, muscles):
    """The line under a deep name: the surface muscle that covers it, or the one that stands in."""
    if not shown_as:
        return ""
    name = muscles[shown_as]["common_name"]
    return f"shown as {name} on this map" if muscle_id in PLACED else f"under {name}"


def build_rows(muscle_rows, group_rows, hex_rows):
    muscles = {m["muscle_id"]: m for m in muscle_rows}
    groups = {g["muscle_group_id"]: g for g in group_rows}
    drawn = drawn_ids(hex_rows, muscles)
    out = []
    for layer in LAYERS:
        missing, longest = [], 0
        for col, group_ids in enumerate(GROUP_COLUMNS, start=1):
            slot = 0
            for gid in group_ids:
                names = group_names(muscle_rows, muscles, drawn[layer], gid, layer)
                if not names:
                    missing.append(groups[gid]["name"])
                    continue
                slot += 1
                out.append(_row(layer, col, slot, "group", gid, gid, groups[gid]["name"], "", 0, ""))
                for m, kind, indent in names:
                    slot += 1
                    shown_as = m["shown_as_muscle_id"] if layer == "deep" else ""
                    second = second_line(m["muscle_id"], shown_as, muscles)
                    out.append(_row(layer, col, slot, kind, m["muscle_id"], gid,
                                    m["common_name"], second, indent, shown_as))
            longest = max(longest, slot)
        if missing:
            text = f"Not in the {layer} layer: {', '.join(missing)}."
            out.append(_row(layer, 1, longest + 1, "foot", "", "", text, "", 0, ""))
    return out


def _row(layer, col, slot, kind, select_id, group_id, label, second, indent, shown_as):
    return dict(zip(COLUMNS, (layer, col, slot, kind, select_id, group_id, label, second,
                              indent, shown_as)))


def main(out=DEFAULT_OUT):
    rows = build_rows(_read(MUSCLE_CSV), _read(GROUP_CSV), _read(HEX_CSV))
    with open(out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {out} ({len(rows)} rows)")
    for layer in LAYERS:
        kinds = {}
        for r in rows:
            if r["layer"] == layer:
                kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
        print(f"  {layer}: " + ", ".join(f"{k} {v}" for k, v in kinds.items()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    main(parser.parse_args().out)
