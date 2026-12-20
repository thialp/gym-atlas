"""Write the muscle and movement reference files in one pass:
data/reference/dim_muscle_group.csv, dim_muscle.csv, dim_movement.csv,
bridge_movement_muscle.csv and docs/sources/uberon_matches.md.

This file is where the rows are authored: edit the lists below, then run
    python tools/make_muscles.py            (writes into the repo)
    python tools/make_muscles.py <root>     (writes under another root)
Origin, insertion and action are our own words from Gray's Anatomy 1918; two
action clauses that Gray's lacks come from later studies, each cited on its
bridge row (multifidus bending the spine backward and only helping to rotate
it, adductor magnus extending the hip).
The movement rows live here too, because every bridge row is read off the
action text of a muscle row in this file and must change with it.
"""
import csv
import sys
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
(root / "data" / "reference").mkdir(parents=True, exist_ok=True)
(root / "docs" / "sources").mkdir(parents=True, exist_ok=True)
# The ids were first matched by hand; on 2026-12-19 every id, label and EXACT
# synonym below was re-checked by script against uberon-basic.obo downloaded from
# github.com/obophenotype/uberon releases/latest, whose data-version line reads
# uberon/releases/2026-11-05. Re-check against the latest release before each
# data release and update these two values.
UBERON_RELEASE = "2026-11-05"
UBERON_CHECKED_ON = "2026-12-19"
# Uberon label for each id used below, and how our name matched it:
# "label" = our name is the Uberon label (a trailing "muscle" / "muscle group" dropped);
# "EXACT synonym" = our name is an EXACT synonym of that class in Uberon;
# "label, plural" = our name is the plural of the label (the class covers both muscles).
UBERON = {
 "UBERON:0002381": ("pectoralis major", "label"),
 "UBERON:0001125": ("serratus ventralis", "EXACT synonym"),
 "UBERON:0002380": ("trapezius muscle", "label"),
 "UBERON:0001112": ("latissimus dorsi muscle", "label"),
 "UBERON:0001478": ("teres major muscle", "label"),
 "UBERON:0002462": ("erector spinae muscle group", "label"),
 "UBERON:0001476": ("deltoid", "label"),
 "UBERON:0001477": ("infraspinatus muscle", "label"),
 "UBERON:0010496": ("teres minor muscle", "label"),
 "UBERON:0001507": ("biceps brachii", "label"),
 "UBERON:0001506": ("brachialis muscle", "label"),
 "UBERON:0001509": ("triceps brachii", "label"),
 "UBERON:0011011": ("brachioradialis", "label"),
 "UBERON:0001520": ("pronator teres", "label"),
 "UBERON:0001521": ("flexor carpi radialis muscle", "label"),
 "UBERON:0016493": ("palmaris longus muscle", "label"),
 "UBERON:0001522": ("flexor carpi ulnaris muscle", "label"),
 "UBERON:0001524": ("extensor carpi radialis longus muscle", "label"),
 "UBERON:0001525": ("extensor carpi radialis brevis muscle", "label"),
 "UBERON:0007612": ("extensor digitorum communis", "EXACT synonym"),
 "UBERON:0001526": ("extensor carpi ulnaris muscle", "label"),
 "UBERON:0002382": ("rectus abdominis muscle", "label"),
 "UBERON:0005442": ("abdominal external oblique muscle", "EXACT synonym"),
 "UBERON:0001370": ("gluteus maximus", "label"),
 "UBERON:0001371": ("gluteus medius", "label"),
 "UBERON:0001376": ("tensor fasciae latae muscle", "label"),
 "UBERON:0001377": ("quadriceps femoris", "label"),
 "UBERON:0001378": ("rectus femoris", "label"),
 "UBERON:0001379": ("vastus lateralis", "label"),
 "UBERON:0001380": ("vastus medialis", "label"),
 "UBERON:0001373": ("sartorius muscle", "label"),
 "UBERON:0001374": ("biceps femoris", "label"),
 "UBERON:0001375": ("semitendinosus", "label"),
 "UBERON:0001381": ("semimembranosus muscle", "label"),
 "UBERON:0000303": ("adductor longus", "label"),
 "UBERON:0000370": ("adductor magnus", "label"),
 "UBERON:0000950": ("gracilis", "label"),
 "UBERON:0001382": ("pectineus muscle", "label"),
 "UBERON:0001388": ("gastrocnemius", "label"),
 "UBERON:0001389": ("soleus muscle", "label"),
 "UBERON:0001385": ("tibialis anterior", "label"),
 "UBERON:0001387": ("fibularis longus", "label"),
 # deep muscles
 "UBERON:0005621": ("rhomboid", "label, plural"),
 "UBERON:0001100": ("pectoralis minor", "label"),
 "UBERON:0005461": ("levator scapulae muscle", "label"),
 "UBERON:0002383": ("supraspinatus muscle", "label"),
 "UBERON:0001129": ("subscapularis muscle", "label"),
 "UBERON:0001505": ("coracobrachialis muscle", "label"),
 "UBERON:0005454": ("abdominal internal oblique muscle", "EXACT synonym"),
 "UBERON:0001221": ("transversus abdominis muscle", "label"),
 "UBERON:0001220": ("quadratus lumborum", "label"),
 "UBERON:0014847": ("vastus intermedius", "label"),
 "UBERON:0008521": ("gluteus minimus", "label"),
 "UBERON:0008529": ("piriformis muscle", "label"),
 "UBERON:0001999": ("iliopsoas", "label"),
 "UBERON:0001298": ("psoas major muscle", "label"),
 "UBERON:0001369": ("iliacus muscle", "label"),
 "UBERON:0000368": ("adductor brevis", "label"),
 "UBERON:0001667": ("tibialis posterior", "label"),
}
G = "src_grays_anatomy_1918"
groups = [
 ("grp_chest","chest","upper body"),("grp_upper_back","upper back","upper body"),
 ("grp_lower_back","lower back","core"),("grp_shoulders","shoulders","upper body"),
 ("grp_biceps_front_arm","biceps and front arm","upper body"),("grp_triceps","triceps","upper body"),
 ("grp_forearms","forearms","upper body"),("grp_core","core","core"),
 ("grp_glutes","glutes","lower body"),("grp_front_thigh","front thigh","lower body"),
 ("grp_back_thigh","back thigh","lower body"),("grp_inner_thigh","inner thigh","lower body"),
 ("grp_calves","calves","lower body"),
]
# Hex body map color per group, in the order of groups. Chosen so that every
# color has at least 3:1 contrast against the body gray #d4d4d4 (the color of
# every body_part hex), every two groups differ in normal vision (OKLab delta E
# x 100 of 8 or more), and groups that touch on the body differ by 15 or more in
# normal vision and by 8 or more under simulated protan, deutan and tritan color
# vision (Machado, Oliveira and Fernandes 2009). tests/test_body_map.py checks
# all of it. Deep muscles take their group's color.
GROUP_COLORS = {
 "grp_chest": "#b33d6e", "grp_upper_back": "#1f6ec9", "grp_lower_back": "#ad5109",
 "grp_shoulders": "#7c3301", "grp_biceps_front_arm": "#4a3d8e", "grp_triceps": "#01546e",
 "grp_forearms": "#028544", "grp_core": "#524f09", "grp_glutes": "#7b275a",
 "grp_front_thigh": "#8750b6", "grp_back_thigh": "#7d7009", "grp_inner_thigh": "#0b7e87",
 "grp_calves": "#025b42",
}
assert list(GROUP_COLORS) == [g[0] for g in groups]
# id, name, common, group, part_of, view, uberon, origin, insertion, action
M = [
 ("mus_pectoralis_major","pectoralis major","pecs","grp_chest","","front","UBERON:0002381",
  "Inner half of the collarbone, front of the breastbone, cartilages of the true ribs and the external oblique aponeurosis",
  "Crest of the greater tubercle of the humerus, by a flat two-layered tendon",
  "Draws the arm forward and across the body and rotates it inward; with the lats and teres major pulls a raised arm back down"),
 ("mus_pectoralis_major_clavicular","pectoralis major, clavicular head","upper chest","grp_chest","mus_pectoralis_major","front","",
  "Front surface of the inner half of the collarbone; fibers run downward and outward",
  "Crest of the greater tubercle of the humerus, in the upper part of the front layer of the tendon",
  "Works with the rest of pectoralis major to draw the arm forward and across the body and rotate it inward"),
 ("mus_pectoralis_major_sternal","pectoralis major, sternocostal head","mid and lower chest","grp_chest","mus_pectoralis_major","front","",
  "Front of the breastbone, cartilages of the true ribs and the external oblique aponeurosis; lower fibers run upward and outward",
  "Crest of the greater tubercle of the humerus, mostly through the back layer of the tendon",
  "Works with the rest of pectoralis major to draw the arm forward and across the body and rotate it inward"),
 ("mus_serratus_anterior","serratus anterior","serratus","grp_chest","","front","UBERON:0001125",
  "Outer surfaces and upper borders of the upper eight or nine ribs",
  "Front (rib-side) surface of the shoulder blade along its inner border, from the upper angle to the lower angle",
  "Carries the shoulder blade forward, as in pushing; lower fibers help the trapezius rotate it so the arm can be raised"),
 ("mus_trapezius","trapezius","traps","grp_upper_back","","back","UBERON:0002380",
  "Back of the skull (occipital bone), the ligament at the back of the neck, and the spines of the seventh neck vertebra and all thoracic vertebrae",
  "Outer third of the collarbone, the acromion and the spine of the shoulder blade",
  "Pulls the shoulder blades back; upper fibers lift the shoulder, lower fibers pull the shoulder blade down, middle and lower fibers rotate it upward"),
 ("mus_latissimus_dorsi","latissimus dorsi","lats","grp_upper_back","","back","UBERON:0001112",
  "Spines of the lower six thoracic vertebrae, the lower-back (lumbodorsal) fascia, the iliac crest and the lower three or four ribs",
  "Floor of the intertubercular groove of the humerus",
  "Pulls the arm down and back and rotates it inward; with the arms fixed, helps pull the trunk up and forward, as in climbing"),
 ("mus_teres_major","teres major","teres major","grp_upper_back","","back","UBERON:0001478",
  "Back surface of the lower angle of the shoulder blade",
  "Crest of the lesser tubercle of the humerus",
  "Helps the lats pull a raised arm down and back and rotate it inward"),
 ("mus_erector_spinae","erector spinae","lower back muscles","grp_lower_back","","back","UBERON:0002462",
  "Broad tendon from the sacrum, the spines of the lumbar and last two thoracic vertebrae, and the back of the iliac crest",
  "Divides into three columns (iliocostalis, longissimus, spinalis) that attach to the ribs and vertebrae up to the neck and skull",
  "Holds the spine upright and bends the trunk backward; one side alone helps bend it to that side"),
 ("mus_deltoid","deltoid","delts","grp_shoulders","","both","UBERON:0001476",
  "Outer third of the collarbone, the acromion, and the spine of the shoulder blade",
  "Deltoid prominence (tuberosity) on the outer side of the middle of the humerus",
  "Raises the arm out from the side to about a right angle; front fibers draw the arm forward, rear fibers draw it backward"),
 ("mus_deltoid_anterior","deltoid, anterior (clavicular) part","front delt","grp_shoulders","mus_deltoid","front","",
  "Front border and upper surface of the outer third of the collarbone",
  "Deltoid prominence (tuberosity) of the humerus",
  "Draws the arm forward, helped by pectoralis major"),
 ("mus_deltoid_lateral","deltoid, lateral (acromial) part","side delt","grp_shoulders","mus_deltoid","both","",
  "Outer edge and upper surface of the acromion",
  "Deltoid prominence (tuberosity) of the humerus",
  "With the rest of the deltoid, raises the arm out from the side to about a right angle"),
 ("mus_deltoid_posterior","deltoid, posterior (spinal) part","rear delt","grp_shoulders","mus_deltoid","back","",
  "Lower lip of the back border of the spine of the shoulder blade",
  "Deltoid prominence (tuberosity) of the humerus",
  "Draws the arm backward, helped by teres major and the lats"),
 ("mus_infraspinatus","infraspinatus","rotator cuff (infraspinatus)","grp_shoulders","","back","UBERON:0001477",
  "Inner two-thirds of the infraspinous fossa on the back of the shoulder blade",
  "Middle impression on the greater tubercle of the humerus",
  "Rotates the arm outward and helps carry it backward"),
 ("mus_teres_minor","teres minor","rotator cuff (teres minor)","grp_shoulders","","back","UBERON:0010496",
  "Back surface of the outer (axillary) border of the shoulder blade, upper two-thirds",
  "Lowest impression on the greater tubercle of the humerus and the bone just below it",
  "Rotates the arm outward and helps carry it backward"),
 ("mus_biceps_brachii","biceps brachii","biceps","grp_biceps_front_arm","","front","UBERON:0001507",
  "Short head from the tip of the coracoid process; long head from the supraglenoid tuberosity of the shoulder blade",
  "Back part of the radial tuberosity, with a fibrous sheet (lacertus fibrosus) to the forearm fascia",
  "Bends the elbow and turns the palm up (supination); to a lesser extent flexes the shoulder"),
 ("mus_brachialis","brachialis","brachialis","grp_biceps_front_arm","","front","UBERON:0001506",
  "Lower half of the front of the humerus, starting around the deltoid insertion",
  "Tuberosity of the ulna and the front of the coronoid process",
  "Bends the elbow"),
 ("mus_triceps_brachii","triceps brachii","triceps","grp_triceps","","back","UBERON:0001509",
  "Long head from the infraglenoid tuberosity of the shoulder blade; lateral and medial heads from the back of the humerus, above and below the radial nerve groove",
  "Back of the upper surface of the olecranon (point of the elbow)",
  "Straightens the elbow; the long head can also help draw the arm backward and toward the body"),
 ("mus_brachioradialis","brachioradialis","brachioradialis","grp_forearms","","both","UBERON:0011011",
  "Upper two-thirds of the lateral supracondylar ridge of the humerus",
  "Outer side of the base of the styloid process of the radius",
  "Bends the elbow, once the biceps and brachialis have started the movement"),
 ("mus_pronator_teres","pronator teres","pronator teres","grp_forearms","","front","UBERON:0001520",
  "Humeral head from just above the medial epicondyle and the common flexor tendon; ulnar head from the inner side of the coronoid process",
  "Rough area at the middle of the outer surface of the radius",
  "Turns the palm down (pronation); helps bend the elbow when the radius is fixed"),
 ("mus_flexor_carpi_radialis","flexor carpi radialis","wrist flexor (thumb side)","grp_forearms","","front","UBERON:0001521",
  "Medial epicondyle of the humerus, by the common flexor tendon",
  "Base of the second metacarpal, with a slip to the third",
  "Bends the wrist and tilts the hand toward the thumb side; helps pronate the hand and bend the elbow"),
 ("mus_palmaris_longus","palmaris longus","palmaris longus","grp_forearms","","front","UBERON:0016493",
  "Medial epicondyle of the humerus, by the common flexor tendon",
  "Transverse carpal ligament and the palmar aponeurosis",
  "Bends the wrist; helps bend the elbow"),
 ("mus_flexor_carpi_ulnaris","flexor carpi ulnaris","wrist flexor (pinky side)","grp_forearms","","front","UBERON:0001522",
  "Humeral head from the medial epicondyle; ulnar head from the inner edge of the olecranon and the upper two-thirds of the back border of the ulna",
  "Pisiform bone, carried on by ligaments to the hamate and fifth metacarpal",
  "Bends the wrist and tilts the hand toward the pinky side; helps bend the elbow"),
 ("mus_extensor_carpi_radialis_longus","extensor carpi radialis longus","wrist extensor (long, thumb side)","grp_forearms","","back","UBERON:0001524",
  "Lower third of the lateral supracondylar ridge of the humerus",
  "Back of the base of the second metacarpal, thumb side",
  "Extends the wrist and tilts the hand toward the thumb side"),
 ("mus_extensor_carpi_radialis_brevis","extensor carpi radialis brevis","wrist extensor (short, thumb side)","grp_forearms","","back","UBERON:0001525",
  "Lateral epicondyle of the humerus, by the common extensor tendon, and the radial collateral ligament of the elbow",
  "Back of the base of the third metacarpal, thumb side",
  "Extends the wrist; may tilt the hand slightly toward the thumb side"),
 ("mus_extensor_digitorum","extensor digitorum","finger extensor","grp_forearms","","back","UBERON:0007612",
  "Lateral epicondyle of the humerus, by the common extensor tendon",
  "Backs of the middle and end bones (second and last phalanges) of the four fingers",
  "Straightens the fingers, then extends the wrist"),
 ("mus_extensor_carpi_ulnaris","extensor carpi ulnaris","wrist extensor (pinky side)","grp_forearms","","back","UBERON:0001526",
  "Lateral epicondyle of the humerus, by the common extensor tendon, and the back border of the ulna",
  "Tubercle on the pinky side of the base of the fifth metacarpal",
  "Extends the wrist; acting alone tilts the hand toward the pinky side"),
 ("mus_rectus_abdominis","rectus abdominis","abs","grp_core","","front","UBERON:0002382",
  "Crest of the pubis and the ligaments in front of the pubic symphysis",
  "Cartilages of the fifth, sixth and seventh ribs",
  "Bends the spine forward, pulling the rib cage toward the pelvis or the pelvis toward the rib cage"),
 ("mus_external_oblique","external oblique","obliques","grp_core","","front","UBERON:0005442",
  "Outer surfaces and lower borders of the lower eight ribs, by eight fleshy slips",
  "Front half of the outer lip of the iliac crest, and a broad aponeurosis to the midline (linea alba) and the inguinal ligament",
  "With the other abdominal muscles compresses the abdomen and bends the trunk forward; one side alone bends it sideways and rotates it"),
 ("mus_gluteus_maximus","gluteus maximus","glutes","grp_glutes","","back","UBERON:0001370",
  "Back of the ilium behind the posterior gluteal line, the back of the lower sacrum, the side of the coccyx and the sacrotuberous ligament",
  "Iliotibial band of the fascia lata, and the gluteal tuberosity of the femur",
  "Extends the hip, bringing the thigh in line with the body; raises the trunk back upright after stooping; lower part also rotates the thigh outward"),
 ("mus_gluteus_medius","gluteus medius","side glutes","grp_glutes","","back","UBERON:0001371",
  "Outer surface of the ilium, between the iliac crest and posterior gluteal line above and the anterior gluteal line below",
  "Oblique ridge on the outer surface of the greater trochanter of the femur",
  "Moves the thigh out to the side (abduction) and steadies the pelvis when standing on one leg; front fibers rotate the thigh inward"),
 ("mus_tensor_fasciae_latae","tensor fasciae latae","TFL","grp_glutes","","front","UBERON:0001376",
  "Front part of the outer lip of the iliac crest and the outer surface of the anterior superior iliac spine",
  "Iliotibial band, about a third of the way down the thigh",
  "Tightens the fascia lata; moves the thigh out to the side and rotates it inward; steadies the pelvis and knee"),
 ("mus_quadriceps_femoris","quadriceps femoris","quads","grp_front_thigh","","front","UBERON:0001377",
  "Four parts: rectus femoris from the hip bone; vastus lateralis, medialis and intermedius from the shaft of the femur",
  "Base of the kneecap by a common tendon, carried on by the patellar ligament to the tibial tuberosity",
  "Straightens the knee"),
 ("mus_rectus_femoris","rectus femoris","quads (rectus femoris)","grp_front_thigh","mus_quadriceps_femoris","front","UBERON:0001378",
  "Anterior inferior iliac spine (straight tendon) and a groove above the rim of the hip socket (reflected tendon)",
  "Base of the kneecap, as part of the quadriceps tendon",
  "Straightens the knee with the rest of the quadriceps; helps flex the hip"),
 ("mus_vastus_lateralis","vastus lateralis","outer quad","grp_front_thigh","mus_quadriceps_femoris","front","UBERON:0001379",
  "Upper intertrochanteric line, greater trochanter, gluteal tuberosity and the upper half of the outer lip of the linea aspera",
  "Outer border of the kneecap, blending with the quadriceps tendon",
  "Straightens the knee with the rest of the quadriceps"),
 ("mus_vastus_medialis","vastus medialis","inner quad (teardrop)","grp_front_thigh","mus_quadriceps_femoris","front","UBERON:0001380",
  "Lower half of the intertrochanteric line, inner lip of the linea aspera and the upper medial supracondylar line",
  "Inner border of the kneecap and the quadriceps tendon",
  "Straightens the knee with the rest of the quadriceps; draws the kneecap inward as well as upward"),
 ("mus_sartorius","sartorius","sartorius","grp_front_thigh","","front","UBERON:0001373",
  "Anterior superior iliac spine and the upper half of the notch below it",
  "Upper part of the inner surface of the shaft of the tibia",
  "Bends the knee and the hip, and moves the thigh outward and rotates it outward"),
 ("mus_biceps_femoris","biceps femoris","hamstrings (outer)","grp_back_thigh","","back","UBERON:0001374",
  "Long head from the ischial tuberosity (sit bone); short head from the outer lip of the linea aspera of the femur",
  "Outer side of the head of the fibula, with a slip to the lateral condyle of the tibia",
  "Bends the knee and, through the long head only (the short head does not cross the hip), extends the hip, drawing the trunk back upright from a stoop; with the knee half bent, rotates the lower leg slightly outward"),
 ("mus_semitendinosus","semitendinosus","hamstrings (inner, cord-like)","grp_back_thigh","","back","UBERON:0001375",
  "Ischial tuberosity (sit bone), by a tendon shared with the long head of biceps femoris",
  "Upper part of the inner surface of the shaft of the tibia",
  "Bends the knee and extends the hip, drawing the trunk back upright from a stoop; with the knee half bent, rotates the lower leg inward"),
 ("mus_semimembranosus","semimembranosus","hamstrings (inner, broad)","grp_back_thigh","","back","UBERON:0001381",
  "Upper and outer impression on the ischial tuberosity (sit bone)",
  "Groove on the back of the medial condyle of the tibia",
  "Bends the knee and extends the hip, drawing the trunk back upright from a stoop; slightly rotates the lower leg inward"),
 ("mus_adductor_longus","adductor longus","adductors (long)","grp_inner_thigh","","front","UBERON:0000303",
  "Front of the pubis, in the angle between its crest and the symphysis",
  "Linea aspera of the femur, between vastus medialis and adductor magnus",
  "Pulls the thigh inward (adduction), helps flex the hip and rotates the thigh outward"),
 ("mus_adductor_magnus","adductor magnus","adductors (large)","grp_inner_thigh","","both","UBERON:0000370",
  "Lower rami of the pubis and ischium and the lower outer edge of the ischial tuberosity",
  "Linea aspera and the line running up from it toward the greater trochanter, and the adductor tubercle on the medial condyle of the femur",
  "Pulls the thigh inward (adduction) and rotates it outward; its back part, which starts at the sit bone, helps extend the hip"),
 ("mus_gracilis","gracilis","gracilis","grp_inner_thigh","","both","UBERON:0000950",
  "Lower half of the pubic symphysis and the upper half of the pubic arch",
  "Upper part of the inner surface of the shaft of the tibia, below the condyle",
  "Pulls the thigh inward (adduction); helps bend the knee and rotate the lower leg inward"),
 ("mus_pectineus","pectineus","pectineus","grp_inner_thigh","","front","UBERON:0001382",
  "Pectineal line of the pubis and the bone just in front of it",
  "Rough line running from the lesser trochanter to the linea aspera of the femur",
  "Pulls the thigh inward (adduction), helps flex the hip and rotates the thigh outward"),
 ("mus_gastrocnemius","gastrocnemius","calves (gastrocnemius)","grp_calves","","both","UBERON:0001388",
  "Two heads, from the back of the medial and lateral condyles of the femur",
  "Back of the heel bone, through the Achilles (calcaneal) tendon shared with the soleus",
  "Points the foot down and raises the heel, as in walking; also helps bend the knee"),
 ("mus_soleus","soleus","calves (soleus)","grp_calves","","both","UBERON:0001389",
  "Back of the head and upper third of the fibula, and the popliteal line and middle third of the inner border of the tibia",
  "Back of the heel bone, through the Achilles (calcaneal) tendon shared with the gastrocnemius",
  "Points the foot down and raises the heel; in standing, steadies the leg on the foot so the body does not fall forward"),
 ("mus_tibialis_anterior","tibialis anterior","shin muscle","grp_calves","","front","UBERON:0001385",
  "Lateral condyle and upper half to two-thirds of the outer surface of the tibia, and the interosseous membrane",
  "Inner and under surface of the first cuneiform bone and the base of the first metatarsal",
  "Pulls the foot up at the ankle (dorsiflexion) and turns the sole inward"),
 ("mus_fibularis_longus","fibularis longus","outer calf (peroneals)","grp_calves","","both","UBERON:0001387",
  "Head and upper two-thirds of the outer surface of the fibula",
  "Outer side of the base of the first metatarsal and of the first cuneiform bone, reached by crossing under the sole",
  "Points the foot down and turns the sole outward; helps hold up the arch across the foot"),
]
# Deep muscles: not seen on the surface, so each names in shown_as the surface
# muscle that lies directly over it, which is what a body map lights up for it.
# view is the side it would be seen from with that surface muscle removed.
# A deep muscle sits in its surface muscle's group unless its job says otherwise
# (the two rotator cuff muscles go with the shoulders, like infraspinatus and
# teres minor; coracobrachialis with the front arm). Multifidus has no Uberon class.
# id, name, common, group, part_of, view, uberon, origin, insertion, action, shown_as
D = [
 ("mus_rhomboids","rhomboids","rhomboids","grp_upper_back","","back","UBERON:0005621",
  "Rhomboid minor from the lower part of the ligament at the back of the neck and the spines of the seventh neck and first thoracic vertebrae; rhomboid major from the spines of the second to fifth thoracic vertebrae",
  "Inner (spine-side) border of the shoulder blade, from the root of its spine down to the lower angle",
  "Pull the shoulder blade back toward the spine, working with the middle and lower trapezius; they also help lift it, and by drawing its lower angle up and back turn the shoulder socket downward",
  "mus_trapezius"),
 ("mus_levator_scapulae","levator scapulae","levator scapulae","grp_upper_back","","back","UBERON:0005461",
  "Transverse processes of the upper four neck vertebrae",
  "Inner border of the shoulder blade, between its upper inner angle and the root of its spine",
  "Raises the upper inner angle of the shoulder blade",
  "mus_trapezius"),
 ("mus_pectoralis_minor","pectoralis minor","pec minor","grp_chest","","front","UBERON:0001100",
  "Upper edges and outer surfaces of the third, fourth and fifth ribs, near their cartilages",
  "Inner border and upper surface of the coracoid process of the shoulder blade",
  "Pulls the point of the shoulder down, drawing the shoulder blade down and in against the ribs; helps tip its lower angle backward",
  "mus_pectoralis_major"),
 ("mus_supraspinatus","supraspinatus","rotator cuff (supraspinatus)","grp_shoulders","","back","UBERON:0002383",
  "Inner two-thirds of the supraspinous fossa, the hollow above the spine of the shoulder blade",
  "Highest impression on the greater tubercle of the humerus",
  "Helps the deltoid lift the arm away from the side and holds the head of the humerus in its socket",
  "mus_trapezius"),
 ("mus_subscapularis","subscapularis","rotator cuff (subscapularis)","grp_shoulders","","front","UBERON:0001129",
  "Inner two-thirds of the subscapular fossa, the front (rib-side) surface of the shoulder blade",
  "Lesser tubercle of the humerus and the front of the shoulder joint capsule",
  "Rotates the arm inward and guards the front of the shoulder joint",
  "mus_serratus_anterior"),
 ("mus_coracobrachialis","coracobrachialis","coracobrachialis","grp_biceps_front_arm","","front","UBERON:0001505",
  "Tip of the coracoid process of the shoulder blade, together with the short head of the biceps",
  "Middle of the inner surface of the shaft of the humerus",
  "Helps draw the arm forward and in toward the body, and helps hold the head of the humerus in its socket",
  "mus_biceps_brachii"),
 ("mus_internal_oblique","internal oblique","deep obliques","grp_core","","front","UBERON:0005454",
  "Outer half of the inguinal ligament, front two-thirds of the iliac crest and the lower-back (lumbodorsal) fascia",
  "Cartilages of the lower three ribs, and a broad aponeurosis to the midline (linea alba) and the crest of the pubis",
  "With the other abdominal muscles compresses the abdomen and bends the trunk forward; one side alone bends it sideways and rotates it",
  "mus_external_oblique"),
 ("mus_transversus_abdominis","transversus abdominis","deep abs (TVA)","grp_core","","front","UBERON:0001221",
  "Outer third of the inguinal ligament, front three-quarters of the inner lip of the iliac crest, inner surfaces of the cartilages of the lower six ribs and the lower-back (lumbodorsal) fascia",
  "Midline of the abdomen (linea alba) by a broad aponeurosis, its lowest fibers reaching the crest of the pubis",
  "With the other abdominal muscles compresses the abdomen",
  "mus_external_oblique"),
 ("mus_quadratus_lumborum","quadratus lumborum","QL","grp_lower_back","","back","UBERON:0001220",
  "Iliolumbar ligament and the part of the iliac crest next to it",
  "Lower border of the last rib and the tips of the transverse processes of the upper four lumbar vertebrae",
  "Draws down and steadies the last rib in breathing; one side alone lifts the pelvis toward its own side, bending the trunk sideways",
  "mus_erector_spinae"),
 ("mus_multifidus","multifidus","multifidus","grp_lower_back","","back","",
  "Back of the sacrum and the erector spinae tendon; higher up, the mamillary processes of the lumbar vertebrae, the transverse processes of the thoracic vertebrae and the articular processes of the lower four neck vertebrae",
  "Spinous process of a vertebra one to four levels above each origin, as far up as the second neck vertebra",
  "Helps bend the lower spine backward and steadies each vertebra on the next; helps rotate the spine so the front of the trunk turns to the opposite side",
  "mus_erector_spinae"),
 ("mus_gluteus_minimus","gluteus minimus","deep side glutes","grp_glutes","","back","UBERON:0008521",
  "Outer surface of the ilium between the anterior and inferior gluteal lines",
  "Front border of the greater trochanter of the femur",
  "Moves the thigh out to the side (abduction) and, with gluteus medius, steadies the pelvis when standing on one leg; front fibers rotate the thigh inward",
  "mus_gluteus_medius"),
 ("mus_piriformis","piriformis","piriformis","grp_glutes","","back","UBERON:0008529",
  "Front of the sacrum, by three fleshy slips, and the edge of the greater sciatic opening",
  "Upper border of the greater trochanter of the femur",
  "Rotates the thigh outward; in sitting, with the hip bent, helps move the thigh out to the side instead",
  "mus_gluteus_maximus"),
 ("mus_vastus_intermedius","vastus intermedius","deep quad","grp_front_thigh","mus_quadriceps_femoris","front","UBERON:0014847",
  "Front and outer surfaces of the upper two-thirds of the shaft of the femur",
  "Base of the kneecap, as the deep part of the quadriceps tendon",
  "Straightens the knee with the rest of the quadriceps",
  "mus_rectus_femoris"),
 ("mus_iliopsoas","iliopsoas","hip flexors","grp_front_thigh","","front","UBERON:0001999",
  "Two parts: psoas major from the lumbar spine, iliacus from the inner surface of the hip bone",
  "Lesser trochanter of the femur, by a shared tendon that passes under the inguinal ligament and in front of the hip joint",
  "Flexes the hip, bringing the thigh up toward the trunk",
  "mus_sartorius"),
 ("mus_psoas_major","psoas major","hip flexors (psoas)","grp_front_thigh","mus_iliopsoas","front","UBERON:0001298",
  "Transverse processes, bodies and discs of the lumbar vertebrae, and the body of the last thoracic vertebra",
  "Lesser trochanter of the femur",
  "Flexes the hip together with the iliacus; with the thigh fixed, helps bend the lower spine forward and to its own side, as in sitting up from lying down",
  "mus_sartorius"),
 ("mus_iliacus","iliacus","hip flexors (iliacus)","grp_front_thigh","mus_iliopsoas","front","UBERON:0001369",
  "Upper two-thirds of the iliac fossa, the hollow inner surface of the hip bone, and the inner lip of the iliac crest",
  "Outer side of the psoas major tendon, and the femur just below the lesser trochanter",
  "Flexes the hip together with psoas major",
  "mus_sartorius"),
 ("mus_adductor_brevis","adductor brevis","adductors (short)","grp_inner_thigh","","front","UBERON:0000368",
  "Outer surfaces of the upper and lower rami of the pubis",
  "Line running from the lesser trochanter to the linea aspera, and the upper part of the linea aspera, behind pectineus and adductor longus",
  "Pulls the thigh inward (adduction), helps flex the hip and rotates the thigh outward",
  "mus_adductor_longus"),
 ("mus_tibialis_posterior","tibialis posterior","deep calf (tibialis posterior)","grp_calves","","back","UBERON:0001667",
  "Back of the interosseous membrane and the neighboring back surfaces of the tibia and fibula",
  "Tuberosity of the navicular bone, with slips to the other tarsal bones and the bases of the second, third and fourth metatarsals",
  "Turns the sole inward, with tibialis anterior, and helps point the foot down; its tendon helps hold up the arch of the foot",
  "mus_soleus"),
]

