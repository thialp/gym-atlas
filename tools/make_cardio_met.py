"""Write data/reference/ref_cardio_met.csv: MET values for the cardio equipment
types, from the 2024 Adult Compendium of Physical Activities (src_compendium_2024).

    python tools/make_cardio_met.py            (writes into the repo)
    python tools/make_cardio_met.py <root>     (writes under another root)

Importing this file writes nothing; tests read PUBLISHED and NO_ENTRY from it.

Rules
- PUBLISHED is the frozen copy of the Compendium codes and MET values as read,
  each with where it was read: the section of the 2024 PDF
  (pacompendium.com/wp-content/uploads/2024/01/2024-adult-compendium_1_2024.pdf)
  and the activity page on pacompendium.com. The PDF text as read has no
  printed page numbers, so the reference names the section and the page URL.
  A MET value is never changed, rounded, averaged or combined; ROWS take the
  value from PUBLISHED, so it is typed once.
- Level treadmill walking: the activity page numbers these rows 17340 to 17367;
  the January 2024 PDF numbers the same rows (same speeds, same METs) 17342 to
  17368 and prints 17350 twice (also for a non-treadmill row). The page codes
  are used, so each code is unique; each reference names the PDF code.
- A row is kept only when the Compendium names the machine or the activity
  done on it (treadmill, curved treadmill, elliptical, stationary rowing, ski
  ergometer, stair treadmill, stationary bicycle, spin class, indoor cycle
  ergometer, Airdyne, arm ergometer). Rows that do not name the machine are not
  attached to it: running by speed is not given to the treadmill.
- Stationary bicycling rows name no bike form, so they go to the upright bike
  only, never copied to the recumbent bike or the indoor cycle.
- is_estimated is true for a code the Compendium shows in red: its legend says
  red codes are estimated MET values, all others are supported by published
  literature. ESTIMATED lists those codes, read on the activity pages
  (Dec 20, 2026); the MET value itself is unchanged.
- activity_description is our own short wording of the activity and its speed,
  watts or effort.
- exercise_id is set when one cardio exercise in dim_exercise is plainly the
  activity on that machine (treadmill walking rows to ex_treadmill_walking);
  empty when none is (backwards walking, curved treadmill walking, air bike
  arms only).
"""
import csv
import sys
from pathlib import Path

SOURCE = "src_compendium_2024"
PDF = "2024 PDF"
WALK = "pacompendium.com/walking/"
RUN = "pacompendium.com/running/"
BIKE = "pacompendium.com/bicycling/"
COND = "pacompendium.com/conditioning-exercise/"

