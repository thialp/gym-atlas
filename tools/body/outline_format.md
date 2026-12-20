# Body outline format

The hex body map starts from hand-drawn outlines in data/reference/sources/body_outlines.json. Each muscle and each non-muscle body part is a region made of one or more polygons. The script tools/make_body_hex.py fills a hex grid from those polygons and writes data/reference/dim_body_hex.csv, the table that Tableau and the artifact draw. The outlines are our own drawing, from Gray's Anatomy 1918 and general anatomy knowledge.

## File layout

```json
{
  "frame": {"width": 500, "height": 2000},
  "base_views": {"deep_front": "front", "deep_back": "back"},
  "views": {
    "front": [
      {"id": "silhouette", "muscle_id": null, "body_part": "body", "z": 0,
       "polygons": [[[0, 0], [120, 0], [140, 1000], [0, 1000]]]},
      {"id": "rectus_abdominis", "muscle_id": "mus_rectus_abdominis", "body_part": null, "z": 10,
       "polygons": [[[0, 620], [70, 620], [75, 980], [0, 980]]]}
    ]
  }
}
```

- frame is the drawing area for one half of the body, in frame units. The real file uses 500 by 2000.
- views holds up to four views: front, back, deep_front and deep_back. Each view is a list of regions. Leave out a view that has no regions yet; the script rejects an empty list.
- A region has an id (unique within its view, used only for labels and error messages), exactly one of muscle_id or body_part, an integer z, and polygons.
- muscle_id is a dim_muscle id such as mus_vastus_lateralis. Draw leaf muscles only: a muscle that has parts in dim_muscle is drawn as its parts.
- smooth is optional: `"smooth": 2` cuts the corners of every ring of the region twice before the grid is filled. It is a whole number from 0 to 4, and 0 (the default) keeps the polygon as drawn. See "Curved borders" below.
- polygons is a list of rings. A ring is a list of [x, y] points, at least three, and it closes by itself (do not repeat the first point). Every point lies inside the frame.
- base_views is optional. A view listed there starts with every region of its base view, then adds its own. This lets a deep view keep the surface muscles where no deep muscle is drawn, and the surface regions are written once. A base view cannot have a base of its own. Region ids must stay unique across the two lists, so a deep view gives its own regions new ids, for example "deep_vastus_intermedius".

## How a hex gets its owner

- The grid has offset rows: odd rows are shifted half a hex to the right, and hexes are pointy-top. A hex at column col and row row sits at x = col + 0.5 * (row % 2), y = -row * 0.866 in Tableau.
- The default hex size is 10 frame units per column (HEX_SIZE in make_body_hex.py). Rows are 0.866 columns apart, so with the 500 by 2000 frame each view has 103 columns and 231 rows. A full-body silhouette that covers 25 to 45 percent of the full 1000 by 2000 frame fills about 5,800 to 10,400 hexes, inside the bound of 3,000 to 15,000 per view.
- Each hex is tested at its center. Among the regions whose polygons cover the center, the one with the highest z owns the hex.
- An overlap of two regions with different owners at the same z is an error, even under a higher region; give one of them another z. Two regions of the same owner may overlap at the same z.
- Every view needs at least one region with body_part "body" (its own or from its base view). A muscle or body part with a hex center outside every body region is an error.
- A region of the view's own that ends up with no hexes is an error: it is too small to hold a hex center, or a higher region hides it. A region from a base view may be hidden in the deep view.
- When any of these checks fails, the script writes nothing and lists every slip it found, each with the first hex where it shows. A slip in a base view is listed once, under that view.
- A polygon covers a point by the even-odd rule: a ray from the point to the right crosses the ring an odd number of times. A region covers a point when any one of its rings does. Holes are not supported; draw the inner shape as its own region with a higher z.
- A hex center on the midline is tested 0.000001 frame units to the right of x 0, so a region drawn up to x 0 covers the middle column.
- Hexes that no region covers are outside the body and are not written.
- is_outline is true when one of the six neighbors of a hex has another owner or is outside the body.
- depth says how far inside its owner a hex lies, so a map can draw each muscle lighter in its middle and darker at its edge. The script counts the hex steps from a hex to the nearest hex with another owner or outside the body: 1 for an outline hex, 2 for the next ring in. It divides that count by the highest count in the same connected piece of the owner and rounds to two decimals. The middle of every piece is 1.00, and a piece that is one ring thick is 1.00 all over. Body parts get a depth as well. The midline is not a border, so a muscle that crosses it is one piece and its two halves match.

