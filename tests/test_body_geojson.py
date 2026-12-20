"""tools/make_body_geojson.py: data/reference/dim_body_hex.csv to the layered GeoJSON
that the Tableau How-To draws on map layers (data/reference/body_layers.geojson)."""
import csv
import importlib.util
import math
from collections import Counter, defaultdict

import pytest

from gym_atlas.build import REPO_ROOT

HEX_CSV = REPO_ROOT / "data" / "reference" / "dim_body_hex.csv"
MUSCLE_CSV = REPO_ROOT / "data" / "reference" / "dim_muscle.csv"
PROPERTIES = {
    "kind", "body", "layer", "muscle_id", "part_of_muscle_id", "muscle_group_id",
    "side", "hex_id", "depth", "label_lon", "label_lat", "body_part",
}
KINDS = {"body", "muscle", "hex", "popout", "shadow", "ghost", "callout"}


def _load(name):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def mk():
    return _load("make_body_geojson")


@pytest.fixture(scope="module")
def hex_rows():
    return _rows(HEX_CSV)


@pytest.fixture(scope="module")
def muscles():
    return {r["muscle_id"]: r for r in _rows(MUSCLE_CSV)}


@pytest.fixture(scope="module")
def features(mk, hex_rows, muscles):
    return mk.build_features(hex_rows, muscles)


def _kind(features, kind):
    return [f for f in features if f["properties"]["kind"] == kind]


def test_hex_count_matches_dim_body_hex(features, hex_rows, muscles):
    hexes = _kind(features, "hex")
    surface = [f for f in hexes if f["properties"]["layer"] == "surface"]
    deep = [f for f in hexes if f["properties"]["layer"] == "deep"]
    assert len(surface) == sum(1 for r in hex_rows if r["view"] in ("front", "back")) == 14348
    deep_rows = [
        r for r in hex_rows
        if r["view"] in ("deep_front", "deep_back")
        and r["muscle_id"] and muscles[r["muscle_id"]]["layer"] == "deep"
    ]
    assert len(deep) == len(deep_rows)
    assert len(surface) + len(deep) == len(hexes)


def test_owner_matches(features, hex_rows):
    owner = {r["hex_id"]: (r["muscle_id"] or None) for r in hex_rows}
    for f in _kind(features, "hex"):
        p = f["properties"]
        assert p["hex_id"] in owner
        assert p["muscle_id"] == owner[p["hex_id"]], p["hex_id"]


def _merc_y(lat):
    return math.degrees(math.asinh(math.tan(math.radians(lat))))


