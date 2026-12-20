"""tools/make_body_hex.py (outline polygons to hex grid) and tools/render_body.py (SVG preview),
on the tiny fixture in tests/fixtures/body and on small outline files written by the tests.

Hand-computed grid for the tiny fixture (frame 30 x 40, hex size 10):
the middle column is C = ceil(30 / 10) + 1 = 4, rows are 8.66 frame units apart, so the
silhouette (y 2 to 30) holds rows 1, 2 and 3. Even row 2 has hex centers at frame x 0 (the
middle column), 10 and 20; odd rows 1 and 3 have centers at x 5 and 15. In the front view the
drawn half (the person's right) is on the low columns, the mirror on the high columns.
"""
import csv
import importlib.util
import io
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter

import pytest

from gym_atlas.build import REPO_ROOT

TINY = REPO_ROOT / "tests" / "fixtures" / "body" / "tiny_outlines.json"
COLUMNS = ["view", "hex_id", "col", "row", "side", "muscle_id", "body_part", "is_outline"]
ABS, OBL = "mus_rectus_abdominis", "mus_external_oblique"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def mk():
    return _load("make_body_hex")


@pytest.fixture(scope="module")
def render():
    return _load("render_body")


def _rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _owner(r):
    return r["muscle_id"] or r["body_part"]


def _fill(mk, tmp_path, outlines, hex_size=10, name="hex.csv"):
    src = tmp_path / ("outlines_" + name + ".json")
    src.write_text(json.dumps(outlines), encoding="utf-8")
    out = tmp_path / name
    mk.main(src, out, hex_size)
    return _rows(out)


def _rect(x0, y0, x1, y1):
    return [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]]]


def _region(rid, z, polygons, muscle_id=None, body_part=None):
    return {"id": rid, "muscle_id": muscle_id, "body_part": body_part, "z": z, "polygons": polygons}


@pytest.fixture
def tiny(mk, tmp_path):
    out = tmp_path / "tiny.csv"
    mk.main(TINY, out, 10)
    return out


def test_default_hex_size_is_ten_frame_units(mk):
    assert mk.HEX_SIZE == 10


def test_columns_and_hex_id(tiny):
    rows = _rows(tiny)
    assert list(rows[0].keys()) == COLUMNS
    for r in rows:
        assert r["hex_id"] == f"{r['view']}-{int(r['col']):03d}-{int(r['row']):04d}"
        assert r["is_outline"] in ("true", "false")
    assert len({r["hex_id"] for r in rows}) == len(rows)


def test_tiny_counts_match_hand_computed_values(tiny):
    counts = Counter((_owner(r), r["side"]) for r in _rows(tiny))
    assert counts == {
        (ABS, "right"): 1, (ABS, "left"): 1, (ABS, "center"): 1,
        (OBL, "right"): 3, (OBL, "left"): 3,
        ("body", "right"): 2, ("body", "left"): 2,
    }


def test_tiny_cells_by_column_and_row(tiny):
    cells = {(int(r["col"]), int(r["row"])): (r["side"], _owner(r)) for r in _rows(tiny)}
    assert cells == {
        (3, 1): ("right", ABS), (4, 1): ("left", ABS),      # odd row, x 5
        (2, 1): ("right", "body"), (5, 1): ("left", "body"),  # odd row, x 15
        (4, 2): ("center", ABS),                             # even row, x 0
        (3, 2): ("right", OBL), (5, 2): ("left", OBL),       # x 10: oblique (z 2) over abs (z 1)
        (2, 2): ("right", OBL), (6, 2): ("left", OBL),       # x 20
        (3, 3): ("right", "body"), (4, 3): ("left", "body"),  # odd row, x 5: below abs, left of oblique
        (2, 3): ("right", OBL), (5, 3): ("left", OBL),       # odd row, x 15
    }


def test_mirrored_counts_are_equal(tiny):
    rows = _rows(tiny)
    for owner in {_owner(r) for r in rows}:
        right = sum(1 for r in rows if _owner(r) == owner and r["side"] == "right")
        left = sum(1 for r in rows if _owner(r) == owner and r["side"] == "left")
        assert right == left, owner


def test_center_column_hexes_have_side_center(tiny):
    for r in _rows(tiny):
        on_middle = int(r["col"]) == 4 and int(r["row"]) % 2 == 0
        assert (r["side"] == "center") == on_middle, r["hex_id"]


