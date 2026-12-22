"""Write docs/images/equipment.png, the picture on the front page: 24 of the equipment
drawings in a grid, each with its name, and the number of machines in the library.

    python tools/make_equipment_picture.py

It needs playwright with chromium, which the build and the tests do not use, so it is
run by hand when a drawing in the grid or the number of machines changes.
"""
import csv
import html
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DRAWINGS = REPO / "data" / "reference" / "images" / "equipment"
OUT = REPO / "docs" / "images" / "equipment.png"
SHOWN = [
    "eqt_leg_press_seated", "eqt_leg_extension", "eqt_leg_curl_seated", "eqt_hip_abduction",
    "eqt_calf_raise_standing", "eqt_squat_hack",
    "eqt_chest_press", "eqt_pec_fly_rear_delt", "eqt_shoulder_press", "eqt_lateral_raise",
    "eqt_biceps_curl", "eqt_abdominal_crunch",
    "eqt_lat_pulldown", "eqt_row_seated_cable", "eqt_cable_crossover", "eqt_hip_thrust",
    "eqt_pull_up_dip_assisted", "eqt_back_extension_bench",
    "eqt_treadmill", "eqt_elliptical", "eqt_rower", "eqt_stair_climber",
    "eqt_bike_upright", "eqt_dumbbells",
]


def page():
    with (REPO / "data" / "reference" / "dim_equipment_type.csv").open(encoding="utf-8", newline="") as f:
        names = {r["equipment_type_id"]: r["name"] for r in csv.DictReader(f)}
    cells = "".join(
        f"<figure>{(DRAWINGS / f'{t}.svg').read_text(encoding='utf-8')}"
        f"<figcaption>{html.escape(names[t][0].upper() + names[t][1:])}</figcaption></figure>"
        for t in SHOWN)
    return f"""<!DOCTYPE html><meta charset="utf-8"><style>
body {{ margin: 0; width: 1500px; background: #fff; color: #2b3445; font-family: "Liberation Sans", Arial, sans-serif; }}
main {{ padding: 36px; }}
p {{ margin: 0 0 24px 6px; font-size: 38px; font-weight: 700; }}
p span {{ font-weight: 400; color: #5b667a; }}
div {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 14px; }}
figure {{ margin: 0; padding: 12px 8px 14px; background: #f3f5f8; border-radius: 12px; text-align: center; }}
svg {{ width: 184px; height: 184px; display: block; margin: 0 auto 8px; }}
figcaption {{ font-size: 21px; line-height: 25px; height: 50px; display: flex; align-items: center; justify-content: center; }}
</style><main><p>{len(names)} machines <span>and the muscles they work. Here are {len(SHOWN)} of them.</span></p>
<div>{cells}</div></main>"""


def main():
    from playwright.sync_api import sync_playwright
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": 1500, "height": 600})
        tab.set_content(page())
        tab.locator("body").screenshot(path=str(OUT))
        browser.close()
    print(f"{OUT.relative_to(REPO)}: {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