# Joint movements. Names of joint actions are standard terms, so the rows are ours.
# movement_id is mov_<joint>_<action>. plane is the plane the limb moves in from
# the standing position: sagittal (forward and back), frontal (out to the side
# and back in), transverse (turning, or across the body at shoulder height).
# joint, action, plane
MOVEMENTS = [
 ("shoulder","flexion","sagittal"),("shoulder","extension","sagittal"),
 ("shoulder","abduction","frontal"),("shoulder","adduction","frontal"),
 ("shoulder","horizontal adduction","transverse"),("shoulder","horizontal abduction","transverse"),
 ("shoulder","internal rotation","transverse"),("shoulder","external rotation","transverse"),
 ("shoulder blade","retraction","transverse"),("shoulder blade","protraction","transverse"),
 ("shoulder blade","elevation","frontal"),("shoulder blade","depression","frontal"),
 ("shoulder blade","upward rotation","frontal"),("shoulder blade","downward rotation","frontal"),
 ("elbow","flexion","sagittal"),("elbow","extension","sagittal"),
 ("forearm","supination","transverse"),("forearm","pronation","transverse"),
 ("wrist","flexion","sagittal"),("wrist","extension","sagittal"),
 ("wrist","radial deviation","frontal"),("wrist","ulnar deviation","frontal"),
 ("fingers","extension","sagittal"),
 ("trunk","flexion","sagittal"),("trunk","extension","sagittal"),
 ("trunk","lateral flexion","frontal"),("trunk","rotation","transverse"),
 ("hip","flexion","sagittal"),("hip","extension","sagittal"),
 ("hip","abduction","frontal"),("hip","adduction","frontal"),
 ("hip","internal rotation","transverse"),("hip","external rotation","transverse"),
 ("knee","flexion","sagittal"),("knee","extension","sagittal"),
 ("knee","internal rotation","transverse"),("knee","external rotation","transverse"),
 ("ankle","plantarflexion","sagittal"),("ankle","dorsiflexion","sagittal"),
 ("foot","inversion","frontal"),("foot","eversion","frontal"),
]

