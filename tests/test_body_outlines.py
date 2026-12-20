"""The real drawing: data/reference/sources/body_outlines.json and the hex table built from it.
A surface view holds every surface leaf muscle of its side. A deep view holds every deep leaf
muscle of its side and keeps the surface regions of its base view where no deep muscle lies."""
import csv
import importlib.util
import json
from collections import Counter

import pytest

from gym_atlas.build import REPO_ROOT

REFERENCE = REPO_ROOT / "data" / "reference"
OUTLINES = REFERENCE / "sources" / "body_outlines.json"
HEX_CSV = REFERENCE / "dim_body_hex.csv"

MIN_HEXES_PER_SIDE = 12
MIN_HEXES_PER_SIDE_SMALL = 8
# Thin muscles that may use the lower minimum: the forearm group (palmaris longus and
# pronator teres are in it). Deep muscles use it too.
SMALL_MUSCLES = {"mus_palmaris_longus", "mus_pronator_teres"}
# Muscles that show as more than one piece on one side, by view.
PIECES_ALLOWED = {
    # Brachialis shows on each side of the lower biceps.
    ("front", "mus_brachialis"): 2,
    ("deep_front", "mus_brachialis"): 2,
    # Levator scapulae and the rhomboids lie across the trapezius, so what is left of it is the
    # neck and upper middle, the shoulder, and the lower tip.
    ("deep_back", "mus_trapezius"): 3,
}
# What is left of a surface muscle in a deep view (the deep muscles drawn over part of it).
MIN_REMNANT_HEXES_PER_SIDE = 8
MIN_PATCH_HEXES = 3
# Muscles too thin to hold a hex with six neighbors of the same owner. None so far.
NO_INTERIOR_HEX = set()
SURFACE_VIEWS = ("front", "back")
BASE_VIEW = {"deep_front": "front", "deep_back": "back"}
ALL_VIEWS = SURFACE_VIEWS + tuple(BASE_VIEW)
BODY_PARTS = {
    "front": {"body", "head", "neck", "hand", "foot", "knee", "elbow", "wrist", "ankle"},
    "back": {"body", "head", "neck", "hand", "foot", "knee", "elbow", "wrist", "ankle", "spine"},
}


def _load_tool(name):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


NEIGHBORS = _load_tool("make_body_hex").neighbors


def _patches(cells):
    """Connected patches of one owner. cells maps (col, row) to an owner; returns a list of
    (owner, [cell, ...])."""
    seen, out = set(), []
    for start, owner in cells.items():
        if start in seen:
            continue
        seen.add(start)
        stack, patch = [start], []
        while stack:
            cell = stack.pop()
            patch.append(cell)
            for n in NEIGHBORS(*cell):
                if n not in seen and cells.get(n) == owner:
                    seen.add(n)
                    stack.append(n)
        out.append((owner, patch))
    return out


def _cells_by_view(hexes, sides=("left", "center", "right")):
    views = {}
    for h in hexes:
        if h["side"] in sides:
            views.setdefault(h["view"], {})[(int(h["col"]), int(h["row"]))] = h["muscle_id"] or h["body_part"]
    return views


def _read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def muscles():
    return {m["muscle_id"]: m for m in _read(REFERENCE / "dim_muscle.csv")}


@pytest.fixture(scope="module")
def hexes():
    return _read(HEX_CSV)


def _surface_leaves(muscles, view):
    parents = {m["part_of_muscle_id"] for m in muscles.values() if m["part_of_muscle_id"]}
    return {mid for mid, m in muscles.items()
            if m["layer"] == "surface" and m["view"] in (view, "both") and mid not in parents}


def _deep_leaves(muscles, view):
    parents = {m["part_of_muscle_id"] for m in muscles.values() if m["part_of_muscle_id"]}
    return {mid for mid, m in muscles.items()
            if m["layer"] == "deep" and m["view"] in (BASE_VIEW[view], "both") and mid not in parents}


def test_outline_file_lists_the_four_views():
    data = json.loads(OUTLINES.read_text(encoding="utf-8"))
    assert set(data["views"]) == set(ALL_VIEWS)
    assert all(regions for regions in data["views"].values())
    assert data["base_views"] == BASE_VIEW


def test_every_view_is_in_the_hex_table(hexes):
    assert {h["view"] for h in hexes} == set(ALL_VIEWS)


