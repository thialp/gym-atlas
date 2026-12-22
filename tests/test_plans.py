"""The plan builder: int_session_candidates, mart_plan_session, mart_plan_muscle_week."""
import pytest
from gym_atlas.build import build_database, export_marts, run_data_tests

CANDIDATE_COLUMNS = ["gym_id", "kind", "exercise_id", "equipment_type_id", "muscle_group_id",
                     "group_tier", "group_position", "top_muscle_id", "involvement", "prime_mover_groups",
                     "also_needed_types", "equipment_rank", "guided", "candidate_rank", "candidates",
                     "rotation_pool", "cardio_family", "family_position", "families", "met",
                     "tied_groups", "tie_day"]
MAJOR = ["grp_chest", "grp_upper_back", "grp_shoulders", "grp_front_thigh", "grp_back_thigh",
         "grp_glutes", "grp_core"]
MINOR = ["grp_biceps_front_arm", "grp_triceps", "grp_lower_back", "grp_calves", "grp_inner_thigh",
         "grp_forearms"]
QUADS = {"mus_quadriceps_femoris", "mus_rectus_femoris", "mus_vastus_lateralis", "mus_vastus_medialis",
         "mus_vastus_intermedius"}
SESSION_COLUMNS = ["gym_id", "schedule_id", "split_id", "plan_id", "day_number", "slot", "kind",
                   "exercise_id", "equipment_type_id", "sets", "reps_low", "reps_high", "rest_seconds",
                   "minutes", "met", "flag", "muscle_group_id", "pick", "exercise_name", "equipment_name"]
WEEK_COLUMNS = ["gym_id", "schedule_id", "split_id", "plan_id", "muscle_group_id", "weekly_sets",
                "prime_mover_sets", "sessions_with_group", "rule_low", "rule_high", "flag"]
A3 = "gym_sample_a__sch_3d_45s_30c__split_full_body_3"
A2 = "gym_sample_a__sch_2d_60s_0c__split_full_body_2"
B3 = "gym_sample_b__sch_3d_45s_30c__split_full_body_3"
B2 = "gym_sample_b__sch_2d_60s_0c__split_full_body_2"
X3 = "gym_sample_x__sch_3d_45s_30c__split_full_body_3"
DATA_TESTS = ("plan_request_rules", "plan_session_rules", "plan_muscle_week_rules",
              "session_candidates_rules")
# the candidate row a strength row fills: its gym, exercise and group
FILLS = ("int_session_candidates c on c.gym_id = s.gym_id and c.kind = 'strength' "
         "and c.exercise_id = s.exercise_id and c.muscle_group_id = s.muscle_group_id")


def _columns(con, table):
    return [r[0] for r in con.execute(
        "select column_name from information_schema.columns "
        f"where table_name = '{table}' order by ordinal_position").fetchall()]


def _failing(con):
    got = {r.name: r.failing_rows for r in run_data_tests(con)}
    return {name: got[name] for name in DATA_TESTS}


def _gym(tmp_path, equipment, requests=(("sch_3d_45s_30c", "split_full_body_3"),)):
    """Build with one sample gym: equipment as (type name, quantity), requests as
    (schedule_id, split_id)."""
    (tmp_path / "input_gym.csv").write_text(
        "gym_id,name,kind\r\ngym_sample_x,Sample club X,sample real\r\n", encoding="utf-8")
    (tmp_path / "input_gym_equipment.csv").write_text(
        "gym_id,raw_name,quantity\r\n" + "".join(f"gym_sample_x,{n},{q}\r\n" for n, q in equipment),
        encoding="utf-8")
    (tmp_path / "plan_requests.csv").write_text(
        "gym_id,schedule_id,split_id\r\n" + "".join(f"gym_sample_x,{s},{p}\r\n" for s, p in requests),
        encoding="utf-8")
    con = build_database(samples_dir=str(tmp_path))
    assert con.execute("select count(*) from int_gym_equipment_match "
                       "where equipment_type_id is null").fetchone()[0] == 0
    return con


def _strength(con, plan_id):
    """(day, slot, exercise_id, top muscle in the group it fills, group, guided) of the
    strength rows, in order."""
    return con.execute(f"""
        select s.day_number, s.slot, s.exercise_id, c.top_muscle_id, s.muscle_group_id, c.guided
        from mart_plan_session s
        join {FILLS}
        where s.plan_id = '{plan_id}' and s.kind = 'strength'
        order by s.day_number, s.slot""").fetchall()


def _days(rows):
    days = {}
    for r in rows:
        days.setdefault(r[0], []).append(r)
    return days


def _day_flags(con, plan_id):
    return dict(con.execute(f"""select day_number, string_agg(flag, '; ' order by slot)
        from mart_plan_session where plan_id = '{plan_id}' group by day_number""").fetchall())


# ---- shape -------------------------------------------------------------------

def test_columns(con):
    assert _columns(con, "int_session_candidates") == CANDIDATE_COLUMNS
    assert _columns(con, "mart_plan_session") == SESSION_COLUMNS
    assert _columns(con, "mart_plan_muscle_week") == WEEK_COLUMNS


def test_sample_requests_give_one_plan_each(con):
    requests = con.execute("select gym_id, schedule_id, split_id from input_plan_request "
                           "order by all").fetchall()
    assert requests == [
        ("gym_sample_a", "sch_2d_60s_0c", "split_full_body_2"),
        ("gym_sample_a", "sch_3d_45s_30c", "split_full_body_3"),
        ("gym_sample_b", "sch_2d_60s_0c", "split_full_body_2"),
        ("gym_sample_b", "sch_3d_45s_30c", "split_full_body_3")]
    for table in ("mart_plan_session", "mart_plan_muscle_week"):
        plans = [r[0] for r in con.execute(f"select distinct plan_id from {table} order by 1").fetchall()]
        assert plans == sorted([A2, A3, B2, B3]), table
    days = dict(con.execute("select plan_id, count(distinct day_number) from mart_plan_session "
                            "group by plan_id").fetchall())
    assert days == {A2: 2, A3: 3, B2: 2, B3: 3}


def test_no_request_file_gives_empty_marts(con_fixture):
    assert con_fixture.execute("select count(*) from input_plan_request").fetchone()[0] == 0
    assert con_fixture.execute("select count(*) from mart_plan_session").fetchone()[0] == 0
    assert con_fixture.execute("select count(*) from mart_plan_muscle_week").fetchone()[0] == 0
    assert _columns(con_fixture, "mart_plan_session") == SESSION_COLUMNS
    assert all(n == 0 for n in _failing(con_fixture).values())


# ---- strength rows -----------------------------------------------------------

def test_strength_rows_carry_the_default_rule_values(con):
    rows = con.execute("select distinct sets, reps_low, reps_high, rest_seconds, minutes, met "
                       "from mart_plan_session where kind = 'strength'").fetchall()
    # 2 x (10 x 3 + 90) + 60 = 300 seconds
    assert [(r[0], r[1], r[2], r[3], float(r[4]), r[5]) for r in rows] == [(2, 8, 12, 90, 5.0, None)]


def test_minutes_follow_the_rule_table(con):
    """The mart reads sets, repetitions, rest and changeover from ref_program_rule."""
    con.execute("update ref_program_rule set value_low = 3, value_high = 3 where parameter = 'default_sets'")
    sql = (__import__("gym_atlas.build", fromlist=["SQL_DIR"]).SQL_DIR / "04_marts" /
           "mart_plan_session.sql").read_text(encoding="utf-8")
    con.execute(sql)
    rows = con.execute("select distinct sets, minutes from mart_plan_session "
                       "where kind = 'strength'").fetchall()
    assert [(r[0], float(r[1])) for r in rows] == [(3, 7.0)]  # 3 x 120 + 60 = 420 seconds
    most = con.execute("select max(n) from (select count(*) as n from mart_plan_session "
                       f"where plan_id = '{A3}' and kind = 'strength' group by day_number)").fetchone()[0]
    assert most == 6  # 45 minutes hold 6 exercises of 7 minutes