# code: (MET as published, where it was read)
PUBLISHED = {
    # Walking (17): treadmill rows
    "17340": ("2.1", f"{WALK}; {PDF}, Walking, code 17360"),
    "17343": ("2.3", f"{WALK}; {PDF}, Walking, code 17364"),
    "17346": ("2.8", f"{WALK}; {PDF}, Walking, code 17368"),
    "17349": ("3.0", f"{WALK}; {PDF}, Walking, code 17342"),
    "17352": ("3.5", f"{WALK}; {PDF}, Walking, code 17346"),
    "17355": ("3.8", f"{WALK}; {PDF}, Walking, code 17350"),
    "17358": ("4.8", f"{WALK}; {PDF}, Walking, code 17354"),
    "17361": ("5.8", f"{WALK}; {PDF}, Walking, code 17358"),
    "17364": ("6.8", f"{WALK}; {PDF}, Walking, code 17362"),
    "17367": ("8.3", f"{WALK}; {PDF}, Walking, code 17366"),
    "17382": ("3.3", f"{WALK}; {PDF}, Walking"),
    "17475": ("7.8", f"{WALK}; {PDF}, Walking"),
    "17455": ("8.3", f"{WALK}; {PDF}, Walking"),
    # Running (12): curved treadmill rows
    "12405": ("5.3", f"{RUN}; {PDF}, Running"),
    "12408": ("6.5", f"{RUN}; {PDF}, Running"),
    "12410": ("11.0", f"{RUN}; {PDF}, Running"),
    "12412": ("12.0", f"{RUN}; {PDF}, Running"),
    "12414": ("14.0", f"{RUN}; {PDF}, Running"),
    "12416": ("16.8", f"{RUN}; {PDF}, Running"),
    # Bicycling (01): stationary rows
    "01200": ("6.8", f"{BIKE}; {PDF}, Bicycling"),
    "01210": ("3.5", f"{BIKE}; {PDF}, Bicycling"),
    "01214": ("4.0", f"{BIKE}; {PDF}, Bicycling"),
    "01216": ("5.0", f"{BIKE}; {PDF}, Bicycling"),
    "01218": ("5.8", f"{BIKE}; {PDF}, Bicycling"),
    "01220": ("6.0", f"{BIKE}; {PDF}, Bicycling"),
    "01224": ("6.8", f"{BIKE}; {PDF}, Bicycling"),
    "01228": ("8.0", f"{BIKE}; {PDF}, Bicycling"),
    "01232": ("10.3", f"{BIKE}; {PDF}, Bicycling"),
    "01236": ("10.8", f"{BIKE}; {PDF}, Bicycling"),
    "01240": ("12.5", f"{BIKE}; {PDF}, Bicycling"),
    "01244": ("13.8", f"{BIKE}; {PDF}, Bicycling"),
    "01248": ("16.3", f"{BIKE}; {PDF}, Bicycling"),
    "01270": ("9.0", f"{BIKE}; {PDF}, Bicycling"),
    "01290": ("8.8", f"{BIKE}; {PDF}, Bicycling"),
    # Conditioning Exercise (02)
    "02048": ("5.0", f"{COND}; {PDF}, Conditioning Exercise"),
    "02049": ("9.0", f"{COND}; {PDF}, Conditioning Exercise"),
    "02065": ("9.3", f"{COND}; {PDF}, Conditioning Exercise"),
    "02070": ("7.3", f"{COND}; {PDF}, Conditioning Exercise"),
    "02071": ("5.0", f"{COND}; {PDF}, Conditioning Exercise"),
    "02072": ("7.5", f"{COND}; {PDF}, Conditioning Exercise"),
    "02073": ("11.0", f"{COND}; {PDF}, Conditioning Exercise"),
    "02074": ("14.0", f"{COND}; {PDF}, Conditioning Exercise"),
    "02082": ("10.5", f"{COND}; {PDF}, Conditioning Exercise"),
    "02084": ("18.0", f"{COND}; {PDF}, Conditioning Exercise"),
    "02115": ("2.8", f"{COND}; {PDF}, Conditioning Exercise"),
    "02116": ("2.0", f"{COND}; {PDF}, Conditioning Exercise"),
    "02117": ("2.8", f"{COND}; {PDF}, Conditioning Exercise"),
    "02118": ("3.5", f"{COND}; {PDF}, Conditioning Exercise"),
    "02119": ("4.3", f"{COND}; {PDF}, Conditioning Exercise"),
}

# Codes used here that the activity pages show in red (estimated MET values).
# Walking, bicycling and conditioning exercise: none of the codes used is red.
ESTIMATED = {"12412"}

WALKING = "ex_treadmill_walking"
CURVED_RUN = "ex_curved_treadmill_running"
UPRIGHT = "ex_upright_bike"

