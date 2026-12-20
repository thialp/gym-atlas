"""The plan builder: int_session_candidates, mart_plan_session, mart_plan_muscle_week."""
import pytest
from gym_atlas.build import build_database, export_marts, run_data_tests

CANDIDATE_COLUMNS = ["gym_id", "kind", "exercise_id", "equipment_type_id", "muscle_group_id",
                     "top_muscle_id", "involvement", "also_needed_types", "equipment_rank", "guided",
                     "candidate_rank", "candidates", "met"]
SESSION_COLUMNS = ["gym_id", "schedule_id", "split_id", "plan_id", "day_number", "slot", "kind",
                   "exercise_id", "equipment_type_id", "sets", "reps_low", "reps_high", "rest_seconds",
                   "minutes", "met", "flag"]
WEEK_COLUMNS = ["gym_id", "schedule_id", "split_id", "plan_id", "muscle_group_id", "weekly_sets",
                "prime_mover_sets", "sessions_with_group", "rule_low", "rule_high", "flag"]
A3 = "gym_sample_a__sch_3d_45s_30c__split_full_body_3"
A2 = "gym_sample_a__sch_2d_60s_0c__split_full_body_2"
B3 = "gym_sample_b__sch_3d_45s_30c__split_full_body_3"
B2 = "gym_sample_b__sch_2d_60s_0c__split_full_body_2"
X3 = "gym_sample_x__sch_3d_45s_30c__split_full_body_3"
DATA_TESTS = ("plan_request_rules", "plan_session_rules", "plan_muscle_week_rules",
              "session_candidates_rules")