# Movement to muscle bridge: one row for each joint movement that a muscle's
# action text above states. A named part gets a row for every movement its own
# action text states. A part's movements are a union: its own rows plus all of
# its parent's rows (both pectoralis heads also adduct the arm, through the
# pectoralis major row), so parent rows are not repeated on the parts. A data
# test keeps every part with a parent and a union of at least one row. Actions that are not joint movements (compressing
# the abdomen, steadying a joint, tightening a fascia, holding up an arch) have no row.
# Role: P = prime mover, S = synergist. Gray's 1918 decides where it ranks the
# muscles: P when it gives the movement to the muscle outright or calls it the
# chief or direct agent; S when it says the muscle helps, assists, acts slightly
# or to a lesser extent, acts only once another muscle has begun, or by
# continuing its own action. Where Gray's states a movement for several muscles
# without ranking them, the role is our judgment: the muscle whose main pull it
# is gets P, a muscle for which it accompanies another main pull gets S (for
# example latissimus dorsi and pectoralis major rotating the arm inward beside
# subscapularis, the adductors rotating the thigh outward beside piriformis).
# Roles are defaults for the movement alone, whatever the position or load;
# fact_exercise_muscle may raise a muscle's role for a given exercise.
# A third item on a row is its source when that is not Gray's 1918.
MB86, N10 = "src_macintosh_1986_multifidus", "src_neumann_2010_hip"
P, S = "prime mover", "synergist"
BRIDGE = {
 ("shoulder","flexion"): [("mus_deltoid_anterior",P),("mus_pectoralis_major",S),("mus_pectoralis_major_clavicular",S),("mus_pectoralis_major_sternal",S),("mus_biceps_brachii",S),("mus_coracobrachialis",S)],
 ("shoulder","extension"): [("mus_latissimus_dorsi",P),("mus_deltoid_posterior",P),("mus_teres_major",S),("mus_triceps_brachii",S),("mus_infraspinatus",S),("mus_teres_minor",S)],
 ("shoulder","abduction"): [("mus_deltoid",P),("mus_deltoid_lateral",P),("mus_supraspinatus",S)],
 ("shoulder","adduction"): [("mus_latissimus_dorsi",P),("mus_pectoralis_major",P),("mus_teres_major",S),("mus_triceps_brachii",S),("mus_coracobrachialis",S)],
 ("shoulder","horizontal adduction"): [("mus_pectoralis_major",P),("mus_pectoralis_major_clavicular",P),("mus_pectoralis_major_sternal",P),("mus_deltoid_anterior",S)],
 ("shoulder","horizontal abduction"): [("mus_deltoid_posterior",P),("mus_infraspinatus",S),("mus_teres_minor",S)],
 ("shoulder","internal rotation"): [("mus_subscapularis",P),("mus_latissimus_dorsi",S),("mus_pectoralis_major",S),("mus_pectoralis_major_clavicular",S),("mus_pectoralis_major_sternal",S),("mus_teres_major",S)],
 ("shoulder","external rotation"): [("mus_infraspinatus",P),("mus_teres_minor",P)],
 ("shoulder blade","retraction"): [("mus_trapezius",P),("mus_rhomboids",P)],
 ("shoulder blade","protraction"): [("mus_serratus_anterior",P)],
 ("shoulder blade","elevation"): [("mus_trapezius",P),("mus_levator_scapulae",P),("mus_rhomboids",S)],
 ("shoulder blade","depression"): [("mus_trapezius",P),("mus_pectoralis_minor",P)],
 ("shoulder blade","upward rotation"): [("mus_trapezius",P),("mus_serratus_anterior",S)],
 ("shoulder blade","downward rotation"): [("mus_rhomboids",P),("mus_pectoralis_minor",S)],
 ("elbow","flexion"): [("mus_biceps_brachii",P),("mus_brachialis",P),("mus_brachioradialis",S),("mus_pronator_teres",S),("mus_flexor_carpi_radialis",S),("mus_palmaris_longus",S),("mus_flexor_carpi_ulnaris",S)],
 ("elbow","extension"): [("mus_triceps_brachii",P)],
 ("forearm","supination"): [("mus_biceps_brachii",P)],
 ("forearm","pronation"): [("mus_pronator_teres",P),("mus_flexor_carpi_radialis",S)],
 ("wrist","flexion"): [("mus_flexor_carpi_radialis",P),("mus_palmaris_longus",P),("mus_flexor_carpi_ulnaris",P)],
 ("wrist","extension"): [("mus_extensor_carpi_radialis_longus",P),("mus_extensor_carpi_radialis_brevis",P),("mus_extensor_carpi_ulnaris",P),("mus_extensor_digitorum",S)],
 ("wrist","radial deviation"): [("mus_flexor_carpi_radialis",P),("mus_extensor_carpi_radialis_longus",P),("mus_extensor_carpi_radialis_brevis",S)],
 ("wrist","ulnar deviation"): [("mus_flexor_carpi_ulnaris",P),("mus_extensor_carpi_ulnaris",P)],
 ("fingers","extension"): [("mus_extensor_digitorum",P)],
 ("trunk","flexion"): [("mus_rectus_abdominis",P),("mus_external_oblique",S),("mus_internal_oblique",S),("mus_psoas_major",S)],
 ("trunk","extension"): [("mus_erector_spinae",P),("mus_multifidus",S,MB86)],
 ("trunk","lateral flexion"): [("mus_external_oblique",P),("mus_internal_oblique",P),("mus_quadratus_lumborum",P),("mus_erector_spinae",S),("mus_psoas_major",S)],
 ("trunk","rotation"): [("mus_external_oblique",P),("mus_internal_oblique",P),("mus_multifidus",S,MB86)],
 ("hip","flexion"): [("mus_iliopsoas",P),("mus_psoas_major",P),("mus_iliacus",P),("mus_rectus_femoris",S),("mus_sartorius",S),("mus_pectineus",S),("mus_adductor_longus",S),("mus_adductor_brevis",S)],
 ("hip","extension"): [("mus_gluteus_maximus",P),("mus_biceps_femoris",P),("mus_semitendinosus",P),("mus_semimembranosus",P),("mus_adductor_magnus",S,N10)],
 ("hip","abduction"): [("mus_gluteus_medius",P),("mus_gluteus_minimus",P),("mus_tensor_fasciae_latae",S),("mus_sartorius",S),("mus_piriformis",S)],
 ("hip","adduction"): [("mus_adductor_longus",P),("mus_adductor_magnus",P),("mus_adductor_brevis",P),("mus_pectineus",P),("mus_gracilis",P)],
 ("hip","internal rotation"): [("mus_gluteus_medius",P),("mus_gluteus_minimus",P),("mus_tensor_fasciae_latae",S)],
 ("hip","external rotation"): [("mus_piriformis",P),("mus_gluteus_maximus",S),("mus_sartorius",S),("mus_pectineus",S),("mus_adductor_longus",S),("mus_adductor_magnus",S),("mus_adductor_brevis",S)],
 ("knee","flexion"): [("mus_biceps_femoris",P),("mus_semitendinosus",P),("mus_semimembranosus",P),("mus_sartorius",S),("mus_gracilis",S),("mus_gastrocnemius",S)],
 ("knee","extension"): [("mus_quadriceps_femoris",P),("mus_rectus_femoris",P),("mus_vastus_lateralis",P),("mus_vastus_medialis",P),("mus_vastus_intermedius",P)],
 ("knee","internal rotation"): [("mus_semitendinosus",P),("mus_semimembranosus",S),("mus_gracilis",S)],
 ("knee","external rotation"): [("mus_biceps_femoris",P)],
 ("ankle","plantarflexion"): [("mus_gastrocnemius",P),("mus_soleus",P),("mus_tibialis_posterior",S),("mus_fibularis_longus",S)],
 ("ankle","dorsiflexion"): [("mus_tibialis_anterior",P)],
 ("foot","inversion"): [("mus_tibialis_anterior",P),("mus_tibialis_posterior",P)],
 ("foot","eversion"): [("mus_fibularis_longus",P)],
}


