"""The README and the data dictionary stay in step with the build."""
import csv
import subprocess
import sys

from gym_atlas.build import REPO_ROOT


def test_make_data_dictionary_reproduces_file(tmp_path):
    """tools/make_data_dictionary.py is how docs/data_dictionary.md is written."""
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "make_data_dictionary.py"), str(tmp_path)],
        check=True,
    )
    rel = "docs/data_dictionary.md"
    assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes(), rel


def test_readme_sources_table_matches_ref_source():
    """Every ref_source row appears in the README sources table, unchanged."""
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    with (REPO_ROOT / "data" / "reference" / "ref_source.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows
    for r in rows:
        title = f"[{r['title']}]({r['url']})" if r["url"] else r["title"]
        line = f"| {r['source_id']} | {title} | {r['license']} | {r['use']} |"
        assert line in readme, r["source_id"]
    table_rows = [ln for ln in readme.splitlines() if ln.startswith("| src_")]
    assert len(table_rows) == len(rows)


def test_readme_names_sample_gyms_only_by_their_labels():
    """The README refers to the sample gyms by the labels the allow-list permits."""
    import re
    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    labels = re.findall(r"Sample club [A-Za-z]+", text)
    assert labels
    assert all(re.fullmatch(r"Sample club [A-Z]", lab) for lab in labels), labels
