"""Turn the hex body grid into layered GeoJSON for Tableau map layers.

    python tools/make_body_geojson.py
        reads data/reference/dim_body_hex.csv and data/reference/dim_muscle.csv and writes
        data/reference/body_layers.geojson
    python tools/make_body_geojson.py --out PATH

Every hex is a pointy-top hexagon laid out in Mercator degrees: column step w = 0.1, circumradius
r = w / sqrt(3), row step 1.5 r. The front body starts at x 0 and the back body at x 10. Each
corner's Mercator y is turned into a latitude with the inverse Mercator formula, so Tableau's
Web Mercator map draws every hex regular. Corners shrink toward the hex centre to leave a gap.

Feature kinds (property kind):
- body: one MultiPolygon per body and body part (rows without a muscle), layer none, with
  body_part.
- muscle: one MultiPolygon per body, layer, muscle and side. Surface pieces come from the front
  and back views, deep pieces from deep_front and deep_back, for deep muscles only.
- hex: one Polygon per hex of the front and back views (surface) and per deep-muscle hex of the
  deep views (deep), with hex_id and depth.
- popout: each muscle piece scaled about its centroid (the mean of its hex centres).
- shadow: the popout moved right and down by 0.03 Mercator degrees.
- ghost: the outline hexes of each surface muscle, per body and side, for the deep layer.
- callout: one line per body and surface muscle, from the centroid of the person's right piece
  (the center piece when there is no right piece) to a label point at x -1.0 (front) or 19.8
  (back). Labels start at the anchor's height; per body, sorted top to bottom, each label is
  pushed down until it sits at least LABEL_GAP Mercator degrees below the one above.

Surface muscle, popout, shadow, ghost, hex and callout features carry deep_pattern: a regular expression such as
\\|(mus_a|mus_b)\\| that matches the pick-string tokens of the deep muscles shown as this
muscle (dim_muscle.shown_as_muscle_id; a shown_as parent without hexes resolves to its drawn
parts, and a deep parent such as iliopsoas joins the pattern wherever its parts land). Empty
string when no deep muscle lies under it (hexes with no surface muscle: empty string).
"""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HEX_CSV = REPO_ROOT / "data" / "reference" / "dim_body_hex.csv"
MUSCLE_CSV = REPO_ROOT / "data" / "reference" / "dim_muscle.csv"
DEFAULT_OUT = REPO_ROOT / "data" / "reference" / "body_layers.geojson"

W = 0.1
R = W / math.sqrt(3)
ROW_STEP = 1.5 * R
TOP_Y = 11.5
BODY_X = {"front": 0.0, "back": 10.0}
VIEW_BODY = {"front": "front", "back": "back", "deep_front": "front", "deep_back": "back"}
LABEL_X = {"front": -1.0, "back": 19.8}
SHADOW_DX, SHADOW_DY = 0.03, -0.03
LABEL_GAP = 0.35
KIND_ORDER = ["body", "muscle", "hex", "popout", "shadow", "ghost", "callout"]
# pointy-top: corners at 90, 150, ..., 30 degrees
CORNERS = [
    (math.cos(math.radians(90 + 60 * k)), math.sin(math.radians(90 + 60 * k))) for k in range(6)
]


def to_lat(y):
    """Inverse Mercator: Mercator y in degrees to latitude in degrees."""
    return math.degrees(math.atan(math.sinh(math.radians(y))))


def hex_centre(row):
    col, r = int(row["col"]), int(row["row"])
    x = (col + 0.5 * (r % 2)) * W + BODY_X[VIEW_BODY[row["view"]]]
    y = TOP_Y - r * ROW_STEP
    return x, y


def hex_ring(cx, cy, shrink):
    """Six corners in Mercator degrees, shrunk about the centre."""
    return [(cx + R * shrink * dx, cy + R * shrink * dy) for dx, dy in CORNERS]


def to_geo(ring, dx=0.0, dy=0.0):
    pts = [[x + dx, to_lat(y + dy)] for x, y in ring]
    return pts + [list(pts[0])]


def scale_ring(ring, cx, cy, k):
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in ring]


def _muscle_props(muscle_id, muscles):
    m = muscles[muscle_id]
    return {
        "muscle_id": muscle_id,
        "part_of_muscle_id": m["part_of_muscle_id"] or None,
        "muscle_group_id": m["muscle_group_id"] or None,
    }


def _empty_owner():
    return {"muscle_id": None, "part_of_muscle_id": None, "muscle_group_id": None}


def _feature(geometry_type, coordinates, props):
    return {
        "type": "Feature",
        "geometry": {"type": geometry_type, "coordinates": coordinates},
        "properties": props,
    }


def _sort_key(f):
    p = f["properties"]
    return (
        KIND_ORDER.index(p["kind"]),
        p["body"],
        p["layer"],
        p["muscle_id"] or "",
        p["side"] or "",
        p.get("body_part") or "",
        p.get("hex_id") or "",
    )


def deep_patterns(muscles, drawn):
    """Surface muscle id -> regex of the deep muscle tokens shown as it ("" when none)."""
    under = defaultdict(set)
    for muscle_id, m in muscles.items():
        if m["layer"] != "deep" or not m["shown_as_muscle_id"]:
            continue
        target = m["shown_as_muscle_id"]
        targets = [target] if target in drawn else sorted(
            k for k, v in muscles.items() if v["part_of_muscle_id"] == target and k in drawn)
        parent = m["part_of_muscle_id"]
        ids = {muscle_id}
        if parent and muscles[parent]["layer"] == "deep":
            ids.add(parent)
        for t in targets:
            under[t] |= ids
    return {
        k: ("\\|(" + "|".join(sorted(under[k])) + ")\\|" if under[k] else "")
        for k in drawn
    }


