"""tools/make_body_list.py: dim_muscle and dim_muscle_group to the tick-list scaffold
that the Tableau How-To draws as its selection panel (data/reference/body_list_slots.csv)."""
import csv
import importlib.util
from collections import Counter

import pytest

from gym_atlas.build import REPO_ROOT

REF = REPO_ROOT / "data" / "reference"
COLUMNS = [
    "layer", "list_column", "slot", "kind", "select_id", "muscle_group_id",
    "label", "second_line", "indent", "shown_as_muscle_id",
]
FOOT = "Not in the deep layer: triceps, forearms, back thigh."
GROUP_COLUMNS = {
    "1": ["grp_chest", "grp_upper_back", "grp_lower_back", "grp_shoulders"],
    "2": ["grp_biceps_front_arm", "grp_triceps", "grp_forearms", "grp_core", "grp_glutes"],
    "3": ["grp_front_thigh", "grp_back_thigh", "grp_inner_thigh", "grp_calves"],
}
DEEP_GROUP_COLUMNS = {
    "1": ["grp_chest", "grp_upper_back", "grp_lower_back", "grp_shoulders"],
    "2": ["grp_biceps_front_arm", "grp_core", "grp_glutes"],
    "3": ["grp_front_thigh", "grp_inner_thigh", "grp_calves"],
}
PLACED = {"mus_subscapularis", "mus_iliopsoas", "mus_psoas_major", "mus_iliacus"}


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
    return _load("make_body_list")


@pytest.fixture(scope="module")
def built(mk, tmp_path_factory):
    out = tmp_path_factory.mktemp("list") / "body_list_slots.csv"
    mk.main(out)
    with open(out, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


@pytest.fixture(scope="module")
def rows(built):
    return built[1]


@pytest.fixture(scope="module")
def muscles():
    return {r["muscle_id"]: r for r in _rows(REF / "dim_muscle.csv")}


@pytest.fixture(scope="module")
def drawn():
    """Drawn muscle_ids per layer: ids with hexes in that layer's views."""
    muscles = {r["muscle_id"]: r for r in _rows(REF / "dim_muscle.csv")}
    out = {"surface": set(), "deep": set()}
    for r in _rows(REF / "dim_body_hex.csv"):
        m = r["muscle_id"]
        if not m:
            continue
        if r["view"] in ("front", "back"):
            out["surface"].add(m)
        elif muscles[m]["layer"] == "deep":
            out["deep"].add(m)
    return out


def _layer(rows, layer):
    return [r for r in rows if r["layer"] == layer]


def test_columns(built):
    assert built[0] == COLUMNS


def test_group_columns_4_5_4(rows):
    surface = [r for r in _layer(rows, "surface") if r["kind"] == "group"]
    by_col = {c: [r["select_id"] for r in surface if r["list_column"] == c] for c in "123"}
    assert by_col == GROUP_COLUMNS
    deep = [r for r in _layer(rows, "deep") if r["kind"] == "group"]
    deep_by_col = {c: [r["select_id"] for r in deep if r["list_column"] == c] for c in "123"}
    assert deep_by_col == DEEP_GROUP_COLUMNS
    for c, groups in DEEP_GROUP_COLUMNS.items():
        assert groups == [g for g in GROUP_COLUMNS[c] if g in groups]


def test_surface_rows(rows):
    s = _layer(rows, "surface")
    kinds = Counter(r["kind"] for r in s)
    assert kinds["group"] == 13
    assert kinds["parent"] + kinds["part"] == 47
    assert kinds["foot"] == 0
    assert {r["select_id"] for r in s if r["kind"] == "parent"} == {
        "mus_pectoralis_major", "mus_deltoid", "mus_quadriceps_femoris"}


def test_deep_rows(rows):
    d = _layer(rows, "deep")
    kinds = Counter(r["kind"] for r in d)
    assert kinds["group"] == 10
    assert kinds["parent"] + kinds["part"] == 18
    feet = [r for r in d if r["kind"] == "foot"]
    assert len(feet) == 1
    assert feet[0]["label"] == FOOT and feet[0]["select_id"] == ""
    assert {r["select_id"] for r in d if r["kind"] == "parent"} == {"mus_iliopsoas"}
    quad = next(r for r in d if r["select_id"] == "mus_vastus_intermedius")
    assert quad["kind"] == "part" and quad["indent"] == "1"


def test_every_drawn_part_listed_once_per_layer(rows, drawn):
    for layer in ("surface", "deep"):
        parts = Counter(r["select_id"] for r in _layer(rows, layer) if r["kind"] == "part")
        assert set(parts) == drawn[layer]
        assert max(parts.values()) == 1


def test_shown_as_lookup_complete(rows, muscles):
    for r in _layer(rows, "deep"):
        if r["kind"] not in ("part", "parent"):
            continue
        sa = r["shown_as_muscle_id"]
        assert sa == muscles[r["select_id"]]["shown_as_muscle_id"]
        assert muscles[sa]["layer"] == "surface"
        name = muscles[sa]["common_name"]
        if r["select_id"] in PLACED:
            assert r["second_line"] == f"shown as {name} on this map"
        else:
            assert r["second_line"] == "under " + name
    for r in _layer(rows, "surface"):
        assert r["second_line"] == "" and r["shown_as_muscle_id"] == ""


def test_placed_second_lines(rows):
    deep = {r["select_id"]: r["second_line"] for r in _layer(rows, "deep")}
    assert deep["mus_subscapularis"] == "shown as serratus on this map"
    for mid in ("mus_iliopsoas", "mus_psoas_major", "mus_iliacus"):
        assert deep[mid] == "shown as sartorius on this map"
    shown = {k for k, v in deep.items() if v.startswith("shown as ")}
    assert shown == PLACED
    assert all(v.startswith("under ") for k, v in deep.items() if v and k not in PLACED)


def test_labels_and_indents(rows, muscles):
    groups = {r["muscle_group_id"]: r for r in _rows(REF / "dim_muscle_group.csv")}
    for r in rows:
        if r["kind"] == "group":
            assert r["label"] == groups[r["select_id"]]["name"]
            assert r["indent"] == "0" and r["muscle_group_id"] == r["select_id"]
        elif r["kind"] in ("parent", "part"):
            m = muscles[r["select_id"]]
            assert r["label"] == m["common_name"]
            assert r["muscle_group_id"] == m["muscle_group_id"]
            parent = m["part_of_muscle_id"]
            in_layer = bool(parent) and muscles[parent]["layer"] == r["layer"]
            assert r["indent"] == ("2" if in_layer else "1")


def test_parents_followed_by_their_parts(rows, muscles):
    for layer in ("surface", "deep"):
        names = [r for r in _layer(rows, layer) if r["kind"] in ("parent", "part")]
        for i, r in enumerate(names):
            if r["kind"] != "parent":
                continue
            kids = [k for k, m in muscles.items() if m["part_of_muscle_id"] == r["select_id"]
                    and m["layer"] == layer]
            assert [n["select_id"] for n in names[i + 1:i + 1 + len(kids)]] == kids


def test_slots_pack_per_column(rows):
    for layer in ("surface", "deep"):
        for c in "123":
            slots = [int(r["slot"]) for r in _layer(rows, layer)
                     if r["list_column"] == c and r["kind"] != "foot"]
            assert slots == list(range(1, len(slots) + 1))


def test_committed_file_matches_build(mk, tmp_path):
    out = tmp_path / "body_list_slots.csv"
    mk.main(out)
    assert out.read_bytes() == (REF / "body_list_slots.csv").read_bytes()
