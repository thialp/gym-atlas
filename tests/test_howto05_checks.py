"""How-To #5: every number the guide states is replayed from the data by tools/howto05_checks.py,
and every phrase that script prints is in how-to/05-hex-body-map/GUIDE.md."""
import importlib.util
import os
import re

import pytest

from gym_atlas.build import REPO_ROOT

LESSON = REPO_ROOT / "how-to" / "05-hex-body-map"
FOOTNOTE = ("Muscle outlines drawn by Gym Atlas from Gray's Anatomy (1918, public domain); muscle ids from Uberon "
            "(CC BY 3.0). Built by a data analyst, not a physician or anatomist. This is a Tableau map-layers exercise; "
            "do not use it for medical, clinical or research work. Found a wrong name or shape? Open an issue on GitHub.")
BANNED = ["delve", "tapestry", "testament", "pivotal", "vibrant", "crucial", "foster", "leverage", "enhance",
          "showcase", "underscore", "multifaceted", "robust", "landscape", "serves as", "stands as", "boasts"]
ING_NOUNS = {"string", "setting", "nothing", "anything", "everything", "something", "thing", "missing", "shading", "during", "bring"}
STEP_SHEETS = [
    "Step 1 · Connect", "Step 2 · Muscle layer", "Step 3 · Group colors", "Step 4 · Surface or deep",
    "Step 5 · Tooltip", "Step 6 · Click to pick", "Step 7 · Pop-out", "Step 8 · Tick list", "Step 9 · Reset",
    "Step 10 · Level 1 checkpoint", "Step 11 · Hex shading", "Step 12 · Callouts", "Step 13 · One side or both",
    "Step 14 · Finished page",
]