def test_higher_z_wins_whatever_the_order(mk, tmp_path):
    """Swap the z values of the tiny fixture: the abs now win the x 10 hex on row 2."""
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["front"][1]["z"], data["views"]["front"][2]["z"] = 2, 1
    cells = {(int(r["col"]), int(r["row"])): _owner(r) for r in _fill(mk, tmp_path, data)}
    assert cells[(3, 2)] == ABS and cells[(5, 2)] == ABS
    assert cells[(2, 2)] == OBL


def test_equal_z_overlap_of_two_owners_is_an_error(mk, tmp_path):
    """abs and oblique both at z 2 share the x 10 hex on row 2: one error names the pair."""
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["front"][1]["z"] = 2
    with pytest.raises(ValueError, match=r"front z 2: abs and oblique overlap .*front-003-0002") as e:
        _fill(mk, tmp_path, data)
    assert str(e.value).count("abs and oblique") == 1  # one line per pair, not per hex


def test_equal_z_overlap_lists_every_pair_once(mk, tmp_path):
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["front"][1]["z"] = 2
    data["views"]["front"].append(_region("pec", 2, _rect(0, 2, 8, 12), muscle_id="mus_pectoralis_major_sternal"))
    with pytest.raises(ValueError) as e:
        _fill(mk, tmp_path, data)
    assert "abs and oblique" in str(e.value) and "abs and pec" in str(e.value)


def test_equal_z_overlap_of_one_owner_is_allowed(mk, tmp_path):
    """Two regions of one muscle may overlap at one z, for example two pieces of one shape."""
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["front"].append(_region("oblique_top", 2, _rect(8, 12, 22, 20), muscle_id=OBL))
    rows = _fill(mk, tmp_path, data)
    assert Counter(_owner(r) for r in rows)[OBL] == 6


def test_a_view_needs_a_body_region(mk, tmp_path):
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["front"] = data["views"]["front"][1:]
    with pytest.raises(ValueError, match="front: no region with body_part \"body\""):
        _fill(mk, tmp_path, data)


def test_a_hex_outside_the_body_regions_is_an_error(mk, tmp_path):
    """The oblique reaches x 25 on odd rows, past the silhouette edge at x 22."""
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["front"][2]["polygons"] = _rect(8, 12, 27, 30)
    with pytest.raises(ValueError, match=r"front: oblique has hexes outside the body .*front-001-0003"):
        _fill(mk, tmp_path, data)


def test_a_slip_in_a_base_view_is_listed_once(mk, tmp_path):
    """The deep view inherits the slip; only the view that draws the region reports it."""
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["front"][2]["polygons"] = _rect(8, 12, 27, 30)
    data["views"]["front"][1]["z"] = 2
    data["base_views"] = {"deep_front": "front"}
    data["views"]["deep_front"] = [
        _region("deep_transversus", 5, _rect(0, 2, 6, 30), muscle_id="mus_transversus_abdominis")]
    with pytest.raises(ValueError) as e:
        _fill(mk, tmp_path, data)
    assert str(e.value).count("oblique has hexes outside") == 1
    assert str(e.value).count("abs and oblique overlap") == 1
    assert "deep_front" not in str(e.value)


def test_a_base_view_body_counts_for_the_deep_view(mk, tmp_path):
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["base_views"] = {"deep_front": "front"}
    data["views"]["deep_front"] = [
        _region("deep_transversus", 5, _rect(0, 2, 6, 30), muscle_id="mus_transversus_abdominis")]
    assert _fill(mk, tmp_path, data)


def test_a_region_with_no_hexes_is_an_error(mk, tmp_path):
    """A small square between hex centers, and a region hidden under a higher z, both fail."""
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["front"].append(_region("speck", 3, _rect(1, 10, 3, 12), muscle_id="mus_pectineus"))
    data["views"]["front"].append(_region("hidden", 1, _rect(13, 24, 17, 28), muscle_id="mus_sartorius"))
    with pytest.raises(ValueError, match=r"front: speck has no hexes") as e:
        _fill(mk, tmp_path, data)
    assert "front: hidden has no hexes" in str(e.value)


def test_an_inherited_region_may_be_hidden_in_the_deep_view(mk, tmp_path):
    """The surface abs vanish under a deep muscle: they still have hexes in front, so no error."""
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["base_views"] = {"deep_front": "front"}
    data["views"]["deep_front"] = [
        _region("deep_transversus", 5, _rect(0, 2, 13, 21), muscle_id="mus_transversus_abdominis")]
    rows = _fill(mk, tmp_path, data)
    assert ABS not in {_owner(r) for r in rows if r["view"] == "deep_front"}


