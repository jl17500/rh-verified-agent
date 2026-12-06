import copy
import random

import pandas as pd
import pytest

from conftest import DANIELLE, JESSICA, MARCUS, RACHEL
from matching import (NEW_TO_RH_NOTE, certify_rule, demand, find, first_record_entry, load_candidates,
                      missing_skills, load_order)
from predict import evidence, readiness
from record import work_record
from skills import DATA_DIR

AI = "AI-assisted reconciliation"


def ids(entries):
    return [e["candidate_id"] for e in entries]


@pytest.fixture
def result(placements):
    return find(placements=placements)


# Requirement change (TalentNext port): Rachel is O-001's proven match, ready to submit.
def test_rachel_is_the_proven_match_for_the_demo_order(result):
    assert ids(result["proven"]) == [RACHEL]
    assert result["status"] == "Proven matches: 1 · ready to fill"


def test_danielle_is_one_skill_away(result):
    assert ids(result["one_skill_away"]) == [DANIELLE]
    [danielle] = result["one_skill_away"]
    assert danielle["missing"] == [AI] and (danielle["has"], danielle["of"]) == (5, 6)
    assert danielle["summary"] == {"avg_rating": 4.8, "placements": 9, "extensions": 4,
                                   "rehire_requests": 4, "early_exits": 0}
    assert danielle["course"]["course"] == "AI-assisted reconciliation in SAP"
    assert danielle["course"]["weeks"] == 2
    assert danielle["features"]["had_adjacent_skill"] == 1


def test_danielle_label_is_the_models_own_output(result):
    [danielle] = result["one_skill_away"]
    assert danielle["readiness"] == readiness(danielle["features"])
    assert danielle["readiness"]["label"] != "Unlikely"
    assert danielle["evidence"] == evidence(danielle["features"])


def test_jessica_is_not_proven_with_the_reason(result):
    assert ids(result["not_proven"]) == [JESSICA]
    [jessica] = result["not_proven"]
    assert jessica["missing"] == [] and jessica["has"] == 6  # claims all 6 skills
    assert "3.1/5" in jessica["reason"] and "2 early exits" in jessica["reason"]
    assert "readiness" not in jessica


def test_marcus_is_new_to_rh_on_the_work_sample_path_and_never_scored(result):
    assert ids(result["new_to_rh"]) == [MARCUS]
    [marcus] = result["new_to_rh"]
    assert marcus["missing"] == [AI] and marcus["has"] == 5
    assert marcus["path"] == "work_sample" and marcus["note"] == NEW_TO_RH_NOTE
    for key in ("readiness", "score", "rank", "summary", "evidence"):
        assert key not in marcus
    for group in ("proven", "one_skill_away", "not_proven"):
        assert MARCUS not in ids(result[group])


def test_a_passed_work_sample_becomes_a_first_record_entry():
    entry = first_record_entry(MARCUS, AI, 3)
    assert entry["source"] == "work sample" and entry["score"] == 3 and entry["out_of"] == 4
    assert first_record_entry(MARCUS, AI, 2) is None


def test_sap_automation_on_a_resume_does_not_close_the_gap():
    danielle = next(c for c in load_candidates() if c["candidate_id"] == DANIELLE)
    danielle = {**danielle, "skills": danielle["skills"] + ["SAP automation"]}
    assert missing_skills(danielle, load_order()["must_know"]) == [AI]


def test_swap_test_result_follows_the_rows_not_the_names(placements):
    swapped = placements.copy()
    is_d, is_j = swapped["candidate_id"] == DANIELLE, swapped["candidate_id"] == JESSICA
    swapped.loc[is_d, "candidate_id"] = JESSICA
    swapped.loc[is_j, "candidate_id"] = DANIELLE

    result = find(placements=swapped)
    # Jessica (all 6 skills) now has the strong rows: a proven match beside Rachel (requirement
    # change: Rachel was added to O-001). Danielle has the weak ones.
    assert ids(result["proven"]) == [RACHEL, JESSICA]
    assert result["proven"][1]["name"] == "Jessica Thornton"
    assert ids(result["not_proven"]) == [DANIELLE]
    assert result["one_skill_away"] == []
    assert result["status"] == "Proven matches: 2 · ready to fill"


def test_same_input_gives_same_result_in_any_order(placements, result):
    candidates = load_candidates()
    rng = random.Random(7)
    for _ in range(5):
        shuffled = copy.deepcopy(candidates)
        rng.shuffle(shuffled)
        assert find(candidates=shuffled, placements=placements) == result


