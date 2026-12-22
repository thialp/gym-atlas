"""Write download/gym-atlas-library/*.csv and download/gym-atlas-library.zip, the
files the front page offers, from the reference tables.

    python tools/make_library_download.py            (writes into the repo)
    python tools/make_library_download.py <root>     (writes under another root)

The CSVs have CRLF rows, as every CSV in data/ and marts/. A cell that holds a list
separates its items with ";". The zip has fixed dates and is stored without compression,
so its bytes do not depend on the day or on the zlib version of the machine.
"""
import csv
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from gym_atlas.build import build_database  # noqa: E402

NAME = "gym-atlas-library"
STATION_EXERCISES = 10
TEMPLATE = ["Leg Press", "Lat Pulldown", "Treadmill"]
ZIP_DATE = (2026, 1, 1, 0, 0, 0)


def muscles_by_type(con):
    """{equipment_type_id: (main muscle ids, other muscle ids)} for every equipment type.

    Count the type's in-scope exercises: P that name it as primary equipment, A as an
    alternative, N as also needed.
    - Support: when N > P + A, such as a bench, both lists are empty.
    - Station: else when P + A is at least STATION_EXERCISES, use P and A together.
    - Default: else use P, or A when P is empty.
    Main muscles are the prime movers of the exercises used, other muscles the rest of the
    muscles they work. Both run from the highest involvement to the lowest, then by group
    order and id. A type with no exercises has two empty lists.
    """
    result = {t: ([], []) for t, in con.execute("select equipment_type_id from dim_equipment_type").fetchall()}
    for eqt, muscle, is_main in con.execute("""
        with links as (
            select b.equipment_type_id, b.exercise_id, b.requirement
            from bridge_exercise_equipment b join dim_exercise e using (exercise_id)
            where e.in_scope
        ), counts as (
            select equipment_type_id,
                   count(distinct exercise_id) filter (where requirement = 'primary') as p,
                   count(distinct exercise_id) filter (where requirement = 'alternative') as a,
                   count(distinct exercise_id) filter (where requirement = 'also needed') as n
            from links group by equipment_type_id
        ), used as (
            select distinct l.equipment_type_id, l.exercise_id
            from links l join counts c using (equipment_type_id)
            where c.n <= c.p + c.a
              and (l.requirement = 'primary'
                   or l.requirement = 'alternative' and (c.p = 0 or c.p + c.a >= ?))
        )
        select u.equipment_type_id, f.muscle_id, bool_or(f.role = 'prime mover') as is_main
        from used u
        join fact_exercise_muscle f using (exercise_id)
        join dim_muscle m using (muscle_id)
        join dim_muscle_group g using (muscle_group_id)
        group by u.equipment_type_id, f.muscle_id, g.display_order
        order by u.equipment_type_id, max(f.involvement) desc, g.display_order, f.muscle_id
    """, [STATION_EXERCISES]).fetchall():
        result[eqt][0 if is_main else 1].append(muscle)
    return result


def library_tables(con):
    """{file name: rows, header first} for the four files of the download."""
    muscles = muscles_by_type(con)
    exercises = dict(con.execute("""
        select b.equipment_type_id, count(distinct b.exercise_id)
        from bridge_exercise_equipment b join dim_exercise e using (exercise_id)
        where e.in_scope and b.requirement in ('primary', 'alternative')
        group by b.equipment_type_id""").fetchall())
    # File order of the reference tables, read from the CSVs: a database table has no order.
    ref = REPO / "data" / "reference"
    with (ref / "dim_equipment_type.csv").open(encoding="utf-8", newline="") as f:
        types = list(csv.DictReader(f))
    with (ref / "ref_equipment_alias.csv").open(encoding="utf-8", newline="") as f:
        aliases = list(csv.DictReader(f))
    with (ref / "dim_muscle_group.csv").open(encoding="utf-8", newline="") as f:
        groups = {r["muscle_group_id"]: r["name"] for r in csv.DictReader(f)}
    with (ref / "dim_muscle.csv").open(encoding="utf-8", newline="") as f:
        muscle_rows = list(csv.DictReader(f))

    names = {t["equipment_type_id"]: [] for t in types}
    for a in aliases:
        if ";" in a["alias"]:
            raise ValueError(f"alias {a['alias']!r} holds the list separator ;")
        names[a["equipment_type_id"]].append(a["alias"])

    equipment = [["equipment_type_id", "equipment_name", "category", "description", "muscle_id",
                  "other_muscle_id", "exercise_count", "other_names"]]
    name_rows = [["name", "equipment_type_id", "equipment_name", "category", "muscle_id"]]
    for t in types:
        eqt = t["equipment_type_id"]
        main, other = (";".join(ids) for ids in muscles[eqt])
        equipment.append([eqt, t["name"], t["category"], t["description"], main, other,
                          exercises.get(eqt, 0), ";".join(n for n in names[eqt] if n != t["name"])])
        name_rows += [[n, eqt, t["name"], t["category"], main] for n in names[eqt]]
    return {
        "gym-equipment.csv": equipment,
        "gym-equipment-names.csv": name_rows,
        "muscles.csv": [["muscle_id", "common_name", "name", "muscle_group", "layer"]] + [
            [m["muscle_id"], m["common_name"], m["name"], groups[m["muscle_group_id"]], m["layer"]]
            for m in muscle_rows],
        "my-gym-template.csv": [["equipment"]] + [[n] for n in TEMPLATE],
    }


def main(root=REPO):
    con = build_database()
    tables = library_tables(con)
    con.close()
    folder = Path(root) / "download" / NAME
    folder.mkdir(parents=True, exist_ok=True)
    for file_name, rows in tables.items():
        with (folder / file_name).open("w", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\r\n").writerows(rows)
    archive = folder.parent / f"{NAME}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_STORED) as z:
        for file_name in tables:
            info = zipfile.ZipInfo(f"{NAME}/{file_name}", ZIP_DATE)
            info.create_system = 3  # the same byte on every platform
            info.external_attr = 0o644 << 16
            z.writestr(info, (folder / file_name).read_bytes())
    for file_name, rows in tables.items():
        print(f"{file_name}: {len(rows) - 1} rows")
    print(f"{archive.name}: {archive.stat().st_size} bytes")


if __name__ == "__main__":
    main(*sys.argv[1:2])