def build_features(hex_rows, muscles, shrink=0.9, pop=1.10):
    features = []
    drawn = {r["muscle_id"] for r in hex_rows if r["view"] in ("front", "back") and r["muscle_id"]}
    patterns = deep_patterns(muscles, drawn)
    anchors = {}  # (body, muscle_id) -> (side, mx, my) for the callout
    pieces = defaultdict(list)  # (body, layer, muscle_id, side) -> [(cx, cy, ring)]
    body_parts = defaultdict(list)  # (body, body_part) -> [ring]
    ghosts = defaultdict(list)  # (body, muscle_id, side) -> [ring]

    for row in hex_rows:
        view, muscle_id = row["view"], row["muscle_id"]
        body = VIEW_BODY[view]
        surface_view = view in ("front", "back")
        if surface_view:
            layer = "surface"
        elif muscle_id and muscles[muscle_id]["layer"] == "deep":
            layer = "deep"
        else:
            continue
        cx, cy = hex_centre(row)
        ring = hex_ring(cx, cy, shrink)
        owner = _muscle_props(muscle_id, muscles) if muscle_id else _empty_owner()
        features.append(_feature("Polygon", [to_geo(ring)], {
            "kind": "hex", "body": body, "layer": layer, **owner,
            "side": row["side"], "hex_id": row["hex_id"], "depth": float(row["depth"]),
            "deep_pattern": patterns[muscle_id] if layer == "surface" and muscle_id else "",
        }))
        if muscle_id:
            pieces[(body, layer, muscle_id, row["side"])].append((cx, cy, ring))
            if (surface_view and row["is_outline"] == "true"
                    and muscles[muscle_id]["layer"] == "surface"):
                ghosts[(body, muscle_id, row["side"])].append(ring)
        elif surface_view:
            body_parts[(body, row["body_part"])].append(ring)

    for (body, part), rings in body_parts.items():
        features.append(_feature("MultiPolygon", [[to_geo(g)] for g in rings], {
            "kind": "body", "body": body, "layer": "none", **_empty_owner(), "side": None,
            "body_part": part,
        }))

    for (body, layer, muscle_id, side), hexes in pieces.items():
        props = {"body": body, "layer": layer, **_muscle_props(muscle_id, muscles), "side": side}
        mx = sum(h[0] for h in hexes) / len(hexes)
        my = sum(h[1] for h in hexes) / len(hexes)
        rings = [h[2] for h in hexes]
        popped = [scale_ring(g, mx, my, pop) for g in rings]
        extra = {"deep_pattern": patterns[muscle_id]} if layer == "surface" else {}
        features.append(_feature("MultiPolygon", [[to_geo(g)] for g in rings],
                                 {"kind": "muscle", **props, **extra}))
        features.append(_feature("MultiPolygon", [[to_geo(g)] for g in popped],
                                 {"kind": "popout", **props, **extra}))
        features.append(_feature("MultiPolygon",
                                 [[to_geo(g, SHADOW_DX, SHADOW_DY)] for g in popped],
                                 {"kind": "shadow", **props, **extra}))
        if layer == "surface" and side in ("right", "center"):
            key = (body, muscle_id)
            if side == "right" or key not in anchors:
                anchors[key] = (side, mx, my)

    for body in ("front", "back"):
        slots = sorted(((a[2], k[1]) for k, a in anchors.items() if k[0] == body),
                       key=lambda s: (-s[0], s[1]))
        last = None
        for my, muscle_id in slots:
            ly = my if last is None else min(my, last - LABEL_GAP)
            last = ly
            side, mx, _ = anchors[(body, muscle_id)]
            label = [LABEL_X[body], to_lat(ly)]
            features.append(_feature("LineString", [[mx, to_lat(my)], label], {
                "kind": "callout", "body": body, "layer": "surface",
                **_muscle_props(muscle_id, muscles), "side": side,
                "label_lon": label[0], "label_lat": label[1],
                "deep_pattern": patterns[muscle_id],
            }))

    for (body, muscle_id, side), rings in ghosts.items():
        features.append(_feature("MultiPolygon", [[to_geo(g)] for g in rings], {
            "kind": "ghost", "body": body, "layer": "deep",
            **_muscle_props(muscle_id, muscles), "side": side,
            "deep_pattern": patterns[muscle_id],
        }))

    features.sort(key=_sort_key)
    return features


def _round(value):
    if isinstance(value, float):
        return round(value, 7) + 0.0
    if isinstance(value, list):
        return [_round(v) for v in value]
    if isinstance(value, dict):
        return {k: _round(v) for k, v in value.items()}
    return value


def _read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main(out=DEFAULT_OUT):
    hex_rows = _read(HEX_CSV)
    muscles = {r["muscle_id"]: r for r in _read(MUSCLE_CSV)}
    features = build_features(hex_rows, muscles)
    collection = {"type": "FeatureCollection", "features": _round(features)}
    text = json.dumps(collection, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    Path(out).write_text(text + "\n", encoding="utf-8")
    counts = defaultdict(int)
    for f in features:
        counts[f["properties"]["kind"]] += 1
    print(f"wrote {out} ({Path(out).stat().st_size:,} bytes)")
    for kind in KIND_ORDER:
        print(f"  {kind}: {counts[kind]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    main(parser.parse_args().out)