def test_main_returns_hex_counts_per_region_and_side(mk, tmp_path):
    out = tmp_path / "h.csv"
    stats = mk.main(TINY, out, 10)
    assert stats["views"] == {"front": 13}
    assert stats["regions"]["front"] == {
        "silhouette": {"right": 2, "center": 0, "left": 2},
        "abs": {"right": 1, "center": 1, "left": 1},
        "oblique": {"right": 3, "center": 0, "left": 3},
    }


def test_cli_prints_region_counts(tmp_path):
    res = subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "make_body_hex.py"),
                          "--outlines", str(TINY), "--out", str(tmp_path / "c.csv")],
                         check=True, capture_output=True, text=True)
    assert "front: 13 hexes" in res.stdout
    assert re.search(r"front\s+abs\s+mus_rectus_abdominis\s+right 1\s+center 1\s+left 1", res.stdout)
    assert re.search(r"front\s+silhouette\s+body\s+right 2\s+center 0\s+left 2", res.stdout)


def test_no_hex_inside_the_silhouette_is_empty(mk, tmp_path, tiny):
    """Each hex has exactly one owner, and the muscles leave no gap: every hex the silhouette
    covers on its own is in the filled grid."""
    rows = _rows(tiny)
    for r in rows:
        assert bool(r["muscle_id"]) != bool(r["body_part"]), r["hex_id"]
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["front"] = data["views"]["front"][:1]
    alone = _fill(mk, tmp_path, data)
    assert {r["hex_id"] for r in alone} == {r["hex_id"] for r in rows}
    assert {r["body_part"] for r in alone} == {"body"}


def test_is_outline_on_a_two_region_fixture(mk, tmp_path):
    """Frame 60 x 60, C = 7. Silhouette x 0-52, y 2-56 (rows 1 to 6); the pecs cover x 0-26."""
    data = {"frame": {"width": 60, "height": 60}, "views": {"front": [
        _region("silhouette", 0, _rect(0, 2, 52, 56), body_part="body"),
        _region("pec", 1, _rect(0, 2, 26, 56), muscle_id="mus_pectoralis_major_sternal"),
    ]}}
    rows = _fill(mk, tmp_path, data)
    c = 7

    def at(row, x):  # front view, drawn half: even rows col = C - x/10, odd rows col = C - 1 - (x - 5)/10
        col = c - x // 10 if row % 2 == 0 else c - 1 - (x - 5) // 10
        hit = [r for r in rows if int(r["row"]) == row and int(r["col"]) == col]
        assert len(hit) == 1, (row, x)
        return hit[0]

    assert at(3, 15)["is_outline"] == "false"   # every neighbor is pec
    assert at(4, 0)["is_outline"] == "false"    # middle column, pec on both sides
    assert at(4, 40)["is_outline"] == "false"   # every neighbor is body
    assert at(3, 25)["is_outline"] == "true"    # pec next to body at x 35
    assert at(4, 30)["is_outline"] == "true"    # body next to pec at x 20
    assert at(4, 50)["is_outline"] == "true"    # body next to the outside at x 60
    assert at(1, 15)["is_outline"] == "true"    # row 0 is outside the body
    assert at(6, 10)["is_outline"] == "true"    # row 7 is outside the frame
    assert (at(3, 15)["muscle_id"], at(4, 30)["body_part"]) == ("mus_pectoralis_major_sternal", "body")
    mirror = {(r["row"], r["side"], r["is_outline"]) for r in rows if r["side"] != "center"}
    for row, side, flag in mirror:
        other = "left" if side == "right" else "right"
        assert sum(1 for r in rows if (r["row"], r["side"], r["is_outline"]) == (row, side, flag)) == \
            sum(1 for r in rows if (r["row"], r["side"], r["is_outline"]) == (row, other, flag))


def test_back_view_puts_the_drawn_half_on_the_high_columns(mk, tmp_path):
    """Seen from behind, the person's right is on the viewer's right."""
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"] = {"back": data["views"]["front"]}
    cells = {(int(r["col"]), int(r["row"])): (r["side"], _owner(r)) for r in _fill(mk, tmp_path, data)}
    assert cells[(4, 2)] == ("center", ABS)
    assert cells[(5, 2)] == ("right", OBL) and cells[(3, 2)] == ("left", OBL)
    assert cells[(4, 1)] == ("right", ABS) and cells[(3, 1)] == ("left", ABS)


