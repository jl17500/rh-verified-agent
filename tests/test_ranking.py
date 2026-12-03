import random

from conftest import DANIELLE, JESSICA, MARCUS
from predict import ESTIMATE_LABEL
from ranking import load_candidates, rank_by_resume, rank_with_record


def ids(result):
    return [e["candidate_id"] for e in result["ranked"]]


def test_resume_ranking_puts_jessica_first(placements):
    result = rank_by_resume(placements=placements)
    assert ids(result) == [JESSICA, DANIELLE]
    jessica, danielle = result["ranked"]
    assert jessica["score"] == danielle["score"] + 2  # Jessica matches 2 more job-order terms


def test_record_ranking_puts_danielle_first(placements):
    result = rank_with_record(placements=placements)
    assert ids(result) == [DANIELLE, JESSICA]
    assert all(e["evidence"] for e in result["ranked"])


def test_swapping_placement_rows_flips_the_record_ranking(placements):
    """Swap whose placements are whose, keep every name: the order follows the rows."""
    swapped = placements.copy()
    is_d, is_j = swapped["candidate_id"] == DANIELLE, swapped["candidate_id"] == JESSICA
    swapped.loc[is_d, "candidate_id"] = JESSICA
    swapped.loc[is_j, "candidate_id"] = DANIELLE

    result = rank_with_record(placements=swapped)
    assert ids(result) == [JESSICA, DANIELLE]
    names = {e["candidate_id"]: e["name"] for e in result["ranked"]}
    assert names == {JESSICA: "Jessica Thornton", DANIELLE: "Danielle Okafor"}


def test_marcus_is_never_scored_or_ranked(placements):
    for result in (rank_by_resume(placements=placements), rank_with_record(placements=placements)):
        assert MARCUS not in ids(result)
        [marcus] = result["new_to_rh"]
        assert marcus["candidate_id"] == MARCUS
        assert "score" not in marcus and "rank" not in marcus
        assert marcus["estimate"]["label"] == ESTIMATE_LABEL
        assert marcus["estimate"]["level"] == "Medium"


def test_same_input_gives_same_order_every_time(placements):
    candidates = load_candidates()
    first_resume = rank_by_resume(candidates, placements)
    first_record = rank_with_record(candidates, placements)
    rng = random.Random(7)
    for _ in range(10):
        shuffled = candidates[:]
        rng.shuffle(shuffled)
        assert rank_by_resume(shuffled, placements) == first_resume
        assert rank_with_record(shuffled, placements) == first_record


def test_ties_break_alphabetically_by_candidate_id(claims, placements):
    # Give Jessica Danielle's skills so their résumé scores tie: C-1042 sorts before C-1077.
    danielle, jessica = claims(DANIELLE), claims(JESSICA)
    jessica["jobs"] = danielle["jobs"]
    assert ids(rank_by_resume([jessica, danielle], placements)) == [DANIELLE, JESSICA]
