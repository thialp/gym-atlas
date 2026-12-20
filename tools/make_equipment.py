"""Write data/reference/dim_equipment_type.csv, ref_equipment_alias.csv,
ref_equipment_ambiguous.csv and ref_match_contrast.csv in one pass.

This file is where the equipment rows are authored: edit the lists below, then run
    python tools/make_equipment.py            (writes into the repo)
    python tools/make_equipment.py <root>     (writes under another root)

Rules
- Ids: eqt_<movement or machine>_<form>. The movement or machine comes first
  (leg_press, chest_press, row, squat, bike, bench, treadmill), then the form
  that tells siblings apart (seated, lying, incline, cable, 45_degree, t_bar);
  a type with no siblings has no form part (eqt_leg_extension, eqt_elliptical).
  The word machine is never in an id (the category column says that), except
  eqt_smith_machine, where it is part of the machine's own name. Ids become
  public keys: do not rename one once released.
- Types are generic and functional, never brand models. A machine sold both
  selectorized and plate-loaded for the same exercise is one type; category is
  the form it most often takes in gyms.
- category: selectorized = pads or lever arms moved on a fixed path by a weight
  stack; plate-loaded = the same, loaded with plates; cable = a handle on a
  cable over a pulley; cardio; free weight; bench or rack; bodyweight station.
- guided = true when the machine sets the path of the movement (selectorized,
  plate-loaded, cable, cardio); false for dumbbells, benches and bodyweight
  stations, where the body or the weight moves freely. GUIDED_OVERRIDE lists
  the named exceptions.
- Aliases: the type's own name, common gym names and spellings (common name,
  src_gym_atlas), brand line names that name one function (brand line,
  src_manufacturer_catalogs), and exercise text read on placards at the sample
  gyms (placard text, src_sample_gym_survey). No alias may mean two types; a
  name that could is recorded in AMBIGUOUS instead. The script stops if one does.
"""
import csv
import re
import sys
import unicodedata
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
(root / "data" / "reference").mkdir(parents=True, exist_ok=True)

OWN = "src_gym_atlas"
BRAND = "src_manufacturer_catalogs"
SURVEY = "src_sample_gym_survey"
GUIDED = {"selectorized": True, "plate-loaded": True, "cable": True, "cardio": True,
          "free weight": False, "bench or rack": False, "bodyweight station": False}
# Per-type exceptions to the category rule: the assisted pull-up/dip machine is a
# bodyweight station, but its counterweighted knee pad moves on a fixed path.
GUIDED_OVERRIDE = {"eqt_pull_up_dip_assisted": True}