def test_minutes_are_rounded_down(con):
    """2 x (10 x 3 + 95) + 60 = 310 seconds = 5.17 minutes, written as 5.1."""
    con.execute("update ref_program_rule set value_low = 95, value_high = 95 "
                "where parameter = 'default_rest_seconds'")
    sql = (__import__("gym_atlas.build", fromlist=["SQL_DIR"]).SQL_DIR / "04_marts" /
           "mart_plan_session.sql").read_text(encoding="utf-8")
    con.execute(sql)
    rows = con.execute("select distinct minutes from mart_plan_session where kind = 'strength'").fetchall()
    assert [float(r[0]) for r in rows] == [5.1]
    most = con.execute("select max(n) from (select count(*) as n from mart_plan_session "
                       f"where plan_id = '{A3}' and kind = 'strength' group by day_number)").fetchone()[0]
    assert most == 8  # 2700 seconds hold 8 exercises of 310 seconds


def test_strength_minutes_never_pass_the_schedule(con):
    rows = con.execute("""select s.plan_id, s.day_number, sum(s.minutes), d.strength_minutes
        from mart_plan_session s join dim_schedule d using (schedule_id)
        where s.kind = 'strength' group by all""").fetchall()
    assert rows
    assert all(total <= budget for _, _, total, budget in rows)
    per_day = dict(con.execute("select plan_id, max(n) from (select plan_id, day_number, count(*) as n "
                               "from mart_plan_session where kind = 'strength' group by all) "
                               "group by plan_id").fetchall())
    assert per_day == {A3: 9, B3: 9, A2: 12, B2: 12}


def test_every_strength_exercise_is_available_at_the_gym(con):
    assert con.execute("""select count(*) from mart_plan_session s
        where s.kind = 'strength' and not exists (
            select 1 from int_gym_exercise_available a
            where a.gym_id = s.gym_id and a.exercise_id = s.exercise_id)""").fetchone()[0] == 0
    # the type on the row is one the gym does the exercise with
    assert con.execute("""select count(*) from mart_plan_session s
        join int_gym_exercise_available a using (gym_id, exercise_id)
        where s.kind = 'strength'
          and not list_contains(string_split(a.used_equipment_type_ids, '; '), s.equipment_type_id)
        """).fetchone()[0] == 0
    assert con.execute("""select count(*) from mart_plan_session s join dim_exercise e using (exercise_id)
        where e.tier = 'cardio'""").fetchone()[0] == 0


def test_gym_without_a_bench_gets_no_bench_exercise(tmp_path):
    con = _gym(tmp_path, [("dumbbells", 2), ("cable crossover", 1), ("lat pulldown", 1),
                          ("chest press machine", 1), ("treadmill", 1)])
    assert con.execute("select count(*) from mart_plan_session where kind = 'strength'").fetchone()[0] > 0
    assert con.execute("""select count(*) from mart_plan_session s
        join bridge_exercise_equipment b using (exercise_id)
        join dim_equipment_type t on t.equipment_type_id = b.equipment_type_id
        where b.requirement in ('primary', 'also needed') and t.category = 'bench or rack'
        """).fetchone()[0] == 0
    assert con.execute("select count(*) from int_session_candidates "
                       "where exercise_id = 'ex_dumbbell_bench_press'").fetchone()[0] == 0
    assert all(n == 0 for n in _failing(con).values())


def test_substitute_bench_lets_the_exercise_into_the_candidates(tmp_path):
    con = _gym(tmp_path, [("dumbbells", 1), ("adjustable bench", 1)])
    assert con.execute("select count(*) from int_session_candidates "
                       "where exercise_id = 'ex_dumbbell_bench_press'").fetchone()[0] == 1


def test_candidate_rank_order(con):
    """Guided equipment first; in a major group, exercises with prime movers in two or more
    muscle groups next, unless their top prime movers are tied between two groups; then selectorized, plate-loaded, cable, bodyweight station, bench,
    free weight; then the higher prime mover level; then fewer also-needed types; then the
    exercise id."""
    rows = con.execute("""select gym_id, muscle_group_id, candidate_rank, guided, group_tier,
               prime_mover_groups, equipment_rank, involvement, also_needed_types, exercise_id,
               candidates, rotation_pool, tied_groups
        from int_session_candidates where kind = 'strength'
        order by gym_id, muscle_group_id, candidate_rank""").fetchall()
    groups = {}
    for r in rows:
        groups.setdefault(r[:2], []).append(r)
    assert groups
    multi_first = 0
    for rs in groups.values():
        assert [r[2] for r in rs] == list(range(1, len(rs) + 1))
        keys = [(not r[3], not (r[4] == "major" and r[5] >= 2 and r[12] == 1), r[6], -r[7], r[8], r[9])
                for r in rs]
        assert keys == sorted(keys)
        assert all(r[10] == len(rs) for r in rs)
        guided = sum(1 for r in rs if r[3])
        assert all(r[11] == (guided if guided >= 2 else len(rs)) for r in rs)  # the rotation pool
        multi_first += rs[0][4] == "major" and rs[0][5] >= 2
    assert multi_first >= 4
    ranks = dict(con.execute("""select distinct t.category, c.equipment_rank
        from int_session_candidates c join dim_equipment_type t using (equipment_type_id)
        where c.kind = 'strength'""").fetchall())
    expected = {"selectorized": 1, "plate-loaded": 2, "cable": 3, "bodyweight station": 4,
                "bench or rack": 5, "free weight": 6}
    assert ranks and all(expected[k] == v for k, v in ranks.items())
    # an untied multi-group exercise leads its major group: the row before the pulldown,
    # the lever squat before the tied leg press
    lead = dict(con.execute("select muscle_group_id, exercise_id from int_session_candidates "
                            "where gym_id = 'gym_sample_a' and candidate_rank = 1").fetchall())
    assert lead["grp_upper_back"] == "ex_seated_machine_row"
    assert lead["grp_front_thigh"] == "ex_lever_squat"


def test_tied_exercise_does_not_lead_a_group_through_the_multi_joint_key(con):
    """The cable iron cross (chest and upper back) and the cable side bend (core and lower
    back) rank after the guided machines of their groups."""
    lead = dict(con.execute("select muscle_group_id, exercise_id from int_session_candidates "
                            "where gym_id = 'gym_sample_a' and candidate_rank = 1").fetchall())
    assert lead["grp_chest"] == "ex_machine_chest_press"
    assert lead["grp_core"] == "ex_abdominal_crunch_machine"
    day_1 = dict(con.execute(f"select muscle_group_id, exercise_id from mart_plan_session "
                             f"where plan_id = '{A3}' and day_number = 1 and kind = 'strength'").fetchall())
    assert day_1["grp_chest"] == "ex_machine_chest_press"
    assert day_1["grp_core"] != "ex_one_arm_high_pulley_cable_side_bend"
    for gym in ("gym_sample_a", "gym_sample_b"):
        ranks = dict(con.execute(f"""select exercise_id, candidate_rank from int_session_candidates
            where gym_id = '{gym}' and muscle_group_id = 'grp_chest'""").fetchall())
        assert ranks["ex_machine_chest_press"] < ranks["ex_cable_iron_cross"]


def test_groups_are_major_or_minor_in_a_fixed_order(con):
    rows = con.execute("select distinct muscle_group_id, group_tier, group_position "
                       "from int_session_candidates where kind = 'strength'").fetchall()
    order = MAJOR + MINOR
    assert rows
    for group, tier, position in rows:
        assert tier == ("major" if group in MAJOR else "minor")
        assert position == order.index(group) + 1


