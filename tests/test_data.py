import math

from conftest import DANIELLE
from matching import load_candidates, load_courses, load_extraction, load_order, parse_resume
from record import placement_rows
from skills import DATA_DIR


def test_order_has_six_must_know_skills():
    order = load_order()
    assert len(order["must_know"]) == 6
    assert order["must_know"][-1] == "AI-assisted reconciliation"


def test_course_closes_the_gap_in_two_weeks_with_intercompany_in_week_1():
    courses = load_courses()
    row = courses[courses["skill"] == "AI-assisted reconciliation"].iloc[0]
    assert row["course"] == "AI-assisted reconciliation in SAP" and int(row["weeks"]) == 2
    week_1 = row["week_topics"].split(";")[0]
    assert week_1.startswith("Week 1") and "intercompany" in week_1


def test_danielle_resume_dates_agree_with_her_placement_rows(placements):
    """Each 'via Robert Half' job matches a placement: same start year, and the end year fits
    months_worked (January start at the earliest, December start at the latest)."""
    jobs = parse_resume((DATA_DIR / "resumes" / f"{DANIELLE}.txt").read_text(encoding="utf-8"))["jobs"]
    rh_jobs = [j for j in jobs if j["via_robert_half"]]
    rows = {r["client"]: r for r in placement_rows(DANIELLE, placements)}
    assert sorted(j["company"] for j in rh_jobs) == sorted(rows)
    for job in rh_jobs:
        row = rows[job["company"]]
        assert job["start_year"] == row["start_year"]
        months = row["months_worked"]
        earliest = row["start_year"] + (months - 1) // 12
        latest = row["start_year"] + math.ceil(months / 12)
        assert earliest <= job["end_year"] <= latest, job


def test_danielle_is_available_now():
    jobs = parse_resume((DATA_DIR / "resumes" / f"{DANIELLE}.txt").read_text(encoding="utf-8"))["jobs"]
    assert all(j["end_year"] is not None for j in jobs)  # no job runs to Present


def test_every_cached_extraction_line_is_on_the_resume():
    for c in load_candidates():
        resume = " ".join(c["resume"].split())
        for item in load_extraction(c["candidate_id"])["skills"]:
            assert " ".join(item["line"].split()) in resume, (c["candidate_id"], item)
