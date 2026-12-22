"""Equipment drawings: one SVG per equipment type, reproduced by the build scripts."""
import csv
import filecmp
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "data" / "reference" / "images" / "equipment"
TOOLS = ROOT / "tools" / "equipment_art"
SCRIPTS = ["build_samples.py", "build_batch_a.py", "build_batch_b.py", "build_batch_c.py"]


def type_ids():
    with open(ROOT / "data" / "reference" / "dim_equipment_type.csv", newline="", encoding="utf-8") as f:
        return {r["equipment_type_id"] for r in csv.DictReader(f)}


def test_one_drawing_per_equipment_type():
    files = {p.stem for p in IMG.glob("*.svg")}
    assert files == type_ids()


def test_drawings_are_small_svg_with_no_text():
    for p in IMG.glob("*.svg"):
        body = p.read_text(encoding="utf-8")
        assert body.startswith("<svg"), p.name
        assert "<text" not in body and "<image" not in body, p.name
        assert p.stat().st_size < 12 * 1024, p.name


def test_build_scripts_reproduce_the_drawings(tmp_path):
    copy = tmp_path / "before"
    shutil.copytree(IMG, copy)
    for s in SCRIPTS:
        subprocess.run([sys.executable, s], cwd=TOOLS, check=True, capture_output=True)
    cmp = filecmp.dircmp(copy, IMG)
    assert not cmp.diff_files and not cmp.left_only and not cmp.right_only


def test_style_guide_and_how_it_works_name_the_data_license():
    style = (TOOLS / "style.md").read_text(encoding="utf-8")
    assert "DATA_LICENSE" in style and "CC BY 4.0" in style
    assert "repository license" not in style
    assert "CC BY 4.0" in (ROOT / "DATA_LICENSE").read_text(encoding="utf-8")
    how = (ROOT / "docs" / "how-it-works.md").read_text(encoding="utf-8")
    assert "data/reference/images/equipment/<equipment_type_id>.svg" in how
    dictionary = (ROOT / "docs" / "data_dictionary.md").read_text(encoding="utf-8")
    assert "## data/reference/images/equipment" in dictionary
