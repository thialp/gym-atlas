"""The hex body map in the warehouse: dim_body_hex joined to the muscle data,
the "covered" rule of int_muscle_region, the muscle group colors and the docs.
The drawing itself is tested in tests/test_body_outlines.py."""
import csv
import importlib.util
import itertools
import math
import re
import xml.etree.ElementTree as ET

from gym_atlas.build import REPO_ROOT, run_data_tests

HEX_COLUMNS = [
    ("view", "VARCHAR"), ("hex_id", "VARCHAR"), ("col", "INTEGER"), ("row", "INTEGER"),
    ("side", "VARCHAR"), ("muscle_id", "VARCHAR"), ("body_part", "VARCHAR"), ("is_outline", "BOOLEAN"),
    ("depth", "DOUBLE"),
]
VIEWS = ["back", "deep_back", "deep_front", "front"]
# The neutral gray that Tableau and the artifact draw every body_part hex in.
BODY_GRAY = "#d4d4d4"
HOW_IT_WORKS = (REPO_ROOT / "docs" / "how-it-works.md").read_text(encoding="utf-8")
DICTIONARY = (REPO_ROOT / "docs" / "data_dictionary.md").read_text(encoding="utf-8")


def _one(con, sql, params=None):
    return con.execute(sql, params or []).fetchone()[0]


def _failing(con):
    return {r.name: r.failing_rows for r in run_data_tests(con)}["body_hex_rules"]


# ---- dim_body_hex in the build ------------------------------------------------

def test_dim_body_hex_is_staged_with_typed_columns(con):
    cols = con.execute("select column_name, data_type from information_schema.columns "
                       "where table_name = 'dim_body_hex' order by ordinal_position").fetchall()
    assert cols == HEX_COLUMNS
    assert con.execute("select view, count(*) from dim_body_hex group by 1 order by 1").fetchall() == [
        (v, 7174) for v in VIEWS]


def test_depth_is_a_share_of_the_way_to_the_middle_of_each_owner(con):
    assert con.execute("select min(depth) > 0, max(depth) = 1, count(*) filter (where depth is null), "
                       "count(*) filter (where round(depth, 2) <> depth) from dim_body_hex").fetchone() == (True, True, 0, 0)
    # every owner in every view has a hex at its middle
    assert _one(con, "select count(*) from (select view, muscle_id, body_part from dim_body_hex "
                     "group by all having max(depth) < 1)") == 0
    # in every view a hex off the outline is deeper than the shallowest outline hex of its owner
    assert _one(con, "select count(*) from (select view, muscle_id, body_part, "
                     "min(depth) filter (where not is_outline) as inner_min, "
                     "min(depth) filter (where is_outline) as edge_min from dim_body_hex "
                     "group by all) where inner_min <= edge_min") == 0
    # the two halves match
    assert _one(con, "select count(*) from (select view, row, muscle_id, body_part, depth, "
                     "count(*) filter (where side = 'left') as l, count(*) filter (where side = 'right') as r "
                     "from dim_body_hex group by all) where l <> r") == 0


def test_staging_sql_uses_core_read_csv_only():
    sql = (REPO_ROOT / "sql" / "02_staging" / "dim_body_hex.sql").read_text(encoding="utf-8")
    assert "read_csv(" in sql and "columns =" in sql
    assert "read_json" not in sql and "read_csv_auto" not in sql


def test_body_hex_rules_pass_and_catch_bad_rows(con):
    assert _failing(con) == 0
    # a hex for a muscle that does not exist, and one drawn as a parent muscle
    con.execute("insert into dim_body_hex values ('front', 'x1', 0, 0, 'right', 'mus_nope', null, false, 1.0)")
    con.execute("insert into dim_body_hex values ('front', 'x2', 0, 1, 'right', 'mus_deltoid', null, false, 1.0)")
    assert _failing(con) == 2
    # a region with no hexes in its view
    con.execute("delete from dim_body_hex where view = 'back' and muscle_id = 'mus_soleus'")
    assert _failing(con) > 2


# ---- int_muscle_region: rule covered (ruling 11) -------------------------------