def test_front_thigh_candidates_are_led_by_the_quadriceps(con):
    """An exercise led by the iliopsoas (a leg raise) is in the front thigh group by its
    muscle, and it is not a candidate; it stays in int_gym_exercise_available."""
    tops = {r[0] for r in con.execute("select distinct top_muscle_id from int_session_candidates "
                                      "where muscle_group_id = 'grp_front_thigh'").fetchall()}
    assert tops and tops <= QUADS
    assert con.execute("select count(*) from int_session_candidates where top_muscle_id in "
                       "('mus_iliopsoas', 'mus_iliacus', 'mus_psoas_major', 'mus_sartorius')"
                       ).fetchone()[0] == 0
    # the reverse crunches tie the iliopsoas with the rectus abdominis: no core row either
    assert con.execute("select count(*) from int_session_candidates where exercise_id in "
                       "('ex_decline_reverse_crunch', 'ex_cable_reverse_crunch')").fetchone()[0] == 0
    assert con.execute("select count(*) from int_gym_exercise_available where gym_id = 'gym_sample_a' "
                       "and exercise_id = 'ex_decline_reverse_crunch'").fetchone()[0] == 1
    assert con.execute("select count(*) from mart_plan_session "
                       "where exercise_id = 'ex_decline_reverse_crunch'").fetchone()[0] == 0
    for plan in (A2, A3, B2, B3):
        fronts = [r for r in _strength(con, plan) if r[4] == "grp_front_thigh"]
        assert fronts and all(r[3] in QUADS for r in fronts)


def test_gym_with_only_a_leg_raise_station_has_a_front_thigh_gap(tmp_path):
    con = _gym(tmp_path, [("knee raise station", 1), ("chest press machine", 1)])
    assert con.execute("select count(*) from int_gym_exercise_available "
                       "where exercise_id = 'ex_vertical_knee_raise'").fetchone()[0] == 1
    assert con.execute("select count(*) from int_session_candidates "
                       "where muscle_group_id = 'grp_front_thigh'").fetchone()[0] == 0
    flag = con.execute("select flag from mart_plan_muscle_week "
                       "where muscle_group_id = 'grp_front_thigh'").fetchone()[0]
    assert "no exercise available" in flag
    assert all(n == 0 for n in _failing(con).values())


def _expected_picks(con, plan, gym, days_per_week, groups_of_day):
    """The picks worked out again in Python, step by step.
    A group's target on day d is rank ((d - 1 + (group position - 1) mod 3) mod pool) + 1.
    When two groups point at one exercise, the group with fewer candidates keeps it, then
    the row with tie_day ((d - 1) mod tied groups) + 1; the other takes its nearest candidate
    from the target on, round the pool, that no group points at and that it owns that day.
    The second exercise starts days per week ranks further on when the pool is larger than
    that, else at the next rank; it is the nearest candidate that is not a first exercise
    of the day and that the group owns that day."""
    rows = con.execute(f"""select muscle_group_id, group_position, candidate_rank, rotation_pool,
            exercise_id, tied_groups, tie_day, candidates
        from int_session_candidates where gym_id = '{gym}' and kind = 'strength'
        order by group_position, candidate_rank""").fetchall()
    groups = {}
    for r in rows:
        groups.setdefault(r[0], []).append(r)

    def distance(c, target, pool):
        return (c[2] - target) % pool if c[2] <= pool else 1000 + c[2]

    out = {}
    for day in range(1, days_per_week + 1):
        todays = [g for g in groups if g in groups_of_day[day]]

        def own(c):
            return c[6] == (day - 1) % c[5] + 1

        target, target2 = {}, {}
        for g in todays:
            position, pool = groups[g][0][1], groups[g][0][3]
            base = day - 1 + (position - 1) % 3
            target[g] = base % pool + 1
            target2[g] = (base + (days_per_week if pool > days_per_week else 1)) % pool + 1
        wanted = {g: next(c for c in groups[g] if c[2] == target[g]) for g in todays}
        first = {}
        for g in todays:
            rivals = [h for h in todays if wanted[h][4] == wanted[g][4]]
            rivals.sort(key=lambda h: (wanted[h][7], not own(wanted[h]), groups[h][0][1]))
            if rivals[0] == g:
                first[g] = wanted[g][4]
        pointed = {c[4] for c in wanted.values()}
        for g in todays:
            if g not in first:
                pool = groups[g][0][3]
                free = sorted((c for c in groups[g] if own(c) and c[4] not in pointed),
                              key=lambda c: distance(c, target[g], pool))
                if free:
                    first[g] = free[0][4]
        for g in todays:
            second = None
            if g in first:
                pool = groups[g][0][3]
                free = sorted((c for c in groups[g] if own(c) and c[4] not in first.values()),
                              key=lambda c: distance(c, target2[g], pool))
                second = free[0][4] if free else None
            out[(day, g)] = (first.get(g), second)
    return out


def test_exercise_choice_rotates_across_days(con):
    for plan, gym, days in ((A3, "gym_sample_a", 3), (B3, "gym_sample_b", 3),
                            (A2, "gym_sample_a", 2), (B2, "gym_sample_b", 2)):
        got = con.execute(f"select day_number, muscle_group_id, pick, exercise_id "
                          f"from mart_plan_session where plan_id = '{plan}' and kind = 'strength'").fetchall()
        groups_of_day = {d: {g for dd, g, _, _ in got if dd == d} for d in range(1, days + 1)}
        want = _expected_picks(con, plan, gym, days, groups_of_day)
        assert len(got) in (27, 24)
        for day, group, pick, exercise in got:
            assert pick in ("first", "second")
            assert exercise == want[(day, group)][0 if pick == "first" else 1], (plan, day, group, pick)
        # a first pick per group and day at most, and a second only beside a first
        firsts = [(d, g) for d, g, pk, _ in got if pk == "first"]
        assert len(firsts) == len(set(firsts))
        assert all((d, g) in set(firsts) for d, g, pk, _ in got if pk == "second")


def test_first_exercise_moves_one_candidate_on_each_day_and_a_small_pool_repeats(tmp_path, con):
    """What docs/how-it-works.md states: a group's first exercise moves one candidate on each day,
    round its rotation, so a rotation of 2 candidates over 3 days repeats the first one."""
    small = _gym(tmp_path, [("chest press machine", 1), ("pec fly and rear delt machine", 1)])
    chest = small.execute("""select s.day_number, c.candidate_rank, c.rotation_pool
        from mart_plan_session s join int_session_candidates c using (gym_id, exercise_id, muscle_group_id)
        where s.muscle_group_id = 'grp_chest' and s.pick = 'first' order by 1""").fetchall()
    assert chest == [(1, 1, 2), (2, 2, 2), (3, 1, 2)]
    # a rotation with as many candidates as days and no tied exercise repeats nothing:
    # the upper back at Sample club A moves 2, 3, 4 of 11
    rows = con.execute(f"""select c.candidate_rank, c.tied_groups
        from mart_plan_session s join {FILLS}
        where s.plan_id = '{A3}' and s.muscle_group_id = 'grp_upper_back'
        order by s.day_number""").fetchall()
    assert [r[0] for r in rows] == [2, 3, 4]


def test_tied_top_prime_movers_make_a_candidate_in_each_group(con):
    """The seated leg press has the gluteus maximus and two vastus muscles at level 3: it
    is a front thigh candidate and a glutes candidate."""
    rows = con.execute("""select gym_id, exercise_id, muscle_group_id, top_muscle_id, tied_groups,
               tie_day
        from int_session_candidates
        where exercise_id in ('ex_seated_leg_press', 'ex_belt_squat', 'ex_cable_deadlift')
        order by 1, 2, 3""").fetchall()
    # tied between the same two groups at Sample club A, in id order: belt squat, cable
    # deadlift, seated leg press; each starts one day after the one before
    assert rows == [
        ("gym_sample_a", "ex_belt_squat", "grp_front_thigh", "mus_vastus_lateralis", 2, 1),
        ("gym_sample_a", "ex_belt_squat", "grp_glutes", "mus_gluteus_maximus", 2, 2),
        ("gym_sample_a", "ex_cable_deadlift", "grp_front_thigh", "mus_quadriceps_femoris", 2, 2),
        ("gym_sample_a", "ex_cable_deadlift", "grp_glutes", "mus_gluteus_maximus", 2, 1),
        ("gym_sample_a", "ex_seated_leg_press", "grp_front_thigh", "mus_vastus_lateralis", 2, 1),
        ("gym_sample_a", "ex_seated_leg_press", "grp_glutes", "mus_gluteus_maximus", 2, 2),
        ("gym_sample_b", "ex_cable_deadlift", "grp_front_thigh", "mus_quadriceps_femoris", 2, 1),
        ("gym_sample_b", "ex_cable_deadlift", "grp_glutes", "mus_gluteus_maximus", 2, 2),
        ("gym_sample_b", "ex_seated_leg_press", "grp_front_thigh", "mus_vastus_lateralis", 2, 2),
        ("gym_sample_b", "ex_seated_leg_press", "grp_glutes", "mus_gluteus_maximus", 2, 1)]
    assert con.execute("select count(*) from int_session_candidates where kind = 'strength' "
                       "and (tie_day < 1 or tie_day > tied_groups)").fetchone()[0] == 0
    # an exercise with one top group has one row
    assert con.execute("select count(*), max(tied_groups) from int_session_candidates "
                       "where gym_id = 'gym_sample_a' and exercise_id = 'ex_machine_chest_press'"
                       ).fetchone() == (1, 1)
    # (gym, exercise, group) is the key
    assert con.execute("select count(*) from (select gym_id, exercise_id, muscle_group_id "
                       "from int_session_candidates where kind = 'strength' group by all "
                       "having count(*) > 1)").fetchone()[0] == 0
    front = {g: n for g, n in con.execute("select gym_id, count(*) from int_session_candidates "
                                          "where muscle_group_id = 'grp_front_thigh' group by 1").fetchall()}
    assert front["gym_sample_a"] >= 3 and front["gym_sample_b"] >= 2