# equipment_type_id, compendium_code, activity_description (our words), exercise_id
ROWS = [
    ("eqt_treadmill", "17340", "Treadmill walk, below 1.0 mph, no incline", WALKING),
    ("eqt_treadmill", "17343", "Treadmill walk, 1.0 mph, no incline", WALKING),
    ("eqt_treadmill", "17346", "Treadmill walk, 1.2 to 1.9 mph, no incline", WALKING),
    ("eqt_treadmill", "17349", "Treadmill walk, 2.0 to 2.4 mph, no incline", WALKING),
    ("eqt_treadmill", "17352", "Treadmill walk, 2.5 to 2.9 mph, no incline", WALKING),
    ("eqt_treadmill", "17355", "Treadmill walk, 3.0 to 3.4 mph, no incline", WALKING),
    ("eqt_treadmill", "17358", "Treadmill walk, 3.5 to 3.9 mph, no incline", WALKING),
    ("eqt_treadmill", "17361", "Treadmill walk, 4.0 to 4.4 mph, no incline", WALKING),
    ("eqt_treadmill", "17364", "Treadmill walk, 4.5 to 4.9 mph, no incline", WALKING),
    ("eqt_treadmill", "17367", "Treadmill walk, 5.0 to 5.5 mph, no incline", WALKING),
    ("eqt_treadmill", "17382", "Treadmill walk downhill, 3 to 12% decline, 2.8 to 3.1 mph", WALKING),
    ("eqt_treadmill", "17475", "Treadmill walk facing backwards, 2.5 mph, 10% incline", None),
    ("eqt_treadmill_curved", "17455", "Curved treadmill walk, brisk, 3.0 to 5.0 mph", None),
    ("eqt_treadmill_curved", "12405", "Curved treadmill jog, 3.0 to 3.9 mph", CURVED_RUN),
    ("eqt_treadmill_curved", "12408", "Curved treadmill jog, 4.0 to 4.9 mph", CURVED_RUN),
    ("eqt_treadmill_curved", "12410", "Curved treadmill run, 5.0 to 5.9 mph", CURVED_RUN),
    ("eqt_treadmill_curved", "12412", "Curved treadmill run, 7.0 to 7.9 mph", CURVED_RUN),
    ("eqt_treadmill_curved", "12414", "Curved treadmill run, 8.0 to 8.9 mph", CURVED_RUN),
    ("eqt_treadmill_curved", "12416", "Curved treadmill run, 9.0 to 9.9 mph", CURVED_RUN),
    ("eqt_elliptical", "02048", "Elliptical, moderate effort", "ex_elliptical"),
    ("eqt_elliptical", "02049", "Elliptical, vigorous effort", "ex_elliptical"),
    ("eqt_rower", "02070", "Rowing machine, general, vigorous effort", "ex_rowing_machine"),
    ("eqt_rower", "02071", "Rowing machine, below 100 watts, moderate effort", "ex_rowing_machine"),
    ("eqt_rower", "02072", "Rowing machine, 100 to 149 watts, vigorous effort", "ex_rowing_machine"),
    ("eqt_rower", "02073", "Rowing machine, 150 to 199 watts, vigorous effort", "ex_rowing_machine"),
    ("eqt_rower", "02074", "Rowing machine, 200 watts or more, very vigorous effort", "ex_rowing_machine"),
    ("eqt_ski_erg", "02082", "Ski erg, double-pole pulls, slow to moderate pace", "ex_ski_erg"),
    ("eqt_ski_erg", "02084", "Ski erg, double-pole pulls, fast to all-out pace", "ex_ski_erg"),
    ("eqt_stair_climber", "02065", "Stair climber (moving staircase), general", "ex_stair_climber"),
    ("eqt_bike_upright", "01200", "Stationary bike, general", UPRIGHT),
    ("eqt_bike_upright", "01210", "Stationary bike, 25 to 30 watts, very light effort", UPRIGHT),
    ("eqt_bike_upright", "01214", "Stationary bike, 50 watts, light effort", UPRIGHT),
    ("eqt_bike_upright", "01216", "Stationary bike, 60 watts, light to moderate effort", UPRIGHT),
    ("eqt_bike_upright", "01218", "Stationary bike, 70 to 80 watts", UPRIGHT),
    ("eqt_bike_upright", "01220", "Stationary bike, 90 to 100 watts, moderate to vigorous effort", UPRIGHT),
    ("eqt_bike_upright", "01224", "Stationary bike, 101 to 125 watts", UPRIGHT),
    ("eqt_bike_upright", "01228", "Stationary bike, 126 to 150 watts", UPRIGHT),
    ("eqt_bike_upright", "01232", "Stationary bike, 151 to 199 watts", UPRIGHT),
    ("eqt_bike_upright", "01236", "Stationary bike, 200 to 229 watts, vigorous effort", UPRIGHT),
    ("eqt_bike_upright", "01240", "Stationary bike, 230 to 250 watts, very vigorous effort", UPRIGHT),
    ("eqt_bike_upright", "01244", "Stationary bike, 270 to 305 watts, very vigorous effort", UPRIGHT),
    ("eqt_bike_upright", "01248", "Stationary bike, above 325 watts, very vigorous effort", UPRIGHT),
    ("eqt_bike_indoor_cycle", "01270", "Indoor cycling (spin) class", "ex_indoor_cycle"),
    ("eqt_bike_indoor_cycle", "01290", "Indoor cycle with an interactive virtual ride", "ex_indoor_cycle"),
    ("eqt_bike_air", "02119", "Air bike, arm handles only, 40 rpm, moderate effort", None),
    ("eqt_arm_ergometer", "02115", "Arm ergometer, general, light effort", "ex_arm_ergometer"),
    ("eqt_arm_ergometer", "02116", "Arm ergometer, 15 watts", "ex_arm_ergometer"),
    ("eqt_arm_ergometer", "02117", "Arm ergometer, 25 to 30 watts", "ex_arm_ergometer"),
    ("eqt_arm_ergometer", "02118", "Arm ergometer, 45 watts", "ex_arm_ergometer"),
]