def test_every_region_has_hexes_in_its_view(con):
    assert _one(con, """
        select count(*) from int_muscle_region r
        where not exists (select 1 from dim_body_hex h
                          where h.view = r.view and h.muscle_id = r.region_muscle_id)
    """) == 0


def test_rectus_femoris_is_covered_by_vastus_intermedius_in_deep_front(con):
    assert _one(con, "select count(*) from dim_body_hex "
                     "where view = 'deep_front' and muscle_id = 'mus_rectus_femoris'") == 0
    assert con.execute("select region_muscle_id, rule from int_muscle_region "
                       "where muscle_id = 'mus_rectus_femoris' and view = 'deep_front'").fetchall() == [
        ("mus_vastus_intermedius", "covered")]
    assert con.execute("select region_muscle_id, rule from int_muscle_region "
                       "where muscle_id = 'mus_rectus_femoris' and view = 'front'").fetchall() == [
        ("mus_rectus_femoris", "self")]


def test_covered_rows_point_at_a_deep_leaf_shown_as_the_hidden_leaf_or_its_parent(con):
    # Pinned on purpose: a new covered row means a surface muscle vanished from a deep
    # view, so review the drawing before adding it here.
    assert con.execute("select muscle_id, view, region_muscle_id from int_muscle_region "
                       "where rule = 'covered' order by all").fetchall() == [
        ("mus_rectus_femoris", "deep_front", "mus_vastus_intermedius")]
    assert _one(con, """
        select count(*) from int_muscle_region r
        join dim_muscle s on s.muscle_id = r.muscle_id
        join dim_muscle d on d.muscle_id = r.region_muscle_id
        where r.rule = 'covered'
          and not (s.layer = 'surface' and d.layer = 'deep' and r.view like 'deep_%'
                   and d.shown_as_muscle_id in (s.muscle_id, s.part_of_muscle_id))
    """) == 0


def test_an_exercise_with_a_rectus_femoris_row_lights_vastus_intermedius_in_deep_front(con):
    """ex_multi_hip_flexion has a rectus femoris row and no other quadriceps row."""
    assert con.execute("select muscle_id from fact_exercise_muscle where exercise_id = 'ex_multi_hip_flexion' "
                       "and muscle_id in ('mus_rectus_femoris', 'mus_vastus_intermedius', "
                       "'mus_quadriceps_femoris')").fetchall() == [("mus_rectus_femoris",)]
    row = con.execute("""
        select contributing_muscle_ids from mart_library_exercise_region
        where exercise_id = 'ex_multi_hip_flexion' and view = 'deep_front'
          and region_muscle_id = 'mus_vastus_intermedius'
    """).fetchone()
    assert row == ("mus_rectus_femoris",)


def test_every_fact_row_lights_a_drawn_region_in_every_view_of_its_side(con):
    assert _one(con, """
        select count(*) from fact_exercise_muscle f
        join dim_muscle d on d.muscle_id = f.muscle_id
        join (values ('front', 'front'), ('back', 'back'), ('deep_front', 'front'), ('deep_back', 'back'))
             v(view, side) on d.view in (v.side, 'both')
        where not exists (
            select 1 from mart_library_exercise_region m
            join dim_body_hex h on h.view = m.view and h.muscle_id = m.region_muscle_id
            where m.exercise_id = f.exercise_id and m.view = v.view
              and list_contains(string_split(m.contributing_muscle_ids, '; '), f.muscle_id))
    """) == 0


def test_every_surface_leaf_of_a_deep_views_side_has_hexes_there_or_is_covered(con):
    assert _one(con, """
        select count(*) from dim_muscle d
        join (values ('deep_front', 'front'), ('deep_back', 'back')) v(view, side) on d.view in (v.side, 'both')
        where d.layer = 'surface'
          and d.muscle_id not in (select part_of_muscle_id from dim_muscle where part_of_muscle_id is not null)
          and not exists (select 1 from dim_body_hex h where h.view = v.view and h.muscle_id = d.muscle_id)
          and not exists (select 1 from int_muscle_region r
                          where r.muscle_id = d.muscle_id and r.view = v.view and r.rule = 'covered')
    """) == 0