def test_views_share_one_grid_and_keep_file_order(mk, tmp_path):
    data = json.loads(TINY.read_text(encoding="utf-8"))
    front = data["views"]["front"]
    data["views"] = {"deep_back": front, "front": front, "back": front, "deep_front": front}
    rows = _fill(mk, tmp_path, data)
    assert list(dict.fromkeys(r["view"] for r in rows)) == ["front", "back", "deep_front", "deep_back"]
    per_view = Counter(r["view"] for r in rows)
    assert set(per_view.values()) == {13}


def test_base_views_copy_the_surface_regions_under_the_deep_ones(mk, tmp_path):
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["base_views"] = {"deep_front": "front"}
    data["views"]["deep_front"] = [
        _region("deep_transversus", 5, _rect(0, 2, 6, 30), muscle_id="mus_transversus_abdominis")]
    rows = _fill(mk, tmp_path, data)
    deep = {(int(r["col"]), int(r["row"])): _owner(r) for r in rows if r["view"] == "deep_front"}
    front = {(int(r["col"]), int(r["row"])): _owner(r) for r in rows if r["view"] == "front"}
    assert deep.keys() == front.keys()
    assert deep[(4, 2)] == "mus_transversus_abdominis"        # x 0
    assert deep[(3, 1)] == deep[(3, 3)] == "mus_transversus_abdominis"  # x 5
    assert deep[(3, 2)] == OBL and deep[(2, 1)] == "body"      # x 10 and x 15 keep the front owner


@pytest.mark.parametrize("bad, message", [
    ({"body_part": "tail"}, "body_part"),
    ({"muscle_id": "mus_rectus_abdominis", "body_part": "head"}, "exactly one"),
    ({"muscle_id": None, "body_part": None}, "exactly one"),
    ({"muscle_id": "rectus"}, "muscle_id"),
    ({"polygons": [[[0, 0], [31, 0], [31, 5]]]}, "outside the frame"),
    ({"polygons": [[[0, 0], [5, 0]]]}, "at least 3 points"),
    ({"z": 1.5}, "z"),
    ({"z": True}, "z"),
    ({"polygons": [[[0, 2], [float("nan"), 2], [12, 20]]]}, "finite"),
    ({"polygons": [[[0, 2], [float("inf"), 2], [12, 20]]]}, "finite"),
])
def test_bad_regions_are_rejected(mk, tmp_path, bad, message):
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["front"][1].update(bad)
    src = tmp_path / "bad.json"
    src.write_text(json.dumps(data), encoding="utf-8")  # json writes NaN and Infinity as Python reads them
    with pytest.raises(ValueError, match=message):
        mk.main(src, tmp_path / "bad.csv", 10)


def test_unknown_view_and_duplicate_id_are_rejected(mk, tmp_path):
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["side"] = data["views"]["front"]
    with pytest.raises(ValueError, match="view"):
        _fill(mk, tmp_path, data)
    data = json.loads(TINY.read_text(encoding="utf-8"))
    data["views"]["front"][2]["id"] = "abs"
    with pytest.raises(ValueError, match="duplicate"):
        _fill(mk, tmp_path, data)


def test_csv_is_byte_for_byte_reproducible(mk, tmp_path, tiny):
    again = tmp_path / "again.csv"
    mk.main(TINY, again, 10)
    assert again.read_bytes() == tiny.read_bytes()
    cli = tmp_path / "cli.csv"
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "make_body_hex.py"),
                    "--outlines", str(TINY), "--out", str(cli), "--hex-size", "10"], check=True)
    assert cli.read_bytes() == tiny.read_bytes()
    assert tiny.read_bytes().count(b"\r\n") == 14  # header and 13 hexes


def test_committed_hex_csv_matches_the_outlines(mk, tmp_path):
    """Once data/reference/sources/body_outlines.json exists, dim_body_hex.csv is its output."""
    src = REPO_ROOT / "data" / "reference" / "sources" / "body_outlines.json"
    committed = REPO_ROOT / "data" / "reference" / "dim_body_hex.csv"
    if not src.exists():
        assert not committed.exists()
        pytest.skip("no outlines drawn yet")
    out = tmp_path / "dim_body_hex.csv"
    mk.main(src, out, mk.HEX_SIZE)
    assert out.read_bytes() == committed.read_bytes()