def test_no_exercise_is_twice_in_a_day(con, tmp_path):
    assert con.execute("select count(*) from (select plan_id, day_number, exercise_id "
                       "from mart_plan_session where kind = 'strength' group by all "
                       "having count(*) > 1)").fetchone()[0] == 0
    # a gym whose front thigh and glutes candidates are the same two tied exercises
    con2 = _gym(tmp_path, [("seated leg press", 1), ("belt squat machine", 1)],
                requests=[("sch_3d_45s_0c", "split_full_body_3")])
    every = con2.execute("select day_number, exercise_id from mart_plan_session "
                         "where kind = 'strength'").fetchall()
    assert len(every) == len(set(every)) > 0
    rows = con2.execute("select day_number, muscle_group_id, exercise_id from mart_plan_session "
                        "where muscle_group_id in ('grp_front_thigh', 'grp_glutes') and pick = 'first' "
                        "order by 1, 2").fetchall()
    # both groups are filled every day, and each has the other exercise the day after
    assert [(d, g) for d, g, _ in rows] == [(d, g) for d in (1, 2, 3)
                                            for g in ("grp_front_thigh", "grp_glutes")]
    by = {(d, g): e for d, g, e in rows}
    assert by[(1, "grp_front_thigh")] == by[(2, "grp_glutes")] == by[(3, "grp_front_thigh")]
    assert by[(1, "grp_glutes")] == by[(2, "grp_front_thigh")] != by[(1, "grp_front_thigh")]
    assert all(n == 0 for n in _failing(con2).values())


def test_tied_exercise_sets_count_to_the_group_it_fills(con):
    rows = con.execute(f"""select s.plan_id, s.muscle_group_id, sum(s.sets)
        from mart_plan_session s where s.kind = 'strength' group by all""").fetchall()
    week = {(p, g): n for p, g, n in con.execute(
        "select plan_id, muscle_group_id, weekly_sets from mart_plan_muscle_week").fetchall()}
    assert rows and all(week[(p, g)] == n for p, g, n in rows)
    assert con.execute("select count(*) from mart_plan_session s where kind = 'strength' and "
                       "muscle_group_id = 'grp_front_thigh' and exercise_id in "
                       "('ex_seated_leg_press', 'ex_belt_squat')").fetchone()[0] > 0


def test_session_rows_carry_names_group_and_pick(con):
    rows = con.execute("""select s.kind, s.muscle_group_id, s.pick, s.exercise_name, s.equipment_name,
               e.name, t.name
        from mart_plan_session s
        left join dim_exercise e using (exercise_id)
        left join dim_equipment_type t using (equipment_type_id)""").fetchall()
    for kind, group, pick, exercise_name, equipment_name, want_exercise, want_type in rows:
        assert equipment_name == want_type and equipment_name
        if kind == "strength":
            assert group and pick in ("first", "second") and exercise_name == want_exercise
        else:
            assert (group, pick, exercise_name) == (None, None, None)


def test_day_one_pick_is_within_the_top_three_candidates_of_its_group(con):
    """The target rank on day 1 is 1, 2 or 3. A group moves further only past a candidate
    that is with its other group that day."""
    for plan in (A2, A3, B2, B3):
        rows = con.execute(f"""select c.muscle_group_id, c.candidate_rank, c.rotation_pool,
                (select count(*) from int_session_candidates x
                 where x.gym_id = c.gym_id and x.muscle_group_id = c.muscle_group_id
                   and x.tied_groups > 1 and x.tie_day <> 1 and x.candidate_rank < c.candidate_rank)
            from mart_plan_session s join {FILLS}
            where s.plan_id = '{plan}' and s.day_number = 1 and s.pick = 'first'""").fetchall()
        assert len(rows) >= 9
        assert all(rank - skipped <= 3 for _, rank, _, skipped in rows), (plan, rows)
        # the stagger is kept: the groups do not all take their first candidate
        assert len({rank for _, rank, pool, _ in rows if pool > 2}) > 1


def test_a_group_with_two_guided_candidates_rotates_among_guided_only(con):
    rows = con.execute(f"""select s.plan_id, c.muscle_group_id, c.guided
        from mart_plan_session s join {FILLS}
        where s.kind = 'strength' and exists (
            select 1 from int_session_candidates x
            where x.gym_id = c.gym_id and x.muscle_group_id = c.muscle_group_id and x.guided
              and x.candidate_rank >= 2)""").fetchall()
    assert len(rows) > 50 and all(r[2] for r in rows)


def test_second_exercise_is_days_per_week_ranks_on(tmp_path):
    """Chest has more candidates than days: the second chest exercise of day d is at rank
    ((d - 1 + days per week) mod pool) + 1, so no chest exercise is done on two days in a
    row when the pool holds twice the days."""
    con = _gym(tmp_path, [("chest press machine", 1), ("incline chest press machine", 1),
                          ("decline chest press machine", 1), ("lying chest press machine", 1)],
               requests=[("sch_2d_30s_0c", "split_full_body_2")])
    pool = con.execute("select distinct rotation_pool from int_session_candidates "
                       "where muscle_group_id = 'grp_chest'").fetchone()[0]
    assert pool == 4
    rows = con.execute("""select s.day_number, c.candidate_rank
        from mart_plan_session s join int_session_candidates c using (gym_id, exercise_id, muscle_group_id)
        where c.muscle_group_id = 'grp_chest' order by 1, 2""").fetchall()
    days = {}
    for day, rank in rows:
        days.setdefault(day, set()).add(rank)
    assert days == {1: {1, 3}, 2: {2, 4}}  # chest is position 1, offset 0: first d, second d + 2


def test_second_exercise_is_the_next_rank_in_a_small_pool(tmp_path):
    con = _gym(tmp_path, [("chest press machine", 1), ("pec fly and rear delt machine", 1)])
    chest = con.execute("""select s.day_number, c.candidate_rank, c.rotation_pool
        from mart_plan_session s join int_session_candidates c using (gym_id, exercise_id, muscle_group_id)
        where c.muscle_group_id = 'grp_chest' order by 1, 2""").fetchall()
    assert chest == [(1, 1, 2), (1, 2, 2), (2, 1, 2), (2, 2, 2), (3, 1, 2), (3, 2, 2)]