def movement_id(joint, action):
    return "mov_" + f"{joint} {action}".replace(" ", "_")


muscle_ids = [m[0] for m in M] + [d[0] for d in D]
assert len(set(muscle_ids)) == len(muscle_ids), "duplicate muscle_id"
assert set(BRIDGE) == set((j, a) for j, a, _ in MOVEMENTS), "BRIDGE and MOVEMENTS differ"
for pairs in BRIDGE.values():
    assert all(row[0] in muscle_ids for row in pairs), pairs

with open(root / "data" / "reference" / "dim_muscle_group.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["muscle_group_id", "name", "region", "display_order", "color"])
    for i, (gid, n, r) in enumerate(groups, 1):
        w.writerow([gid, n, r, i, GROUP_COLORS[gid]])
with open(root / "data" / "reference" / "dim_muscle.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["muscle_id", "name", "common_name", "muscle_group_id", "part_of_muscle_id", "layer",
                "shown_as_muscle_id", "view", "uberon_id", "origin", "insertion", "action", "source_id"])
    for (mid, n, c, g, p, v, u, o, i, a) in M:
        w.writerow([mid, n, c, g, p, "surface", "", v, u, o, i, a, G])
    for (mid, n, c, g, p, v, u, o, i, a, shown) in D:
        w.writerow([mid, n, c, g, p, "deep", shown, v, u, o, i, a, G])