# id, name, category, description, common names (besides the name itself)
TYPES = [
 # selectorized
 ("eqt_leg_press_seated", "seated leg press", "selectorized",
  "A seated machine where you push a foot plate away from you with your legs.",
  ["horizontal leg press", "seated leg press machine", "leg press machine"]),
 ("eqt_leg_extension", "leg extension", "selectorized",
  "A seated machine where you straighten your knees against a pad at your shins.",
  ["leg extension machine", "leg extensions", "quad extension", "knee extension machine"]),
 ("eqt_leg_curl_seated", "seated leg curl", "selectorized",
  "A seated machine where you bend your knees against a pad behind your lower legs.",
  ["seated leg curl machine", "seated hamstring curl"]),
 ("eqt_leg_curl_lying", "lying leg curl", "selectorized",
  "A machine where you lie face down and bend your knees against a pad behind your ankles.",
  ["prone leg curl", "lying hamstring curl", "lying leg curl machine"]),
 ("eqt_leg_curl_standing", "standing leg curl", "selectorized",
  "A machine where you stand and bend one knee at a time against a pad behind the ankle.",
  ["standing hamstring curl", "standing leg curl machine"]),
 ("eqt_hip_abduction", "hip abduction machine", "selectorized",
  "A seated machine where you push your knees apart against pads on the outside of your legs.",
  ["abductor machine", "hip abductor", "outer thigh machine", "abduction machine"]),
 ("eqt_hip_adduction", "hip adduction machine", "selectorized",
  "A seated machine where you squeeze your knees together against pads on the inside of your legs.",
  ["adductor machine", "hip adductor", "inner thigh machine", "adduction machine"]),
 ("eqt_hip_adduction_abduction_combo", "hip adduction and abduction machine", "selectorized",
  "A seated machine whose leg pads switch between pushing the knees apart and squeezing them together.",
  ["inner outer thigh machine", "adductor abductor machine", "abductor adductor machine",
   "hip adduction abduction machine", "hip abduction adduction machine"]),
 ("eqt_multi_hip", "multi hip machine", "selectorized",
  "A standing machine with a swinging pad that moves one leg forward, back or to either side.",
  ["multi hip", "multi-hip", "4 way hip machine", "four way hip machine"]),
 ("eqt_glute_kickback", "glute kickback machine", "selectorized",
  "A machine where you lean on a chest or elbow pad and push one leg back against a foot plate or pad.",
  ["glute kickback", "rear kick machine", "glute press machine"]),
 ("eqt_calf_raise_standing", "standing calf raise machine", "selectorized",
  "A machine where you stand under shoulder pads and rise onto the balls of your feet.",
  ["standing calf raise", "standing calf machine", "standing calf"]),
 ("eqt_chest_press", "chest press machine", "selectorized",
  "A seated machine where you push handles straight forward from your chest.",
  ["chest press", "seated chest press", "machine chest press", "chest press station"]),
 ("eqt_chest_press_incline", "incline chest press machine", "selectorized",
  "A seated machine where you push handles forward and upward from your upper chest.",
  ["incline chest press", "incline press machine", "machine incline press"]),
 ("eqt_chest_press_decline", "decline chest press machine", "selectorized",
  "A seated machine where you push handles forward and downward from your lower chest.",
  ["decline chest press", "decline press machine"]),
 ("eqt_pec_fly_rear_delt", "pec fly and rear delt machine", "selectorized",
  "A seated machine with swinging arms that you bring together in front of your chest, or push apart behind you for the back of the shoulders.",
  ["pec deck", "pec dec", "butterfly", "butterfly machine", "pec fly", "pec fly machine",
   "chest fly machine", "chest fly", "fly machine", "reverse fly", "rear delt machine", "rear delt fly machine", "reverse pec deck",
   "reverse fly machine", "pec fly rear delt"]),
 ("eqt_shoulder_press", "shoulder press machine", "selectorized",
  "A seated machine where you push handles overhead from shoulder height.",
  ["shoulder press", "seated shoulder press", "machine shoulder press", "overhead press machine"]),
 ("eqt_lateral_raise", "lateral raise machine", "selectorized",
  "A seated machine where you lift pads at your upper arms out to the sides.",
  ["lateral raise", "delt raise machine", "side raise machine",
   "deltoid machine", "delts machine"]),
 ("eqt_row_seated", "seated row machine", "selectorized",
  "A seated machine with a chest pad where you pull handles back toward your body.",
  ["chest supported row", "chest-supported row machine", "machine row",
   "iso lateral row", "upper back machine", "rear delt row machine"]),
 ("eqt_pullover", "pullover machine", "selectorized",
  "A seated machine where you sweep your arms from overhead down to your sides against pads at your elbows.",
  ["pullover", "machine pullover"]),
 ("eqt_biceps_curl", "biceps curl machine", "selectorized",
  "A seated machine where you bend your elbows to lift handles, with your upper arms resting on a pad.",
  ["bicep curl machine", "arm curl machine", "arm curl", "machine curl", "preacher curl machine",
   "biceps machine"]),
 ("eqt_triceps_extension", "triceps extension machine", "selectorized",
  "A seated machine where you straighten your elbows to push handles or pads away.",
  ["tricep extension machine", "arm extension", "arm extension machine", "triceps machine",
   "tricep machine", "triceps press machine"]),
 ("eqt_dip_seated", "seated dip machine", "selectorized",
  "A seated machine where you push handles at your sides down until your arms are straight.",
  ["seated dip", "triceps dip machine", "tricep dip machine", "seated triceps dip"]),
 ("eqt_abdominal_crunch", "abdominal crunch machine", "selectorized",
  "A seated machine where you curl your upper body forward against pads or handles.",
  ["ab crunch machine", "abdominal machine", "abdominal crunch", "crunch machine", "abdominals machine", "ab crunch"]),
 ("eqt_torso_rotation", "torso rotation machine", "selectorized",
  "A seated machine where you turn your upper body to one side against resistance.",
  ["rotary torso", "rotary torso machine", "torso rotation", "oblique twist machine"]),
 ("eqt_back_extension_seated", "back extension machine", "selectorized",
  "A seated machine where you lean your upper body back against a pad behind your shoulders.",
  ["lower back machine", "seated back extension", "lumbar extension machine"]),
 # plate-loaded
 ("eqt_leg_press_45_degree", "45 degree leg press", "plate-loaded",
  "A plate-loaded machine where you lie back and push a sled up a rail set at an angle.",
  ["45 leg press", "45-degree leg press", "incline leg press", "inclined leg press",
   "leg press sled", "sled leg press", "plate loaded leg press"]),
 ("eqt_squat_hack", "hack squat machine", "plate-loaded",
  "A machine where you stand on an angled foot plate with your back and shoulders against pads that slide on a rail as you squat.",
  ["hack squat", "hack squat sled", "hack machine"]),
 ("eqt_squat_lever", "lever squat machine", "plate-loaded",
  "A machine where shoulder pads on a swinging arm move in an arc as you squat.",
  ["pendulum squat", "v squat", "v-squat machine", "lever squat", "power squat machine"]),
 ("eqt_squat_belt", "belt squat machine", "plate-loaded",
  "A machine where the load hangs from a belt around your hips while you squat on a platform.",
  ["belt squat"]),
 ("eqt_hip_thrust", "hip thrust machine", "plate-loaded",
  "A machine where you sit with your upper back on a pad and push your hips up against a padded bar or belt.",
  ["hip thrust", "glute bridge machine", "glute drive machine"]),
 ("eqt_calf_raise_seated", "seated calf raise machine", "plate-loaded",
  "A seated machine where you rise onto the balls of your feet against pads on top of your knees.",
  ["seated calf raise", "seated calf machine", "seated calf"]),
 ("eqt_row_t_bar", "t-bar row machine", "plate-loaded",
  "A machine with a chest pad where you pull a lever arm with handles up toward your chest.",
  ["t bar row", "chest supported t bar row", "t-bar row"]),
 ("eqt_smith_machine", "smith machine", "plate-loaded",
  "A bar fixed to vertical rails so it only moves up and down, with hooks to rack it at many heights.",
  ["smith", "smith rack"]),
 # cable
 ("eqt_lat_pulldown", "lat pulldown", "cable",
  "A seated station where you pull a bar or handles down from overhead toward your chest.",
  ["lat pull down", "lat pulldown machine", "pulldown", "pull down machine", "pulldown machine",
   "lat machine", "front pulldown"]),
 ("eqt_row_seated_cable", "seated cable row", "cable",
  "A seated station with a foot rest where you pull a cable handle back toward your waist.",
  ["low row", "cable row", "seated cable row machine", "low pulley row", "low row machine"]),
 ("eqt_lat_pulldown_low_row_combo", "lat pulldown and low row station", "cable",
  "A station with a high pulley for pulldowns and a low pulley and foot rest for seated rows.",
  ["lat pulldown low row combo", "pulldown row combo", "lat row combo", "lat pulldown seated row combo"]),
 ("eqt_cable_crossover", "cable crossover", "cable",
  "Two tall cable towers joined by a frame, each with a pulley you can set high or low.",
  ["cable cross", "cable crossover machine", "crossover", "cable crossover station", "cable cross over", "cable fly"]),
 ("eqt_dual_adjustable_pulley", "dual adjustable pulley", "cable",
  "A freestanding machine with two pulley arms that slide up and down, often with a pull-up bar.",
  ["functional trainer", "dual pulley", "dual adjustable pulley machine", "dap", "functional training machine",
   "dual cable column"]),
 ("eqt_single_cable_column", "single cable column", "cable",
  "One cable tower with a pulley you can slide up and down to set the height.",
  ["single adjustable pulley", "cable column", "single pulley", "adjustable cable column", "single cable station"]),
 # cardio
 ("eqt_treadmill", "treadmill", "cardio",
  "A motorized belt you walk or run on in place.",
  ["treadmills", "running machine", "motorized treadmill"]),
 ("eqt_treadmill_curved", "curved treadmill", "cardio",
  "A treadmill with a curved belt that you move with your own legs, with no motor.",
  ["manual treadmill", "self powered treadmill", "non motorized treadmill", "curve treadmill"]),
 ("eqt_elliptical", "elliptical", "cardio",
  "A standing machine where your feet move in a smooth oval on pedals while your hands push and pull handles.",
  ["elliptical trainer", "elliptical machine", "cross trainer", "crosstrainer", "arc trainer"]),
 ("eqt_rower", "rowing machine", "cardio",
  "A machine where you slide on a seat and pull a handle to row in place.",
  ["rower", "erg", "rowing erg", "indoor rower", "ergometer rower"]),
 ("eqt_ski_erg", "ski erg", "cardio",
  "A tall machine where you pull two handles down from overhead, as in cross-country skiing.",
  ["skierg", "ski machine", "ski ergometer"]),
 ("eqt_stair_climber", "stair climber", "cardio",
  "A machine with a moving staircase that you climb in place.",
  ["stairmaster", "stair master", "stepmill", "step mill", "stair machine", "stairs machine",
   "revolving stairs", "stair climber machine"]),
 ("eqt_vertical_climber", "vertical climber", "cardio",
  "A machine where your hands and feet climb a moving ladder or slide along a tall rail.",
  ["ladder climber", "ladder machine", "vertical climbing machine"]),
 ("eqt_bike_upright", "upright bike", "cardio",
  "A stationary bike with a regular seat where you sit upright and pedal.",
  ["upright exercise bike", "upright cycle", "upright stationary bike"]),
 ("eqt_bike_recumbent", "recumbent bike", "cardio",
  "A stationary bike with a chair seat and backrest where you pedal with your legs out in front.",
  ["recumbent exercise bike", "recumbent cycle", "recumbent stationary bike"]),
 ("eqt_bike_indoor_cycle", "indoor cycle", "cardio",
  "A stationary bike built like a road bike, with a heavy flywheel, used for cycling classes.",
  ["spin bike", "spinning bike", "studio bike", "indoor cycling bike", "cycle studio bike"]),
 ("eqt_bike_air", "air bike", "cardio",
  "A stationary bike with a fan wheel and moving arm handles, where effort sets the resistance.",
  ["fan bike", "assault bike", "air resistance bike"]),
 ("eqt_recumbent_stepper", "recumbent stepper", "cardio",
  "A seated machine where you push foot pedals and arm handles back and forth together.",
  ["seated stepper", "seated total body trainer", "recumbent cross trainer"]),
 ("eqt_arm_ergometer", "arm ergometer", "cardio",
  "A machine where you turn hand pedals in circles with your arms.",
  ["upper body ergometer", "ube", "arm bike", "hand bike", "arm cycle"]),
 ("eqt_rope_trainer", "rope trainer", "cardio",
  "A machine with an endless rope that you pull hand over hand.",
  ["endless rope", "rope climber", "rope pull machine", "endless rope trainer"]),
 # free weight
 ("eqt_dumbbells", "dumbbells", "free weight",
  "Hand weights in fixed or adjustable sizes, held one in each hand or one with both hands.",
  ["dumbbell", "dumbbell rack", "dumbbell set", "hex dumbbells", "free weights dumbbells",
   "dumbbell and kettlebell rack"]),
 # bench or rack
 ("eqt_bench_adjustable", "adjustable bench", "bench or rack",
  "A weight bench whose back pad sets flat, inclined or upright.",
  ["adjustable weight bench", "incline bench", "flat incline bench", "fid bench", "adjustable incline bench"]),
 ("eqt_bench_flat", "flat bench", "bench or rack",
  "A weight bench with a fixed flat pad.",
  ["flat weight bench", "flat utility bench", "flat dumbbell bench"]),
 ("eqt_bench_decline", "decline bench", "bench or rack",
  "A bench set at a downward angle with rollers or a hook to hold your feet.",
  ["decline ab bench", "ab bench", "sit up bench", "decline sit up bench", "decline crunch bench"]),
 ("eqt_bench_utility", "upright utility bench", "bench or rack",
  "A low seat with a fixed tall back pad for seated work with dumbbells.",
  ["utility bench", "upright bench", "seated utility bench", "shoulder press bench", "military bench"]),
 ("eqt_preacher_curl_bench", "preacher curl bench", "bench or rack",
  "A seat with an angled arm pad that the backs of your upper arms rest on.",
  ["preacher bench", "preacher curl", "scott bench", "preacher curl station"]),
 # bodyweight station
 ("eqt_pull_up_dip_assisted", "assisted pull-up and dip machine", "bodyweight station",
  "A station with pull-up and dip handles and a knee pad or step that takes some of your weight.",
  ["assisted pull up machine", "assisted chin dip", "assisted chin and dip", "assisted dip machine",
   "assisted pull up", "chin dip assist", "assisted chin up machine"]),
 ("eqt_knee_raise_station", "vertical knee raise station", "bodyweight station",
  "A tall frame with a back pad and forearm rests where you hang and raise your knees.",
  ["captain's chair", "captains chair", "knee raise station", "vertical knee raise",
   "knee raise", "vkr", "leg raise station"]),
 ("eqt_power_tower", "power tower", "bodyweight station",
  "A tall frame that combines a pull-up bar, dip handles and a knee raise station.",
  ["pull up dip station", "pull up and dip tower", "knee raise dip pull up station"]),
 ("eqt_back_extension_bench", "back extension bench", "bodyweight station",
  "An angled bench with a hip pad and ankle rollers where you bend forward at the hips and lift back up.",
  ["hyperextension bench", "hyperextension", "45 degree back extension", "45 degree hyperextension",
   "back hyper bench", "hyper bench"]),
 ("eqt_glute_ham_developer", "glute ham developer", "bodyweight station",
  "A bench with a knee pad and foot plates where you lower your body forward from the knees and pull back up.",
  ["ghd", "glute ham bench", "glute ham raise bench", "ghr bench"]),
 ("eqt_pull_up_bar", "pull-up bar", "bodyweight station",
  "A fixed overhead bar you hang from and pull yourself up to.",
  ["pull up station", "chin up bar", "chin-up bar", "pullup bar"]),
 ("eqt_dip_station", "dip station", "bodyweight station",
  "Two parallel handles at hip height where you lower and press your body up with your arms.",
  ["dip bars", "parallel bars", "dip stand", "parallel dip bars"]),
]

