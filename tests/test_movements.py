"""Deep muscles, joint movements and the movement-to-muscle bridge."""
import subprocess
import sys

from gym_atlas.build import REPO_ROOT, run_data_tests

# Muscle groups that touch on the body. A deep muscle sits in the group of the
# surface muscle it is drawn under, or in one that adjoins it.
ADJOINING_GROUPS = {frozenset(p) for p in [
    ("grp_chest", "grp_shoulders"), ("grp_chest", "grp_core"),
    ("grp_upper_back", "grp_shoulders"), ("grp_upper_back", "grp_lower_back"),
    ("grp_lower_back", "grp_core"), ("grp_lower_back", "grp_glutes"),
    ("grp_shoulders", "grp_biceps_front_arm"), ("grp_shoulders", "grp_triceps"),
    ("grp_biceps_front_arm", "grp_triceps"), ("grp_biceps_front_arm", "grp_forearms"),
    ("grp_triceps", "grp_forearms"), ("grp_core", "grp_front_thigh"),
    ("grp_glutes", "grp_back_thigh"), ("grp_glutes", "grp_front_thigh"),
    ("grp_front_thigh", "grp_inner_thigh"), ("grp_front_thigh", "grp_back_thigh"),
    ("grp_back_thigh", "grp_inner_thigh"), ("grp_back_thigh", "grp_calves"),
    ("grp_front_thigh", "grp_calves"),
]}

# The joint actions the plan names; the table may hold more.
PLAN_MOVEMENTS = [
    ("shoulder", "flexion"), ("shoulder", "extension"), ("shoulder", "abduction"),
    ("shoulder", "adduction"), ("shoulder", "horizontal adduction"),
    ("shoulder", "horizontal abduction"), ("shoulder", "internal rotation"),
    ("shoulder", "external rotation"),
    ("shoulder blade", "retraction"), ("shoulder blade", "protraction"),
    ("shoulder blade", "elevation"), ("shoulder blade", "depression"),
    ("elbow", "flexion"), ("elbow", "extension"), ("wrist", "flexion"), ("wrist", "extension"),
    ("trunk", "flexion"), ("trunk", "extension"), ("trunk", "rotation"), ("trunk", "lateral flexion"),
    ("hip", "flexion"), ("hip", "extension"), ("hip", "abduction"), ("hip", "adduction"),
    ("knee", "flexion"), ("knee", "extension"),
    ("ankle", "plantarflexion"), ("ankle", "dorsiflexion"),
]

# Deep muscles the plan names (iliopsoas as a whole and its two parts).
PLAN_DEEP = {
    "mus_rhomboids", "mus_pectoralis_minor", "mus_levator_scapulae", "mus_supraspinatus",
    "mus_subscapularis", "mus_coracobrachialis", "mus_internal_oblique",
    "mus_transversus_abdominis", "mus_quadratus_lumborum", "mus_multifidus",
    "mus_vastus_intermedius", "mus_gluteus_minimus", "mus_piriformis", "mus_iliopsoas",
    "mus_psoas_major", "mus_iliacus", "mus_tibialis_posterior", "mus_adductor_brevis",
}

# Muscles whose stated action is not a joint movement, so they have no bridge row.
NO_JOINT_MOVEMENT = {"mus_transversus_abdominis"}


def _failing(con, name):
    return {r.name: r.failing_rows for r in run_data_tests(con)}[name]


def _columns(con, table):
    return [r[0] for r in con.execute(
        "select column_name from information_schema.columns "
        f"where table_name = '{table}' order by ordinal_position").fetchall()]


def test_deep_muscle_count(con):
    n = con.execute("select count(*) from dim_muscle where layer = 'deep'").fetchone()[0]
    assert 12 <= n <= 30


def test_plan_deep_muscles_present(con):
    deep = {r[0] for r in con.execute("select muscle_id from dim_muscle where layer = 'deep'").fetchall()}
    assert PLAN_DEEP <= deep


def test_deep_rows_shown_as_surface_in_same_or_adjoining_group(con):
    rows = con.execute("""
        select d.muscle_id, d.muscle_group_id, s.layer, s.muscle_group_id
        from dim_muscle d left join dim_muscle s on s.muscle_id = d.shown_as_muscle_id
        where d.layer = 'deep'""").fetchall()
    assert rows
    for muscle_id, group, shown_layer, shown_group in rows:
        assert shown_layer == "surface", muscle_id
        assert group == shown_group or frozenset((group, shown_group)) in ADJOINING_GROUPS, muscle_id


def test_deep_rows_seen_from_the_side_of_their_surface_muscle(con):
    """A deep muscle is lit through its surface muscle, so both must be on a shared view."""
    rows = con.execute("""
        select d.muscle_id, d.view, s.view
        from dim_muscle d join dim_muscle s on s.muscle_id = d.shown_as_muscle_id
        where d.layer = 'deep'""").fetchall()
    for muscle_id, view, shown_view in rows:
        assert view == shown_view or "both" in (view, shown_view), muscle_id


def test_movement_columns(con):
    assert _columns(con, "dim_movement") == ["movement_id", "joint", "action", "plane", "source_id"]
    assert _columns(con, "bridge_movement_muscle") == ["movement_id", "muscle_id", "role", "source_id"]