def test_major_groups_are_in_every_day_and_minor_groups_take_turns(con):
    """7 major groups go in every day; the minor groups fill the slots left, and each day
    starts at the minor group after the last one of the day before. Each sample gym has 5
    minor groups with a candidate and a 45-minute day has 2 slots left for them."""
    for plan, gym in ((A3, "gym_sample_a"), (B3, "gym_sample_b")):
        have = {r[0] for r in con.execute(f"select distinct muscle_group_id from int_session_candidates "
                                          f"where gym_id = '{gym}' and kind = 'strength'").fetchall()}
        assert set(MAJOR) <= have
        minors = [g for g in MINOR if g in have]
        assert minors == MINOR[:5]
        seen = {}
        for day, rows in _days(_strength(con, plan)).items():
            groups = [r[4] for r in rows]
            assert len(groups) == 9 and len(set(groups)) == 9
            assert set(MAJOR) <= set(groups), (plan, day)
            start = ((day - 1) * 2) % 5
            assert set(groups) - set(MAJOR) == {minors[start], minors[(start + 1) % 5]}, (plan, day)
            # guided rows run in the fixed group order, large groups first
            order = [(MAJOR + MINOR).index(r[4]) for r in rows if r[5]]
            assert order == sorted(order), (plan, day)
            for g in groups:
                seen[g] = seen.get(g, 0) + 1
        assert all(seen[g] == 3 for g in MAJOR)
        assert [seen[g] for g in minors] == [2, 1, 1, 1, 1]
        flags = _day_flags(con, plan)
        assert all("groups left out by strength minutes" in flags[d] for d in (1, 2, 3))


def test_a_short_day_keeps_the_first_major_groups(tmp_path, con):
    """A 30-minute day holds 6 exercises: the first 6 major groups, no minor group."""
    import shutil
    from gym_atlas.build import REPO_ROOT
    for name in ("input_gym.csv", "input_gym_equipment.csv"):
        shutil.copy(REPO_ROOT / "data" / "samples" / name, tmp_path / name)
    (tmp_path / "plan_requests.csv").write_text(
        "gym_id,schedule_id,split_id\ngym_sample_a,sch_3d_30s_0c,split_full_body_3\n", encoding="utf-8")
    short = build_database(samples_dir=str(tmp_path))
    plan = "gym_sample_a__sch_3d_30s_0c__split_full_body_3"
    for day, rows in _days(_strength(short, plan)).items():
        assert {r[4] for r in rows} == set(MAJOR[:6]), day
    flags = _day_flags(short, plan)
    assert all("groups left out by strength minutes" in flags[d] for d in (1, 2, 3))
    assert all(n == 0 for n in _failing(short).values())
    short.close()


def test_one_exercise_per_group_before_any_second(tmp_path):
    """4 machines, 3 muscle groups, 9 slots a day: every group has its first exercise, and
    a group with another candidate has a second one; no group has three."""
    con = _gym(tmp_path, [("chest press machine", 1), ("pec fly and rear delt machine", 1),
                          ("lat pulldown", 1), ("seated row machine", 1)])
    have = dict(con.execute("select muscle_group_id, count(*) from int_session_candidates "
                            "where kind = 'strength' group by 1").fetchall())
    assert len(have) >= 3
    rows = con.execute("select day_number, muscle_group_id, pick, exercise_id from mart_plan_session "
                       "where kind = 'strength'").fetchall()
    for day in (1, 2, 3):
        firsts = [g for d, g, pk, _ in rows if d == day and pk == "first"]
        seconds = [g for d, g, pk, _ in rows if d == day and pk == "second"]
        assert sorted(firsts) == sorted(have)
        assert sorted(seconds) == sorted(g for g, n in have.items() if n >= 2)
        used = [e for d, _, _, e in rows if d == day]
        assert len(used) == len(set(used))
    assert sum(1 for r in rows if r[2] == "second") >= 3


def test_no_two_exercises_in_a_row_share_their_top_prime_mover(con):
    for plan in (A2, A3, B2, B3):
        for day, rows in _days(_strength(con, plan)).items():
            muscles = [r[3] for r in rows]
            assert all(a != b for a, b in zip(muscles, muscles[1:])), (plan, day)
            assert [r[1] for r in rows] == list(range(1, len(rows) + 1))


def test_guided_machines_come_before_free_weights(con):
    for plan in (A2, A3, B2, B3):
        for day, rows in _days(_strength(con, plan)).items():
            guided = [r[5] for r in rows]
            assert guided == sorted(guided, reverse=True), (plan, day)


def test_guided_machines_come_before_free_weights_in_a_mixed_gym(tmp_path):
    con = _gym(tmp_path, [("dumbbells", 1), ("adjustable bench", 1), ("chest press machine", 1),
                          ("seated leg press", 1), ("lat pulldown", 1)])
    mixed = 0
    for day, rows in _days(_strength(con, X3)).items():
        guided = [r[5] for r in rows]
        mixed += True in guided and False in guided
        assert guided == sorted(guided, reverse=True), day
        muscles = [r[3] for r in rows]
        assert all(a != b for a, b in zip(muscles, muscles[1:])), day
    assert mixed == 3
    assert all(n == 0 for n in _failing(con).values())


def test_same_prime_mover_twice_moves_apart_when_it_can(tmp_path):
    """A gym with chest and upper back machines only: 2 groups, so second exercises fill
    the day. Without the reorder the day would run chest, back, chest, back by group
    order; the test is that no pair in a row shares its top prime mover."""
    con = _gym(tmp_path, [("chest press machine", 1), ("pec fly and rear delt machine", 1),
                          ("lat pulldown", 1), ("seated row machine", 1)])
    rows = _strength(con, X3)
    assert rows
    for day, rs in _days(rows).items():
        muscles = [r[3] for r in rs]
        if len(rs) > 2:
            assert all(a != b for a, b in zip(muscles, muscles[1:])), (day, muscles)
    assert all(n == 0 for n in _failing(con).values())


def test_a_day_of_two_exercises_with_one_prime_mover_is_flagged(tmp_path):
    con = _gym(tmp_path, [("chest press machine", 1), ("pec fly and rear delt machine", 1)])
    rows = con.execute(f"""select s.day_number, s.slot, c.top_muscle_id, s.flag
        from mart_plan_session s join {FILLS}
        where s.kind = 'strength' order by 1, 2""").fetchall()
    chest_only = con.execute("select count(distinct muscle_group_id), count(distinct top_muscle_id) "
                             "from int_session_candidates where kind = 'strength'").fetchone()
    if chest_only == (1, 1):
        assert [r[1] for r in rows if r[0] == 1] == [1, 2]
        assert "same prime mover in a row" in rows[1][3]
    flags = _day_flags(con, X3)
    assert all("strength minutes not filled" in flags[d] for d in (1, 2, 3))
    assert all("no cardio machine" in flags[d] for d in (1, 2, 3))


# ---- flags -------------------------------------------------------------------

def test_day_that_cannot_fill_its_minutes_is_flagged(tmp_path):
    con = _gym(tmp_path, [("chest press machine", 1), ("lat pulldown", 1), ("treadmill", 1)])
    counts = dict(con.execute("select day_number, count(*) from mart_plan_session "
                              "where kind = 'strength' group by 1").fetchall())
    assert set(counts) == {1, 2, 3} and all(n < 9 for n in counts.values())
    flags = _day_flags(con, X3)
    assert all("strength minutes not filled" in flags[d] for d in (1, 2, 3))
    # full days at the sample gyms carry no such flag
    full = build_database()
    assert full.execute("select count(*) from mart_plan_session "
                        "where flag like '%strength minutes not filled%'").fetchone()[0] == 0
    full.close()


def test_gym_with_no_strength_exercise_still_gets_a_flagged_row_per_day(tmp_path):
    con = _gym(tmp_path, [("treadmill", 1)], requests=[("sch_2d_60s_0c", "split_full_body_2")])
    rows = con.execute("select day_number, slot, kind, exercise_id, equipment_type_id, minutes, flag "
                       "from mart_plan_session order by 1, 2").fetchall()
    assert [(r[0], r[1], r[2], r[3], r[4], float(r[5])) for r in rows] == [
        (1, 1, "none", None, None, 0.0), (2, 1, "none", None, None, 0.0)]
    assert all("no exercise available" in r[6] and "strength minutes not filled" in r[6] for r in rows)
    week = con.execute("select count(*), count(*) filter (flag like '%no exercise available%') "
                       "from mart_plan_muscle_week").fetchone()
    assert week == (13, 13)
    assert all(n == 0 for n in _failing(con).values())