# Brand line names that name one function (src_manufacturer_catalogs).
BRAND_LINES = [
 ("Technogym Selection 900 Leg Press", "eqt_leg_press_seated"),
 ("Selection 900 Leg Press", "eqt_leg_press_seated"),
 ("Selection 900 Leg Extension", "eqt_leg_extension"),
 ("Selection 900 Leg Curl", "eqt_leg_curl_seated"),
 ("Selection 900 Prone Leg Curl", "eqt_leg_curl_lying"),
 ("Selection 900 Abductor", "eqt_hip_abduction"),
 ("Selection 900 Adductor", "eqt_hip_adduction"),
 ("Selection 900 Arm Extension", "eqt_triceps_extension"),
 ("Selection 900 Delts Machine", "eqt_lateral_raise"),
 ("Selection 900 Shoulder Press", "eqt_shoulder_press"),
 ("Selection 900 Upper Back", "eqt_row_seated"),
 ("Selection 900 Vertical Traction", "eqt_lat_pulldown"),
 ("Vertical Traction", "eqt_lat_pulldown"),
 ("Pure Strength Pulldown", "eqt_lat_pulldown"),
 ("Pure Strength Row", "eqt_row_seated"),
 ("Pure Strength Seated Calf", "eqt_calf_raise_seated"),
 ("Pure Strength Shoulder Press", "eqt_shoulder_press"),
 ("Pure Strength Adjustable Decline Ab Crunch", "eqt_bench_decline"),
 ("Kinesis High Pull", "eqt_lat_pulldown"),
 ("Kinesis Low Pull", "eqt_row_seated_cable"),
 ("Kinesis Overhead Press", "eqt_shoulder_press"),
 ("Kinesis Press", "eqt_chest_press"),
 ("Technogym Skillrow", "eqt_rower"),
 ("Skillrow", "eqt_rower"),
 ("Skillrun", "eqt_treadmill"),
 ("Skillmill", "eqt_treadmill_curved"),
 ("Hoist ROC-IT Pec Fly", "eqt_pec_fly_rear_delt"),
 ("Hoist ROC-IT Shoulder Press", "eqt_shoulder_press"),
 ("Hoist ROC-IT Abdominals", "eqt_abdominal_crunch"),
 ("Hammer Strength Select Pectoral Fly/Rear Deltoid", "eqt_pec_fly_rear_delt"),
 ("Hammer Strength Iso-Lateral Row", "eqt_row_seated"),
 ("Hammer Strength Iso-Lateral Chest Press", "eqt_chest_press"),
 ("Hammer Strength Iso-Lateral Incline Press", "eqt_chest_press_incline"),
 ("Hammer Strength Iso-Lateral Decline Press", "eqt_chest_press_decline"),
 ("Hammer Strength Iso-Lateral Front Lat Pulldown", "eqt_lat_pulldown"),
 ("Hammer Strength Belt Squat", "eqt_squat_belt"),
 ("Cybex Prestige VRS Standing Calf", "eqt_calf_raise_standing"),
 ("Cybex Arc Trainer", "eqt_elliptical"),
 ("Life Fitness Insignia Seated Leg Curl", "eqt_leg_curl_seated"),
 ("Life Fitness Signature Shoulder Press", "eqt_shoulder_press"),
 ("Life Fitness Cable Motion Adjustable Cable Crossover", "eqt_cable_crossover"),
 ("Freemotion Genesis Biceps", "eqt_biceps_curl"),
 ("Freemotion Genesis Lat", "eqt_lat_pulldown"),
 ("Freemotion Genesis Multi-Plane Chest", "eqt_chest_press"),
 ("Freemotion Genesis Multi-Plane Shoulder", "eqt_shoulder_press"),
 ("Freemotion Genesis Row", "eqt_row_seated_cable"),
 ("Freemotion Genesis Triceps", "eqt_triceps_extension"),
 ("Freemotion Genesis Total Glute/Hamstring", "eqt_leg_curl_standing"),
 ("Freemotion Genesis Cable Column", "eqt_single_cable_column"),
 ("Freemotion Dual Cable Cross", "eqt_cable_crossover"),
 ("Concept2 SkiErg", "eqt_ski_erg"),
 ("Concept2 RowErg", "eqt_rower"),
 ("Concept2 rower", "eqt_rower"),
 ("StairMaster StepMill", "eqt_stair_climber"),
 ("Jacobs Ladder", "eqt_vertical_climber"),
 ("VersaClimber", "eqt_vertical_climber"),
 ("Stages bike", "eqt_bike_indoor_cycle"),
 ("Stages SC3", "eqt_bike_indoor_cycle"),
 ("Assault AirBike", "eqt_bike_air"),
 ("Assault AirRunner", "eqt_treadmill_curved"),
 ("Woodway Curve", "eqt_treadmill_curved"),
 ("Rogue Echo Bike", "eqt_bike_air"),
 ("Precor AMT", "eqt_elliptical"),
 ("NuStep", "eqt_recumbent_stepper"),
 ("StairMaster Gravitron", "eqt_pull_up_dip_assisted"),
 ("Gravitron", "eqt_pull_up_dip_assisted"),
 ("Schwinn Airdyne", "eqt_bike_air"),
 ("Airdyne", "eqt_bike_air"),
 ("Marpo rope trainer", "eqt_rope_trainer"),
]

