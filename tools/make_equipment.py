"""Write data/reference/dim_equipment_type.csv, ref_equipment_alias.csv,
ref_equipment_ambiguous.csv, ref_match_contrast.csv, ref_equipment_model.csv and
ref_equipment_substitute.csv in one pass.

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
  src_manufacturer_catalogs for the plan 01 rows, src_catalog_<manufacturer>
  for the names built from MODELS: line name + product name, never with a
  model number), and exercise text read on placards at the sample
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
  ["adductor machine", "hip adductor", "adductor", "inner thigh machine", "adduction machine"]),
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
  ["chest press", "seated chest press", "machine chest press", "chest press station",
   "iso lateral bench press"]),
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
 ("eqt_leg_extension_curl_combo", "leg extension and leg curl machine", "selectorized",
  "A seated machine whose leg pad switches between straightening the knees and bending them.",
  ["leg extension leg curl", "leg extension/leg curl", "leg extension curl combo",
   "leg curl leg extension", "quad hamstring machine", "leg extension and curl machine"]),
 ("eqt_calf_raise_horizontal", "horizontal calf press", "selectorized",
  "A seated machine where your legs are almost straight and you push a foot plate away with the balls of your feet.",
  ["calf extension", "calf extension machine", "horizontal calf", "horizontal calf machine",
   "straight leg calf press"]),
 ("eqt_chest_shoulder_press_combo", "chest and shoulder press machine", "selectorized",
  "A seated machine whose handles or seat switch between pressing forward from the chest and pressing overhead.",
  ["multi press", "multi-press", "chest shoulder press", "chest/shoulder press",
   "chest and shoulder press", "chest press shoulder press combo"]),
 ("eqt_biceps_triceps_combo", "biceps and triceps machine", "selectorized",
  "A seated machine with an arm pad whose handles switch between bending and straightening the elbows.",
  ["biceps triceps", "biceps/triceps", "bicep tricep machine", "biceps curl triceps extension",
   "arm curl arm extension", "bicep tricep"]),
 ("eqt_abdominal_back_combo", "abdominal and back extension machine", "selectorized",
  "A seated machine whose pad switches between curling the upper body forward and leaning it back.",
  ["ab back machine", "abdominal back extension", "abdominal/back extension", "ab back combo",
   "abdominal lower back", "ab crunch back extension"]),
 ("eqt_lat_pulldown_high_row_combo", "lat pulldown and high row machine", "selectorized",
  "A seated machine whose handles switch between pulling straight down from overhead and pulling down and back.",
  ["lat pulldown high row", "lat pulldown/high row", "pulldown high row combo"]),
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
  ["v squat", "v-squat machine", "lever squat", "power squat machine", "power squat",
   "super squat", "reverse v squat"]),
 ("eqt_squat_pendulum", "pendulum squat machine", "plate-loaded",
  "A machine where your back rests on a pad that swings on a pendulum arm as you squat on a fixed foot plate.",
  ["pendulum squat", "pendulum", "pendulum squat sled"]),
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
 ("eqt_hip_abduction_standing", "standing hip abductor", "plate-loaded",
  "A machine where you stand on one leg and push the other leg out to the side against a pad.",
  ["standing abductor", "standing hip abduction", "standing hip abduction machine",
   "standing abductor machine"]),
 ("eqt_leg_curl_kneeling", "kneeling leg curl", "plate-loaded",
  "A machine where you kneel on a pad and bend one knee at a time against a pad behind the ankle.",
  ["kneeling leg curl machine", "kneeling hamstring curl", "kneeling curl"]),
 ("eqt_chest_press_lying", "lying chest press machine", "plate-loaded",
  "A machine where you lie on your back on a bench and push handles straight up from your chest.",
  ["lying chest press", "supine chest press", "horizontal bench press", "supine bench press",
   "lying press machine"]),
 ("eqt_chest_press_row_combo", "chest press and row machine", "plate-loaded",
  "A seated machine with lever arms that you push forward for a chest press or pull back for a row.",
  ["chest press row combo", "chest back machine", "chest/back", "chest press and row"]),
 ("eqt_row_high", "high row machine", "plate-loaded",
  "A seated machine where you pull handles from above and in front of you down and back toward your chest.",
  ["high row", "iso lateral high row", "lever high row", "plate loaded high row"]),
 ("eqt_shrug", "shrug machine", "plate-loaded",
  "A machine where you hold handles at your sides and lift your shoulders straight up toward your ears.",
  ["shrug", "seated shrug", "standing shrug", "shrug station", "seated standing shrug"]),
 ("eqt_deadlift_lever", "lever deadlift machine", "plate-loaded",
  "A machine where you stand on a platform and lift handles on a lever arm from near the floor to hip height.",
  ["deadlift machine", "lever deadlift", "machine deadlift", "plate loaded deadlift"]),
 ("eqt_neck_4_way", "4-way neck machine", "plate-loaded",
  "A seated machine with a head pad that you push forward, back or to either side with your neck.",
  ["4 way neck", "four way neck", "neck machine", "four way neck machine"]),
 ("eqt_tibialis_raise", "tibialis raise machine", "plate-loaded",
  "A machine where you lift the tops of your feet against a pad by bending at the ankles.",
  ["tibialis raise", "tib raise", "tibia dorsiflexion", "tibia dorsi flexion machine",
   "dorsiflexion machine", "tibialis machine"]),
 ("eqt_nordic_curl", "nordic hamstring curl machine", "plate-loaded",
  "A machine where you kneel with your ankles held and lower your body forward from the knees, with a counterweight taking some of your weight.",
  ["nordic curl", "nordic hamstring curl", "nordic ham", "assisted nordic ham", "nordic curl bench"]),
 ("eqt_reverse_hyper", "reverse hyperextension machine", "plate-loaded",
  "A machine where you lie face down on a high pad and swing your legs up behind you against a loaded arm.",
  ["reverse hyper", "reverse hyperextension", "reverse hyper machine"]),
 ("eqt_glute_ham_reverse_hyper_combo", "glute ham and reverse hyper machine", "plate-loaded",
  "A machine that works as a glute ham bench on one side and a reverse hyperextension on the other.",
  ["glute ham reverse hyper", "glute ham/reverse hyper", "ghd reverse hyper"]),
 ("eqt_grip", "grip machine", "plate-loaded",
  "A seated machine where you squeeze handles together with your fingers against a loaded lever.",
  ["gripper", "grip trainer", "hand gripper machine", "forearm grip machine"]),
 # cable
 ("eqt_lat_pulldown", "lat pulldown", "cable",
  "A seated station where you pull a bar or handles down from overhead toward your chest.",
  ["lat pull down", "lat pulldown machine", "pulldown", "pull down machine", "pulldown machine",
   "lat machine", "front pulldown"]),
 ("eqt_row_seated_cable", "seated cable row", "cable",
  "A seated station with a foot rest where you pull a cable handle back toward your waist.",
  ["cable row", "seated cable row machine", "low pulley row", "low row machine"]),
 ("eqt_lat_pulldown_low_row_combo", "lat pulldown and low row station", "cable",
  "A station with a high pulley for pulldowns and a low pulley and foot rest for seated rows.",
  ["lat pulldown low row combo", "lat pulldown low row", "pulldown row combo", "lat row combo", "lat pulldown seated row combo"]),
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
 ("eqt_triceps_pushdown", "triceps pushdown station", "cable",
  "A standing cable station with a fixed high pulley where you push a bar or rope down by straightening your elbows.",
  ["triceps pushdown", "tricep pushdown", "triceps pressdown", "tricep pressdown", "pushdown station"]),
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
 ("eqt_stepper_pedal", "pedal stepper", "cardio",
  "A standing machine with two foot pedals that move up and down as you step in place.",
  ["stepper with pedals", "pedal stair stepper", "pedal stepper machine"]),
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
 ("eqt_knee_raise_dip_combo", "knee raise and dip station", "bodyweight station",
  "A tall frame with a back pad and forearm rests for knee raises, and dip handles on the outside.",
  ["vkr dip", "vkr/dip", "knee raise dip station", "dip leg raise", "dip/leg raise",
   "vertical knee raise dip"]),
 ("eqt_stretch_trainer", "stretch trainer", "bodyweight station",
  "A frame with a seat or pads and handles that you hold and lean against to hold stretches.",
  ["stretching machine", "flexibility trainer", "stretch machine", "stretching station"]),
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
 ("magnum low row", "brand line sold as a plate-loaded row and a cable row"),
 ("matrix magnum low row", "brand line sold as a plate-loaded row and a cable row"),
 ("low row", "brands use it for the seated row machine; people also use it for the seated cable row"),
 ("triceps press", "could be a seated dip or a triceps extension machine"),
 ("tricep press", "could be a seated dip or a triceps extension machine"),
 ("technogym bike", "brand name that makes several bike types"),
 ("deadlift", TWO), ("deadlifts", TWO),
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
 ("kneeling", "lying"), ("kneeling", "seated"), ("kneeling", "standing"), ("kneeling", "prone"),
 ("pushdown", "pulldown"), ("pendulum", "hack"), ("press", "pressdown"),
]

# Manufacturer catalogs (ref_source rows src_catalog_<manufacturer>, written by
# hand in data/reference/ref_source.csv). Product and line names only, read off
# the manufacturers' current catalog pages on 2026-12-20 (the last five product
# pages in MODELS on 2026-12-19); no descriptions.
CATALOG = {
 "Technogym": "src_catalog_technogym", "Life Fitness": "src_catalog_life_fitness",
 "Hammer Strength": "src_catalog_hammer_strength", "Cybex": "src_catalog_cybex",
 "Hoist": "src_catalog_hoist", "Matrix": "src_catalog_matrix", "Precor": "src_catalog_precor",
 "Nautilus": "src_catalog_nautilus", "Freemotion": "src_catalog_freemotion",
 "Star Trac": "src_catalog_star_trac", "Concept2": "src_catalog_concept2",
 "VersaClimber": "src_catalog_versaclimber", "SciFit": "src_catalog_scifit",
 "Marpo": "src_catalog_marpo",
}
TG = "https://www.technogym.com/en-IN/category/"
LF = "https://www.lifefitness.com/en-gb/catalog/"
LFC = "https://www.lifefitness.com/en-us/catalog/cybex/cybex-products/cybex-eagle-nx-"
MX = "https://us.matrixfitness.com/eng/"
CH = "https://corehandf.com/collections/"
FM = "https://www.freemotionfitness.com/strength-machines/"
HO = "https://www.hoistfitness.com/collections/"
# (manufacturer, product line, catalog page, line names people type before the
#  product name ("" = the product name alone), [(product name, type)]).
# A product is listed only when its name names one type; the others are in
# UNMAPPED below and get no row.
MODELS = [
 ("Technogym", "Selection 900", TG + "selection-900/",
  ["Selection 900", "Selection", "Technogym Selection", "Technogym Selection 900"], [
  ("Standing Calf", "eqt_calf_raise_standing"), ("Glute Press", "eqt_glute_kickback"),
  ("Hip Thrust", "eqt_hip_thrust"), ("Arm Extension", "eqt_triceps_extension"),
  ("Adductor", "eqt_hip_adduction"), ("Low Row", "eqt_row_seated"),
  ("Lower Back", "eqt_back_extension_seated"), ("Shoulder Press", "eqt_shoulder_press"),
  ("Leg Extension", "eqt_leg_extension"), ("Lat Machine", "eqt_lat_pulldown"),
  ("Pectoral", "eqt_pec_fly_rear_delt"), ("Rotary Torso", "eqt_torso_rotation"),
  ("Pulley", "eqt_row_seated_cable"), ("Vertical Traction", "eqt_lat_pulldown"),
  ("Leg Press", "eqt_leg_press_seated"), ("Prone Leg Curl", "eqt_leg_curl_lying"),
  ("Delts Machine", "eqt_lateral_raise"), ("Chest Press", "eqt_chest_press"),
  ("Arm Curl", "eqt_biceps_curl"), ("Abdominal Crunch", "eqt_abdominal_crunch"),
  ("Leg Curl", "eqt_leg_curl_seated"), ("Reverse Fly", "eqt_pec_fly_rear_delt")]),
 ("Technogym", "Biostrength", TG + "biostrength/", ["Biostrength", "Technogym Biostrength"], [
  ("Arm Curl", "eqt_biceps_curl"), ("Lower Back", "eqt_back_extension_seated"),
  ("Low Row", "eqt_row_seated"), ("Arm Extension", "eqt_triceps_extension"),
  ("Abductor", "eqt_hip_abduction"), ("Vertical Traction", "eqt_lat_pulldown"),
  ("Shoulder Press", "eqt_shoulder_press"), ("Chest Press", "eqt_chest_press"),
  ("Adductor", "eqt_hip_adduction"), ("Reverse Fly", "eqt_pec_fly_rear_delt"),
  ("Leg Extension", "eqt_leg_extension"), ("Pectoral", "eqt_pec_fly_rear_delt"),
  ("Leg Press", "eqt_leg_press_seated")]),
 ("Technogym", "Pure Strength", TG + "pure-strength/", ["Pure Strength", "Technogym Pure Strength"], [
  ("Hip Thrust", "eqt_hip_thrust"), ("Linear Leg Press", "eqt_leg_press_45_degree"),
  ("Leg Press", "eqt_leg_press_seated"), ("Hack Squat", "eqt_squat_hack"),
  ("Belt Squat", "eqt_squat_belt"), ("Row", "eqt_row_seated"),
  ("Incline Chest Press", "eqt_chest_press_incline"), ("Chest Press", "eqt_chest_press"),
  ("Shoulder Press", "eqt_shoulder_press"), ("Seated Calf", "eqt_calf_raise_seated"),
  ("Low Row", "eqt_row_seated"), ("Biceps", "eqt_biceps_curl"),
  ("Rear Kick", "eqt_glute_kickback"), ("Pullover", "eqt_pullover"),
  ("Seated Dip", "eqt_dip_seated"), ("Leg Extension", "eqt_leg_extension"),
  ("Standing Leg Curl", "eqt_leg_curl_standing"),
  ("Standing Abductor", "eqt_hip_abduction_standing"), ("Pulldown", "eqt_lat_pulldown"),
  ("Wide Chest Press", "eqt_chest_press"), ("Deadlift", "eqt_deadlift_lever"),
  ("Lower Back Bench", "eqt_back_extension_bench")]),
 ("Technogym", "Cable Stations", TG + "cable-stations/", ["Technogym"], [
  ("Dual Adjustable Pulley Performance", "eqt_dual_adjustable_pulley"),
  ("Dual Adjustable Pulley Fitness", "eqt_dual_adjustable_pulley"),
  ("Adjustable Pulley", "eqt_single_cable_column"), ("Cable Crossover", "eqt_cable_crossover")]),
 ("Technogym", "Skill", TG + "skill/", [""], [
  ("Technogym Run", "eqt_treadmill"), ("Skillrun", "eqt_treadmill"),
  ("Technogym Bike", "eqt_bike_indoor_cycle"), ("Technogym Ride", "eqt_bike_indoor_cycle"),
  ("Skillmill", "eqt_treadmill_curved"), ("Skillrow", "eqt_rower")]),
 ("Technogym", "Excite+", TG + "excite/", ["Excite+", "Technogym Excite"], [
  ("Run", "eqt_treadmill"), ("Synchro", "eqt_elliptical"), ("Bike", "eqt_bike_upright"),
  ("Recline", "eqt_bike_recumbent"), ("Vario", "eqt_elliptical"), ("Top", "eqt_arm_ergometer")]),
 # Excite+ Climb: its product page describes three steps always available (a stair climber).
 ("Technogym", "Excite+ Climb", "https://www.technogym.com/en-AU/product/excite-climb_DFE-DGE.html",
  ["Excite+", "Technogym Excite"], [("Climb", "eqt_stair_climber")]),
 ("Life Fitness", "Insignia Series", LF + "strength-training/selectorized/insignia-series",
  ["Insignia Series", "Insignia", "Life Fitness Insignia"], [
  ("Dual Axis Chest Press", "eqt_chest_press"), ("Assist Dip Chin", "eqt_pull_up_dip_assisted"),
  ("Biceps Curl", "eqt_biceps_curl"), ("Biceps Curl - Dependent", "eqt_biceps_curl"),
  ("Chest Press", "eqt_chest_press"), ("Dual Axis Pulldown", "eqt_lat_pulldown"),
  ("Lateral Raise", "eqt_lateral_raise"), ("Pectoral Fly/Rear Deltoid", "eqt_pec_fly_rear_delt"),
  ("Pulldown", "eqt_lat_pulldown"), ("Row", "eqt_row_seated"),
  ("Shoulder Press", "eqt_shoulder_press"), ("Triceps Extension", "eqt_triceps_extension"),
  ("Abdominal", "eqt_abdominal_crunch"), ("Torso Rotation", "eqt_torso_rotation"),
  ("Abdominal Advanced", "eqt_abdominal_crunch"), ("Back Extension", "eqt_back_extension_seated"),
  ("Arc Leg Press", "eqt_leg_press_seated"), ("Calf Extension", "eqt_calf_raise_horizontal"),
  ("Glute", "eqt_glute_kickback"), ("Glute Bridge", "eqt_hip_thrust"),
  ("Hip Abductor / Adductor", "eqt_hip_adduction_abduction_combo"),
  ("Hip Adduction", "eqt_hip_adduction"), ("Leg Curl", "eqt_leg_curl_lying"),
  ("Leg Extension", "eqt_leg_extension"), ("Seated Leg Curl", "eqt_leg_curl_seated")]),
 ("Life Fitness", "Axiom Series", LF + "strength-training/selectorized/axiom-series",
  ["Axiom Series", "Axiom", "Life Fitness Axiom"], [
  ("Biceps Curl", "eqt_biceps_curl"), ("Biceps / Triceps", "eqt_biceps_triceps_combo"),
  ("Chest Press", "eqt_chest_press"), ("Dip/Leg Raise", "eqt_knee_raise_dip_combo"),
  ("Lat Pulldown", "eqt_lat_pulldown"), ("Lat Pulldown/Low Row", "eqt_lat_pulldown_low_row_combo"),
  ("Multi-Press", "eqt_chest_shoulder_press_combo"),
  ("Pectoral Fly/Rear Deltoid", "eqt_pec_fly_rear_delt"), ("Seated Row", "eqt_row_seated"),
  ("Shoulder Press", "eqt_shoulder_press"), ("Triceps Extension", "eqt_triceps_extension"),
  ("Abdominal", "eqt_abdominal_crunch"), ("Abdominal / Back Extension", "eqt_abdominal_back_combo"),
  ("Abdominal Bench", "eqt_bench_decline"),
  ("Dual Adjustable Pulley 2:1", "eqt_dual_adjustable_pulley"),
  ("Hip Abductor Adductor", "eqt_hip_adduction_abduction_combo"),
  ("Leg Extension", "eqt_leg_extension"), ("Leg Extension / Leg Curl", "eqt_leg_extension_curl_combo"),
  ("Leg Press", "eqt_leg_press_seated"),
  ("Seated Leg Curl / Extension", "eqt_leg_extension_curl_combo"),
  ("Adjustable Bench", "eqt_bench_adjustable"), ("Smith Rack", "eqt_smith_machine")]),
 ("Life Fitness", "Life Fitness Plate Loaded", LF + "strength-training/plate-loaded/life-fitness-plate-loaded",
  ["Life Fitness Plate Loaded"], [
  ("Decline Chest Press", "eqt_chest_press_decline"), ("Seated Dip", "eqt_dip_seated"),
  ("Front Pulldown", "eqt_lat_pulldown"), ("High Row", "eqt_row_high"),
  ("Kneeling Leg Curl", "eqt_leg_curl_kneeling"), ("Leg Extension", "eqt_leg_extension"),
  ("Linear Leg Press", "eqt_leg_press_45_degree"), ("Incline Press", "eqt_chest_press_incline"),
  ("Row", "eqt_row_seated"), ("Shoulder Press", "eqt_shoulder_press"),
  ("Smith Machine", "eqt_smith_machine")]),
 ("Life Fitness", "Life Fitness cardio", LF + "cardio", ["", "Life Fitness"], [
  ("Symbio Runner", "eqt_treadmill"), ("PowerMill Climber", "eqt_stair_climber"),
  ("Integrity+ Treadmill", "eqt_treadmill"), ("Aspire Elliptical", "eqt_elliptical"),
  ("Club Series+ Treadmill", "eqt_treadmill"),
  ("Club Series+ Elliptical Cross-Trainer", "eqt_elliptical"),
  ("F3 Folding Treadmill", "eqt_treadmill"), ("T3 Treadmill", "eqt_treadmill"),
  ("T5 Treadmill", "eqt_treadmill"), ("E1 Elliptical Cross-Trainer", "eqt_elliptical"),
  ("E3 Elliptical Cross-Trainer", "eqt_elliptical")]),
 ("Hammer Strength", "Hammer Strength Plate Loaded", LF + "strength-training/plate-loaded/hammer-strength",
  ["Hammer Strength", "Hammer Strength Plate Loaded"], [
  ("Iso-Lateral T-Bar Row", "eqt_row_t_bar"), ("Reverse V-Squat", "eqt_squat_lever"),
  ("Hack Squat", "eqt_squat_hack"), ("Iso-Lateral Wide Pulldown", "eqt_lat_pulldown"),
  ("Abdominal / Oblique Crunch", "eqt_abdominal_crunch"),
  ("Iso-Lateral Shoulder Press", "eqt_shoulder_press"),
  ("Iso-Lateral Leg Extension", "eqt_leg_extension"), ("T-Bar Row", "eqt_row_t_bar"),
  ("Glute Ham / Reverse Hyper", "eqt_glute_ham_reverse_hyper_combo"),
  ("Super Squat Press", "eqt_squat_lever"), ("Seated / Standing Shrug", "eqt_shrug"),
  ("Iso-Lateral Low Row", "eqt_row_seated"), ("Iso-Lateral Chest / Back", "eqt_chest_press_row_combo"),
  ("Iso-Lateral Incline Press", "eqt_chest_press_incline"), ("4-Way Neck", "eqt_neck_4_way"),
  ("Tibia Dorsi-Flexion", "eqt_tibialis_raise"), ("Seated Calf Raise", "eqt_calf_raise_seated"),
  ("Belt Squat", "eqt_squat_belt"), ("Assisted Nordic Ham", "eqt_nordic_curl"),
  ("Glute Drive", "eqt_hip_thrust"), ("Linear Leg Press", "eqt_leg_press_45_degree"),
  ("Iso-Lateral Horizontal Bench Press", "eqt_chest_press_lying"),
  ("Iso-Lateral High Row", "eqt_row_high"), ("Iso-Lateral Wide Chest", "eqt_chest_press"),
  ("Iso-Lateral Decline Chest Press", "eqt_chest_press_decline"),
  ("Pendulum-X Squat", "eqt_squat_pendulum"), ("Super Fly", "eqt_pec_fly_rear_delt"),
  ("Iso-Lateral Front Lat Pulldown", "eqt_lat_pulldown"),
  ("Iso-Lateral Super Incline Press", "eqt_chest_press_incline"),
  ("Iso-Lateral Bench Press", "eqt_chest_press"), ("Iso-Lateral Row", "eqt_row_seated"),
  ("Seated Dip", "eqt_dip_seated"), ("Seated Biceps", "eqt_biceps_curl"),
  ("Iso-Lateral D.Y. Row", "eqt_row_seated"), ("Pullover", "eqt_pullover"),
  ("Iso-Lateral Kneeling Leg Curl", "eqt_leg_curl_kneeling"), ("Lateral Raise", "eqt_lateral_raise"),
  ("Gripper", "eqt_grip"), ("Vertical Smith Machine", "eqt_smith_machine")]),
 ("Hammer Strength", "Hammer Strength Select", LF + "strength-training/selectorized/hammer-strength-select",
  ["Hammer Strength Select"], [
  ("Assist Dip Chin", "eqt_pull_up_dip_assisted"), ("Biceps Curl", "eqt_biceps_curl"),
  ("Chest Press", "eqt_chest_press"), ("Fixed Pulldown", "eqt_lat_pulldown"),
  ("Lat Pulldown", "eqt_lat_pulldown"), ("Lateral Raise", "eqt_lateral_raise"),
  ("Seated Row", "eqt_row_seated"), ("Shoulder Press", "eqt_shoulder_press"),
  ("Pectoral Fly/Rear Deltoid", "eqt_pec_fly_rear_delt"),
  ("Triceps Extension", "eqt_triceps_extension"), ("Pectoral Fly", "eqt_pec_fly_rear_delt"),
  ("Abdominal Crunch", "eqt_abdominal_crunch"), ("Back Extension", "eqt_back_extension_seated"),
  ("Hip Abduction", "eqt_hip_abduction"), ("Hip Adduction", "eqt_hip_adduction"),
  ("Horizontal Calf", "eqt_calf_raise_horizontal"), ("Leg Curl", "eqt_leg_curl_lying"),
  ("Leg Extension", "eqt_leg_extension"), ("Seated Leg Press", "eqt_leg_press_seated"),
  ("Standing Calf", "eqt_calf_raise_standing"), ("Seated Leg Curl", "eqt_leg_curl_seated")]),
 ("Cybex", "Eagle NX", "https://www.lifefitness.com/en-us/cybex",
  ["Cybex Eagle NX", "Eagle NX", "Cybex Eagle"], [
  ("Leg Press", "eqt_leg_press_seated"),
  ("Hip Abduction Adduction", "eqt_hip_adduction_abduction_combo"),
  ("Abdominal", "eqt_abdominal_crunch"), ("Leg Extension", "eqt_leg_extension"),
  ("Glute", "eqt_glute_kickback"), ("Back Extension", "eqt_back_extension_seated")]),
 ("Cybex", "Arc Trainer", "https://www.lifefitness.com/en-us/catalog/cardio/arc-trainers",
  ["", "Cybex"], [
  ("Lower Body Arc Trainer", "eqt_elliptical"), ("Total Body Arc Trainer", "eqt_elliptical")]),
 ("Hoist", "ROC-IT Selectorized", HO + "roc-it-selectorized", ["Hoist ROC-IT", "ROC-IT", "Hoist"], [
  ("Shoulder Press", "eqt_shoulder_press"), ("Outer Thigh", "eqt_hip_abduction"),
  ("Inner Thigh", "eqt_hip_adduction"), ("Pec Fly", "eqt_pec_fly_rear_delt"),
  ("Low Back", "eqt_back_extension_seated"), ("Chin/Dip Assist", "eqt_pull_up_dip_assisted"),
  ("Rotary Torso", "eqt_torso_rotation"), ("Abdominals", "eqt_abdominal_crunch"),
  ("Prone Leg Curl", "eqt_leg_curl_lying"), ("Leg Press", "eqt_leg_press_seated"),
  ("Leg Curl", "eqt_leg_curl_seated"), ("Leg Extension", "eqt_leg_extension"),
  ("Chest Press", "eqt_chest_press"), ("Lat Pulldown", "eqt_lat_pulldown"),
  ("Lateral Raise", "eqt_lateral_raise"), ("Triceps Extension", "eqt_triceps_extension")]),
 ("Hoist", "ROC-IT Plate Loaded", HO + "roc-it-plate-loaded",
  ["Hoist ROC-IT Plate Loaded", "ROC-IT Plate Loaded", "Hoist"], [
  ("Abdominals", "eqt_abdominal_crunch"), ("Shoulder Press", "eqt_shoulder_press"),
  ("Standing Calf Raise", "eqt_calf_raise_standing"), ("Seated Calf Raise", "eqt_calf_raise_seated"),
  ("Decline Chest Press", "eqt_chest_press_decline"), ("Incline Chest Press", "eqt_chest_press_incline"),
  ("Chest Press", "eqt_chest_press"), ("Mid Row", "eqt_row_seated"),
  ("Lat Pulldown", "eqt_lat_pulldown"), ("Biceps Curl", "eqt_biceps_curl"),
  ("Seated Dip", "eqt_dip_seated")]),
 ("Hoist", "HD Dual", "https://www.hoistfitness.com/products/hd-3400-leg-extension-leg-curl", ["Hoist"], [
  ("Leg Extension/Leg Curl", "eqt_leg_extension_curl_combo")]),
 ("Matrix", "Aura single-station", MX + "strength/single-station", ["Aura", "Matrix Aura"], [
  ("Chest Press", "eqt_chest_press"), ("Pectoral Fly", "eqt_pec_fly_rear_delt"),
  ("Converging Chest Press", "eqt_chest_press"), ("Shoulder Press", "eqt_shoulder_press"),
  ("Lateral Raise", "eqt_lateral_raise"), ("Rear Delt / Pec Fly", "eqt_pec_fly_rear_delt"),
  ("Converging Shoulder Press", "eqt_shoulder_press"), ("Lat Pulldown", "eqt_lat_pulldown"),
  ("Seated Row", "eqt_row_seated"), ("Diverging Lat Pulldown", "eqt_lat_pulldown"),
  ("Diverging Seated Row", "eqt_row_seated"), ("Arm Curl", "eqt_biceps_curl"),
  ("Tricep Extension", "eqt_triceps_extension"), ("Abdominal Crunch", "eqt_abdominal_crunch"),
  ("Back Extension", "eqt_back_extension_seated"), ("Rotary Torso", "eqt_torso_rotation"),
  ("Dip / Chin Assist", "eqt_pull_up_dip_assisted"), ("Leg Press", "eqt_leg_press_seated"),
  ("Leg Extension", "eqt_leg_extension"), ("Seated Leg Curl", "eqt_leg_curl_seated"),
  ("Prone Leg Curl", "eqt_leg_curl_lying"), ("Hip Adductor", "eqt_hip_adduction"),
  ("Hip Abductor", "eqt_hip_abduction")]),
 ("Matrix", "Aura multi-station", MX + "strength/multi-station", ["Aura", "Matrix Aura"], [
  ("Adjustable Cable Crossover", "eqt_cable_crossover"),
  ("Adjustable Pulley", "eqt_single_cable_column"), ("Lat Pulldown", "eqt_lat_pulldown"),
  ("Triceps Pressdown", "eqt_triceps_pushdown"), ("Low Row", "eqt_row_seated_cable"),
  ("Functional Trainer", "eqt_dual_adjustable_pulley")]),
 ("Matrix", "Magnum plate-loaded", MX + "strength/plate-loaded", ["Magnum", "Matrix Magnum"], [
  ("Vertical Bench Press", "eqt_chest_press"), ("Supine Bench Press", "eqt_chest_press_lying"),
  ("Incline Bench Press", "eqt_chest_press_incline"),
  ("Vertical Decline Bench Press", "eqt_chest_press_decline"),
  ("Seated Lateral Raise", "eqt_lateral_raise"), ("Decline Pec Fly", "eqt_pec_fly_rear_delt"),
  ("Shoulder Press", "eqt_shoulder_press"), ("Lat Pulldown", "eqt_lat_pulldown"),
  ("Seated Row", "eqt_row_seated"), ("T-bar Row", "eqt_row_t_bar"),
  ("Incline Lever Row", "eqt_row_t_bar"), ("High Row", "eqt_row_high"),
  ("Low Row", "eqt_row_seated"), ("Elevated Biceps Curl", "eqt_biceps_curl"),
  ("Ab Crunch Bench", "eqt_abdominal_crunch"), ("Smith Machine", "eqt_smith_machine"),
  ("45-degree Leg Press", "eqt_leg_press_45_degree"), ("Hack Squat", "eqt_squat_hack"),
  ("Kneeling Leg Curl", "eqt_leg_curl_kneeling"), ("Reclining Leg Extension", "eqt_leg_extension"),
  ("Standing Hip Abductor", "eqt_hip_abduction_standing"),
  ("Standing Calf", "eqt_calf_raise_standing"), ("Seated Calf", "eqt_calf_raise_seated")]),
 ("Matrix", "Magnum multi-station", MX + "strength/multi-station", ["Magnum", "Matrix Magnum"], [
  ("Lat Pulldown", "eqt_lat_pulldown"), ("Adjustable Pulley", "eqt_single_cable_column"),
  ("Adjustable Crossover", "eqt_cable_crossover"), ("Low Row", "eqt_row_seated_cable"),
  ("Triceps Pushdown", "eqt_triceps_pushdown"),
  ("Lat Pulldown / Low Row", "eqt_lat_pulldown_low_row_combo")]),
 ("Matrix", "Go Series", MX + "strength/multi-station", ["Matrix Go Series", "Go Series"], [
  ("Functional Trainer", "eqt_dual_adjustable_pulley")]),
 ("Matrix", "Versa", MX + "strength/multi-station", ["Matrix Versa"], [
  ('Functional Trainer w/30" Storage', "eqt_dual_adjustable_pulley"),
  ('Functional Trainer w/18" Storage', "eqt_dual_adjustable_pulley")]),
 ("Matrix", "Onyx", MX + "cardio/catalog", ["Matrix Onyx"], [
  ("Treadmill", "eqt_treadmill"), ("Ascent Trainer", "eqt_elliptical"),
  ("ClimbMill", "eqt_stair_climber"), ("Recumbent Cycle", "eqt_bike_recumbent"),
  ("Upright Cycle", "eqt_bike_upright")]),
 ("Matrix", "Performance Plus", MX + "cardio/catalog", ["Matrix Performance Plus"], [
  ("Treadmill", "eqt_treadmill")]),
 ("Matrix", "Performance", MX + "cardio/catalog", ["Matrix Performance"], [
  ("Treadmill", "eqt_treadmill"), ("Ascent Trainer", "eqt_elliptical"),
  ("Lower Body Ascent Trainer", "eqt_elliptical"), ("Elliptical", "eqt_elliptical"),
  ("ClimbMill", "eqt_stair_climber"), ("Recumbent Cycle", "eqt_bike_recumbent"),
  ("Upright Cycle", "eqt_bike_upright")]),
 ("Matrix", "Endurance", MX + "cardio/catalog", ["Matrix Endurance"], [
  ("Treadmill", "eqt_treadmill"), ("Elliptical", "eqt_elliptical"),
  ("ClimbMill", "eqt_stair_climber"), ("Stepper", "eqt_stepper_pedal"),
  ("Recumbent Cycle", "eqt_bike_recumbent"), ("Upright Cycle", "eqt_bike_upright")]),
 ("Matrix", "Lifestyle", MX + "cardio/catalog", ["Matrix Lifestyle"], [
  ("Treadmill", "eqt_treadmill"), ("Elliptical", "eqt_elliptical"),
  ("ClimbMill", "eqt_stair_climber"), ("Recumbent Cycle", "eqt_bike_recumbent"),
  ("Upright Cycle", "eqt_bike_upright")]),
 ("Precor", "Resolute", "https://www.precor.com/strength/selectorized", ["Precor Resolute", "Resolute"], [
  ("Leg Press", "eqt_leg_press_seated"), ("Chest Press", "eqt_chest_press"),
  ("Biceps Curl", "eqt_biceps_curl")]),
 ("Precor", "Vitality", "https://www.precor.com/strength/selectorized", ["Precor Vitality", "Vitality"], [
  ("Leg Extension", "eqt_leg_extension"), ("Multi-Press", "eqt_chest_shoulder_press_combo"),
  ("Seated Leg Curl", "eqt_leg_curl_seated"),
  ("Seated Pulldown Row", "eqt_lat_pulldown_low_row_combo")]),
 ("Precor", "Discovery Plate Loaded", "https://files.precor.com/strength/plate-loaded/discovery/all",
  ["Precor Discovery", "Discovery"], [
  ("Smith Machine", "eqt_smith_machine"), ("Hack Squat", "eqt_squat_hack"),
  ("Angled Leg Press", "eqt_leg_press_45_degree"), ("Squat Machine", "eqt_squat_lever"),
  ("Leg Extension", "eqt_leg_extension"), ("Shoulder Press", "eqt_shoulder_press"),
  ("Chest Press", "eqt_chest_press"), ("Decline Chest Press", "eqt_chest_press_decline"),
  ("Incline Press", "eqt_chest_press_incline"), ("Biceps Curl", "eqt_biceps_curl"),
  ("Seated Dip", "eqt_dip_seated"), ("Pulldown", "eqt_lat_pulldown"),
  ("Low Row", "eqt_row_seated"), ("Seated Row", "eqt_row_seated"),
  ("Incline Lever Row", "eqt_row_t_bar")]),
 ("Precor", "Cable Stations", "https://www.precor.com/strength/selectorized", ["Precor"], [
  ("Dual Adjustable Pulley", "eqt_dual_adjustable_pulley"),
  ("FTS Glide", "eqt_dual_adjustable_pulley")]),
 ("Precor", "Precor cardio", "https://www.precor.com/cardio", ["Precor"], [
  ("Slat Belt Treadmill", "eqt_treadmill"), ("Adaptive Motion Trainer", "eqt_elliptical"),
  ("AMT 885", "eqt_elliptical")]),
 ("Nautilus", "Leverage", CH + "leverage-line", ["Nautilus Leverage", "Leverage"], [
  ("Chest Press", "eqt_chest_press"), ("Incline Press", "eqt_chest_press_incline"),
  ("Decline Press", "eqt_chest_press_decline"), ("Lat Pull Down", "eqt_lat_pulldown"),
  ("High Row", "eqt_row_high"), ("Low Row", "eqt_row_seated"),
  ("Shoulder Press", "eqt_shoulder_press"), ("Biceps Curl", "eqt_biceps_curl"),
  ("Incline Lever Row", "eqt_row_t_bar"), ("Abdominal Crunch", "eqt_abdominal_crunch"),
  ("Deadlift Shrug", "eqt_deadlift_lever"), ("Smith Machine", "eqt_smith_machine"),
  ("Angled Leg Press", "eqt_leg_press_45_degree"), ("Hack Squat", "eqt_squat_hack"),
  ("Glute Drive", "eqt_hip_thrust"), ("Standing Calf", "eqt_calf_raise_standing")]),
 ("Nautilus", "Nautilus plate loaded", CH + "plate-loaded", ["Nautilus"], [
  ("Belt Squat", "eqt_squat_belt"), ("Angled Leg Press Pro", "eqt_leg_press_45_degree"),
  ("Pendulum Squat", "eqt_squat_pendulum"), ("Power Squat", "eqt_squat_lever"),
  ("Lying Leg Curl", "eqt_leg_curl_lying"), ("Tricep Dip", "eqt_dip_seated"),
  ("Leg Extension", "eqt_leg_extension")]),
 ("Nautilus", "Instinct", CH + "instinct-line", ["Nautilus Instinct", "Instinct"], [
  ("45 Degree Back Extension", "eqt_back_extension_bench"), ("Ab Bench", "eqt_bench_decline"),
  ("Adjustable Abdominal Decline Bench", "eqt_bench_decline"), ("Chest Press", "eqt_chest_press"),
  ("Dual Abdominal Lower Back", "eqt_abdominal_back_combo"),
  ("Dual Adjustable Pulley", "eqt_dual_adjustable_pulley"),
  ("Dual Biceps Curl Triceps Extension", "eqt_biceps_triceps_combo"),
  ("Dual Inner Outer Thigh", "eqt_hip_adduction_abduction_combo"),
  ("Dual Lat Pull Down Vertical Row", "eqt_lat_pulldown_low_row_combo"),
  ("Dual Leg Extension Leg Curl", "eqt_leg_extension_curl_combo"),
  ("Dual Pectoral Fly Rear Deltoid", "eqt_pec_fly_rear_delt"),
  ("Glute Press", "eqt_glute_kickback"), ("Leg Extension", "eqt_leg_extension"),
  ("Multi-Adjustable Bench", "eqt_bench_adjustable"), ("Rotary Torso", "eqt_torso_rotation"),
  ("Dual Multi-Press", "eqt_chest_shoulder_press_combo"), ("Lat Pull Down", "eqt_lat_pulldown"),
  ("Vertical Row", "eqt_row_seated"), ("Shoulder Press", "eqt_shoulder_press"),
  ("Smith Machine", "eqt_smith_machine")]),
 ("Nautilus", "Inspiration", CH + "strength-training", ["Nautilus Inspiration", "Inspiration"], [
  ("Leg Press", "eqt_leg_press_seated"), ("Leg Extension", "eqt_leg_extension"),
  ("Abduction/ Adduction", "eqt_hip_adduction_abduction_combo"),
  ("Glute Press", "eqt_glute_kickback"), ("Chest Press", "eqt_chest_press"),
  ("Lat Pull Down", "eqt_lat_pulldown"), ("Vertical Row", "eqt_row_seated"),
  ("Pec Fly/Rear Deltoid", "eqt_pec_fly_rear_delt"), ("Shoulder Press", "eqt_shoulder_press"),
  ("Deltoid Raise", "eqt_lateral_raise"), ("Biceps Curl", "eqt_biceps_curl"),
  ("Bilateral Arm Curl", "eqt_biceps_curl"), ("Tricep Dip", "eqt_dip_seated"),
  ("Triceps Extension", "eqt_triceps_extension"), ("Abdominal Crunch", "eqt_abdominal_crunch")]),
 ("Freemotion", "GENESIS", FM + "cable-machines/", ["Freemotion Genesis", "Genesis"], [
  ("Abdominal", "eqt_abdominal_crunch"), ("Biceps", "eqt_biceps_curl"),
  ("Cable Column", "eqt_single_cable_column"), ("Dual Cable Cross", "eqt_cable_crossover"),
  ("Dual Cable Cross Lite", "eqt_cable_crossover"), ("Lat", "eqt_lat_pulldown"),
  ("Multi-Plane Chest", "eqt_chest_press"), ("Multi-Plane Shoulder", "eqt_shoulder_press"),
  # Total Glute / Hamstring keeps the plan 01 mapping (its placard names the
  # standing hamstring curl); Total Quad / Hip has no quad or hip type of its own.
  ("Row", "eqt_row_seated_cable"), ("Total Glute / Hamstring", "eqt_leg_curl_standing"),
  ("Triceps", "eqt_triceps_extension")]),
 ("Freemotion", "GENESIS DS", FM + "cable-machines/", ["Freemotion Genesis DS", "Genesis DS"], [
  ("Chest / Shoulder", "eqt_chest_shoulder_press_combo"),
  ("Lat Pulldown / High Row", "eqt_lat_pulldown_high_row_combo"),
  ("Quad / Hamstring", "eqt_leg_extension_curl_combo")]),
 ("Freemotion", "EPIC Selectorized", FM + "selectorized-machines/",
  ["Freemotion Epic Selectorized", "Epic Selectorized", "Freemotion Epic"], [
  ("Abdominal Crunch", "eqt_abdominal_crunch"), ("Back Extension", "eqt_back_extension_seated"),
  ("Biceps Curl", "eqt_biceps_curl"), ("Calf Extension", "eqt_calf_raise_horizontal"),
  ("Chest Press", "eqt_chest_press"), ("Dip-Chin Assist", "eqt_pull_up_dip_assisted"),
  ("Glute", "eqt_glute_kickback"), ("Hip Adduction/Abduction", "eqt_hip_adduction_abduction_combo"),
  ("Lat Pulldown/High Row", "eqt_lat_pulldown_high_row_combo"),
  ("Lateral Raise", "eqt_lateral_raise"), ("Leg Curl", "eqt_leg_curl_seated"),
  ("Leg Extension", "eqt_leg_extension"), ("Leg Press", "eqt_leg_press_seated"),
  ("Pec Fly/Rear Delt", "eqt_pec_fly_rear_delt"), ("Prone Leg Curl", "eqt_leg_curl_lying"),
  ("Seated Row", "eqt_row_seated"), ("Shoulder Press", "eqt_shoulder_press"),
  ("Torso Rotation", "eqt_torso_rotation"), ("Triceps Extension", "eqt_triceps_extension")]),
 ("Freemotion", "EPIC Plate Loaded", FM + "plate-loaded-machines/",
  ["Freemotion Epic Plate Loaded", "Epic Plate Loaded"], [
  ("Belt Squat", "eqt_squat_belt"), ("Biceps Curl", "eqt_biceps_curl"),
  ("Chest Press", "eqt_chest_press"), ("Hip Thrust", "eqt_hip_thrust"),
  ("Incline Chest Press", "eqt_chest_press_incline"), ("Lat Pull Down", "eqt_lat_pulldown"),
  ("Low Row", "eqt_row_seated"), ("Rear Kick", "eqt_glute_kickback"),
  ("Row", "eqt_row_seated"), ("Seated Dip", "eqt_dip_seated"),
  ("Shoulder Press", "eqt_shoulder_press")]),
 ("Star Trac", "Star Trac cardio", CH + "star-trac", ["Star Trac"], [
  ("FreeRunner 10TRx", "eqt_treadmill"), ("8RDE Rear Drive Elliptical", "eqt_elliptical"),
  ("8RB Recumbent Bike", "eqt_bike_recumbent"), ("8CT Cross Trainer", "eqt_elliptical"),
  ("6TR Treadmill", "eqt_treadmill"), ("6UB Upright Bike", "eqt_bike_upright"),
  ("6CT Cross Trainer", "eqt_elliptical"), ("6RB Recumbent Bike", "eqt_bike_recumbent"),
  ("4RB Recumbent Bike", "eqt_bike_recumbent"), ("4TR Treadmill", "eqt_treadmill"),
  ("4UB Upright Bike", "eqt_bike_upright")]),
 # Product pages cited by catalog-sourced exercises in tools/make_exercises.py
 # (read on 2026-12-19).
 ("Technogym", "Selection 900", "https://www.technogym.com/us/multi-hip-selection-900.html",  # read 2026-12-19
  ["Selection 900", "Selection", "Technogym Selection", "Technogym Selection 900"], [
  ("Multi Hip", "eqt_multi_hip")]),
 ("Concept2", "Concept2", "https://concept2.com/skierg/concept2-skierg", ["Concept2"], [
  ("SkiErg", "eqt_ski_erg")]),
 ("VersaClimber", "VersaClimber", "https://versaclimber.com/product/sm-sport-model", ["VersaClimber"], [
  ("SM Sport Model", "eqt_vertical_climber")]),
 ("SciFit", "SciFit",
  "https://www.lifefitness.com/en-us/catalog/cardio/stair-climbers-stepper-machines/stepone-recumbent-stepper",
  ["SciFit"], [("StepOne Recumbent Stepper", "eqt_recumbent_stepper")]),
 ("Marpo", "Marpo", "https://marpofitness.com/vmx", ["Marpo"], [
  ("VMX Rope Trainer", "eqt_rope_trainer")]),
]
# Products whose names give no brand-line alias: the alias would be a name
# recorded as ambiguous in another spelling, or the name carries a size.
NO_ALIAS = {("Technogym", "Pure Strength", "Leg Press"),
            ("Matrix", "Versa", 'Functional Trainer w/30" Storage'),
            ("Matrix", "Versa", 'Functional Trainer w/18" Storage')}
# Brand-line names without model numbers that the generated names miss.
EXTRA_BRAND = [
 ("Hammer Strength", "Hammer Strength Leg Press", "eqt_leg_press_45_degree"),
 ("Hammer Strength", "Hammer Strength High Row", "eqt_row_high"),
 ("Hammer Strength", "Hammer Strength Pendulum Squat", "eqt_squat_pendulum"),
 ("Hammer Strength", "Hammer Strength Kneeling Leg Curl", "eqt_leg_curl_kneeling"),
 ("Hammer Strength", "Hammer Strength Shrug", "eqt_shrug"),
 ("Hammer Strength", "Hammer Strength Neck", "eqt_neck_4_way"),
 ("Life Fitness", "PowerMill", "eqt_stair_climber"),
 ("Matrix", "Matrix ClimbMill", "eqt_stair_climber"),
 ("Matrix", "ClimbMill", "eqt_stair_climber"),
 ("Matrix", "Matrix Ascent Trainer", "eqt_elliptical"),
 ("Matrix", "Matrix Stepper", "eqt_stepper_pedal"),
 ("Star Trac", "Star Trac FreeRunner", "eqt_treadmill"),
 ("Star Trac", "FreeRunner", "eqt_treadmill"),
 ("Star Trac", "Star Trac Rear Drive Elliptical", "eqt_elliptical"),
]
# A maker's name in front of a single-machine name that no catalog row in
# MODELS carries. The Life Fitness rows hold "Hip Abductor / Adductor" (the
# combo) and "Hip Adduction" (the single machine), so "Life Fitness Hip
# Abductor" would reach the combo by fuzzy match; the name says one movement,
# so it is entered as a common name for the single abduction machine.
MAKER_COMMON = [
 ("Life Fitness Hip Abductor", "eqt_hip_abduction"),
]
# Catalog products left without a row: no type fits, or the name does not say
# which type it is. Listed so the next pass can add types for them.
UNMAPPED = [
 ("Technogym", "Selection 900", "Multi Flight", "name does not say which movement"),
 ("Technogym", "Selection 900", "Total Abdominal", "name does not say which movement"),
 ("Technogym", "Biostrength", "Leg Curl", "seated or lying not stated"),
 ("Technogym", "Biostrength", "Total Abdominal", "name does not say which movement"),
 ("Technogym", "Pure Strength", "Calf", "standing or seated not stated"),
 ("Technogym", "Pure Strength", "Olympic Decline Bench", "barbell bench, out of scope"),
 ("Technogym", "Cable Stations", "Cable Tower, Cable Station 4/5/8/12/16, High Low Pulley", "multi-station or fixed pulley frame, no single type"),
 ("Technogym", "Skill", "Skillup", "name does not say which movement"),
 ("Technogym", "Skill", "Technogym Bench", "bench type not stated"),
 ("Life Fitness", "Insignia Series", "Triceps Press", "dip or triceps extension not stated; the alias triceps press machine already means triceps extension"),
 ("Life Fitness", "Axiom Series", "Leg Curl", "seated or lying not stated"),
 ("Life Fitness", "Axiom Series", "Flexibility Trainer, racks and storage", "stretching or storage"),
 ("Life Fitness", "Life Fitness Plate Loaded", "Calf Raise", "standing or seated not stated"),
 ("Hammer Strength", "Hammer Strength Plate Loaded", "Iso-Lateral Leg Curl", "lying or seated not stated"),
 ("Hammer Strength", "Hammer Strength Plate Loaded", "Ground Base Squat / High Pull", "free standing lever, no type"),
 ("Hammer Strength", "Hammer Strength Plate Loaded", "Squat Lunge", "lunges are out of scope"),
 ("Hammer Strength", "Hammer Strength Select", "Hip and Glute", "name does not say which movement"),
 ("Cybex", "Eagle NX", "Leg Curl", "seated or lying not stated"),
 ("Cybex", "Arc Trainer", "HD SPARC", "name does not say which movement"),
 ("Hoist", "ROC-IT Selectorized", "Rotary Calf", "name does not say which calf type"),
 ("Hoist", "ROC-IT Selectorized", "Glute Master", "name does not say which movement"),
 ("Hoist", "ROC-IT Plate Loaded", "Dual Action Leg Press", "leg press type not stated"),
 ("Hoist", "ROC-IT Plate Loaded", "Hack Squat/Dead Lift/Shrug", "three movements on one machine"),
 ("Matrix", "Aura single-station", "Triceps Press", "dip or triceps extension not stated"),
 ("Matrix", "Aura multi-station", "Blank Station, 4/5/8-Stack Multi-Station", "multi-station, no single type"),
 ("Matrix", "Magnum plate-loaded", "Glute Trainer", "name does not say which movement"),
 ("Matrix", "Xult", "3-Stack Multi-Gym, Push Sled, racks", "multi-station, sled or storage"),
 ("Precor", "Discovery Plate Loaded", "Leg Curl, Calf Raise, Discovery Pro Squat", "form not stated"),
 ("Precor", "Vitality", "Low Row", "cable or chest-supported row not stated"),
 ("Precor", "Glutebuilder", "Glutebuilder", "name does not say which movement"),
 ("Precor", "Wellness", "StretchTrainer, AB-X", "line pages not read"),
 ("Precor", "Precor cardio", "800 Stairclimber, 800/600/500 Ellipticals, 800/700/600/500 Treadmills", "line numbers only on the page"),
 ("Nautilus", "Leverage", "Tilt Seat Calf", "name does not say which calf type"),
 ("Nautilus", "Leverage", "Freedom Rack", "rack"),
 ("Nautilus", "Nautilus plate loaded", "3D Motion Rack", "rack"),
 ("Nautilus", "Instinct", "Dual Leg Press Calf Raise", "leg press type not stated"),
 ("Nautilus", "Instinct", "Leg Curl", "seated or lying not stated"),
 ("Nautilus", "Instinct", "Olympic Flat Bench, Olympic Incline Bench, racks", "barbell benches and storage"),
 ("Nautilus", "Inspiration", "Leg Curl", "seated or lying not stated"),
 ("Freemotion", "GENESIS", "Multi-Plane Calf, Multi-Plane Lift, Multi-Pull / Rotation High, Multi-Pull / Rotation Low, Squat, Step, Total Quad / Hip", "cable stations with no single fitting type"),
 ("Freemotion", "GENESIS DS", "Abdominal / Biceps, Lift / Step, Multi-Pull Press", "two unrelated movements on one station"),
 ("Freemotion", "EPIC Plate Loaded", "Calf, Plate-Loaded Leg Press, Plate-Loaded Squat", "form not stated"),
 ("Star Trac", "Star Trac cardio", "8VS VersaStrider, Star Trac Virtual Bike", "name does not say which machine"),
]
# Equipment substitutes: a type that can stand in for another when an exercise
# lists it as also needed (an adjustable bench set flat replaces a flat bench).
# (type, substitute). The utility bench is a seat with a fixed tall back, so it does
# not replace a flat bench; the decline bench has no substitute.
SUBSTITUTES = [
 ("eqt_bench_flat", "eqt_bench_adjustable"),
 ("eqt_bench_utility", "eqt_bench_adjustable"),
]
MODEL_NUMBER = re.compile(r"^(?=[a-z0-9]*\d)(?=[a-z0-9]*[a-z])[a-z0-9]+$|^\d{3,}$")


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
# Brand-line names from the catalogs: each line name people type, then the
# product name, never with a model number. A name recorded as ambiguous is skipped.
ambiguous_keys = {normalize(x) for x, _ in AMBIGUOUS}
model_rows, seen_models = [], set()
for manufacturer, line, url, line_names, products in MODELS:
    source = CATALOG[manufacturer]
    for product, eqt in products:
        if eqt not in type_ids:
            sys.exit(f"unknown type {eqt} for {manufacturer} {product!r}")
        if (manufacturer, line, product) in seen_models:
            sys.exit(f"{manufacturer} {line} {product!r} is entered twice")
        seen_models.add((manufacturer, line, product))
        model_rows.append((manufacturer, line, product, eqt, url, source))
        if (manufacturer, line, product) in NO_ALIAS:
            continue
        if any(MODEL_NUMBER.match(tok) for tok in normalize(product).split()):
            continue
        for line_name in line_names:
            alias = f"{line_name} {product}".strip()
            if normalize(alias) not in ambiguous_keys:
                add(alias, eqt, "brand line", source)
for manufacturer, alias, eqt in EXTRA_BRAND:
    add(alias, eqt, "brand line", CATALOG[manufacturer])
# Manufacturer + product names ("Life Fitness Leg Press"), and Hammer Strength
# names without "Iso-Lateral", only when every line of that manufacturer that
# sells the product name maps it to one type and no unmapped product has it.
by_maker = {}
for manufacturer, line, _, _, products in MODELS:
    for product, eqt in products:
        if (manufacturer, line, product) in NO_ALIAS:
            continue
        names = [product]
        if manufacturer == "Hammer Strength" and product.startswith("Iso-Lateral "):
            names.append(product[len("Iso-Lateral "):])
        for name in names:
            by_maker.setdefault((manufacturer, normalize(name)), (name, set()))[1].add(eqt)
unmapped_names = {(m, normalize(n)) for m, _, names, _ in UNMAPPED for n in names.split(", ")}
unmapped_names |= {(m, k[len("iso lateral "):]) for m, k in unmapped_names
                   if m == "Hammer Strength" and k.startswith("iso lateral ")}
for (manufacturer, key), (name, eqts) in by_maker.items():
    if len(eqts) != 1 or (manufacturer, key) in unmapped_names:
        continue
    if any(MODEL_NUMBER.match(tok) for tok in key.split()) or key.startswith(normalize(manufacturer)):
        continue
    alias = f"{manufacturer} {name}"
    if normalize(alias) not in ambiguous_keys:
        add(alias, next(iter(eqts)), "brand line", CATALOG[manufacturer])
for eqt, _, _, _, commons in TYPES:
    for c in commons:
        add(c, eqt, "common name", OWN)
for alias, eqt in MAKER_COMMON:
    add(alias, eqt, "common name", OWN)

with open(root / "data" / "reference" / "dim_equipment_type.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["equipment_type_id", "name", "category", "guided", "description", "source_id"])
    w.writerows(type_rows)
with open(root / "data" / "reference" / "ref_equipment_alias.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["alias", "equipment_type_id", "alias_kind", "source_id"])
    w.writerows(alias_rows)
with open(root / "data" / "reference" / "ref_equipment_model.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["manufacturer", "product_line", "product_name", "equipment_type_id", "product_url",
                "source_id"])
    w.writerows(model_rows)
with open(root / "data" / "reference" / "ref_equipment_ambiguous.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["name", "reason", "source_id"])
    w.writerows((name, reason, OWN) for name, reason in AMBIGUOUS)
for eqt, substitute in SUBSTITUTES:
    if eqt not in type_ids or substitute not in type_ids or eqt == substitute:
        sys.exit(f"bad substitute pair {eqt} / {substitute}")
if len(set(SUBSTITUTES)) != len(SUBSTITUTES):
    sys.exit("a substitute pair is entered twice")
with open(root / "data" / "reference" / "ref_equipment_substitute.csv", "w", newline="",
          encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["equipment_type_id", "substitute_type_id", "source_id"])
    w.writerows((eqt, substitute, OWN) for eqt, substitute in SUBSTITUTES)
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
      f"{len(CONTRAST)} contrast pairs, {len(model_rows)} models ({len(UNMAPPED)} unmapped entries)")
