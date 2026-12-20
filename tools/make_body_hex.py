"""Fill the hex body grid from the muscle outlines.

    python tools/make_body_hex.py
        reads data/reference/sources/body_outlines.json and writes data/reference/dim_body_hex.csv
    python tools/make_body_hex.py --outlines PATH --out PATH [--hex-size N]

The outline format, the grid and the rules a drawer needs are in tools/body/outline_format.md.
In short: each view is a list of regions drawn on the person's right half (x 0 at the midline,
y 0 at the top of the head); a region with "smooth": n has its corners cut n times first; a
hex takes the owner of the highest-z region that covers its center; the drawn half is mirrored
to make the left half; depth says how far inside its muscle or body part a hex lies.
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
COLUMNS = ["view", "hex_id", "col", "row", "side", "muscle_id", "body_part", "is_outline", "depth"]
# The most corner-cutting passes a region may ask for. Each pass doubles the points of a ring,
# and after four the curve moves by less than a hex.
MAX_SMOOTH = 4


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
            if not (isinstance(p, list) and len(p) == 2
                    and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in p)):
                _fail(where, f"a point must be [x, y], got {p!r}")
            if not all(math.isfinite(v) for v in p):
                _fail(where, f"a point must have finite coordinates, got {p!r}")
            if not (0 <= p[0] <= width and 0 <= p[1] <= height):
                _fail(where, f"point {p} lies outside the frame {width} x {height}")
    smooth = region.get("smooth", 0)
    if not isinstance(smooth, int) or isinstance(smooth, bool) or not 0 <= smooth <= MAX_SMOOTH:
        _fail(where, f"smooth must be an integer from 0 to {MAX_SMOOTH}, got {smooth!r}")


def smooth_ring(ring, passes):
    """The ring as a list of (x, y) after the given number of Chaikin corner-cutting passes.
    One pass replaces every corner by two points, a quarter of the way along each of its two
    edges, so the ring keeps its straight stretches and loses its sharp corners.

    The ring is one half of a mirrored shape, so the midline (x 0) is not a border. An edge that
    runs along the midline is kept, and where the outline meets the midline it is cut as the
    whole shape would be: the cut runs level to the midline instead of leaving a notch there."""
    ring = [tuple(p) for p in ring]
    for _ in range(passes):
        n, out = len(ring), []
        for i in range(n):
            p, q = ring[i], ring[(i + 1) % n]
            p_mid, q_mid = p[0] == 0, q[0] == 0
            if p_mid and q_mid:
                continue  # an edge on the midline; its ends are added by the edges next to it
            a = (0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1])
            b = (0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1])
            if p_mid and ring[i - 1][0] == 0:
                out.append((0, a[1]))
            out += [a, b]
            if q_mid and ring[(i + 2) % n][0] == 0:
                out.append((0, b[1]))
        if len(out) < 3:
            break  # every point is on the midline; nothing to cut
        ring = out
    return ring


def load_outlines(path):
    """Read and check an outline file. Returns (frame, {view: [region, ...]}) where each view's
    list holds its base view's regions first (marked "inherited": True), then its own, in file
    order. The polygons of a region with "smooth" come back smoothed, as tuples, so the fill, the
    checks and the preview all use the same shape. Each view must hold at least one region with
    body_part "body"."""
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
    views = {view: [dict(r, polygons=[smooth_ring(ring, r.get("smooth", 0)) for ring in r["polygons"]])
                    if r.get("smooth", 0) else r for r in regions]
             for view, regions in views.items()}
    resolved = {}
    for view in VIEWS:
        if view not in views and view not in bases:
            continue
        base = bases.get(view)
        if base is not None and (base not in views or base in bases):
            _fail("base_views", f"{view} uses {base!r}, which must be a drawn view without a base of its own")
        regions = ([dict(r, inherited=True) for r in views[base]] if base else []) + \
            [dict(r, inherited=False) for r in views.get(view, [])]
        if not any(r["body_part"] == "body" for r in regions):
            _fail(view, 'no region with body_part "body"; start the view with a silhouette')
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


def covering(x, y, prepared):
    """Every region that covers the point, the winner (highest z, then listed later) first."""
    out = []
    for region, rings in prepared:
        if any(x0 <= x <= x1 and y0 <= y <= y1 and point_in_ring(x, y, ring)
               for x0, x1, y0, y1, ring in rings):
            out.append(region)
    return out


def neighbors(col, row):
    """The six neighbors in an offset-row grid where odd rows are shifted half a hex right."""
    if row % 2 == 0:
        return [(col - 1, row), (col + 1, row), (col - 1, row - 1), (col, row - 1),
                (col - 1, row + 1), (col, row + 1)]
    return [(col - 1, row), (col + 1, row), (col, row - 1), (col + 1, row - 1),
            (col, row + 1), (col + 1, row + 1)]


def depths(cells):
    """{(col, row): "0.00" to "1.00"} for cells {(col, row): owner}. A hex next to another owner
    or to the outside is 1 step deep, a hex next to that one 2, and so on. The steps are divided
    by the most steps in the same connected piece of that owner, so the middle of every piece is
    1.00 and a piece one ring thick is 1.00 all over. The midline is not a border: a piece that
    crosses it is one piece, and its two halves get the same values."""
    steps = {}
    ring = [c for c in cells if any(cells.get(n) != cells[c] for n in neighbors(*c))]
    step = 0
    while ring:
        step += 1
        for c in ring:
            steps[c] = step
        ring = sorted({n for c in ring for n in neighbors(*c) if n in cells and n not in steps})
    out, seen = {}, set()
    for start in cells:
        if start in seen:
            continue
        seen.add(start)
        piece, todo = [start], [start]
        while todo:
            c = todo.pop()
            for n in neighbors(*c):
                if n not in seen and cells.get(n) == cells[start]:
                    seen.add(n)
                    piece.append(n)
                    todo.append(n)
        most = max(steps[c] for c in piece)
        for c in piece:
            hundredths = (200 * steps[c] + most) // (2 * most)  # whole-number rounding, half up
            out[c] = f"{hundredths // 100}.{hundredths % 100:02d}"
    return out


# ---- the fill -------------------------------------------------------------------

def _owner(region):
    return (region["muscle_id"] or "", region["body_part"] or "")


def fill(frame, views, hex_size):
    """All filled hexes as CSV rows (lists), views in VIEWS order, then row, then column, and
    the hex count of each region by side. Raises one ValueError that lists every drawing slip:
    two owners overlapping at one z, a hex outside the view's body regions, a region of the
    view's own with no hexes."""
    middle, rows = grid_shape(frame, hex_size)
    out, region_counts, problems = [], {}, []
    for view in VIEWS:
        if view not in views:
            continue
        regions = views[view]
        index = {id(r): i for i, r in enumerate(regions)}
        prepared = _prepared(regions)
        counts = {r["id"]: {"right": 0, "center": 0, "left": 0} for r in regions}
        overlaps, outside = {}, {}
        cells = {}  # (col, row) -> (side, muscle_id, body_part)
        for row, k, x, y in half_positions(middle, rows, hex_size):
            hits = covering(max(x, MIDLINE_NUDGE), y, prepared)
            if not hits:
                continue
            region = hits[0]
            drawn, mirrored = columns_for(view, row, k, middle)
            example = f"{view}-{drawn:03d}-{row:04d}"
            for a in hits:
                for b in hits:
                    if (index[id(a)] < index[id(b)] and a["z"] == b["z"] and _owner(a) != _owner(b)
                            and not (a["inherited"] and b["inherited"])):  # the base view reports those
                        overlaps.setdefault((a["z"], index[id(a)], index[id(b)]), (a["id"], b["id"], example))
            if (region["body_part"] != "body" and not region["inherited"]
                    and not any(h["body_part"] == "body" for h in hits)):
                outside.setdefault(index[id(region)], (region["id"], example))
            owner = _owner(region)
            if row % 2 == 0 and k == 0:
                cells[(drawn, row)] = ("center",) + owner
                counts[region["id"]]["center"] += 1
            else:
                cells[(drawn, row)] = ("right",) + owner
                cells[(mirrored, row)] = ("left",) + owner
                counts[region["id"]]["right"] += 1
                counts[region["id"]]["left"] += 1
        for (z, _, _), (a, b, example) in sorted(overlaps.items()):
            problems.append(f"{view} z {z}: {a} and {b} overlap with different owners (first at {example}); "
                            "give one of them another z")
        for _, (rid, example) in sorted(outside.items()):
            problems.append(f"{view}: {rid} has hexes outside the body regions (first at {example})")
        for r in regions:
            if not r["inherited"] and not any(counts[r["id"]].values()):
                problems.append(f"{view}: {r['id']} has no hexes (too small, or hidden under a higher z)")
        region_counts[view] = counts
        depth = depths({c: v[1:] for c, v in cells.items()})
        for (col, row) in sorted(cells, key=lambda c: (c[1], c[0])):
            side, muscle_id, body_part = cells[(col, row)]
            mine = (muscle_id, body_part)
            edge = any(cells.get(n, (None, None, None))[1:] != mine for n in neighbors(col, row))
            out.append([view, f"{view}-{col:03d}-{row:04d}", col, row, side, muscle_id, body_part,
                        "true" if edge else "false", depth[(col, row)]])
    if problems:
        raise ValueError("the outlines have drawing slips:\n" + "\n".join(problems))
    return out, region_counts