## Curved borders

- A region with "smooth" is rounded by corner cutting (Chaikin's method). One pass replaces each corner by two points, a quarter of the way along each of its two edges. The straight stretches stay and the corners turn into short bevels; more passes make the bevels finer. Two passes are enough at the default hex size, and the script accepts up to four.
- Smoothing only cuts inside the drawn polygon, so a smoothed shape is a little smaller than its points. Draw the corners slightly outside where the curve should run.
- Smoothing runs first. Every check above (the same z overlap, a hex outside the body, a region with no hexes) and the hex counts use the smoothed shape.
- Neighbors that share a border should use the same points and the same smooth value along it. The cut points of an edge depend only on its two ends, so the two borders stay on top of each other and no gap opens. Where the shared stretch ends, the two corners are cut apart and a small gap can open; let one of the two shapes run under the other there, or leave the gap to the silhouette.
- z still settles overlaps: where two smoothed shapes cover the same hex, the higher z keeps it.
- The midline is not a corner. An edge drawn along x 0 stays on x 0, and where the outline meets the midline the cut runs level to the midline. A region drawn up to x 0 keeps the middle column.
- The preview draws the smoothed polygons, so the overlay shows the shape that was filled.
- The rings of the deep regions are not drawn by hand. tools/body/make_deep_rings.py builds them from the smoothed borders of the surface regions, so a deep muscle ends on the same line as the surface muscle beside it. After a change to a front or back region, run `python tools/body/make_deep_rings.py`; it rewrites the deep_front and deep_back views in body_outlines.json.

## Mirroring and sides

- Draw the person's right half only. x runs from 0 at the midline to the frame width at the outer edge; y runs from 0 at the top of the head to the frame height at the sole.
- The script copies every hex of the drawn half to the other side, so the left and right counts of each region are equal.
- side is right for the drawn half, left for the copy, and center for the middle column. Only even rows have a hex on the middle column; odd rows have no hex on the midline, only a pair of hexes half a column either side of it. A shape that ends closer to the midline than half a hex (x below 5 at the default size) therefore shows only in the even rows.
- In front and deep_front the person's right is on the viewer's left (the low columns). In back and deep_back the person's right is on the viewer's right (the high columns). The outline is drawn the same way in every view, with x 0 at the midline.

## How to draw a region

1. Start each view with a silhouette: one region with body_part "body" at z 0 that covers the whole half body. No hex inside it is left without an owner.
2. Add the body parts at z 1 or higher. The allowed body_part names are `head`, `neck`, `hand`, `foot`, `knee`, `elbow`, `wrist`, `ankle`, `spine` and `body`.
3. Add each muscle as a region with its muscle_id, at a z above the silhouette. A muscle that lies over another one in the view gets the higher z. Shapes may overlap; the higher z keeps the shared hexes. Two shapes with different owners that overlap need different z values.
4. In a deep view, list the matching surface view in base_views and add the deep muscles with a z above every surface region.
5. Keep each shape at least two or three hexes wide (20 to 30 frame units at the default size), or it reads as noise on the map.
6. A region may use several rings, for example a muscle that shows in two separate places.

## Build and render

```
python tools/make_body_hex.py
python tools/render_body.py data/reference/dim_body_hex.csv /tmp/body.svg --outlines data/reference/sources/body_outlines.json --png /tmp/body.png
```

The first command writes data/reference/dim_body_hex.csv and prints the hex count per view and per region (right, center and left), so a drawer can check each shape against the minimum size. The second writes an SVG with one panel per view, hexes colored by muscle group, and the region polygons drawn on top with their region ids. Without --outlines it draws the hexes only. --png converts the SVG with rsvg-convert, and --views front,back limits the panels. With --png the hexes are shaded by depth: the middle of a muscle keeps its color and the edge is up to 35 percent darker, and body parts are shaded lightly. --no-shade turns the shading off, and --shade turns it on for an SVG written without --png. Previews are for review and are never committed.
