"""Draw dim_body_hex.csv as an SVG for visual review, one panel per view, side by side.

    python tools/render_body.py HEX_CSV OUT.svg [--outlines OUTLINES_JSON] [--png OUT.png]
        [--views front,back] [--px 6] [--color-by group|muscle] [--hex-size 10]

Hexes are colored by muscle group (dim_muscle_group.color, or a stand-in palette while that
column is empty); body parts are gray; hexes with is_outline true get a dark edge. With
--color-by muscle each muscle gets its own color, so neighbors in one group differ. With
--outlines the raw region polygons are drawn on top, each labeled with its region id, so a
drawer can see which polygon is which; --hex-size must then match the size the CSV was built
with. Without --outlines the middle column is read from the center hexes of the CSV, and the
script stops if it has none. --png also converts the SVG with rsvg-convert, when it is
installed. The output is for looking at and is never committed.
"""
import argparse
import csv
import importlib.util
import math
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

REPO_ROOT = Path(__file__).resolve().parent.parent
REFERENCE = REPO_ROOT / "data" / "reference"

_spec = importlib.util.spec_from_file_location("make_body_hex", Path(__file__).resolve().parent / "make_body_hex.py")
mbh = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mbh)

# Stand-in colors by muscle group display order, used only while dim_muscle_group.color is
# empty (Task 6 sets the real palette).
STAND_IN = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f", "#edc948", "#b07aa1",
            "#ff9da7", "#9c755f", "#1f77b4", "#8c564b", "#17becf", "#bcbd22"]
BODY_COLOR = "#d4d4d4"       # body filler
PART_COLOR = "#a9a9a9"       # head, hands, joints, spine
UNKNOWN_COLOR = "#ff00ff"    # a muscle_id missing from dim_muscle
OUTLINE_STROKE = "#333333"
REGION_STROKES = ["#000000", "#d62728", "#1f3fbf", "#007a3d", "#8a2be2", "#b8860b"]
MARGIN = 3  # columns of space around each panel


def group_colors():
    groups = list(csv.DictReader((REFERENCE / "dim_muscle_group.csv").open(encoding="utf-8", newline="")))
    by_group = {}
    for g in groups:
        order = int(g["display_order"])
        by_group[g["muscle_group_id"]] = (g.get("color") or STAND_IN[(order - 1) % len(STAND_IN)]).lower()
    muscles = csv.DictReader((REFERENCE / "dim_muscle.csv").open(encoding="utf-8", newline=""))
    return {m["muscle_id"]: by_group.get(m["muscle_group_id"], UNKNOWN_COLOR) for m in muscles}


def muscle_colors():
    """One stand-in color per muscle, cycling through the palette in dim_muscle order."""
    muscles = csv.DictReader((REFERENCE / "dim_muscle.csv").open(encoding="utf-8", newline=""))
    return {m["muscle_id"]: STAND_IN[i % len(STAND_IN)] for i, m in enumerate(muscles)}


