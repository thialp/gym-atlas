"""Fill the hex body grid from the muscle outlines.

    python tools/make_body_hex.py
        reads data/reference/sources/body_outlines.json and writes data/reference/dim_body_hex.csv
        (does nothing while the outline file does not exist)
    python tools/make_body_hex.py --outlines PATH --out PATH [--hex-size N]

The outline format, the grid and the rules a drawer needs are in tools/body/outline_format.md.
In short: each view is a list of regions drawn on the person's right half (x 0 at the midline,
y 0 at the top of the head); a hex takes the owner of the highest-z region that covers its
center; the drawn half is mirrored to make the left half.
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTLINES = REPO_ROOT / "data" / "reference" / "sources" / "body_outlines.json"
DEFAULT_OUT = REPO_ROOT / "data" / "reference" / "dim_body_hex.csv"

# Frame units between two column centers. With the 500 x 2000 half frame this gives a grid of
# 103 columns and 231 rows per view; a full-body silhouette (about 25 to 45 percent of the
# 1000 x 2000 full frame) fills about 5,800 to 10,400 hexes, inside the 3,000 to 15,000 bound.
HEX_SIZE = 10
# Rows are 0.866 columns apart, the same number the Tableau formula y = -row * 0.866 uses.
ROW_STEP = 0.866
# A hex center on the midline is tested this far to the right of x 0, so a region drawn up to
# x 0 covers the middle column instead of sitting on its edge.
MIDLINE_NUDGE = 1e-6

VIEWS = ("front", "back", "deep_front", "deep_back")
# Views seen from behind: the person's right half is on the viewer's right (the high columns).
SEEN_FROM_BEHIND = {"back", "deep_back"}
BODY_PARTS = {"head", "neck", "hand", "foot", "knee", "elbow", "wrist", "ankle", "spine", "body"}
COLUMNS = ["view", "hex_id", "col", "row", "side", "muscle_id", "body_part", "is_outline"]


# ---- reading and checking the outline file -------------------------------------

def _fail(where, message):
    raise ValueError(f"{where}: {message}")


def _check_region(view, i, region, width, height):
    where = f"{view} region {i} ({region.get('id')!r})"
    if not isinstance(region.get("id"), str) or not region["id"]:
        _fail(where, "id must be a non-empty string")
    muscle_id, body_part = region.get("muscle_id"), region.get("body_part")
    if (muscle_id is None) == (body_part is None):
        _fail(where, "set exactly one of muscle_id and body_part")
    if muscle_id is not None and (not isinstance(muscle_id, str) or not muscle_id.startswith("mus_")):
        _fail(where, f"muscle_id must be a dim_muscle id (mus_...), got {muscle_id!r}")
    if body_part is not None and body_part not in BODY_PARTS:
        _fail(where, f"body_part must be one of {sorted(BODY_PARTS)}, got {body_part!r}")
    z = region.get("z")
    if not isinstance(z, int) or isinstance(z, bool):
        _fail(where, f"z must be an integer, got {z!r}")
    polygons = region.get("polygons")
    if not isinstance(polygons, list) or not polygons:
        _fail(where, "polygons must be a non-empty list of rings")
    for ring in polygons:
        if not isinstance(ring, list) or len(ring) < 3:
            _fail(where, "each polygon needs at least 3 points")
        for p in ring:
            if not (isinstance(p, list) and len(p) == 2 and all(isinstance(v, (int, float)) for v in p)):
                _fail(where, f"a point must be [x, y], got {p!r}")
            if not (0 <= p[0] <= width and 0 <= p[1] <= height):
                _fail(where, f"point {p} lies outside the frame {width} x {height}")


def load_outlines(path):
    """Read and check an outline file. Returns (frame, {view: [region, ...]}) where each view's
    list holds its base view's regions first, then its own, in file order."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    frame = data.get("frame") or {}
    width, height = frame.get("width"), frame.get("height")
    if not all(isinstance(v, (int, float)) and v > 0 for v in (width, height)):
        _fail("frame", "width and height must be positive numbers")
    views = data.get("views") or {}
    bases = data.get("base_views") or {}
    for view in list(views) + list(bases) + list(bases.values()):
        if view not in VIEWS:
            _fail("views", f"unknown view {view!r}; views are {list(VIEWS)}")
    for view, regions in views.items():
        if not isinstance(regions, list):
            _fail(view, "a view is a list of regions")
        for i, region in enumerate(regions):
            _check_region(view, i, region, width, height)
    resolved = {}
    for view in VIEWS:
        if view not in views and view not in bases:
            continue
        base = bases.get(view)
        if base is not None and (base not in views or base in bases):
            _fail("base_views", f"{view} uses {base!r}, which must be a drawn view without a base of its own")
        regions = (views[base] if base else []) + views.get(view, [])
        ids = [r["id"] for r in regions]
        dupes = sorted({x for x in ids if ids.count(x) > 1})
        if dupes:
            _fail(view, f"duplicate region ids {dupes}")
        resolved[view] = regions
    return {"width": width, "height": height}, resolved