# Exercise text read on placards at the sample gyms (src_sample_gym_survey).
# Plain readings only; partial or unreadable placards are not entered.
PLACARDS = [
 ("ABDUCTOR", "eqt_hip_abduction"),
 ("ARM EXTENSION", "eqt_triceps_extension"),
 ("HIGH PULL", "eqt_lat_pulldown"),
 ("LOW PULL", "eqt_row_seated_cable"),
 ("DELTS MACHINE", "eqt_lateral_raise"),
 ("LEG PRESS", "eqt_leg_press_seated"),
 ("OVERHEAD PRESS", "eqt_shoulder_press"),
 ("SHOULDER PRESS", "eqt_shoulder_press"),
 ("PEC FLY", "eqt_pec_fly_rear_delt"),
 ("PECTORAL FLY/REAR DELTOID", "eqt_pec_fly_rear_delt"),
 ("STANDING CALF", "eqt_calf_raise_standing"),
 ("UPPER BACK", "eqt_row_seated"),
 ("CHEST PRESS", "eqt_chest_press"),
 ("HAMMER STRENGTH CHEST PRESS", "eqt_chest_press"),
 ("HAMMER STRENGTH BELT SQUAT", "eqt_squat_belt"),
 ("BELT SQUAT", "eqt_squat_belt"),
 ("FREEMOTION CHEST", "eqt_chest_press"),
 ("FREEMOTION HAMSTRING", "eqt_leg_curl_standing"),
 ("FREEMOTION LAT", "eqt_lat_pulldown"),
 ("FREEMOTION SHOULDER", "eqt_shoulder_press"),
 ("FREEMOTION TRICEP", "eqt_triceps_extension"),
]