TOP = """(select exercise_id, muscle_id as top_muscle_id from (
    select exercise_id, muscle_id,
           row_number() over (partition by exercise_id order by involvement desc, muscle_id) as rn
    from fact_exercise_muscle where role = 'prime mover') where rn = 1)"""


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
    """(day, slot, exercise_id, top muscle, group, guided) of the strength rows, in order."""
    return con.execute(f"""
        select s.day_number, s.slot, s.exercise_id, t.top_muscle_id, m.muscle_group_id, q.guided
        from mart_plan_session s
        join {TOP} t using (exercise_id)
        join dim_muscle m on m.muscle_id = t.top_muscle_id
        join dim_equipment_type q using (equipment_type_id)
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
    """Guided machines first (selectorized, plate-loaded, cable), then bodyweight stations,
    benches and free weights; then the higher prime mover level; then fewer also-needed
    types; then the exercise id."""
    rows = con.execute("""select gym_id, muscle_group_id, candidate_rank, equipment_rank, involvement,
               also_needed_types, exercise_id, candidates
        from int_session_candidates where kind = 'strength'
        order by gym_id, muscle_group_id, candidate_rank""").fetchall()
    groups = {}
    for r in rows:
        groups.setdefault(r[:2], []).append(r)
    assert groups
    for rs in groups.values():
        assert [r[2] for r in rs] == list(range(1, len(rs) + 1))
        keys = [(r[3], -r[4], r[5], r[6]) for r in rs]
        assert keys == sorted(keys)
        assert all(r[7] == len(rs) for r in rs)
    ranks = dict(con.execute("""select distinct t.category, c.equipment_rank
        from int_session_candidates c join dim_equipment_type t using (equipment_type_id)
        where c.kind = 'strength'""").fetchall())
    expected = {"selectorized": 1, "plate-loaded": 2, "cable": 3, "bodyweight station": 4,
                "bench or rack": 5, "free weight": 6}
    assert ranks and all(expected[k] == v for k, v in ranks.items())


def test_exercise_choice_rotates_across_days(con):
    """Day d takes the group's candidate at position (d - 1) mod candidates, so a group
    with more than one candidate gets a different exercise on each of its days."""
    n = dict(con.execute("select muscle_group_id, max(candidates) from int_session_candidates "
                         "where gym_id = 'gym_sample_a' and kind = 'strength' group by 1").fetchall())
    by_group = {}
    for day, _, exercise, _, group, _ in _strength(con, A3):
        by_group.setdefault(group, []).append((day, exercise))
    assert len(by_group) == 11
    checked = 0
    for group, picks in by_group.items():
        assert len({d for d, _ in picks}) == len(picks)  # 9 slots, 11 groups: no second exercises
        assert len({e for _, e in picks}) == min(len(picks), n[group]), group
        checked += n[group] > 1 and len(picks) > 1
        for day, exercise in picks:
            want = con.execute(f"""select exercise_id from int_session_candidates
                where gym_id = 'gym_sample_a' and muscle_group_id = '{group}'
                  and candidate_rank = {(day - 1) % n[group] + 1}""").fetchone()[0]
            assert exercise == want
    assert checked >= 5


def test_groups_that_do_not_fit_rotate_so_none_is_left_out_all_week(con):
    """Sample club A has exercises for 11 groups and a 45-minute day holds 9: each day
    starts where the day before stopped."""
    days = _days(_strength(con, A3))
    order = [r[0] for r in con.execute("""select g.muscle_group_id from dim_muscle_group g
        where exists (select 1 from int_session_candidates c where c.gym_id = 'gym_sample_a'
                      and c.muscle_group_id = g.muscle_group_id) order by g.display_order""").fetchall()]
    assert len(order) == 11
    for day, rows in days.items():
        start = ((day - 1) * 9) % 11
        assert {r[4] for r in rows} == {order[(start + i) % 11] for i in range(9)}
    sessions = {}
    for rows in days.values():
        for r in rows:
            sessions[r[4]] = sessions.get(r[4], 0) + 1
    assert set(sessions) == set(order) and min(sessions.values()) >= 2
    flags = _day_flags(con, A3)
    assert all("groups left out by strength minutes" in flags[d] for d in (1, 2, 3))


def test_one_exercise_per_group_before_any_second(con):
    for plan, gym in ((A2, "gym_sample_a"), (B2, "gym_sample_b")):
        have = {r[0] for r in con.execute(f"select distinct muscle_group_id from int_session_candidates "
                                          f"where gym_id = '{gym}' and kind = 'strength'").fetchall()}
        for day, rows in _days(_strength(con, plan)).items():
            groups = [r[4] for r in rows]
            assert set(groups) == have  # 12 slots, 11 groups
            assert len(groups) == 12 and max(groups.count(g) for g in have) == 2
            twice = [g for g in have if groups.count(g) == 2]
            assert twice == ["grp_chest"]  # the first group in display order with two candidates
            assert len({r[2] for r in rows}) == 12


def test_no_two_exercises_in_a_row_share_their_top_prime_mover(con):
    for plan in (A2, A3, B2, B3):
        for day, rows in _days(_strength(con, plan)).items():
            muscles = [r[3] for r in rows]
            assert all(a != b for a, b in zip(muscles, muscles[1:])), (plan, day)
            assert [r[1] for r in rows] == list(range(1, len(rows) + 1))


def test_guided_machines_come_before_free_weights(con):
    seen_unguided = 0
    for plan in (A2, A3, B2, B3):
        for day, rows in _days(_strength(con, plan)).items():
            guided = [r[5] for r in rows]
            seen_unguided += guided.count(False)
            assert guided == sorted(guided, reverse=True), (plan, day)
    assert seen_unguided > 0  # the sample plans do hold bench or free weight exercises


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
    rows = con.execute(f"""select s.day_number, s.slot, t.top_muscle_id, s.flag
        from mart_plan_session s join {TOP} t using (exercise_id)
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
    for plan, types in ((A3, ["eqt_ski_erg", "eqt_vertical_climber"]),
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


def test_cardio_met_is_the_moderate_row_or_a_flag(con):
    rows = dict(con.execute(f"select equipment_type_id, (met, flag) from mart_plan_session "
                            f"where kind = 'cardio' and day_number in (1, 2)").fetchall())
    assert float(rows["eqt_ski_erg"][0]) == 10.5 and rows["eqt_ski_erg"][1] is None
    for t in ("eqt_vertical_climber", "eqt_recumbent_stepper", "eqt_rope_trainer"):
        assert rows[t][0] is None and "no MET" in rows[t][1]


@pytest.mark.parametrize("name, met", [
    ("elliptical", 5.0),        # "Elliptical, moderate effort"; the vigorous row is left
    ("rowing machine", 5.0),    # "below 100 watts, moderate effort"
    ("upright bike", None),     # "light to moderate" and "moderate to vigorous" do not count
    ("treadmill", None),        # rows by speed, none says moderate
])
def test_met_pick_rule(tmp_path, name, met):
    con = _gym(tmp_path, [(name, 1), ("chest press machine", 1)])
    got = con.execute("select distinct met, flag from mart_plan_session where kind = 'cardio'").fetchall()
    assert len(got) == 1
    if met is None:
        assert got[0][0] is None and "no MET" in got[0][1]
    else:
        assert float(got[0][0]) == met and "no MET" not in (got[0][1] or "")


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
          and muscle_group_id in ('grp_lower_back', 'grp_forearms')""").fetchall()
    assert len(rows) == 2
    for group, weekly, sessions, flag in rows:
        assert weekly == 0 and "no exercise available" in flag, group
    gaps = con.execute("select count(*) from mart_plan_muscle_week "
                       "where flag like '%no exercise available%'").fetchone()[0]
    assert gaps == 8  # 2 groups in each of the 4 plans
    assert con.execute("""select count(*) from mart_plan_muscle_week w
        where (flag like '%no exercise available%') = exists (
            select 1 from int_session_candidates c
            where c.gym_id = w.gym_id and c.muscle_group_id = w.muscle_group_id)""").fetchone()[0] == 0


def test_weekly_sets_come_from_the_exercise_muscle_table(con):
    """weekly_sets: sets of exercises whose top prime mover is in the group;
    prime_mover_sets: sets of exercises with any prime mover in the group;
    sessions_with_group: days with such an exercise."""
    want = con.execute(f"""
        with rows as (select * from mart_plan_session where kind = 'strength'),
        top as (select r.plan_id, m.muscle_group_id, sum(r.sets) as n
                from rows r join {TOP} t using (exercise_id)
                join dim_muscle m on m.muscle_id = t.top_muscle_id group by all),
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


@pytest.mark.parametrize("schedule, split, days", [
    ("sch_1d_30s_0c", "split_full_body_2", 1),
    ("sch_4d_45s_15c", "split_full_body_3", 4),
    ("sch_5d_30s_0c", "split_full_body_3", 5),
    ("sch_7d_30s_15c", "split_full_body_2", 7),
])
def test_schedule_with_no_sourced_split_builds_full_body_days_and_flags_every_row(
        tmp_path, schedule, split, days):
    """dim_split_template has full body splits of 2 and 3 days only."""
    con = _gym(tmp_path, [("chest press machine", 1), ("lat pulldown", 1), ("seated leg press", 1),
                          ("treadmill", 1)], requests=[(schedule, split)])
    rows = con.execute("select day_number, kind, flag from mart_plan_session").fetchall()
    assert {r[0] for r in rows} == set(range(1, days + 1))
    assert all("no sourced split for this many days" in r[2] for r in rows)
    per_day = con.execute("select count(distinct muscle_group_id) from (select s.day_number, "
                          "c.muscle_group_id from mart_plan_session s join int_session_candidates c "
                          "using (gym_id, exercise_id)) group by day_number").fetchall()
    assert len(per_day) == days and len({n for (n,) in per_day}) == 1  # every day is full body
    week = con.execute("select sessions_with_group, flag from mart_plan_muscle_week").fetchall()
    assert len(week) == 13
    assert all("no sourced split for this many days" in f for _, f in week)
    if days == 1:
        assert all("under 2 sessions" in f for _, f in week)
    assert all(n == 0 for n in _failing(con).values())


def test_sourced_split_days_carry_no_split_flag(con):
    for table in ("mart_plan_session", "mart_plan_muscle_week"):
        assert con.execute(f"select count(*) from {table} "
                           "where flag like '%no sourced split%'").fetchone()[0] == 0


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
    # sessions: an exercise the gym cannot do
    (f"update mart_plan_session set exercise_id = 'ex_dumbbell_bench_press' "
     f"where plan_id = '{B3}' and day_number = 1 and slot = 1", "plan_session_rules", 1),
    # a day over its strength minutes
    (f"insert into mart_plan_session select * replace (11 as slot) from mart_plan_session "
     f"where plan_id = '{A3}' and day_number = 1 and slot = 1", "plan_session_rules", 2),
    # a cardio row in a plan with no cardio minutes
    (f"insert into mart_plan_session select * replace ('{A2}' as plan_id, 'sch_2d_60s_0c' as schedule_id, "
     f"'split_full_body_2' as split_id, 13 as slot) from mart_plan_session "
     f"where plan_id = '{A3}' and day_number = 1 and kind = 'cardio'", "plan_session_rules", 1),
    # a cardio machine the gym does not have
    (f"update mart_plan_session set equipment_type_id = 'eqt_treadmill' "
     f"where plan_id = '{A3}' and day_number = 1 and kind = 'cardio'", "plan_session_rules", 1),
    # a missing day; a gap in the slots (also room for one more exercise, unflagged); a wrong plan id
    (f"delete from mart_plan_session where plan_id = '{A3}' and day_number = 2", "plan_session_rules", 1),
    (f"delete from mart_plan_session where plan_id = '{A3}' and day_number = 2 and slot = 4",
     "plan_session_rules", 2),
    (f"update mart_plan_session set plan_id = 'plan_1' where plan_id = '{A3}'", "plan_session_rules", 30),
    # the same top prime mover twice in a row
    (f"update mart_plan_session set exercise_id = 'ex_machine_chest_press', "
     f"equipment_type_id = 'eqt_chest_press' "
     f"where plan_id = '{A3}' and day_number = 1 and slot = 2", "plan_session_rules", 1),
    # the split flag on a plan whose split and schedule agree, on one row and on one weekly row
    (f"update mart_plan_session set flag = 'no sourced split for this many days' "
     f"where plan_id = '{A3}' and day_number = 1 and slot = 2", "plan_session_rules", 1),
    (f"update mart_plan_muscle_week set flag = 'no sourced split for this many days' "
     f"where plan_id = '{A3}' and muscle_group_id = 'grp_chest'", "plan_muscle_week_rules", 1),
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