def test_every_deep_leaf_is_deep_self_in_its_deep_view(con):
    assert _one(con, """
        select count(*) from dim_muscle d
        join (values ('deep_front', 'front'), ('deep_back', 'back')) v(view, side) on d.view in (v.side, 'both')
        where d.layer = 'deep'
          and d.muscle_id not in (select part_of_muscle_id from dim_muscle where part_of_muscle_id is not null)
          and not exists (select 1 from int_muscle_region r
                          where r.muscle_id = d.muscle_id and r.view = v.view
                            and r.region_muscle_id = d.muscle_id and r.rule = 'deep_self')
    """) == 0
    for muscle in ["mus_pectoralis_minor", "mus_vastus_intermedius", "mus_psoas_major", "mus_iliacus"]:
        assert _one(con, "select count(*) from dim_body_hex where view = 'deep_front' and muscle_id = ? "
                         "and side = 'right'", [muscle]) >= 8, muscle


def test_views_list_and_allowed_rules_change_together():
    sql = (REPO_ROOT / "sql" / "03_intermediate" / "int_muscle_region.sql").read_text(encoding="utf-8")
    rules = (REPO_ROOT / "tests" / "sql" / "muscle_region_rules.sql").read_text(encoding="utf-8")
    assert "tests/sql/muscle_region_rules.sql" in sql
    assert "'covered'" in rules


# ---- mart: a merged row pinned -------------------------------------------------

def test_merged_mart_row_takes_level_and_role_from_different_rows(con):
    """Torso rotation machine, back view: erector spinae is a stabilizer at 2 and
    multifidus (shown as erector spinae) a synergist at 1. One row: level 2, synergist."""
    assert sorted(con.execute("select muscle_id, role, involvement from fact_exercise_muscle "
                              "where exercise_id = 'ex_torso_rotation_machine' "
                              "and muscle_id in ('mus_erector_spinae', 'mus_multifidus')").fetchall()) == [
        ("mus_erector_spinae", "stabilizer", 2), ("mus_multifidus", "synergist", 1)]
    assert con.execute("""
        select exercise_name, region_name, muscle_group_id, level, role, contributing_muscle_ids,
               contributing_count
        from mart_library_exercise_region
        where exercise_id = 'ex_torso_rotation_machine' and view = 'back'
          and region_muscle_id = 'mus_erector_spinae'
    """).fetchall() == [("Torso rotation machine", "erector spinae", "grp_lower_back", 2, "synergist",
                         "mus_erector_spinae; mus_multifidus", 2)]


# ---- colors --------------------------------------------------------------------

_MACHADO = {  # Machado, Oliveira and Fernandes (2009), severity 1.0, linear RGB
    "protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216],
               [-0.003882, -0.048116, 1.051998]],
    "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413],
               [-0.011820, 0.042940, 0.968881]],
    "tritan": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602],
               [0.004733, 0.691367, 0.303900]],
}


def _lin(h):
    s = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in s]


