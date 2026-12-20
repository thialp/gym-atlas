import pytest
from gym_atlas.build import build_database

@pytest.mark.parametrize("raw,expected", [
    ("Leg-Press", "leg press"),
    ("  Seated  LEG curls ", "seated leg curls"),
    ("Pec Deck / Rear Delt", "pec deck rear delt"),
    ("Hammer Strength Iso-Lateral Row", "hammer strength iso lateral row"),
    ("Lat pulldown (cable)", "lat pulldown cable"),
    ("Élliptique", "elliptique"),
    ("Presse à cuisses", "presse a cuisses"),
])
def test_normalize_name(raw, expected):
    con = build_database()
    assert con.execute("select normalize_name(?)", [raw]).fetchone()[0] == expected


@pytest.mark.parametrize("raw,expected", [
    ("seated leg curls", "seated leg curl"),
    ("hip abductors", "hip abductor"),
    ("abs bench", "abs bench"),
    ("dips", "dip"),
    ("selection 900 adductors", "selection 900 adductor"),
    # -es plurals after ss, x, ch, sh drop "es", so they meet the singular of the base word
    ("triceps presses", "tricep pres"),
    ("triceps press", "tricep pres"),
    ("benches", "bench"),
    ("boxes", "box"),
    ("raises", "raise"),
])
def test_singular_name(raw, expected):
    con = build_database()
    assert con.execute("select singular_name(?)", [raw]).fetchone()[0] == expected