@pytest.mark.parametrize("view", tuple(BASE_VIEW))
def test_deep_view_draws_every_deep_leaf(hexes, muscles, view):
    """Every deep leaf has hexes in its deep view. The rest of the view is surface leaves of
    the base view; one that a deep muscle covers whole may be missing."""
    drawn = {h["muscle_id"] for h in hexes if h["view"] == view and h["muscle_id"]}
    deep = _deep_leaves(muscles, view)
    assert deep <= drawn
    assert drawn - deep <= _surface_leaves(muscles, BASE_VIEW[view])


@pytest.mark.parametrize("view", tuple(BASE_VIEW))
def test_deep_region_ids_are_marked_deep(view):
    regions = json.loads(OUTLINES.read_text(encoding="utf-8"))["views"][view]
    assert all(r["id"].startswith("deep_") and r["muscle_id"] for r in regions)


@pytest.mark.parametrize("view", SURFACE_VIEWS)
def test_surface_views_hold_no_deep_muscle(hexes, muscles, view):
    assert not [h["hex_id"] for h in hexes
                if h["view"] == view and h["muscle_id"] and muscles[h["muscle_id"]]["layer"] == "deep"]


@pytest.mark.parametrize("view", SURFACE_VIEWS)
def test_surface_view_draws_every_surface_leaf_and_nothing_else(hexes, muscles, view):
    drawn = {h["muscle_id"] for h in hexes if h["view"] == view and h["muscle_id"]}
    assert drawn == _surface_leaves(muscles, view)


def test_a_muscle_that_has_parts_is_never_drawn(hexes, muscles):
    parents = {m["part_of_muscle_id"] for m in muscles.values() if m["part_of_muscle_id"]}
    assert not {h["muscle_id"] for h in hexes} & parents


def test_a_muscle_with_view_both_is_drawn_front_and_back(hexes, muscles):
    for mid, m in muscles.items():
        if m["layer"] == "surface" and m["view"] == "both" and mid in _surface_leaves(muscles, "front"):
            assert {h["view"] for h in hexes if h["muscle_id"] == mid} >= set(SURFACE_VIEWS), mid


def test_each_hex_has_one_muscle_or_one_body_part(hexes):
    for h in hexes:
        assert bool(h["muscle_id"]) != bool(h["body_part"]), h["hex_id"]


@pytest.mark.parametrize("view", ALL_VIEWS)
def test_body_parts_of_each_view(hexes, view):
    """The spine shows only from behind. A deep view keeps the body parts of its base view."""
    wanted = BODY_PARTS[BASE_VIEW.get(view, view)]
    assert {h["body_part"] for h in hexes if h["view"] == view and h["body_part"]} == wanted


def test_all_views_share_one_silhouette(hexes):
    """Every view fills the same cells: the back is the front outline seen from behind and a
    deep view only changes owners."""
    cells = {view: {(int(h["col"]), int(h["row"])) for h in hexes if h["view"] == view}
             for view in ALL_VIEWS}
    assert all(cells[view] == cells["front"] for view in ALL_VIEWS)


@pytest.mark.parametrize("view", tuple(BASE_VIEW))
def test_deep_view_changes_only_the_hexes_under_deep_muscles(hexes, muscles, view):
    base = {(h["col"], h["row"]): (h["muscle_id"], h["body_part"]) for h in hexes if h["view"] == BASE_VIEW[view]}
    for h in hexes:
        if h["view"] == view and not (h["muscle_id"] and muscles[h["muscle_id"]]["layer"] == "deep"):
            assert base[(h["col"], h["row"])] == (h["muscle_id"], h["body_part"]), h["hex_id"]


def test_each_view_has_3000_to_15000_hexes(hexes):
    for view, n in Counter(h["view"] for h in hexes).items():
        assert 3000 <= n <= 15000, (view, n)


def test_surface_remnants_in_deep_views_meet_a_floor(hexes, muscles):
    """A surface muscle that still shows in a deep view keeps at least 8 hexes per side."""
    per_side = Counter((h["view"], h["muscle_id"], h["side"]) for h in hexes if h["muscle_id"])
    small = {k: n for k, n in per_side.items()
             if k[0] in BASE_VIEW and k[2] != "center" and muscles[k[1]]["layer"] == "surface"
             and n < MIN_REMNANT_HEXES_PER_SIDE}
    assert not small


