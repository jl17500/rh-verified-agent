from conftest import DANIELLE, JESSICA, MARCUS
from record import MATCHES, NO_RECORD, WEAKER, certify_check, claims_vs_record, work_record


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


def test_brightline_claim_is_weaker_than_claimed(claims, placements):
    results = claims_vs_record(claims(JESSICA), work_record(JESSICA, placements)["rows"])
    brightline = next(r for r in results if r["company"] == "Brightline Logistics")
    assert brightline["claim"] == "Led month-end close at Brightline Logistics"
    assert brightline["status"] == WEAKER
    assert "left after 3 of 6 months" in brightline["record"]
    assert "rated 2.9/5" in brightline["record"]
    assert "not extended" in brightline["record"] and "no rehire request" in brightline["record"]


def test_strong_danielle_claim_matches_record(claims, placements):
    results = claims_vs_record(claims(DANIELLE), work_record(DANIELLE, placements)["rows"])
    halvorsen = next(r for r in results if r["company"] == "Halvorsen Logistics")
    assert halvorsen["status"] == MATCHES
    assert not any(r["status"] == WEAKER for r in results)


def test_job_without_placement_has_no_record(claims, placements):
    results = claims_vs_record(claims(DANIELLE), work_record(DANIELLE, placements)["rows"])
    lindqvist = next(r for r in results if r["company"].startswith("Lindqvist"))
    assert lindqvist["status"] == NO_RECORD and lindqvist["record"] is None


def test_low_rating_alone_makes_a_claim_weaker(claims, placements):
    rows = work_record(DANIELLE, placements)["rows"]
    rows[0]["client_rating"] = 3.4  # completed and extended, but rated below 3.5
    results = claims_vs_record(claims(DANIELLE), rows)
    assert next(r for r in results if r["company"] == rows[0]["client"])["status"] == WEAKER


def test_certify_rule(claims, placements):
    assert certify_check(claims(DANIELLE), placements)[0] is True
    assert certify_check(claims(JESSICA), placements)[0] is False
    assert certify_check(claims(MARCUS), placements)[0] is False
