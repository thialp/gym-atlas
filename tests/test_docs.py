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


def test_readme_follows_the_writing_rules():
    """Plain sentences: no bold, curly quotes, emoji or the banned words (a product line
    name such as Nautilus Leverage is a proper name and is written capitalized)."""
    import re
    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    prose = re.sub(r"```.*?```", "", text, flags=re.S)
    # Prose only: table rows (the sources table holds product and paper titles) are left out.
    prose = "\n".join(ln for ln in prose.splitlines() if not ln.startswith("|"))
    assert "**" not in prose
    assert not re.search("[\u2018\u2019\u201c\u201d]", prose)
    assert not re.search("[\U0001F300-\U0001FAFF\u2600-\u27BF]", prose)
    banned = ["delve", "tapestry", "testament", "pivotal", "vibrant", "crucial", "foster", "leverage",
              "enhance", "showcase", "underscore", "multifaceted", "robust", "landscape",
              "serves as", "boasts", "stands as", "features"]
    found = [w for w in banned if re.search(rf"\b{w}", prose)]  # lowercase: product line names stay
    assert found == []
    headings = [ln.lstrip("#").strip() for ln in text.splitlines() if ln.startswith("#")]
    for h in headings[1:]:
        words = h.split()
        assert all(not w[0].isupper() or w in KEEP_CAPS for w in words[1:]), h


KEEP_CAPS = {"DuckDB", "Tableau", "Public", "How-To", "Claude", "Gray's", "EMG", "MVIC"}


def test_dictionary_documents_the_evidence_file_columns():
    """Contributors fill data/reference/sources/exercise_muscle_evidence.csv by hand, so the
    dictionary lists each of its columns, in the order the script requires."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "make_exercise_muscle", REPO_ROOT / "tools" / "make_exercise_muscle.py")
    mk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mk)
    text = (REPO_ROOT / "docs" / "data_dictionary.md").read_text(encoding="utf-8")
    assert "## exercise_muscle_evidence.csv" in text
    section = text.split("## exercise_muscle_evidence.csv", 1)[1].split("\n## ", 1)[0]
    rows = [ln.split("|")[1].strip() for ln in section.splitlines()
            if ln.startswith("| ") and not ln.startswith("| column")]
    assert rows == mk.SOURCE_COLUMNS


def test_readme_and_dictionary_state_the_twin_and_comparability_rules():
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    dictionary = (REPO_ROOT / "docs" / "data_dictionary.md").read_text(encoding="utf-8")
    for text in (readme, dictionary):
        assert "twin_of" in text
        assert "not a ranking across exercises" in text