# ---- cardio ------------------------------------------------------------------

def test_no_cardio_row_when_cardio_minutes_are_zero(con):
    assert con.execute(f"select count(*) from mart_plan_session where kind = 'cardio' "
                       f"and plan_id in ('{A2}', '{B2}')").fetchone()[0] == 0
    assert con.execute("select count(*) from mart_plan_session s join dim_schedule d using (schedule_id) "
                       "where d.cardio_minutes = 0 and s.flag like '%cardio%'").fetchone()[0] == 0


def test_cardio_row_closes_each_day_and_rotates_the_gym_machines(con):
    # Sample club A: the climber family comes before the ski erg; Sample club B: two
    # machines of the family "other", in turn by id
    for plan, types in ((A3, ["eqt_vertical_climber", "eqt_ski_erg"]),
                        (B3, ["eqt_recumbent_stepper", "eqt_rope_trainer"])):
        rows = con.execute(f"""select day_number, slot, equipment_type_id, exercise_id, sets, reps_low,
                   reps_high, rest_seconds, minutes,
                   (select max(slot) from mart_plan_session x
                    where x.plan_id = s.plan_id and x.day_number = s.day_number) as last_slot
            from mart_plan_session s where plan_id = '{plan}' and kind = 'cardio'
            order by day_number""").fetchall()
        assert [r[0] for r in rows] == [1, 2, 3]
        assert [r[2] for r in rows] == [types[0], types[1], types[0]]
        assert all(r[1] == r[9] == 10 for r in rows)  # after the 9 strength slots
        assert all(r[3:8] == (None, None, None, None, None) and float(r[8]) == 30.0 for r in rows)


def test_cardio_met_is_in_the_moderate_range_or_a_flag(con):
    """rule_074: moderate is 3.0 to 5.9 METs. The sample gyms' machines have no row in it
    (the ski erg rows are 10.5 and 18.0; the other three have no Compendium row)."""
    low, high = con.execute("select value_low, value_high from ref_program_rule "
                            "where rule_id = 'rule_074'").fetchone()
    assert (float(low), float(high)) == (3.0, 5.9)
    rows = con.execute("select equipment_type_id, met, flag from mart_plan_session "
                       "where kind = 'cardio'").fetchall()
    assert len(rows) == 6
    assert all(met is None and "no MET in the moderate range" in flag for _, met, flag in rows)


@pytest.mark.parametrize("name, met", [
    ("elliptical", 5.0),        # "Elliptical, moderate effort"
    ("rowing machine", 5.0),    # "below 100 watts, moderate effort"
    ("air bike", 4.3),          # "moderate effort"
    ("upright bike", 3.5),      # no row says moderate alone: the lowest code in range, 01210
    ("treadmill", 3.0),         # 17349, 2.0 to 2.4 mph; the slower rows are under 3.0
    ("curved treadmill", 5.3),  # 12405
    ("arm ergometer", 3.5),     # 02118; the other rows are under 3.0
    ("ski erg", None),          # 10.5 and 18.0
    ("stair climber", None),    # 9.3
    ("indoor cycle", None),     # 9.0 and 8.8
    ("vertical climber", None), # no Compendium row
])
def test_met_pick_rule(tmp_path, name, met):
    con = _gym(tmp_path, [(name, 1), ("chest press machine", 1)])
    got = con.execute("select distinct met, flag from mart_plan_session where kind = 'cardio'").fetchall()
    assert len(got) == 1
    if met is None:
        assert got[0][0] is None and "no MET in the moderate range" in got[0][1]
    else:
        assert float(got[0][0]) == met and "MET" not in (got[0][1] or "")


def test_met_range_is_read_from_the_rule_table(con):
    con.execute("update ref_program_rule set value_low = 9.0, value_high = 11.0 where rule_id = 'rule_074'")
    sql = (__import__("gym_atlas.build", fromlist=["SQL_DIR"]).SQL_DIR / "03_intermediate" /
           "int_session_candidates.sql").read_text(encoding="utf-8")
    con.execute(sql)
    met = con.execute("select met from int_session_candidates where gym_id = 'gym_sample_a' "
                      "and equipment_type_id = 'eqt_ski_erg'").fetchone()[0]
    assert float(met) == 10.5


def test_explicit_moderate_row_wins_over_a_lower_code_in_range(con):
    con.execute("""insert into ref_cardio_met values
        ('eqt_elliptical', '02001', 'Elliptical, light to moderate effort', 3.3, false, 'ex_elliptical',
         'src_compendium_2024')""")
    sql = (__import__("gym_atlas.build", fromlist=["SQL_DIR"]).SQL_DIR / "03_intermediate" /
           "int_session_candidates.sql").read_text(encoding="utf-8")
    con.execute("insert into input_gym_equipment values ('gym_sample_a', 'elliptical', 1)")
    con.execute((__import__("gym_atlas.build", fromlist=["SQL_DIR"]).SQL_DIR / "03_intermediate" /
                 "int_gym_equipment_match.sql").read_text(encoding="utf-8"))
    con.execute(sql)
    met = con.execute("select met from int_session_candidates where gym_id = 'gym_sample_a' "
                      "and equipment_type_id = 'eqt_elliptical'").fetchone()[0]
    assert float(met) == 5.0


def test_cardio_rotates_by_family_before_a_family_repeats(tmp_path):
    """Families in order: treadmill, elliptical, bike, rower, climber, ski erg, other.
    Two treadmills and two bikes: each family has its turn before the second treadmill."""
    con = _gym(tmp_path, [("chest press machine", 1), ("treadmill", 1), ("curved treadmill", 1),
                          ("upright bike", 1), ("recumbent bike", 1), ("rowing machine", 1),
                          ("elliptical", 1)],
               requests=[("sch_7d_30s_15c", "split_full_body_3")])
    days = [r[0] for r in con.execute("select equipment_type_id from mart_plan_session "
                                      "where kind = 'cardio' order by day_number").fetchall()]
    assert days == ["eqt_treadmill", "eqt_elliptical", "eqt_bike_recumbent", "eqt_rower",
                    "eqt_treadmill_curved", "eqt_elliptical", "eqt_bike_upright"]
    families = dict(con.execute("select equipment_type_id, (cardio_family, family_position, families, "
                                "candidate_rank, candidates) from int_session_candidates "
                                "where kind = 'cardio'").fetchall())
    assert families["eqt_treadmill_curved"] == ("treadmill", 1, 4, 2, 2)
    assert families["eqt_bike_upright"] == ("bike", 3, 4, 2, 2)
    assert families["eqt_rower"] == ("rower", 4, 4, 1, 1)
    assert all(n == 0 for n in _failing(con).values())


def test_every_cardio_type_has_a_family(con):
    got = dict(con.execute("""select equipment_type_id,
        case when equipment_type_id like 'eqt_treadmill%' then 'treadmill'
             when equipment_type_id = 'eqt_elliptical' then 'elliptical'
             when equipment_type_id like 'eqt_bike_%' then 'bike'
             when equipment_type_id = 'eqt_rower' then 'rower'
             when equipment_type_id in ('eqt_stair_climber', 'eqt_vertical_climber') then 'climber'
             when equipment_type_id = 'eqt_ski_erg' then 'ski erg' else 'other' end
        from dim_equipment_type where category = 'cardio'""").fetchall())
    assert sorted(k for k, v in got.items() if v == "other") == [
        "eqt_arm_ergometer", "eqt_recumbent_stepper", "eqt_rope_trainer", "eqt_stepper_pedal"]
    assert sum(1 for v in got.values() if v == "bike") == 4
    mine = dict(con.execute("select equipment_type_id, cardio_family from int_session_candidates "
                            "where kind = 'cardio'").fetchall())
    assert mine and all(got[k] == v for k, v in mine.items())