# Names recorded as ambiguous (ref_equipment_ambiguous): they could mean two or
# more types, or name no type. None of them may be an alias; matching treats
# them as "ambiguous" instead of guessing.
TWO = "could mean more than one equipment type"
GENERIC = "too generic to name any one equipment type"
NO_TYPE = "brand station with no single fitting type"
AMBIGUOUS = [
 ("multi station", TWO), ("multi gym", TWO), ("roman chair", TWO), ("press", TWO),
 ("core", TWO), ("squat", TWO), ("squat machine", TWO), ("row", TWO), ("row machine", TWO),
 ("seated row", TWO), ("lever row", TWO), ("bike", TWO), ("exercise bike", TWO),
 ("stationary bike", TWO), ("stepper", TWO), ("stair stepper", TWO), ("calf raise", TWO),
 ("calf raise machine", TWO),
 ("calf machine", TWO), ("leg curl", TWO), ("leg curl machine", TWO), ("incline press", TWO),
 ("climbing machine", TWO), ("total body trainer", TWO), ("back extension", TWO),
 ("dip machine", TWO), ("ab machine", TWO), ("glute machine", TWO), ("chest machine", TWO),
 ("shoulder machine", TWO), ("leg machine", TWO), ("hip machine", TWO), ("thigh machine", TWO),
 ("cable machine", TWO), ("cable tower", TWO), ("cable", GENERIC), ("machine", GENERIC),
 ("pulley", GENERIC), ("bench", GENERIC), ("rack", GENERIC),
 ("kinesis core", NO_TYPE), ("freemotion squat", NO_TYPE), ("genesis squat", NO_TYPE),
 ("genesis step", NO_TYPE), ("kinesis step squat", NO_TYPE),
 ("pure strength leg press", "brand line sold as more than one leg press type"),
 ("octane", "brand name that makes several machine types"),
]

