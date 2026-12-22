"""The public download (download/gym-atlas-library) and its main-muscle rule."""
import csv
import importlib.util
import os
import re
import subprocess
import sys
import zipfile

import pytest

from gym_atlas.build import REPO_ROOT

FOLDER = REPO_ROOT / "download" / "gym-atlas-library"
ARCHIVE = REPO_ROOT / "download" / "gym-atlas-library.zip"
ROWS = {"gym-equipment.csv": 90, "gym-equipment-names.csv": 1758, "muscles.csv": 65, "my-gym-template.csv": 3}


def _load(name):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DL = _load("make_library_download")


def _rows(name):
    with (FOLDER / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _ids(cell):
    return cell.split(";") if cell else []


def test_script_reproduces_the_committed_files(tmp_path):
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "make_library_download.py"), str(tmp_path)],
                   check=True, capture_output=True)
    made = {p.relative_to(tmp_path / "download") for p in (tmp_path / "download").rglob("*") if p.is_file()}
    committed = {p.relative_to(REPO_ROOT / "download") for p in (REPO_ROOT / "download").rglob("*") if p.is_file()}
    assert made == committed
    for rel in made:
        assert (tmp_path / "download" / rel).read_bytes() == (REPO_ROOT / "download" / rel).read_bytes(), rel


def test_zip_equals_the_folder():
    with zipfile.ZipFile(ARCHIVE) as z:
        assert sorted(z.namelist()) == sorted(f"gym-atlas-library/{n}" for n in ROWS)
        assert sorted(p.name for p in FOLDER.iterdir()) == sorted(ROWS)
        for info in z.infolist():
            assert z.read(info) == (FOLDER / info.filename.split("/")[1]).read_bytes()
            # stored with a fixed date, so the bytes are the same on every machine
            assert info.compress_type == zipfile.ZIP_STORED and info.date_time == DL.ZIP_DATE


@pytest.mark.parametrize("name", ROWS)
def test_row_counts(name):
    assert len(_rows(name)) == ROWS[name]


def test_keys_and_lists_point_to_the_library(con):
    muscles = {r["muscle_id"] for r in _rows("muscles.csv")}
    assert muscles == {m for m, in con.execute("select muscle_id from dim_muscle").fetchall()}
    machines = {r["equipment_type_id"]: r for r in _rows("gym-equipment.csv")}
    assert set(machines) == {t for t, in con.execute("select equipment_type_id from dim_equipment_type").fetchall()}
    for r in machines.values():
        main, other = _ids(r["muscle_id"]), _ids(r["other_muscle_id"])
        assert set(main + other) <= muscles and len(set(main + other)) == len(main + other), r["equipment_type_id"]
    names = _rows("gym-equipment-names.csv")
    assert len({r["name"] for r in names}) == len(names)
    for r in names:
        machine = machines[r["equipment_type_id"]]
        assert [r[c] for c in ("equipment_name", "category", "muscle_id")] == [
            machine[c] for c in ("equipment_name", "category", "muscle_id")]
    for eqt, machine in machines.items():
        listed = [r["name"] for r in names if r["equipment_type_id"] == eqt and r["name"] != machine["equipment_name"]]
        assert _ids(machine["other_names"]) == listed, eqt


def test_template_has_one_column_of_names_the_library_knows():
    rows = _rows("my-gym-template.csv")
    assert list(rows[0]) == ["equipment"]
    known = {r["name"].lower() for r in _rows("gym-equipment-names.csv")}
    assert all(r["equipment"].lower() in known for r in rows)


def _read(name):
    with (REPO_ROOT / "data" / "reference" / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _links():
    """{equipment_type_id: {requirement: in-scope exercise ids}}, from the CSVs."""
    scope = {r["exercise_id"] for r in _read("dim_exercise") if r["in_scope"] == "true"}
    out = {r["equipment_type_id"]: {} for r in _read("dim_equipment_type")}
    for r in _read("bridge_exercise_equipment"):
        if r["exercise_id"] in scope:
            out[r["equipment_type_id"]].setdefault(r["requirement"], set()).add(r["exercise_id"])
    return out


def _muscles(exercises):
    facts = [f for f in _read("fact_exercise_muscle") if f["exercise_id"] in exercises]
    prime = {f["muscle_id"] for f in facts if f["role"] == "prime mover"}
    return prime, {f["muscle_id"] for f in facts} - prime


def test_all_90_types_follow_the_rule(con):
    """The rule worked out a second way, from the CSVs, equals the function and the file."""
    got = DL.muscles_by_type(con)
    committed = {r["equipment_type_id"]: (_ids(r["muscle_id"]), _ids(r["other_muscle_id"]))
                 for r in _rows("gym-equipment.csv")}
    assert len(got) == 90 and got == committed
    for eqt, by in _links().items():
        p, a, n = (by.get(k, set()) for k in ("primary", "alternative", "also needed"))
        if len(n) > len(p) + len(a):
            used = set()
        elif len(p) + len(a) >= 10:
            used = p | a
        else:
            used = p or a
        assert tuple(map(set, got[eqt])) == _muscles(used), eqt


def test_support_and_station_change_four_types(con):
    """Against the plain rule (primary exercises, else alternative ones), four types differ."""
    got = DL.muscles_by_type(con)
    plain = {eqt: _muscles(by.get("primary") or by.get("alternative") or set())[0] for eqt, by in _links().items()}
    assert {eqt for eqt in got if set(got[eqt][0]) != plain[eqt]} == {
        "eqt_bench_flat", "eqt_bench_adjustable", "eqt_cable_crossover", "eqt_dual_adjustable_pulley"}
    assert plain["eqt_bench_flat"] == plain["eqt_bench_adjustable"] == {"mus_iliopsoas"}
    assert got["eqt_bench_flat"] == got["eqt_bench_adjustable"] == ([], [])
    crossover, pulley = got["eqt_cable_crossover"][0], got["eqt_dual_adjustable_pulley"][0]
    assert len(crossover) == 33 and set(crossover) == set(pulley)


def test_ten_types_have_blank_muscles():
    blank = {r["equipment_type_id"] for r in _rows("gym-equipment.csv") if not r["muscle_id"]}
    assert blank == {
        "eqt_bench_flat", "eqt_bench_adjustable", "eqt_bench_utility", "eqt_preacher_curl_bench",
        "eqt_smith_machine", "eqt_neck_4_way", "eqt_grip", "eqt_pull_up_bar", "eqt_dip_station",
        "eqt_stretch_trainer"}
    assert all(not r["other_muscle_id"] for r in _rows("gym-equipment.csv") if r["equipment_type_id"] in blank)


def test_download_names_no_gym():
    """The files hold library rows only: no sample gym, id or label of a club."""
    for name in ROWS:
        text = (FOLDER / name).read_text(encoding="utf-8")
        assert not re.search(r"gym_sample|sample club|src_sample", text, flags=re.I), name


@pytest.mark.skipif(not os.environ.get("GYM_ATLAS_PRIVATE_TERMS_FILE"), reason="no private terms file")
def test_download_has_no_private_terms():
    from pathlib import Path
    patterns = _load("check_private_terms").load_patterns(Path(os.environ["GYM_ATLAS_PRIVATE_TERMS_FILE"]))
    hits = [name for name in ROWS
            if any(p.search((FOLDER / name).read_text(encoding="utf-8")) for p in patterns)]
    assert hits == []