with open(root / "data" / "reference" / "dim_movement.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["movement_id", "joint", "action", "plane", "source_id"])
    for (joint, action, plane) in MOVEMENTS:
        w.writerow([movement_id(joint, action), joint, action, plane, "src_gym_atlas"])
with open(root / "data" / "reference" / "bridge_movement_muscle.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["movement_id", "muscle_id", "role", "source_id"])
    for (joint, action, plane) in MOVEMENTS:
        for (mid, role, *src) in BRIDGE[(joint, action)]:
            w.writerow([movement_id(joint, action), mid, role, src[0] if src else G])

lines = [
    "# Uberon matches for dim_muscle",
    "",
    f"Every id, Uberon label and EXACT synonym below was re-checked on {UBERON_CHECKED_ON} "
    "against uberon-basic.obo from the latest Uberon release on GitHub "
    f"(github.com/obophenotype/uberon, data-version uberon/releases/{UBERON_RELEASE}, CC BY 3.0): "
    f"all {len(UBERON)} ids exist, none is obsolete, and every label and synonym is as listed. "
    "Re-check before each data release.",
    "",
    "Match type: label = our name is the Uberon label, with a trailing \"muscle\" or "
    "\"muscle group\" dropped; EXACT synonym = our name is an EXACT synonym of that "
    "class in Uberon; label, plural = our name is the plural of the label, for a class "
    "that covers both muscles of a pair. Rows with no id are named parts, or a muscle "
    "(multifidus), that have no Uberon class.",
    "",
    "| muscle_id | name | uberon_id | Uberon label | match type |",
    "|---|---|---|---|---|",
]
for (mid, n, c, g, p, v, u, o, i, a, *_) in M + D:
    if u:
        label, kind = UBERON[u]
        lines.append(f"| {mid} | {n} | {u} | {label} | {kind} |")
    else:
        lines.append(f"| {mid} | {n} |  | no Uberon class | none |")
(root / "docs" / "sources" / "uberon_matches.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