# Word pairs whose swap changes the machine (ref_match_contrast). Fuzzy matching
# must not accept a match that differs from the alias only by one of these swaps.
CONTRAST = [
 ("abductor", "adductor"), ("abduction", "adduction"), ("abductors", "adductors"),
 ("biceps", "triceps"), ("bicep", "tricep"), ("incline", "decline"), ("incline", "flat"),
 ("decline", "flat"), ("bench", "machine"), ("bike", "bench"), ("curl", "press"),
 ("curl", "extension"), ("press", "extension"), ("front", "rear"), ("upright", "recumbent"),
 ("run", "row"), ("push", "pull"), ("chest", "shoulder"), ("lat", "leg"), ("air", "arm"),
 ("skillrow", "skillrun"), ("rowerg", "skierg"), ("seated", "standing"), ("seated", "lying"),
 ("lying", "standing"), ("prone", "seated"), ("high", "low"), ("pulldown", "pullover"),
 ("hack", "hip"), ("calf", "chest"), ("cable", "bench"), ("bike", "trainer"),
]

def normalize(s):
    """Same rule as the normalize_name macro in sql/00_macros.sql."""
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


type_rows, alias_rows = [], []
owner = {}          # alias_normalized -> equipment_type_id
type_ids = {t[0] for t in TYPES}