def main(outlines_path, out_path, hex_size=HEX_SIZE):
    """Write the hex CSV. Returns {"views": {view: hexes}, "regions": {view: {region id:
    {"right": n, "center": n, "left": n}}}}."""
    if not (isinstance(hex_size, (int, float)) and math.isfinite(hex_size) and hex_size > 0):
        raise ValueError(f"hex_size must be a positive number, got {hex_size!r}")
    frame, views = load_outlines(outlines_path)
    rows, region_counts = fill(frame, views, hex_size)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(COLUMNS)
        w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r[0]] = counts.get(r[0], 0) + 1
    return {"views": counts, "regions": region_counts}


def cli(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--outlines", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--hex-size", type=float, default=HEX_SIZE)
    args = ap.parse_args(argv)
    src = args.outlines if args.outlines is not None else DEFAULT_OUTLINES
    hex_size = int(args.hex_size) if float(args.hex_size).is_integer() else args.hex_size
    stats = main(src, args.out, hex_size)
    _, views = load_outlines(src)
    for view, n in stats["views"].items():
        print(f"{view}: {n} hexes")
        for r in views[view]:
            c = stats["regions"][view][r["id"]]
            owner = r["muscle_id"] or r["body_part"]
            mark = "  (from base view)" if r["inherited"] else ""
            print(f"  {view}  {r['id']}  {owner}  right {c['right']}  center {c['center']}  "
                  f"left {c['left']}{mark}")
    return 0


if __name__ == "__main__":
    sys.exit(cli())