def test_gym_with_no_cardio_machine_gets_a_flag_not_a_cardio_row(tmp_path):
    con = _gym(tmp_path, [("chest press machine", 1), ("lat pulldown", 1), ("seated leg press", 1)])
    assert con.execute("select count(*) from mart_plan_session where kind = 'cardio'").fetchone()[0] == 0
    flags = _day_flags(con, X3)
    assert set(flags) == {1, 2, 3}
    assert all("no cardio machine" in f for f in flags.values())
    assert all(n == 0 for n in _failing(con).values())


def test_cardio_machine_with_quantity_zero_is_not_used(tmp_path):
    con = _gym(tmp_path, [("chest press machine", 1), ("treadmill", 0), ("elliptical", 1)])
    assert con.execute("select distinct equipment_type_id from mart_plan_session "
                       "where kind = 'cardio'").fetchall() == [("eqt_elliptical",)]


# ---- weekly muscle sets ------------------------------------------------------

def test_every_plan_has_a_row_for_every_muscle_group(con):
    rows = con.execute("select plan_id, count(*), count(distinct muscle_group_id) "
                       "from mart_plan_muscle_week group by plan_id").fetchall()
    assert len(rows) == 4 and all(r[1:] == (13, 13) for r in rows)


def test_group_with_no_exercise_is_a_flagged_gap(con):
    rows = con.execute(f"""select muscle_group_id, weekly_sets, sessions_with_group, flag
        from mart_plan_muscle_week where plan_id = '{A3}'
          and muscle_group_id = 'grp_forearms'""").fetchall()
    assert len(rows) == 1
    for group, weekly, sessions, flag in rows:
        assert weekly == 0 and "no exercise available" in flag, group
    gaps = con.execute("select count(*) from mart_plan_muscle_week "
                       "where flag like '%no exercise available%'").fetchone()[0]
    assert gaps == 4  # the forearms in each of the 4 plans
    assert con.execute("""select count(*) from mart_plan_muscle_week w
        where (flag like '%no exercise available%') = exists (
            select 1 from int_session_candidates c
            where c.gym_id = w.gym_id and c.muscle_group_id = w.muscle_group_id)""").fetchone()[0] == 0


def test_weekly_sets_come_from_the_exercise_muscle_table(con):
    """weekly_sets: sets of the exercises that fill the group's slot;
    prime_mover_sets: sets of exercises with any prime mover in the group;
    sessions_with_group: days with such an exercise."""
    want = con.execute(f"""
        with rows as (select * from mart_plan_session where kind = 'strength'),
        top as (select r.plan_id, r.muscle_group_id, sum(r.sets) as n from rows r group by all),
        anyp as (select plan_id, muscle_group_id, sum(sets) as n, count(distinct day_number) as d
                 from (select distinct r.plan_id, r.day_number, r.slot, r.sets, m.muscle_group_id
                       from rows r join fact_exercise_muscle f using (exercise_id)
                       join dim_muscle m using (muscle_id) where f.role = 'prime mover')
                 group by all)
        select w.plan_id, w.muscle_group_id
        from mart_plan_muscle_week w
        left join top using (plan_id, muscle_group_id)
        left join anyp using (plan_id, muscle_group_id)
        where w.weekly_sets <> coalesce(top.n, 0) or w.prime_mover_sets <> coalesce(anyp.n, 0)
           or w.sessions_with_group <> coalesce(anyp.d, 0)
           or w.prime_mover_sets < w.weekly_sets""").fetchall()
    assert want == []
    total = dict(con.execute("select plan_id, sum(weekly_sets) from mart_plan_muscle_week "
                             "group by plan_id").fetchall())
    assert total == {A3: 54, B3: 54, A2: 48, B2: 48}  # 2 sets x exercises in the week


def test_weekly_flags_follow_the_rule_rows(con):
    low, high, sessions = con.execute("""select
        (select value_low from ref_program_rule where rule_id = 'rule_081'),
        (select value_low from ref_program_rule where rule_id = 'rule_034'),
        (select value_low from ref_program_rule where rule_id = 'rule_055')""").fetchone()
    assert (low, high, sessions) == (4, 10, 2)
    rows = con.execute("select prime_mover_sets, sessions_with_group, rule_low, rule_high, flag, "
                       "weekly_sets from mart_plan_muscle_week").fetchall()
    seen = set()
    for sets, days, rule_low, rule_high, flag, weekly in rows:
        assert (rule_low, rule_high) == (4, 10)
        parts = set(flag.split("; ")) if flag else set()
        assert ("below weekly minimum" in parts) == (sets < 4)
        assert ("under 2 sessions" in parts) == (days < 2)
        assert parts <= {"no exercise available", "below weekly minimum", "under 2 sessions"}  # no split flag
        seen |= parts
    assert {"no exercise available", "below weekly minimum", "under 2 sessions"} <= seen


@pytest.mark.parametrize("schedule, split, days, flag", [
    ("sch_1d_30s_0c", "split_full_body_2", 1, "no sourced split for this many days"),
    ("sch_5d_30s_0c", "split_full_body_3", 5, "no sourced split for this many days"),
    ("sch_7d_30s_15c", "split_full_body_2", 7, "no sourced split for this many days"),
    # dim_split_template has a full body split of 2 and of 3 days: the request names the other one
    ("sch_3d_45s_30c", "split_full_body_2", 3, "split does not match the schedule"),
    ("sch_2d_60s_0c", "split_full_body_3", 2, "split does not match the schedule"),
    # 4 days: the only 4-day split is upper/lower, which is not built
    ("sch_4d_45s_15c", "split_full_body_3", 4, "no sourced split for this many days"),
])
def test_split_of_other_days_builds_full_body_days_and_flags_every_row(
        tmp_path, schedule, split, days, flag):
    """dim_split_template has full body splits of 2 and 3 days only."""
    other = ({"no sourced split for this many days", "split does not match the schedule"} - {flag}).pop()
    con = _gym(tmp_path, [("chest press machine", 1), ("lat pulldown", 1), ("seated leg press", 1),
                          ("treadmill", 1)], requests=[(schedule, split)])
    rows = con.execute("select day_number, kind, flag from mart_plan_session").fetchall()
    assert {r[0] for r in rows} == set(range(1, days + 1))
    assert all(flag in r[2] and other not in r[2] for r in rows)
    per_day = con.execute("select count(distinct muscle_group_id) from mart_plan_session "
                          "where kind = 'strength' group by day_number").fetchall()
    assert len(per_day) == days and len({n for (n,) in per_day}) == 1  # every day is full body
    week = con.execute("select sessions_with_group, flag from mart_plan_muscle_week").fetchall()
    assert len(week) == 13
    assert all(flag in f and other not in f for _, f in week)
    if days == 1:
        assert all("under 2 sessions" in f for _, f in week)
    assert all(n == 0 for n in _failing(con).values())


def test_sourced_split_days_carry_no_split_flag(con):
    for table in ("mart_plan_session", "mart_plan_muscle_week"):
        assert con.execute(f"select count(*) from {table} where flag like '%no sourced split%' "
                           "or flag like '%split does not match%'").fetchone()[0] == 0


# ---- determinism and data tests ----------------------------------------------

def test_two_builds_export_byte_identical_plan_marts(tmp_path):
    out = []
    for name in ("one", "two"):
        con = build_database()
        export_marts(con, str(tmp_path / name))
        con.close()
        out.append(tmp_path / name)
    for mart in ("mart_plan_session.csv", "mart_plan_muscle_week.csv"):
        a, b = [(o / mart).read_bytes() for o in out]
        assert a == b and len(a) > 200, mart


def test_rows_are_sorted(con):
    rows = con.execute("select plan_id, day_number, slot from mart_plan_session").fetchall()
    assert rows == sorted(rows)
    week = con.execute("select w.plan_id, g.display_order from mart_plan_muscle_week w "
                       "join dim_muscle_group g using (muscle_group_id)").fetchall()
    # join order is not promised, so read the table order itself
    order = con.execute("select plan_id, muscle_group_id from mart_plan_muscle_week").fetchall()
    display = dict(con.execute("select muscle_group_id, display_order from dim_muscle_group").fetchall())
    keys = [(p, display[g]) for p, g in order]
    assert keys == sorted(keys) and len(week) == len(order)