def test_plan_movements_present(con):
    have = set(con.execute("select joint, action from dim_movement").fetchall())
    assert [m for m in PLAN_MOVEMENTS if m not in have] == []


def test_movement_ids_follow_joint_and_action(con):
    """mov_<joint>_<action>, words joined by single underscores."""
    for movement_id, joint, action in con.execute(
            "select movement_id, joint, action from dim_movement").fetchall():
        assert movement_id == "mov_" + f"{joint} {action}".replace(" ", "_"), movement_id


def test_movement_rules_pass(con):
    assert _failing(con, "movement_keys") == 0
    assert _failing(con, "movement_muscle_rules") == 0


def test_movement_keys_catch_bad_rows(con):
    con.execute("insert into dim_movement values ('mov_Bad__id', 'hip', 'x', 'sagittal', 'src_gym_atlas')")
    con.execute("insert into bridge_movement_muscle values "
                "('mov_Bad__id', 'mus_deltoid', 'prime mover', 'src_gym_atlas')")
    assert _failing(con, "movement_keys") == 1
    con.execute("insert into dim_movement values ('mov_test_plane', 'hip', 'y', 'diagonal', 'src_gym_atlas')")
    con.execute("insert into dim_movement values ('mov_test_source', 'hip', 'z', 'frontal', 'src_nope')")
    con.execute("insert into dim_movement values ('mov_test_blank', 'hip', ' ', 'frontal', 'src_gym_atlas')")
    con.execute("insert into dim_movement values ('mov_test_twice', 'hip', 'flexion', 'sagittal', 'src_gym_atlas')")
    assert _failing(con, "movement_keys") == 5


def test_movement_muscle_rules_catch_bad_rows(con):
    con.execute("insert into bridge_movement_muscle values "
                "('mov_nope', 'mus_deltoid', 'prime mover', 'src_grays_anatomy_1918')")
    con.execute("insert into bridge_movement_muscle values "
                "('mov_hip_flexion', 'mus_nope', 'synergist', 'src_grays_anatomy_1918')")
    con.execute("insert into bridge_movement_muscle values "
                "('mov_hip_flexion', 'mus_deltoid', 'stabilizer', 'src_grays_anatomy_1918')")
    con.execute("insert into bridge_movement_muscle values "
                "('mov_hip_abduction', 'mus_deltoid', 'synergist', 'src_nope')")
    assert _failing(con, "movement_muscle_rules") == 4
    # the same pair twice
    con.execute("insert into bridge_movement_muscle values "
                "('mov_hip_flexion', 'mus_iliopsoas', 'prime mover', 'src_grays_anatomy_1918')")
    assert _failing(con, "movement_muscle_rules") == 5
    # a movement whose only rows are synergists
    con.execute("insert into dim_movement values ('mov_test_lonely', 'hip', 'x', 'sagittal', 'src_gym_atlas')")
    con.execute("insert into bridge_movement_muscle values "
                "('mov_test_lonely', 'mus_deltoid', 'synergist', 'src_grays_anatomy_1918')")
    assert _failing(con, "movement_muscle_rules") == 6


def test_every_muscle_reaches_a_movement(con):
    """Each muscle has a bridge row itself or through its parent, apart from
    the ones whose stated action is not a joint movement."""
    rows = con.execute("""
        select m.muscle_id from dim_muscle m
        where not exists (select 1 from bridge_movement_muscle b where b.muscle_id = m.muscle_id)
          and not exists (select 1 from bridge_movement_muscle b where b.muscle_id = m.part_of_muscle_id)
        order by 1""").fetchall()
    assert {r[0] for r in rows} == NO_JOINT_MOVEMENT


def test_known_prime_movers(con):
    """A few rows any anatomy text agrees on."""
    got = set(con.execute(
        "select movement_id, muscle_id from bridge_movement_muscle where role = 'prime mover'").fetchall())
    for pair in [
        ("mov_knee_extension", "mus_quadriceps_femoris"),
        ("mov_elbow_extension", "mus_triceps_brachii"),
        ("mov_elbow_flexion", "mus_biceps_brachii"),
        ("mov_shoulder_abduction", "mus_deltoid"),
        ("mov_hip_extension", "mus_gluteus_maximus"),
        ("mov_hip_flexion", "mus_iliopsoas"),
        ("mov_shoulder_blade_retraction", "mus_rhomboids"),
        ("mov_shoulder_internal_rotation", "mus_subscapularis"),
        ("mov_ankle_plantarflexion", "mus_gastrocnemius"),
        ("mov_trunk_flexion", "mus_rectus_abdominis"),
    ]:
        assert pair in got, pair


def test_bridge_sources(con):
    assert con.execute("select distinct source_id from bridge_movement_muscle").fetchall() == [
        ("src_grays_anatomy_1918",)]


def test_make_muscles_reproduces_movement_csvs(tmp_path):
    """tools/make_muscles.py also writes the movement tables."""
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "make_muscles.py"), str(tmp_path)],
                   check=True)
    for rel in ("data/reference/dim_movement.csv", "data/reference/bridge_movement_muscle.csv"):
        assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes(), rel