def _contrast(a, b):
    def lum(h):
        r, g, bl = _lin(h)
        return 0.2126 * r + 0.7152 * g + 0.0722 * bl
    hi, lo = sorted([lum(a), lum(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _oklab(rgb):
    r, g, b = rgb
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def _delta_e(a, b, kind=None):
    """OKLab distance x 100, under simulated color vision when kind is given."""
    def sim(h):
        rgb = _lin(h)
        if kind is None:
            return rgb
        return [min(1, max(0, sum(m * c for m, c in zip(row, rgb)))) for row in _MACHADO[kind]]
    return 100 * math.dist(_oklab(sim(a)), _oklab(sim(b)))


def _colors(con):
    return dict(con.execute("select muscle_group_id, color from dim_muscle_group order by display_order").fetchall())


def _touching_groups(con):
    """Pairs of muscle groups whose hexes are neighbors in some view (offset rows,
    odd rows shifted right)."""
    return con.execute("""
        with m as (
            select h.view, h.col, h."row", d.muscle_group_id as g
            from dim_body_hex h join dim_muscle d on d.muscle_id = h.muscle_id
        ), n(dc, dr, odd) as (
            values (-1, 0, 0), (1, 0, 0), (-1, -1, 0), (0, -1, 0), (-1, 1, 0), (0, 1, 0),
                   (-1, 0, 1), (1, 0, 1), (0, -1, 1), (1, -1, 1), (0, 1, 1), (1, 1, 1)
        )
        select distinct least(a.g, b.g), greatest(a.g, b.g)
        from m a join n on n.odd = a."row" % 2
        join m b on b.view = a.view and b.col = a.col + n.dc and b."row" = a."row" + n.dr
        where a.g <> b.g
        order by 1, 2
    """).fetchall()


def test_every_group_has_a_distinct_hex_color(con):
    colors = _colors(con)
    assert len(colors) == 13
    assert all(re.fullmatch(r"#[0-9a-f]{6}", c or "") for c in colors.values()), colors
    assert len(set(colors.values())) == 13
    # every two groups differ in normal vision
    assert min(_delta_e(a, b) for a, b in itertools.combinations(colors.values(), 2)) >= 8


def test_group_colors_stand_out_from_the_body_gray(con):
    for group, color in _colors(con).items():
        assert _contrast(color, BODY_GRAY) >= 3.0, (group, color, round(_contrast(color, BODY_GRAY), 2))


def test_groups_that_touch_on_the_body_differ_for_colorblind_readers(con):
    """Touching groups: OKLab delta E x 100 of at least 8 under protan, deutan and
    tritan simulation and at least 15 in normal vision."""
    colors = _colors(con)
    pairs = _touching_groups(con)
    assert len(pairs) >= 15
    for a, b in pairs:
        ca, cb = colors[a], colors[b]
        assert _delta_e(ca, cb) >= 15, (a, b)
        for kind in _MACHADO:
            assert _delta_e(ca, cb, kind) >= 8, (a, b, kind, round(_delta_e(ca, cb, kind), 1))


def _render_module():
    spec = importlib.util.spec_from_file_location("render_body", REPO_ROOT / "tools" / "render_body.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_renderer_draws_every_body_part_in_the_readme_body_gray(tmp_path):
    render = _render_module()
    assert render.BODY_COLOR == BODY_GRAY
    assert not hasattr(render, "PART_COLOR")
    hexes = tmp_path / "hex.csv"
    rows = [("front", "front-000-0000", 0, 0, "right", "", "head", "true", "1.00"),
            ("front", "front-001-0000", 1, 0, "center", "", "body", "true", "1.00"),
            ("front", "front-002-0000", 2, 0, "left", "", "knee", "true", "1.00"),
            ("front", "front-001-0002", 1, 2, "center", "mus_rectus_abdominis", "", "true", "1.00")]
    with hexes.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([c for c, _ in HEX_COLUMNS])
        w.writerows(rows)
    out = tmp_path / "body.svg"
    render.main([str(hexes), str(out)])
    fill = {p.get("data-hex"): p.get("fill") for p in ET.parse(out).getroot().iter("{http://www.w3.org/2000/svg}polygon")
            if p.get("data-hex")}
    assert [fill[r[1]] for r in rows[:3]] == [BODY_GRAY] * 3
    assert fill["front-001-0002"] != BODY_GRAY


# ---- docs ----------------------------------------------------------------------

def _section(heading):
    start = HOW_IT_WORKS.index(heading)
    end = HOW_IT_WORKS.find("\n## ", start + len(heading))
    return HOW_IT_WORKS[start:end if end != -1 else len(HOW_IT_WORKS)]


def test_how_it_works_has_a_hex_body_map_section():
    section = _section("## Hex body map")
    for text in ["dim_body_hex", "front", "back", "deep_front", "deep_back",
                 "x = col + 0.5 * (row % 2)", "y = -row * 0.866", "mart_library_exercise_region",
                 "region_muscle_id", "Gray's Anatomy", "public domain", BODY_GRAY, "layer"]:
        assert text in section, text
    for word in ["delve", "tapestry", "testament", "pivotal", "vibrant", "crucial", "foster", "leverage",
                 "enhance", "showcase", "underscore", "multifaceted", "robust", "landscape", "stands as",
                 "serves as", "boasts", "features", "**"]:
        assert word not in section.lower(), word
    assert not re.search(r"\w+ing\.(\s|$)", section), re.findall(r"[^.]*\w+ing\.(?:\s|$)", section)
    for text in [
        "Groups whose hexes touch on the body differ by at least 8 (OKLab delta E x 100) under simulated "
        "protan, deutan and tritan vision, and by at least 15 in normal vision.",
        "Some pairs that never touch are closer, so legends and tooltips show the group name.",
        "dim_muscle_group.color is the same in the deep views",
        "the higher the level, the stronger the fill (1 low, 2 moderate, 3 high)",
        "continuous (green) pills",
        "solid single-color PNG with a transparent background",
        "Edit Colors",
        ".tps",
        'IF ISNULL([lit level]) THEN "none" ELSE ATTR([muscle_group_id]) END',
    ]:
        assert " ".join(text.split()) in " ".join(section.split()), text


def test_how_it_works_names_every_library_mart_and_the_body_table():
    line = next(l for l in HOW_IT_WORKS.splitlines() if "library marts" in l)
    assert "Three library marts" in line
    for name in ["mart_library_exercise_muscle", "mart_library_coverage", "mart_library_exercise_region",
                 "dim_body_hex"]:
        assert name in line, name


def test_dictionary_documents_the_body_tables_and_the_five_rules():
    for table in ["dim_body_hex", "int_muscle_region", "mart_library_exercise_region"]:
        assert f"## {table}" in DICTIONARY, table
    rollup = DICTIONARY[DICTIONARY.index("## int_muscle_region"):]
    rollup = rollup[:rollup.index("\n## ", 5)]
    for sentence in [
        "self: a surface leaf drawn in the view, as itself.",
        "deep_self: a deep leaf in its deep view, as itself.",
        "shown_as: a deep muscle in a surface view, as its shown_as_muscle_id, or that muscle's drawn "
        "parts when it has parts.",
        "covered: a surface leaf with no hexes in a deep view, because a deep muscle is drawn over all of "
        "it there, as the deep leaves whose shown_as_muscle_id is that leaf or its parent (rectus femoris "
        "as vastus intermedius in deep_front).",
        "part: a parent, as every region its parts light in the view",
    ]:
        assert sentence in rollup, sentence
    assert rollup.count("part: a") == 1
    hexes = DICTIONARY[DICTIONARY.index("## dim_body_hex"):]
    depth_row = next(l for l in hexes.splitlines() if l.startswith("| depth |"))
    assert "DOUBLE" in depth_row and "lighter in its middle and darker at its edge" in depth_row
    mart = DICTIONARY[DICTIONARY.index("## mart_library_exercise_region"):]
    group_row = next(l for l in mart.splitlines() if l.startswith("| muscle_group_id |"))
    assert "the region's group" in group_row and "supraspinatus" in group_row


def test_how_it_works_names_no_internal_plan_and_no_opacity_shelf():
    for page in ("README.md", "docs/how-it-works.md", "docs/sources.md", "docs/add-equipment.md"):
        text = (REPO_ROOT / page).read_text(encoding="utf-8")
        assert not re.search(r"\b(plan|Plan) 0\d\b|\bTask \d\b|\bruling\b", text), page
        assert "Opacity" not in text, page
    section = _section("## Hex body map")
    assert "how-to/05-hex-body-map/README.md" in section and "the coming Tableau How-To" not in section
    assert "three shades" in section and "sequential palette" in section


def test_how_it_works_intro_lists_the_body_map():
    intro = _section("## What it is")
    assert "Today it holds" in intro and "hex body map" in intro
    assert "a drawing of every equipment type" in intro and "plan builder" in intro
    assert "five things" not in intro


def test_outline_format_example_has_no_empty_view():
    doc = (REPO_ROOT / "tools" / "body" / "outline_format.md").read_text(encoding="utf-8")
    assert '"back": []' not in doc and '": []' not in doc