# ---- geometry ------------------------------------------------------------------

def grid_shape(frame, hex_size):
    """Middle column C (columns run 0 to 2C) and the number of rows."""
    middle = math.ceil(frame["width"] / hex_size) + 1
    rows = math.floor(frame["height"] / (ROW_STEP * hex_size)) + 1
    return middle, rows


def half_positions(middle, rows, hex_size):
    """Hex centers on the drawn half: (row, k, frame_x, frame_y). k counts from the midline;
    even rows have k = 0 on the midline, odd rows start half a column out."""
    for row in range(rows):
        y = row * ROW_STEP * hex_size
        if row % 2 == 0:
            for k in range(middle + 1):
                yield row, k, k * hex_size, y
        else:
            for k in range(middle):
                yield row, k, (k + 0.5) * hex_size, y


def columns_for(view, row, k, middle):
    """(drawn column, mirrored column) for position k of a row; the drawn half is the person's
    right, which is the viewer's left in a front view and the viewer's right from behind."""
    behind = view in SEEN_FROM_BEHIND
    if row % 2 == 0:
        return (middle + k, middle - k) if behind else (middle - k, middle + k)
    return (middle + k, middle - 1 - k) if behind else (middle - 1 - k, middle + k)


def point_in_ring(x, y, ring):
    """Even-odd rule: a ray to the right of the point crosses the ring an odd number of times."""
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _prepared(regions):
    """Regions in the order they are tried: highest z first, and for equal z the one listed
    later first. Each ring carries its bounding box for a quick reject."""
    order = sorted(range(len(regions)), key=lambda i: (-regions[i]["z"], -i))
    out = []
    for i in order:
        rings = []
        for ring in regions[i]["polygons"]:
            xs, ys = [p[0] for p in ring], [p[1] for p in ring]
            rings.append((min(xs), max(xs), min(ys), max(ys), [tuple(p) for p in ring]))
        out.append((regions[i], rings))
    return out


def owner_at(x, y, prepared):
    for region, rings in prepared:
        for x0, x1, y0, y1, ring in rings:
            if x0 <= x <= x1 and y0 <= y <= y1 and point_in_ring(x, y, ring):
                return region
    return None


def neighbors(col, row):
    """The six neighbors in an offset-row grid where odd rows are shifted half a hex right."""
    if row % 2 == 0:
        return [(col - 1, row), (col + 1, row), (col - 1, row - 1), (col, row - 1),
                (col - 1, row + 1), (col, row + 1)]
    return [(col - 1, row), (col + 1, row), (col, row - 1), (col + 1, row - 1),
            (col, row + 1), (col + 1, row + 1)]


# ---- the fill -------------------------------------------------------------------

def fill(frame, views, hex_size):
    """All filled hexes as CSV rows (lists), views in VIEWS order, then row, then column."""
    middle, rows = grid_shape(frame, hex_size)
    out = []
    for view in VIEWS:
        if view not in views:
            continue
        prepared = _prepared(views[view])
        cells = {}  # (col, row) -> (side, muscle_id, body_part)
        for row, k, x, y in half_positions(middle, rows, hex_size):
            region = owner_at(max(x, MIDLINE_NUDGE), y, prepared)
            if region is None:
                continue
            owner = (region["muscle_id"] or "", region["body_part"] or "")
            drawn, mirrored = columns_for(view, row, k, middle)
            if row % 2 == 0 and k == 0:
                cells[(drawn, row)] = ("center",) + owner
            else:
                cells[(drawn, row)] = ("right",) + owner
                cells[(mirrored, row)] = ("left",) + owner
        for (col, row) in sorted(cells, key=lambda c: (c[1], c[0])):
            side, muscle_id, body_part = cells[(col, row)]
            mine = (muscle_id, body_part)
            edge = any(cells.get(n, (None, None, None))[1:] != mine for n in neighbors(col, row))
            out.append([view, f"{view}-{col:03d}-{row:04d}", col, row, side, muscle_id, body_part,
                        "true" if edge else "false"])
    return out


def main(outlines_path, out_path, hex_size=HEX_SIZE):
    frame, views = load_outlines(outlines_path)
    rows = fill(frame, views, hex_size)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(COLUMNS)
        w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r[0]] = counts.get(r[0], 0) + 1
    return counts


def cli(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--outlines", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--hex-size", type=float, default=HEX_SIZE)
    args = ap.parse_args(argv)
    src = args.outlines
    if src is None:
        if not DEFAULT_OUTLINES.exists():
            print(f"{DEFAULT_OUTLINES.relative_to(REPO_ROOT)} does not exist yet; nothing written")
            return 0
        src = DEFAULT_OUTLINES
    hex_size = int(args.hex_size) if float(args.hex_size).is_integer() else args.hex_size
    counts = main(src, args.out, hex_size)
    for view, n in counts.items():
        print(f"{view}: {n} hexes")
    return 0


if __name__ == "__main__":
    sys.exit(cli())