def add(alias, eqt, kind, source):
    if eqt not in type_ids:
        sys.exit(f"unknown type {eqt} for alias {alias!r}")
    key = normalize(alias)
    if not key:
        sys.exit(f"alias {alias!r} normalizes to nothing")
    if key in owner:
        if owner[key] != eqt:
            sys.exit(f"alias {alias!r} would map to {owner[key]} and {eqt}")
        return      # same name already entered for this type
    if key in {normalize(x) for x, _ in AMBIGUOUS}:
        sys.exit(f"alias {alias!r} is on the ambiguous list")
    owner[key] = eqt
    alias_rows.append((alias, eqt, kind, source))


for eqt, name, category, description, commons in TYPES:
    type_rows.append((eqt, name, category, "true" if GUIDED_OVERRIDE.get(eqt, GUIDED[category]) else "false", description, OWN))
# Order: own names, then placard text (so a name seen on a placard keeps that
# provenance), then brand lines, then the other common names. A name already
# entered for the same type is skipped.
for eqt, name, _, _, _ in TYPES:
    add(name, eqt, "common name", OWN)
for alias, eqt in PLACARDS:
    add(alias, eqt, "placard text", SURVEY)
for alias, eqt in BRAND_LINES:
    add(alias, eqt, "brand line", BRAND)