def test_hexes_regular_after_mercator(features):
    hexes = sorted(_kind(features, "hex"), key=lambda f: f["properties"]["hex_id"])
    step = max(1, len(hexes) // 200)
    sample = hexes[::step][:200]
    assert len(sample) == 200
    rows_seen = set()
    for f in sample:
        assert f["geometry"]["type"] == "Polygon"
        ring = f["geometry"]["coordinates"][0]
        assert ring[0] == ring[-1] and len(ring) == 7
        pts = [(lon, _merc_y(lat)) for lon, lat in ring[:6]]
        sides = [math.dist(pts[i], pts[(i + 1) % 6]) for i in range(6)]
        for s in sides:
            assert abs(s - sides[0]) <= 1e-9 * sides[0]
        rows_seen.add(f["properties"]["hex_id"].rsplit("-", 1)[1])
    assert len(rows_seen) > 100


def test_piece_counts(features):
    pieces = _kind(features, "muscle")
    surface = [f["properties"] for f in pieces if f["properties"]["layer"] == "surface"]
    deep = [f["properties"] for f in pieces if f["properties"]["layer"] == "deep"]
    assert len(surface) == 104
    assert len({p["muscle_id"] for p in surface}) == 44
    assert len(deep) == 35
    assert len({p["muscle_id"] for p in deep}) == 17
    assert Counter(f["properties"]["side"] for f in pieces) == {"right": 68, "left": 68, "center": 3}
    assert all(f["geometry"]["type"] == "MultiPolygon" for f in pieces)
    keys = [(p["body"], p["layer"], p["muscle_id"], p["side"]) for p in surface + deep]
    assert len(keys) == len(set(keys))


def test_center_pieces_marked(features):
    pieces = [f["properties"] for f in _kind(features, "muscle")]
    sides = defaultdict(set)
    for p in pieces:
        sides[(p["body"], p["layer"], p["muscle_id"])].add(p["side"])
    centers = [p for p in pieces if p["side"] == "center"]
    assert len(centers) == 3
    for p in centers:
        assert sides[(p["body"], p["layer"], p["muscle_id"])] & {"right", "left"}


def test_popout_shadow_callout_follow_pieces(features):
    pieces = {
        (p["body"], p["layer"], p["muscle_id"], p["side"])
        for p in (f["properties"] for f in _kind(features, "muscle"))
    }
    for kind in ("popout", "shadow"):
        keys = [
            (p["body"], p["layer"], p["muscle_id"], p["side"])
            for p in (f["properties"] for f in _kind(features, kind))
        ]
        assert sorted(keys) == sorted(pieces)
    callouts = _kind(features, "callout")
    assert len(callouts) == sum(1 for k in pieces if k[3] != "center")
    for f in callouts:
        p = f["properties"]
        assert f["geometry"]["type"] == "LineString"
        assert p["label_lon"] == (-1.0 if p["body"] == "front" else 19.8)
        assert f["geometry"]["coordinates"][-1] == [p["label_lon"], p["label_lat"]]


def test_ghost_covers_surface_outlines(features, hex_rows, muscles):
    ghosts = _kind(features, "ghost")
    want = {
        ("front" if r["view"] == "front" else "back", r["muscle_id"], r["side"])
        for r in hex_rows
        if r["view"] in ("front", "back") and r["muscle_id"]
        and muscles[r["muscle_id"]]["layer"] == "surface" and r["is_outline"] == "true"
    }
    keys = [(f["properties"]["body"], f["properties"]["muscle_id"], f["properties"]["side"])
            for f in ghosts]
    assert len(keys) == len(set(keys))
    assert set(keys) == want
    assert {k[2] for k in keys} <= {"right", "left", "center"}
    assert all(f["properties"]["layer"] == "deep" for f in ghosts)


def test_deterministic(mk, tmp_path):
    a, b = tmp_path / "a.geojson", tmp_path / "b.geojson"
    mk.main(a)
    mk.main(b)
    assert a.read_bytes() == b.read_bytes()


def test_committed_file_matches_build(mk, tmp_path):
    out = tmp_path / "body_layers.geojson"
    mk.main(out)
    assert out.read_bytes() == (REPO_ROOT / "data" / "reference" / "body_layers.geojson").read_bytes()


def test_only_body_columns(features):
    assert {f["properties"]["kind"] for f in features} == KINDS
    for f in features:
        p = f["properties"]
        assert set(p) <= PROPERTIES, set(p) - PROPERTIES
        assert p["body"] in ("front", "back")
        assert p["layer"] in ("surface", "deep", "none")
        if p["kind"] != "hex":
            assert "hex_id" not in p and "depth" not in p
        if p["kind"] != "callout":
            assert "label_lon" not in p and "label_lat" not in p
        if p["kind"] != "body":
            assert "body_part" not in p
        else:
            assert p["body_part"]


def test_body_parts_named(features, hex_rows):
    want = {
        ("front" if r["view"] == "front" else "back", r["body_part"])
        for r in hex_rows if r["view"] in ("front", "back") and not r["muscle_id"]
    }
    got = [(f["properties"]["body"], f["properties"]["body_part"]) for f in _kind(features, "body")]
    assert len(got) == len(set(got))
    assert set(got) == want
