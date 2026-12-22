"""The README, the pages in docs/ and the data dictionary stay in step with the build."""
import csv
import re
import subprocess
import sys

import pytest

from gym_atlas.build import REPO_ROOT

PAGES = ["README.md", "docs/how-it-works.md", "docs/sources.md", "docs/add-equipment.md"]


def _read(page):
    return (REPO_ROOT / page).read_text(encoding="utf-8")


def test_make_data_dictionary_reproduces_file(tmp_path):
    """tools/make_data_dictionary.py is how docs/data_dictionary.md is written."""
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "make_data_dictionary.py"), str(tmp_path)],
        check=True,
    )
    rel = "docs/data_dictionary.md"
    assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes(), rel


def test_sources_table_matches_ref_source():
    """Every ref_source row appears in the table of docs/sources.md, unchanged."""
    page = _read("docs/sources.md")
    with (REPO_ROOT / "data" / "reference" / "ref_source.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows
    for r in rows:
        title = f"[{r['title']}]({r['url']})" if r["url"] else r["title"]
        line = f"| {r['source_id']} | {title} | {r['license']} | {r['use']} |"
        assert line in page, r["source_id"]
    table_rows = [ln for ln in page.splitlines() if ln.startswith("| src_")]
    assert len(table_rows) == len(rows)


def test_pages_name_sample_gyms_only_by_their_labels():
    """The pages refer to the sample gyms by the labels the allow-list permits."""
    assert re.search(r"Sample club [A-Za-z]+", _read("docs/how-it-works.md"))
    labels = [lab for page in PAGES for lab in re.findall(r"Sample club [A-Za-z]+", _read(page))]
    assert all(re.fullmatch(r"Sample club [A-Z]", lab) for lab in labels), labels


@pytest.mark.parametrize("page", PAGES)
def test_pages_follow_the_writing_rules(page):
    """Plain sentences: no bold, curly quotes, emoji or the banned words (a product line
    name such as Nautilus Leverage is a proper name and is written capitalized). The README
    follows the How-To layout, so it alone has bold on a link or a list label, and one arrow."""
    text = _read(page)
    if page == "README.md":
        assert text.count("## \u2b07\ufe0f Download\n") == 1
        text = text.replace("## \u2b07\ufe0f Download\n", "## Download\n")
        text = re.sub(r"^\*\*(\[[^\]\n]+\]\([^)\n]+\))\*\*", r"\1", text, flags=re.M)
        text = re.sub(r"^- \*\*([^*\n]+:)\*\*", r"- \1", text, flags=re.M)
    prose = re.sub(r"```.*?```", "", text, flags=re.S)
    # Prose only: table rows (the sources table holds product and paper titles) are left out.
    prose = "\n".join(ln for ln in prose.splitlines() if not ln.startswith("|"))
    assert "**" not in prose
    assert not re.search("[\u2018\u2019\u201c\u201d]", prose)
    assert not re.search("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2b00-\u2bff]", prose)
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


def test_how_it_works_and_dictionary_state_the_twin_and_comparability_rules():
    how = _read("docs/how-it-works.md")
    dictionary = (REPO_ROOT / "docs" / "data_dictionary.md").read_text(encoding="utf-8")
    for text in (how, dictionary):
        assert "twin_of" in text
        assert "not a ranking across exercises" in text


def _anchors(path):
    """The anchors GitHub gives the headings of a Markdown file."""
    text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
    heads = re.findall(r"^#+ (.+)$", text, flags=re.M)
    return {re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-") for h in heads}


@pytest.mark.parametrize("page", PAGES + ["docs/data_dictionary.md", "how-to/05-hex-body-map/README.md"])
def test_internal_links_reach_a_file_and_a_heading(page):
    source = REPO_ROOT / page
    for target in re.findall(r"\]\(([^)\s]+)\)", _read(page)):
        if re.match(r"https?://", target):
            continue
        name, _, anchor = target.replace("%20", " ").partition("#")
        path = (source.parent / name).resolve() if name else source
        assert path.exists(), target
        if anchor:
            assert anchor in _anchors(path), target


def test_readme_download_link_and_picture():
    readme = _read("README.md")
    assert "https://github.com/thialp/gym-atlas/raw/main/download/gym-atlas-library.zip" in readme
    assert (REPO_ROOT / "download" / "gym-atlas-library.zip").stat().st_size < 1_000_000  # "under 1 MB"
    picture = REPO_ROOT / "docs" / "images" / "equipment.png"
    assert "](docs/images/equipment.png)](https://github.com/thialp/gym-atlas/raw/main/download/gym-atlas-library.zip)" in readme
    assert picture.read_bytes().startswith(b"\x89PNG") and picture.stat().st_size < 400 * 1024


def test_readme_is_short():
    assert len(_read("README.md").split()) <= 260