for eqt, _, _, _, commons in TYPES:
    for c in commons:
        add(c, eqt, "common name", OWN)

with open(root / "data" / "reference" / "dim_equipment_type.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["equipment_type_id", "name", "category", "guided", "description", "source_id"])
    w.writerows(type_rows)
with open(root / "data" / "reference" / "ref_equipment_alias.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["alias", "equipment_type_id", "alias_kind", "source_id"])
    w.writerows(alias_rows)
with open(root / "data" / "reference" / "ref_equipment_ambiguous.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["name", "reason", "source_id"])
    w.writerows((name, reason, OWN) for name, reason in AMBIGUOUS)
for a, b in CONTRAST:
    if a == b or not re.fullmatch(r"[a-z0-9]+", a) or not re.fullmatch(r"[a-z0-9]+", b):
        sys.exit(f"bad contrast pair {a!r} / {b!r}")
if len({frozenset(p) for p in CONTRAST}) != len(CONTRAST):
    sys.exit("a contrast pair is entered twice")
with open(root / "data" / "reference" / "ref_match_contrast.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["token_a", "token_b", "source_id"])
    w.writerows((a, b, OWN) for a, b in CONTRAST)
print(f"{len(type_rows)} types, {len(alias_rows)} aliases, {len(AMBIGUOUS)} ambiguous names, "
      f"{len(CONTRAST)} contrast pairs")