def test_muscles_meet_the_minimum_size(hexes, muscles):
    """Surface muscles in their own view and deep muscles in theirs. What is left of a surface
    muscle in a deep view has its own floor (test_surface_remnants_in_deep_views_meet_a_floor)."""
    per_side = Counter((h["view"], h["muscle_id"], h["side"]) for h in hexes if h["muscle_id"])
    too_small = {}
    for view, mid in {(h["view"], h["muscle_id"]) for h in hexes if h["muscle_id"]}:
        deep = muscles[mid]["layer"] == "deep"
        if view in BASE_VIEW and not deep:
            continue
        small = deep or mid in SMALL_MUSCLES or muscles[mid]["muscle_group_id"] == "grp_forearms"
        need = MIN_HEXES_PER_SIDE_SMALL if small else MIN_HEXES_PER_SIDE
        for side in ("left", "right"):
            if per_side[(view, mid, side)] < need:
                too_small[(view, mid, side)] = per_side[(view, mid, side)]
    assert not too_small


def test_left_and_right_counts_match_for_every_owner(hexes):
    per_side = Counter((h["view"], h["muscle_id"] or h["body_part"], h["side"]) for h in hexes)
    for (view, owner, side), n in per_side.items():
        if side == "left":
            assert per_side[(view, owner, "right")] == n, (view, owner)


@pytest.mark.parametrize("view", ALL_VIEWS)
def test_arms_hang_clear_of_the_trunk(hexes, muscles, view):
    """Below the armpit no arm hex touches a trunk or thigh hex."""
    arm_groups = {"grp_biceps_front_arm", "grp_triceps", "grp_forearms"}
    arm_parts = {"elbow", "wrist", "hand"}
    cells = {(int(h["col"]), int(h["row"])): h for h in hexes if h["view"] == view}

    def is_arm(h):
        return h["body_part"] in arm_parts or (
            h["muscle_id"] and muscles[h["muscle_id"]]["muscle_group_id"] in arm_groups)

    def is_trunk(h):
        if h["body_part"]:
            return h["body_part"] == "body"
        return muscles[h["muscle_id"]]["muscle_group_id"] in {
            "grp_core", "grp_glutes", "grp_front_thigh", "grp_inner_thigh", "grp_lower_back",
            "grp_back_thigh"} or \
            h["muscle_id"] in {"mus_serratus_anterior", "mus_latissimus_dorsi"}

    touching = []
    for (col, row), h in cells.items():
        if not is_arm(h):
            continue
        near = [(col - 1, row), (col + 1, row)] + [(col + d, row + e) for e in (-1, 1)
                                                    for d in ((-1, 0) if row % 2 == 0 else (0, 1))]
        touching += [h["hex_id"] for n in near if n in cells and is_trunk(cells[n])]
    assert not touching


def test_each_muscle_is_one_piece_per_side(hexes):
    """On the drawn half (with the middle column) a muscle is one connected patch; the listed
    muscles may be more."""
    wrong = {}
    for view, cells in _cells_by_view(hexes, sides=("right", "center")).items():
        pieces = Counter(owner for owner, _ in _patches(cells) if owner.startswith("mus_"))
        for owner, n in pieces.items():
            if n > PIECES_ALLOWED.get((view, owner), 1):
                wrong[(view, owner)] = n
    assert not wrong


def test_no_patch_is_smaller_than_three_hexes(hexes):
    """No muscle patch and no filler patch of one or two hexes: those read as noise."""
    small = []
    for view, cells in _cells_by_view(hexes).items():
        for owner, patch in _patches(cells):
            if (owner.startswith("mus_") or owner == "body") and len(patch) < MIN_PATCH_HEXES:
                small.append((view, owner, sorted(patch)[0]))
    assert not small


def test_each_muscle_has_an_interior_hex(hexes):
    """Each muscle has at least one hex whose six neighbors belong to the same muscle."""
    missing = []
    for view, cells in _cells_by_view(hexes).items():
        with_interior = {owner for cell, owner in cells.items()
                         if all(cells.get(n) == owner for n in NEIGHBORS(*cell))}
        missing += [(view, owner) for owner in set(cells.values())
                    if owner.startswith("mus_") and owner not in with_interior | NO_INTERIOR_HEX]
    assert not missing


def test_deep_rings_tool_reproduces_the_outline_file(tmp_path):
    """tools/body/make_deep_rings.py builds the deep views from the front and back views; the
    committed file is its output, byte for byte."""
    tool = _load_tool("body/make_deep_rings")
    out = tmp_path / "body_outlines.json"
    assert tool.main(["--outlines", str(OUTLINES), "--out", str(out)]) == 0
    assert out.read_bytes() == OUTLINES.read_bytes()