def test_data_tests_pass_on_samples(con):
    assert _failing(con) == {name: 0 for name in DATA_TESTS}


@pytest.mark.parametrize("statement, test, expected", [
    # requests: unknown gym, unknown schedule, unknown split, a split that is not full body
    ("insert into input_plan_request values ('gym_sample_z', 'sch_3d_45s_30c', 'split_full_body_3')",
     "plan_request_rules", 1),
    ("insert into input_plan_request values ('gym_sample_a', 'sch_3d_50s_30c', 'split_full_body_3')",
     "plan_request_rules", 1),
    ("insert into input_plan_request values ('gym_sample_a', 'sch_3d_45s_0c', 'split_full_body_9')",
     "plan_request_rules", 1),
    ("insert into input_plan_request values ('gym_sample_a', 'sch_4d_45s_0c', 'split_upper_lower_4')",
     "plan_request_rules", 1),
    ("insert into input_plan_request values ('gym_sample_a', 'sch_3d_45s_30c', 'split_full_body_3')",
     "plan_request_rules", 2),
    # sessions: an exercise the gym cannot do, in the chest slot (so chest is also left out)
    (f"update mart_plan_session set exercise_id = 'ex_dumbbell_bench_press' "
     f"where plan_id = '{B3}' and day_number = 1 and slot = 1", "plan_session_rules", 2),
    # a day over its strength minutes: also a cardio row that is not last, the same exercise
    # twice in the day and two first rows for one group
    (f"insert into mart_plan_session select * replace (11 as slot) from mart_plan_session "
     f"where plan_id = '{A3}' and day_number = 1 and slot = 1", "plan_session_rules", 4),
    # a cardio row in a plan with no cardio minutes
    (f"insert into mart_plan_session select * replace ('{A2}' as plan_id, 'sch_2d_60s_0c' as schedule_id, "
     f"'split_full_body_2' as split_id, 13 as slot) from mart_plan_session "
     f"where plan_id = '{A3}' and day_number = 1 and kind = 'cardio'", "plan_session_rules", 1),
    # a cardio machine the gym does not have (and the name on the row is now another machine's)
    (f"update mart_plan_session set equipment_type_id = 'eqt_treadmill' "
     f"where plan_id = '{A3}' and day_number = 1 and kind = 'cardio'", "plan_session_rules", 2),
    # a wrong name, a wrong pick, a group on a cardio row
    (f"update mart_plan_session set exercise_name = 'Chest press' "
     f"where plan_id = '{A3}' and day_number = 1 and slot = 1", "plan_session_rules", 1),
    (f"update mart_plan_session set pick = 'third' "
     f"where plan_id = '{A3}' and day_number = 1 and slot = 1", "plan_session_rules", 1),
    (f"update mart_plan_session set muscle_group_id = 'grp_core' "
     f"where plan_id = '{A3}' and day_number = 1 and kind = 'cardio'", "plan_session_rules", 1),
    # a tied exercise whose two rows have the same tie_day
    ("update int_session_candidates set tie_day = 1 where gym_id = 'gym_sample_a' "
     "and exercise_id = 'ex_seated_leg_press'", "session_candidates_rules", 2),
    # a missing day; a gap in the slots (also room for one more exercise, unflagged, and a major
    # group left out); a wrong plan id
    (f"delete from mart_plan_session where plan_id = '{A3}' and day_number = 2", "plan_session_rules", 1),
    (f"delete from mart_plan_session where plan_id = '{A3}' and day_number = 2 and slot = 4",
     "plan_session_rules", 3),
    (f"update mart_plan_session set plan_id = 'plan_1' where plan_id = '{A3}'", "plan_session_rules", 30),
    # the same top prime mover twice in a row: chest twice, and the upper back left out
    (f"update mart_plan_session set exercise_id = 'ex_machine_pec_fly', "
     f"equipment_type_id = 'eqt_pec_fly_rear_delt', muscle_group_id = 'grp_chest', pick = 'second', "
     f"exercise_name = (select name from dim_exercise where exercise_id = 'ex_machine_pec_fly'), "
     f"equipment_name = (select name from dim_equipment_type "
     f"where equipment_type_id = 'eqt_pec_fly_rear_delt') "
     f"where plan_id = '{A3}' and day_number = 1 and slot = 2", "plan_session_rules", 2),
    # a minor group in the place of a major one (and the names on the row are the old ones)
    (f"update mart_plan_session set exercise_id = 'ex_standing_calf_raise', "
     f"equipment_type_id = 'eqt_calf_raise_standing', muscle_group_id = 'grp_calves' "
     f"where plan_id = '{A3}' and day_number = 1 and slot = 1", "plan_session_rules", 2),
    # candidates: a leg raise as a front thigh candidate, a wrong pool, a wrong family
    ("update int_session_candidates set rotation_pool = rotation_pool + 1 where gym_id = 'gym_sample_b' "
     "and muscle_group_id = 'grp_calves'", "session_candidates_rules", 1),
    ("update int_session_candidates set cardio_family = 'bike' where gym_id = 'gym_sample_a' "
     "and equipment_type_id = 'eqt_ski_erg'", "session_candidates_rules", 1),
    ("update int_session_candidates set group_tier = 'major' where gym_id = 'gym_sample_b' "
     "and muscle_group_id = 'grp_calves'", "session_candidates_rules", 1),
    # the split flag on a plan whose split and schedule agree, on one row and on one weekly row
    (f"update mart_plan_session set flag = 'no sourced split for this many days' "
     f"where plan_id = '{A3}' and day_number = 1 and slot = 2", "plan_session_rules", 1),
    (f"update mart_plan_muscle_week set flag = 'no sourced split for this many days' "
     f"where plan_id = '{A3}' and muscle_group_id = 'grp_chest'", "plan_muscle_week_rules", 1),
    (f"update mart_plan_session set flag = 'split does not match the schedule' "
     f"where plan_id = '{A3}' and day_number = 1 and slot = 2", "plan_session_rules", 1),
    # the flag for groups left out: dropped from a day that leaves groups out, put on one that does not
    (f"update mart_plan_session set flag = null where plan_id = '{A3}' and day_number = 2 and slot = 1",
     "plan_session_rules", 1),
    (f"update mart_plan_session set flag = 'groups left out by strength minutes' "
     f"where plan_id = '{A2}' and day_number = 2 and slot = 1", "plan_session_rules", 1),
    # weekly rows: a group missing, a wrong count, a flag dropped
    (f"delete from mart_plan_muscle_week where plan_id = '{A3}' and muscle_group_id = 'grp_forearms'",
     "plan_muscle_week_rules", 1),
    (f"update mart_plan_muscle_week set weekly_sets = weekly_sets + 2 "
     f"where plan_id = '{A3}' and muscle_group_id = 'grp_chest'", "plan_muscle_week_rules", 1),
    (f"update mart_plan_muscle_week set flag = null "
     f"where plan_id = '{A3}' and muscle_group_id = 'grp_forearms'", "plan_muscle_week_rules", 1),
    # candidates: an available exercise left out; an exercise the gym cannot do in its place
    # (not available, wrong top prime mover, wrong type, and the exercise it replaced is missing);
    # a rank used twice
    ("delete from int_session_candidates where gym_id = 'gym_sample_b' "
     "and muscle_group_id = 'grp_calves'", "session_candidates_rules", 1),
    ("update int_session_candidates set exercise_id = 'ex_dumbbell_bench_press' "
     "where gym_id = 'gym_sample_b' and muscle_group_id = 'grp_calves'", "session_candidates_rules", 4),
    ("update int_session_candidates set candidate_rank = 1 where gym_id = 'gym_sample_a' "
     "and muscle_group_id = 'grp_chest' and candidate_rank = 2", "session_candidates_rules", 2),
    ("delete from int_session_candidates where gym_id = 'gym_sample_a' "
     "and equipment_type_id = 'eqt_ski_erg' and kind = 'cardio'", "session_candidates_rules", 2),
])
def test_data_tests_catch_bad_rows(con, statement, test, expected):
    con.execute(statement)
    assert _failing(con)[test] == expected