def hex_points(cx, cy, px):
    """Pointy-top hexagon whose width is one column (px pixels)."""
    r = px / math.sqrt(3)
    return " ".join(f"{cx + r * math.cos(math.radians(a)):.2f},{cy + r * math.sin(math.radians(a)):.2f}"
                    for a in (30, 90, 150, 210, 270, 330))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 usage="python tools/render_body.py HEX_CSV OUT.svg [options]")
    ap.add_argument("hex_csv", type=Path)
    ap.add_argument("out", type=Path, help="SVG file to write")
    ap.add_argument("--outlines", type=Path, help="outline JSON to draw on top, with region ids")
    ap.add_argument("--png", type=Path, help="also write a PNG with rsvg-convert")
    ap.add_argument("--views", help="comma-separated views to draw (default: all in the file)")
    ap.add_argument("--px", type=float, default=6.0, help="pixels per column (default 6)")
    ap.add_argument("--color-by", choices=["group", "muscle"], default="group",
                    help="muscle: a separate color per muscle, to tell neighbors in one group apart")
    ap.add_argument("--hex-size", type=float, default=mbh.HEX_SIZE,
                    help="frame units per column the CSV was built with (for --outlines)")
    args = ap.parse_args(argv)

    rows = list(csv.DictReader(args.hex_csv.open(encoding="utf-8", newline="")))
    views = [v for v in mbh.VIEWS if any(r["view"] == v for r in rows)]
    if args.views:
        views = [v for v in args.views.split(",") if v in views]
    outline_views = {}
    if args.outlines:
        frame, outline_views = mbh.load_outlines(args.outlines)
        middle, n_rows = mbh.grid_shape(frame, args.hex_size)
    else:
        centers = [int(r["col"]) for r in rows if r["side"] == "center"]
        if not centers:
            raise SystemExit(f"{args.hex_csv}: no center hexes to find the middle column from; "
                             "pass --outlines with the outline file the CSV was built from")
        middle = centers[0]
        n_rows = max(int(r["row"]) for r in rows) + 1
    colors = group_colors() if args.color_by == "group" else muscle_colors()

    px = args.px
    label = min(max(1.6 * px, 8), 14)
    panel_w = (2 * middle + 2 + 2 * MARGIN) * px
    panel_h = (n_rows * mbh.ROW_STEP + 2 * MARGIN + 2) * px
    width, height = panel_w * max(len(views), 1), panel_h
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
           f'viewBox="0 0 {width:.2f} {height:.2f}" font-family="sans-serif">',
           f'<rect width="{width:.2f}" height="{height:.2f}" fill="#ffffff"/>']
    for i, view in enumerate(views):
        ox, oy = i * panel_w + MARGIN * px, (MARGIN + 2) * px
        out.append(f'<g id="{view}">')
        out.append(f'<text x="{ox:.2f}" y="{(MARGIN + 0.5) * px:.2f}" font-size="{min(max(2 * px, 12), 28):.1f}">{view}</text>')
        for r in rows:
            if r["view"] != view:
                continue
            col, row = int(r["col"]), int(r["row"])
            cx, cy = ox + (col + 0.5 * (row % 2)) * px, oy + row * mbh.ROW_STEP * px
            if r["muscle_id"]:
                fill = colors.get(r["muscle_id"], UNKNOWN_COLOR)
            else:
                fill = BODY_COLOR if r["body_part"] == "body" else PART_COLOR
            stroke = (f' stroke="{OUTLINE_STROKE}" stroke-width="{min(px * 0.12, 1.2):.2f}"'
                      if r["is_outline"] == "true" else "")
            out.append(f'<polygon data-hex="{r["hex_id"]}" points="{hex_points(cx, cy, px)}" '
                       f'fill="{fill}"{stroke}/>')
        behind = view in mbh.SEEN_FROM_BEHIND
        for j, region in enumerate(sorted(outline_views.get(view, []), key=lambda g: g["z"])):
            color = REGION_STROKES[j % len(REGION_STROKES)]
            for sign in (1, -1):  # drawn half, then its mirror
                side = sign if behind else -sign
                for ring in region["polygons"]:
                    pts = " ".join(f"{ox + (middle + side * x / args.hex_size) * px:.2f},"
                                   f"{oy + y / args.hex_size * px:.2f}" for x, y in ring)
                    out.append(f'<polygon data-region="{escape(view + "/" + region["id"])}" '
                               f'points="{pts}" fill="none" stroke="{color}" '
                               f'stroke-width="{min(px * 0.25, 2.5):.2f}" stroke-opacity="0.85"/>')
            ring = region["polygons"][0]
            side = 1 if behind else -1
            lx = ox + (middle + side * sum(p[0] for p in ring) / len(ring) / args.hex_size) * px
            ly = oy + sum(p[1] for p in ring) / len(ring) / args.hex_size * px
            out.append(f'<text x="{lx:.2f}" y="{ly:.2f}" font-size="{label:.1f}" fill="{color}" '
                       f'text-anchor="middle" stroke="#ffffff" stroke-width="{label * 0.2:.2f}" '
                       f'paint-order="stroke">{escape(region["id"])}</text>')
        out.append("</g>")
    out.append("</svg>")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(out) + "\n", encoding="utf-8")
    if args.png:
        if not shutil.which("rsvg-convert"):
            print("rsvg-convert is not installed; wrote the SVG only", file=sys.stderr)
            return 1
        subprocess.run(["rsvg-convert", "-o", str(args.png), str(args.out)], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