# Cardio types with no Compendium row that names the machine or its activity.
NO_ENTRY = {
    "eqt_bike_recumbent": "No recumbent row; the stationary bicycling rows name no bike form "
                          "and are not copied here.",
    "eqt_recumbent_stepper": "No recumbent stepper or seated stepping row.",
    "eqt_vertical_climber": "No climbing machine or ladder climber row.",
    "eqt_rope_trainer": "No rope pulling machine row; rope skipping is a different activity.",
    "eqt_stepper_pedal": "No pedal stepper row; the stair treadmill row is the moving staircase.",
}

# Compendium rows on a cardio machine that were read and left out, with the reason.
LEFT_OUT = {
    "02080": "Ski machine, general: does not say which machine (a ski erg or a striding ski machine).",
    "17412": "Treadmill downhill walk with Nordic poles: poles are not part of the machine.",
    "17434": "Treadmill walk carrying a 40 lb load in a set temperature: a lab condition.",
    "17438": "Treadmill walk carrying a 40 lb load in the cold: a lab condition.",
    "17492": "Treadmill walk with a walker or step-to gait: a clinical gait.",
    "01252": "Concentric-only cycling: a lab ergometer, not a gym bike.",
    "01254": "Concentric-only cycling: a lab ergometer, not a gym bike.",
    "01262": "Eccentric-only cycling: a lab ergometer, not a gym bike.",
    "01264": "Eccentric-only cycling: a lab ergometer, not a gym bike.",
}

COLUMNS = ["equipment_type_id", "compendium_code", "activity_description", "met", "is_estimated",
           "exercise_id", "source_id"]


def build_rows():
    seen = set()
    out = []
    for eqt, code, description, exercise_id in ROWS:
        if code not in PUBLISHED:
            sys.exit(f"{code}: not in PUBLISHED")
        if (eqt, code) in seen:
            sys.exit(f"{eqt} {code}: listed twice")
        if eqt in NO_ENTRY:
            sys.exit(f"{eqt}: has rows and is listed in NO_ENTRY")
        if code in LEFT_OUT:
            sys.exit(f"{code}: used and listed in LEFT_OUT")
        seen.add((eqt, code))
        out.append([eqt, code, description, PUBLISHED[code][0], "true" if code in ESTIMATED else "false",
                    exercise_id or "", SOURCE])
    if not ESTIMATED <= set(PUBLISHED):
        sys.exit(f"ESTIMATED codes not in PUBLISHED: {sorted(ESTIMATED - set(PUBLISHED))}")
    unused = sorted(set(PUBLISHED) - {code for _, code, _, _ in ROWS})
    if unused:
        sys.exit(f"PUBLISHED codes with no row: {unused}")
    return out


def main(root):
    rows = build_rows()
    path = root / "data" / "reference" / "ref_cardio_met.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(COLUMNS)
        w.writerows(rows)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