# --- Certify: record bar, work sample >= 3 of 4, course completed, retest passed ----------------

@pytest.fixture
def records(placements):
    return {cid: (work_record(cid, placements) or {}).get("summary") for cid in (DANIELLE, JESSICA, MARCUS)}


def test_certify_accepts_danielle_with_everything_done(records):
    ok, reason = certify_rule(records[DANIELLE], 3, course_completed=True, retest_passed=True)
    assert ok is True, reason


@pytest.mark.parametrize("score, course, retest, why", [
    (3, False, True, "Course not completed"),
    (2, True, True, "Work sample scored 2 of 4"),
    (3, True, False, "Retest on the missed item not passed"),
])
def test_certify_refuses_danielle_until_all_four_hold(records, score, course, retest, why):
    ok, reason = certify_rule(records[DANIELLE], score, course, retest)
    assert ok is False and reason.startswith(why)


def test_certify_says_the_work_sample_is_not_taken_when_there_is_no_score(records):
    ok, reason = certify_rule(records[DANIELLE], None, True, True)
    assert (ok, reason) == (False, "Work sample not taken yet")
    assert certify_rule(records[DANIELLE], 0, True, True)[1].startswith("Work sample scored 0 of 4")


def test_certify_refuses_jessica_on_her_record(records):
    ok, reason = certify_rule(records[JESSICA], 4, True, True)
    assert ok is False and "3.1/5" in reason


def test_certify_refuses_marcus_even_with_a_passing_sample(records):
    assert records[MARCUS] is None
    ok, reason = certify_rule(records[MARCUS], 4, True, True)
    assert ok is False and "first Robert Half placement" in reason


# --- Demand for the missing skill (data/open_orders.csv, data/bench.csv) ------------------------

def _skills(text):
    return {s.strip().lower() for s in str(text).split(";") if s.strip()}


def test_open_orders_that_need_the_skill_are_counted_from_the_file():
    orders = pd.read_csv(DATA_DIR / "open_orders.csv")
    n = sum(AI.lower() in _skills(m) for m in orders["must_know"])
    assert 1 < n < len(orders)  # some orders need it, some do not
    assert demand(AI, load_order())["open_orders"] == n


def test_bench_one_course_away_is_counted_from_the_file():
    bench = pd.read_csv(DATA_DIR / "bench.csv")
    others = {s.lower() for s in load_order()["must_know"]} - {AI.lower()}
    k = sum(r.avg_rating >= 4.0 and r.early_exits == 0 and others <= _skills(r.skills)
            and AI.lower() not in _skills(r.skills) for r in bench.itertuples())
    assert 0 < k < len(bench)  # some bench rows miss the bar or another skill
    assert demand(AI, load_order())["one_course_away"] == k


def test_demand_rows_that_do_not_qualify_never_count():
    order = load_order()
    bench = pd.DataFrame([
        {"contractor_id": "X1", "avg_rating": 3.9, "early_exits": 0, "skills": ";".join(order["must_know"][:5])},
        {"contractor_id": "X2", "avg_rating": 4.5, "early_exits": 1, "skills": ";".join(order["must_know"][:5])},
        {"contractor_id": "X3", "avg_rating": 4.5, "early_exits": 0, "skills": ";".join(order["must_know"][:4])},
        {"contractor_id": "X4", "avg_rating": 4.5, "early_exits": 0, "skills": ";".join(order["must_know"][:5])},
    ])
    orders = pd.DataFrame([{"order_id": "A", "must_know": f"SAP;{AI}"}, {"order_id": "B", "must_know": "SAP"}])
    assert demand(AI, order, orders, bench) == {"skill": AI, "open_orders": 1, "one_course_away": 1}


def test_danielle_carries_the_demand_for_her_missing_skill(result):
    [danielle] = result["one_skill_away"]
    assert danielle["demand"] == demand(AI, load_order())


def test_danielle_is_on_the_bench_and_her_bench_row_matches_her_record(placements):
    """She counts in the bench before she is certified, so the closing frame shows one fewer."""
    bench = pd.read_csv(DATA_DIR / "bench.csv")
    [row] = bench[bench["contractor_id"] == DANIELLE].itertuples()
    s = work_record(DANIELLE, placements)["summary"]
    assert (row.avg_rating, row.early_exits) == (s["avg_rating"], s["early_exits"])
    [her] = [c for c in load_candidates() if c["candidate_id"] == DANIELLE]
    assert _skills(row.skills) == {x.lower() for x in her["skills"]}