def _load():
    spec = importlib.util.spec_from_file_location("howto05_checks", REPO_ROOT / "tools" / "howto05_checks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECKS = _load()
GUIDE = (LESSON / "GUIDE.md").read_text(encoding="utf-8")
README = (LESSON / "README.md").read_text(encoding="utf-8")
# a pipe inside a table cell is written \| in Markdown; compare without the backslash
PLAIN = GUIDE.replace("\\|", "|")
CLAIMS = CHECKS.checks()


def _prose(text):
    """the text without code blocks, inline code, links' addresses and html comments"""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", "", text)
    return re.sub(r"\]\([^)]*\)", "]", text)


@pytest.mark.parametrize("label,phrase", CLAIMS, ids=[label for label, _ in CLAIMS])
def test_every_printed_number_is_in_the_guide(label, phrase):
    assert phrase.replace("\\|", "|") in PLAIN, f"{label}: the guide does not say {phrase!r}"


def test_claims_cover_the_guide_examples():
    labels = {label for label, _ in CLAIMS}
    assert len(labels) == len(CLAIMS), "two claims share a label"
    for needed in ("GeoJSON features", "tick Shoulders", "untick Front delt", "mus_supraspinatus in Surface mode",
                   "abs, one side", "a row keyed mus_deltoid"):
        assert needed in labels


def test_main_prints_one_line_per_claim(capsys):
    CHECKS.main()
    lines = capsys.readouterr().out.strip().split("\n")
    assert lines == [f"{label}: {phrase}" for label, phrase in CLAIMS]


@pytest.mark.parametrize("name", ["Common Name", "Muscle Name", "Callout Common", "Callout Name", "Group Name", "Geo Anchor", "Row Parts"])
def test_long_formulas_match_the_data(name):
    """the CASE formulas that carry names and part lists are the data files, line for line"""
    block = f"```\n// {name}\n{CHECKS.generated_formulas()[name]}\n```"
    assert block in GUIDE


def test_parent_file_reaches_every_part():
    """review focus 5: a file keyed by mus_deltoid joins all three delts through part_of_muscle_id"""
    phrase = dict(CLAIMS)["a row keyed mus_deltoid"]
    assert phrase == "3 parts (front delt, side delt, rear delt)"
    assert "IFNULL([part_of_muscle_id], [muscle_id])" in GUIDE
    assert phrase in README


def test_center_pieces_light_with_either_side():
    """review focus 1: the center column of the abs lights with Left and with Right"""
    assert dict(CLAIMS)["abs, one side"] == "2 pieces light with Right and 2 with Left"
    assert '[p_Side] = "Both" OR [side] = "center" OR [side] = LOWER([p_Side])' in GUIDE


def test_series_format():
    for sheet in STEP_SHEETS:
        assert f"**{sheet}**" in GUIDE, sheet
    for n in range(1, 15):
        section = re.search(rf"^### Step {n}: .*?(?=^### Step |^## |\Z)", GUIDE, flags=re.S | re.M)
        assert section, f"Step {n} has no section"
        for part in ("**Why.**", "**Do.**", "**You should see**", "**Try it.**"):
            assert part in section.group(0), f"Step {n} lacks {part}"
    for heading in ("## 0. Get ready", "### 0.1 Download the files", "### 0.2 Install the shapes", "### 0.3 Connect the data",
                    "### 0.4 The moves you'll repeat", "## Use it on your own data", "## Checks",
                    "## Why it works this way", "## Files in this folder", "### The data, column by column"):
        assert f"\n{heading}\n" in GUIDE, heading
    assert "Restart Tableau after installing shapes, since Tableau loads shapes at launch." in GUIDE


def test_synced_to_the_final_workbook():
    """names the final workbook dropped are gone, and no formula is left marked as unchecked"""
    assert "check against stage 2" not in GUIDE
    for gone in ("Second Line", "Item Label", "Foot Text", "Page · Foot", "Level 1 · The body", "Level 2 · Shading and callouts",
                 "Page · Body 2", "Page · List 2", "Page · Reset 2", "Page · Layer 2", "Page · Back 2", "Page · Note", "Drawn Note",
                 "Selected Count", "Step 10 · Finished page", "Finished Level 2 page", "Navigation", "// Indent", "[Indent]"):
        assert gone not in GUIDE, gone
        assert gone not in README, gone
    for needed in ("// Sub Line", "// Name Indent", "// Layer Word", "// Geo Anchor", "// Back Shape", "**Page · Back**",
                   "Map > Map Options", "Presentation Mode", "Layers** button", "**The hex body map**",
                   "Pick (Step 10 · Level 1 checkpoint)", "Hex body map.twbx"):
        assert needed in GUIDE, needed


def test_page_zone_positions():
    """the final layout: title and a one-line intro above the map card, map card and list at their final positions"""
    for row in ("| Page · Body | 28 | 76 | 720 | 712 |", "| Page · Back | 28 | 88 | 92 | 32 |", "| Page · Layer | 838 | 105 | 155 | 32 |",
                "| Page · Side | 1003 | 105 | 268 | 32 |", "pill_on_wide.png", "47 files", "| Page · Reset | 1280 | 105 | 71 | 32 |",
                "| Page · List | 785 | 192 | 582 | 548 |", "at x 28, y 8, 720 wide and 36 high", "at x 28, y 44, 1344 wide and 20 high",
                "How-To session: hex shapes on Tableau map layers. Click a muscle or tick a name to pick it.", "(x 764, y 86, 608 × 700)"):
        assert row in GUIDE, row


def test_map_options_only_on_the_dashboard():
    """map settings on a worksheet stopped clicks and tooltips on the step sheets: the click is in Step 14 only"""
    step14 = GUIDE[GUIDE.index("### Step 14: the finished page"):GUIDE.index("## Use it on your own data")]
    assert "Map > Map Options" in step14 and "Layers** button" in step14
    assert GUIDE.count("Map > Map Options") == 1


@pytest.mark.skipif(os.environ.get("GYM_ATLAS_RELEASE") != "1",
                    reason="the Tableau Public link and the finished image are added at publish; set GYM_ATLAS_RELEASE=1 to enforce")
@pytest.mark.parametrize("name", ["GUIDE.md", "README.md"])
def test_no_placeholder_at_release(name):
    text = GUIDE if name == "GUIDE.md" else README
    assert "goes here" not in text, f"{name}: the live link placeholder is still in"
    assert "<!-- live link" not in text, f"{name}: the live link comment is still in"
    for needed in ("hex-body-map-files.zip", "Hex body map.twbx", "images/finished.jpg"):
        assert (LESSON / needed).exists(), f"{needed} is not in the lesson folder"


def test_footnote_verbatim():
    assert FOOTNOTE in GUIDE
    assert FOOTNOTE.replace("Open an issue on GitHub.", "[Open an issue on GitHub](https://github.com/thialp/gym-atlas/issues).") in GUIDE
    assert FOOTNOTE.replace("Open an issue on GitHub.", "[Open an issue on GitHub](https://github.com/thialp/gym-atlas/issues).") in README


@pytest.mark.parametrize("name", ["GUIDE.md", "README.md"])
def test_writing_rules(name):
    text = GUIDE if name == "GUIDE.md" else README
    prose = _prose(text)
    assert not re.search("[\u2018\u2019\u201c\u201d]", text), f"{name}: curly quotes"
    found = [w for w in BANNED if re.search(rf"\b{w}", prose, flags=re.I)]
    assert not found, f"{name}: banned words {found}"
    # no sentence that ends on an -ing word, and none that trails off in an -ing clause after a comma
    last = [w for w in re.findall(r"\b(\w+ing)[.!?](?=\s|$)", prose) if w.lower() not in ING_NOUNS]
    assert not last, f"{name}: sentences that end in -ing: {last[:3]}"
    trailing = [m for m in re.findall(r", (\w+ing)\b[^.,;:!?\n]*[.!?](?=\s|$)", prose) if m.lower() not in ING_NOUNS]
    assert not trailing, f"{name}: sentences that trail off in an -ing clause: {trailing[:3]}"
    assert not re.search(r"\bnot\b[^.\n]{0,40}\bbut\b", prose, flags=re.I), f"{name}: a 'not X but Y' sentence"
    for line in text.split("\n"):
        heading = re.match(r"^#{1,4} (.+)$", line)
        if heading:      # sentence case: after the first word, capitals only on names and on Level, Step, Part
            words = [w for w in re.sub(r"`[^`]*`", "", heading.group(1)).split() if w[:1].isalpha()][1:]
            shouting = [w for w in words if w[:1].isupper() and w.strip(":,") not in ("Tableau", "Level", "Step", "Part", "GitHub")]
            assert not shouting, f"{name}: heading not in sentence case: {line}"


DATA_FILES = ("body_layers.geojson", "body_list_slots.csv", "dim_muscle.csv", "dim_muscle_group.csv")
REF = REPO_ROOT / "data" / "reference"


def test_data_copies_equal_the_reference():
    """review I5: the lesson's CSVs, the zip's data/ and the workbook's Data/data/ are data/reference, byte for byte"""
    import zipfile
    assert not (LESSON / "data" / "body_layers.geojson").exists(), "the GeoJSON lives in data/reference only"
    for f in DATA_FILES[1:]:
        assert (LESSON / "data" / f).read_bytes() == (REF / f).read_bytes(), f"how-to data/{f}"
    with zipfile.ZipFile(LESSON / "hex-body-map-files.zip") as z:
        for f in DATA_FILES:
            assert z.read(f"data/{f}") == (REF / f).read_bytes(), f"zip data/{f}"
    with zipfile.ZipFile(LESSON / "Hex body map.twbx") as z:
        for f in DATA_FILES:
            assert z.read(f"Data/data/{f}") == (REF / f).read_bytes(), f"twbx Data/data/{f}"


def _workbook_formulas():
    """caption -> formulas of every calculation in the packaged .twb, internal names turned back into captions"""
    import html
    import zipfile
    with zipfile.ZipFile(LESSON / "Hex body map.twbx") as z:
        twb = z.read("Hex body map.twb").decode("utf-8")
    cols = re.findall(r"<column caption='([^']*)' datatype='[^']*'(?: default-format='[^']*')? name='\[([^\]]+)\]'[^>]*>\s*"
                      r"<calculation class='tableau' formula='([^']*)'", twb)
    names = {internal: html.unescape(cap) for cap, internal, _ in cols}
    out = {}
    for cap, internal, formula in cols:
        f = html.unescape(formula)
        f = re.sub(r"\[Parameters\]\.\[([^\]]+)\]", lambda m: "[" + names.get(m.group(1), m.group(1)) + "]", f)
        f = re.sub(r"\[(Calculation_\d+)\]", lambda m: "[" + names[m.group(1)] + "]", f)
        if internal.startswith("Calculation_"):
            out.setdefault(html.unescape(cap), set()).add(f.split("\n", 1)[1] if f.startswith("// ") else f)   # a name can sit in both data sources
    return out


def test_guide_formulas_equal_the_packaged_workbook():
    """review M9: every // Name block of GUIDE.md is the calculation of that name in Hex body map.twbx"""
    book = _workbook_formulas()
    blocks = re.findall(r"```\n// ([^\n]+)\n(.*?)\n```", GUIDE, flags=re.S)
    assert len(blocks) >= 60
    guide_only = {"Join Id", "Picked In My Data"}
    for name, formula in blocks:
        if name in guide_only:
            continue
        assert name in book, f"{name} is in the guide, not in the workbook"
        assert formula in book[name], f"{name}: the guide and the workbook differ"