# ---- render_body.py ----------------------------------------------------------

def _svg(render, csv_path, tmp_path, *extra):
    out = tmp_path / "body.svg"
    render.main([str(csv_path), str(out), *extra])
    return ET.parse(out).getroot(), out


NS = "{http://www.w3.org/2000/svg}"


def test_render_draws_one_hexagon_per_hex(render, tiny, tmp_path):
    root, _ = _svg(render, tiny, tmp_path)
    hexes = [p for p in root.iter(NS + "polygon") if p.get("data-hex")]
    assert sorted(p.get("data-hex") for p in hexes) == sorted(r["hex_id"] for r in _rows(tiny))
    for p in hexes:
        assert len(p.get("points").split()) == 6
    titles = [t.text for t in root.iter(NS + "text")]
    assert "front" in titles


def test_render_colors_hexes_by_muscle_group(render, tiny, tmp_path):
    root, _ = _svg(render, tiny, tmp_path)
    fill = {p.get("data-hex"): p.get("fill") for p in root.iter(NS + "polygon") if p.get("data-hex")}
    rows = {r["hex_id"]: r for r in _rows(tiny)}
    by_owner = {}
    for hid, color in fill.items():
        by_owner.setdefault(_owner(rows[hid]), set()).add(color)
    assert all(len(c) == 1 for c in by_owner.values())  # one color per owner
    assert by_owner[ABS] == by_owner[OBL]               # both in the core group
    assert by_owner["body"] != by_owner[ABS]
    assert all(re.fullmatch(r"#[0-9a-f]{6}", c.pop()) for c in by_owner.values())


def test_render_outline_overlay_labels_each_region(render, tiny, tmp_path):
    root, _ = _svg(render, tiny, tmp_path, "--outlines", str(TINY))
    regions = [p for p in root.iter(NS + "polygon") if p.get("data-region")]
    # each region polygon is drawn twice, once on the drawn half and once mirrored
    assert Counter(p.get("data-region") for p in regions) == {"front/silhouette": 2, "front/abs": 2,
                                                              "front/oblique": 2}
    labels = {t.text for t in root.iter(NS + "text")}
    assert {"silhouette", "abs", "oblique"} <= labels


def test_render_refuses_to_guess_the_middle_column(render, tmp_path):
    """Without a middle-column hex or an outline file the panel cannot be placed."""
    src = tmp_path / "odd.csv"
    src.write_text("view,hex_id,col,row,side,muscle_id,body_part,is_outline\r\n"
                   "front,front-003-0001,3,1,right,,body,true\r\n"
                   "front,front-004-0001,4,1,left,,body,true\r\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="middle column"):
        render.main([str(src), str(tmp_path / "odd.svg")])


def test_render_command_line_writes_svg(tiny, tmp_path):
    out = tmp_path / "cli.svg"
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "render_body.py"), str(tiny), str(out),
                    "--outlines", str(TINY)], check=True)
    assert out.read_text(encoding="utf-8").startswith("<?xml")


# ---- outline_format.md ---------------------------------------------------------

def test_outline_format_doc_follows_the_writing_rules(mk):
    text = (REPO_ROOT / "tools" / "body" / "outline_format.md").read_text(encoding="utf-8")
    prose = re.sub(r"```.*?```", "", text, flags=re.S)
    assert "**" not in prose
    assert not re.search("[\u2018\u2019\u201c\u201d]", text)
    assert not re.search("[\U0001F300-\U0001FAFF\u2600-\u27BF]", text)
    banned = ["delve", "tapestry", "testament", "pivotal", "vibrant", "crucial", "foster", "leverage",
              "enhance", "showcase", "underscore", "multifaceted", "robust", "landscape",
              "serves as", "boasts", "stands as", "features"]
    assert [w for w in banned if re.search(rf"\b{w}", prose, flags=re.I)] == []
    for h in (ln.lstrip("#").strip() for ln in text.splitlines() if ln.startswith("#")):
        assert all(not w[0].isupper() or w in {"JSON", "SVG", "PNG", "CSV", "Tableau"} for w in h.split()[1:]), h
    for name in sorted(mk.BODY_PARTS):
        assert f"`{name}`" in text, name
    assert f"{mk.HEX_SIZE}" in text and "render_body.py" in text and "## How to draw a region" in text
    assert "deep_vastus_intermedius" in text and "odd rows have no hex on the midline" in text
    assert "same z" in text and "is an error" in text
