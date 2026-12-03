from conftest import DANIELLE, JESSICA, MARCUS
from record import meets_record_bar, work_record


def test_danielle_work_record_summary(placements):
    s = work_record(DANIELLE, placements)["summary"]
    assert s == {"avg_rating": 4.8, "placements": 2, "extensions": 2,
                 "rehire_requests": 2, "early_exits": 0}


def test_jessica_work_record_has_two_early_exits_and_no_rehires(placements):
    record = work_record(JESSICA, placements)
    assert record["summary"]["early_exits"] == 2
    assert record["summary"]["rehire_requests"] == 0
    assert all(r["ended_early"] for r in record["rows"])


def test_marcus_has_no_work_record(placements):
    assert work_record(MARCUS, placements) is None


def test_ended_early_is_computed_not_stored(placements):
    assert "ended_early" not in placements.columns
    brightline = next(r for r in work_record(JESSICA, placements)["rows"]
                      if r["client"] == "Brightline Logistics")
    assert (brightline["contract_months"], brightline["months_worked"]) == (6, 3)
    assert brightline["ended_early"] is True


def test_danielle_meets_the_record_bar(placements):
    ok, reason = meets_record_bar(work_record(DANIELLE, placements)["summary"])
    assert ok is True and reason == "Rated 4.8/5 · 0 early exits"


def test_jessica_misses_the_record_bar(placements):
    ok, reason = meets_record_bar(work_record(JESSICA, placements)["summary"])
    assert ok is False
    assert "3.1/5" in reason and "2 early exits" in reason


def test_record_bar_edges():
    good = {"avg_rating": 4.0, "early_exits": 0}
    assert meets_record_bar(good)[0] is True
    assert meets_record_bar({**good, "avg_rating": 3.99})[0] is False
    assert meets_record_bar({**good, "early_exits": 1})[0] is False
    assert meets_record_bar(None) == (False, "No Robert Half work record yet")
