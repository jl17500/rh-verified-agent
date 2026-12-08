"""The five open jobs (data/jobs.json): the board, who applied, each job's groups, and every
number the teammate's demo showed that our data reproduces, recounted from the CSV files."""
import csv
import hashlib
import json
import math
import re

import pytest

import app as server
from conftest import DANIELLE, RACHEL
from grading import load_cached, validate_extraction
from matching import (JOB_TYPES, PERM_FEE_RATE, PERM_MONTHS, find, finish_label, job_of, jobs_board, load_candidates, load_courses, load_jobs, load_order,
                      load_pronouns, order_value, parse_resume, prep_course)
from predict import load_completion_model, load_model
from record import placement_rows, work_record
from scripts import train_completion
from skills import AS_OF, DATA_DIR, canonical_skill

JOBS = ["O-001", "O-006", "O-009", "O-012", "O-015"]

# Who lands where in each job (the teammate's groups; our rules put them there).
GROUPS = {
    "O-001": {"proven": [RACHEL], "one_skill_away": [DANIELLE], "not_proven": ["C-1077"], "new_to_rh": ["C-1103"]},
    "O-006": {"proven": [], "one_skill_away": ["C-2061"], "not_proven": ["C-2078"], "new_to_rh": ["C-2104"]},
    "O-009": {"proven": [], "one_skill_away": ["C-2142"], "not_proven": ["C-2155"], "new_to_rh": ["C-2190"]},
    "O-012": {"proven": [], "one_skill_away": ["C-2211"], "not_proven": ["C-2230"], "new_to_rh": ["C-2245"]},
    "O-015": {"proven": [], "one_skill_away": ["C-2302"], "not_proven": ["C-2318"], "new_to_rh": ["C-2333"]},
}
# The skill each job's one-skill-away person lacks: open jobs now / in June, one course away.
DEMAND = {"O-001": ("AI-assisted reconciliation", 14, 3, 10), "O-006": ("AI bank-feed matching", 11, 2, 7),
          "O-009": ("AI-assisted intercompany matching", 9, 2, 6), "O-012": ("AI cash application review", 8, 1, 5),
          "O-015": ("AI invoice capture review", 12, 3, 8)}
# Contract and contract-to-hire: bill rate x hours x months. Permanent: salary x the 25% fee.
VALUES = {"O-001": 57200, "O-006": 21840, "O-009": 26250, "O-012": 23750, "O-015": 19760}
# Robert Half fills all three kinds of job, so the five are a mix (matched by role, not by ID).
TYPES = {"O-001": "Contract", "O-006": "Contract-to-hire", "O-009": "Permanent", "O-012": "Permanent",
         "O-015": "Contract"}
FACTS = {"O-001": "6-month contract · NYC hybrid · $55/hr bill rate",
         "O-006": "3-month contract, then permanent · Remote · $42/hr bill rate",
         "O-009": "Permanent · NYC hybrid · $105K salary",
         "O-012": "Permanent · NYC onsite · $95K salary",
         "O-015": "3-month contract · NYC hybrid · $38/hr bill rate"}
# The teammate's record summaries: rating, placements, early exits, extensions, rehire requests.
RECORDS = {RACHEL: (4.8, 8, 0, 4, 6), DANIELLE: (4.8, 9, 0, 4, 4), "C-1077": (3.1, 2, 2, 0, 0),
           "C-2061": (4.8, 6, 0, 3, 4), "C-2078": (3.4, 3, 2, 0, 0), "C-2142": (4.7, 7, 0, 3, 5),
           "C-2155": (4.2, 3, 1, 0, 0), "C-2211": (4.8, 5, 0, 2, 3), "C-2230": (3.4, 2, 2, 0, 0),
           "C-2302": (4.7, 6, 0, 3, 4), "C-2318": (3.2, 2, 1, 0, 0)}
# Years of experience on the teammate's résumé cards; ours come from the résumé's job dates.
YEARS = {RACHEL: 12, DANIELLE: 10, "C-1077": 11, "C-1103": 8, "C-2061": 7, "C-2078": 9, "C-2104": 4,
         "C-2142": 9, "C-2155": 12, "C-2190": 6, "C-2211": 6, "C-2230": 8, "C-2245": 3, "C-2302": 5,
         "C-2318": 7, "C-2333": 3}


def _rows(name):
    with (DATA_DIR / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _skills(text):
    return {s.strip().casefold() for s in text.split(";") if s.strip()}


@pytest.fixture(scope="module")
def results():
    return {oid: find(order=load_order(oid)) for oid in JOBS}


@pytest.fixture
def client():
    server.app.config["TESTING"] = True
    with server.app.test_client() as c:
        yield c


def _page(client):
    page = client.get("/").get_data(as_text=True)
    return json.loads(re.search(r'<script id="page-data" type="application/json">(.*?)</script>', page, re.S).group(1))


# --- The jobs and who applied ------------------------------------------------------------------

def test_five_jobs_each_matching_its_open_orders_row():
    jobs, rows = load_jobs(), {r["order_id"]: r for r in _rows("open_orders.csv")}
    assert list(jobs) == JOBS
    for oid, job in jobs.items():
        row = rows[oid]
        assert (job["title"], job["location"]) == (row["title"], row["location"])
        assert job["must_know"] == [s.strip() for s in row["must_know"].split(";")]
        assert len(job["must_know"]) == 6 and set(job["skill_notes"]) == {job["must_know"][-1]}


def test_every_resume_applied_to_exactly_one_job():
    jobs = load_jobs()
    applicants = [cid for j in jobs.values() for cid in j["applicants"]]
    assert sorted(applicants) == sorted(p.stem for p in (DATA_DIR / "resumes").glob("*.txt"))
    assert len(applicants) == len(set(applicants))
    assert {cid: job_of(cid) for cid in applicants} == {cid: oid for oid, j in jobs.items() for cid in j["applicants"]}


def test_each_job_searches_only_its_own_applicants(results):
    for oid, r in results.items():
        found = {e["candidate_id"] for g in GROUPS[oid] for e in r[g]}
        assert found == set(load_order(oid)["applicants"]), oid


@pytest.mark.parametrize("oid", JOBS)
def test_each_job_puts_each_applicant_in_the_teammates_group(results, oid):
    assert {g: [e["candidate_id"] for e in results[oid][g]] for g in GROUPS[oid]} == GROUPS[oid]


@pytest.mark.parametrize("oid", JOBS)
def test_status_says_ready_to_fill_only_with_a_proven_match(results, oid):
    n = len(results[oid]["proven"])
    assert results[oid]["status"] == f"Proven matches: {n} · {'ready to fill' if n else 'order at risk'}"


# --- The board ---------------------------------------------------------------------------------

def test_board_lists_the_five_jobs_with_their_proven_counts(results):
    opened = {r["order_id"]: r["opened"] for r in _rows("open_orders.csv")}
    board = jobs_board()
    assert [o["order_id"] for o in board] == JOBS
    for o in board:
        job = load_order(o["order_id"])
        assert (o["title"], o["location"], o["must_know"]) == (job["title"], job["location"], job["must_know"])
        assert o["opened"] == opened[o["order_id"]]
        assert o["proven"] == len(results[o["order_id"]]["proven"])
    assert [o["proven"] for o in board] == [1, 0, 0, 0, 0]


def test_page_data_carries_the_board_and_every_job(client, results):
    data = _page(client)
    assert data["orders"] == jobs_board() and data["first_job"] == "O-001"
    assert list(data["jobs"]) == JOBS
    for oid in JOBS:
        job = data["jobs"][oid]
        assert job["order"] == load_order(oid)
        assert [r["candidate_id"] for r in job["resumes"]] == load_order(oid)["applicants"]
        assert job["status"] == results[oid]["status"]
        assert job["scan"]["contractors"] == len(load_order(oid)["applicants"])


# --- Numbers recounted from the files ------------------------------------------------------------

# Requirement change (job types): a permanent job's value is its placement fee, not a bill rate.
@pytest.mark.parametrize("oid", [o for o in JOBS if TYPES[o] != "Permanent"])
def test_order_value_is_rate_times_hours_times_months(oid):
    job = load_order(oid)
    rate, months = float(job["rate"].strip("$/hr")), int(job["terms"].split()[0])
    assert order_value(job) == round(rate * 40 * 52 / 12 * months) == VALUES[oid]


@pytest.mark.parametrize("oid", [o for o in JOBS if TYPES[o] == "Permanent"])
def test_permanent_value_is_salary_times_the_fee_rate(oid):
    job = load_order(oid)
    assert PERM_FEE_RATE == 0.25 and "rate" not in job and "terms" not in job
    assert order_value(job) == round(job["salary"] * PERM_FEE_RATE) == VALUES[oid]


# --- Job types ---------------------------------------------------------------------------------

def test_every_job_has_a_type_and_each_type_appears():
    jobs = load_jobs()
    assert {oid: j["type"] for oid, j in jobs.items()} == TYPES
    assert all(j["type"] in JOB_TYPES for j in jobs.values())
    assert {j["type"] for j in jobs.values()} == set(JOB_TYPES)


def test_titles_are_the_role_without_contract():
    for oid, job in load_jobs().items():
        assert job["title"] == job["role"] and not job["title"].startswith("Contract"), oid
    assert load_order("O-001")["title"] == "Senior Accountant"


def test_board_and_page_carry_the_type_facts_line_and_bar_label(client):
    data = _page(client)
    assert {o["order_id"]: o["type"] for o in data["orders"]} == TYPES
    for oid in JOBS:
        job = data["jobs"][oid]
        assert job["facts"] == FACTS[oid] and job["order_value"] == VALUES[oid]
        assert job["finish_label"] == finish_label(load_order(oid))


def test_completion_bar_label_by_type():
    labels = {oid: finish_label(load_order(oid)) for oid in JOBS}
    assert labels == {"O-001": "Finishes the 6-month contract", "O-006": "Finishes the 3-month contract",
                      "O-009": "Stays past the first 6 months", "O-012": "Stays past the first 6 months",
                      "O-015": "Finishes the 3-month contract"}


def test_permanent_jobs_reuse_the_six_month_completion_model(results):
    assert PERM_MONTHS == 6
    for oid in ("O-009", "O-012"):
        [person] = results[oid]["one_skill_away"]
        assert person["completion_evidence"]["contract_months"] == load_completion_model(6)["contract_months"] == 6


@pytest.mark.parametrize("cid", sorted(RECORDS))
def test_record_summary_is_recounted_from_placements_csv(cid):
    rows = [r for r in _rows("placements.csv") if r["candidate_id"] == cid]
    rating = round(sum(float(r["client_rating"]) for r in rows) / len(rows), 1)
    exits = sum(int(r["months_worked"]) < int(r["contract_months"]) for r in rows)
    ext = sum(r["extended"] == "yes" for r in rows)
    rehire = sum(r["rehire_request"] == "yes" for r in rows)
    s = work_record(cid)["summary"]
    assert (s["avg_rating"], s["placements"], s["early_exits"], s["extensions"], s["rehire_requests"]) \
        == (rating, len(rows), exits, ext, rehire) == RECORDS[cid]


def test_placements_csv_has_his_42_new_rows():
    rows = _rows("placements.csv")
    assert len(rows) == 112
    new = [r for r in rows if r["candidate_id"] in RECORDS and r["candidate_id"] not in (DANIELLE, "C-1077")]
    assert len(new) == 42


@pytest.mark.parametrize("oid", JOBS)
def test_demand_and_june_trend_are_counted_from_open_orders_csv(results, oid):
    skill, now, june, away = DEMAND[oid]
    [person] = results[oid]["one_skill_away"]
    assert person["missing"] == [skill]
    rows = [r for r in _rows("open_orders.csv") if skill.casefold() in _skills(r["must_know"])]
    before = sum(r["opened"] <= "2026-06-01" for r in rows)
    assert AS_OF == "2026-12-01"
    assert (len(rows), before) == (now, june)
    assert person["demand"]["open_orders"] == person["trend"]["open_now"] == now
    assert person["trend"]["open_six_months_ago"] == june


@pytest.mark.parametrize("oid", JOBS)
def test_one_course_away_is_counted_from_bench_csv(results, oid):
    skill, _, _, away = DEMAND[oid]
    others = {s.casefold() for s in load_order(oid)["must_know"]} - {skill.casefold()}
    k = sum(float(r["avg_rating"]) >= 4.0 and int(r["early_exits"]) == 0 and others <= _skills(r["skills"])
            and skill.casefold() not in _skills(r["skills"]) for r in _rows("bench.csv"))
    [person] = results[oid]["one_skill_away"]
    assert person["demand"]["one_course_away"] == k == away


@pytest.mark.parametrize("oid", JOBS)
def test_the_one_skill_away_person_is_on_the_bench_with_their_own_record(results, oid):
    """They count in "one course away" until certified, so the closing card shows one fewer."""
    [person] = results[oid]["one_skill_away"]
    [row] = [r for r in _rows("bench.csv") if r["contractor_id"] == person["candidate_id"]]
    s = person["summary"]
    assert (float(row["avg_rating"]), int(row["early_exits"])) == (s["avg_rating"], s["early_exits"])
    [cand] = [c for c in load_candidates() if c["candidate_id"] == person["candidate_id"]]
    assert {canonical_skill(x).casefold() for x in row["skills"].split(";")} == {x.casefold() for x in cand["skills"]}


@pytest.mark.parametrize("oid", JOBS)
def test_course_name_and_price_come_from_courses_csv(results, oid):
    [person] = results[oid]["one_skill_away"]
    [row] = [r for r in _rows("courses.csv") if r["skill"] == person["missing"][0] and not r["order_id"]]
    assert person["course"] == {"skill": row["skill"], "course": row["course"], "weeks": int(row["weeks"]),
                                "cost_usd": int(row["cost_usd"]), "week_topics": row["week_topics"]}
    assert person["course"]["weeks"] == 2


def test_not_proven_reasons_are_the_record_bar_lines(results):
    for oid in JOBS:
        [e] = results[oid]["not_proven"]
        rating, _, exits, _, _ = RECORDS[e["candidate_id"]]
        assert e["reason"] == f"Rated {rating:g}/5 · {exits} early exit{'s' if exits != 1 else ''} (needs 4.0+ and none)"


@pytest.mark.parametrize("cid", sorted(YEARS))
def test_years_of_experience_come_from_the_resume_dates(cid):
    [cand] = [c for c in load_candidates() if c["candidate_id"] == cid]
    assert cand["years_experience"] == YEARS[cid]


@pytest.mark.parametrize("cid", sorted(set(RECORDS) - {"C-1077"}))
def test_resume_robert_half_jobs_agree_with_placement_rows(cid):
    """Each 'via Robert Half' job is one placement row: same client and start year, and the end
    year fits months_worked. (Jessica's older résumé lists no 'via Robert Half' jobs.)"""
    jobs = parse_resume((DATA_DIR / "resumes" / f"{cid}.txt").read_text(encoding="utf-8"))["jobs"]
    rh = sorted((j["company"], j["start_year"], j["end_year"]) for j in jobs if j["via_robert_half"])
    rows = sorted((r["client"], r["start_year"], r["months_worked"]) for r in placement_rows(cid))
    assert [(c, s) for c, s, _ in rh] == [(c, s) for c, s, _ in rows]
    for (_, start, end), (_, _, months) in zip(rh, rows):
        assert start + (months - 1) // 12 <= end <= start + math.ceil(months / 12)


@pytest.mark.parametrize("oid", JOBS)
def test_each_resume_card_has_the_jobs_six_skills_counted(oid, results):
    job = load_order(oid)
    have = {e["candidate_id"]: e["has"] for g in GROUPS[oid] for e in results[oid][g]}
    for cid in job["applicants"]:
        [cand] = [c for c in load_candidates() if c["candidate_id"] == cid]
        assert sum(canonical_skill(s).casefold() in {x.casefold() for x in cand["skills"]} for s in job["must_know"]) == have[cid]


def test_people_two_skills_short_get_no_work_sample(results):
    """Our rule: only someone exactly one skill short takes the work sample."""
    for oid in ("O-012", "O-015"):
        [e] = results[oid]["new_to_rh"]
        assert len(e["missing"]) == 2 and e["path"] is None


# --- Contract length, pronouns, prep course, extraction cache ------------------------------------

def test_three_month_jobs_use_the_three_month_model_and_rows(results):
    for oid in ("O-006", "O-015"):
        [person] = results[oid]["one_skill_away"]
        assert person["completion_evidence"]["contract_months"] == 3
    model = load_completion_model(3)
    refit = train_completion.fit(train_completion.load_rows(months=3), 3)
    assert model["contract_months"] == 3 and refit["training_rows"] == model["training_rows"]
    assert sum(int(r["contract_months"]) == 3 for r in _rows("placement_history.csv")) == model["training_rows"]
    for key in ("coef", "mean", "std"):
        assert refit[key] == pytest.approx(model[key], abs=1e-4)
    assert refit["intercept"] == pytest.approx(model["intercept"], abs=1e-4)


def test_pronouns_are_for_display_only():
    pronouns = load_pronouns()
    assert set(pronouns) == {p.stem for p in (DATA_DIR / "resumes").glob("*.txt")}
    assert set(pronouns.values()) <= {"she", "he", "they"}
    for model in (load_model(), load_completion_model(6), load_completion_model(3)):
        assert not any("pron" in f or "gender" in f for f in model["features"])
    assert "pron" not in json.dumps(find())


def test_rachels_prep_course_comes_from_courses_csv_and_never_closes_a_gap():
    [row] = [r for r in _rows("courses.csv") if r["order_id"] == "O-001"]
    assert prep_course("O-001") == {"skill": row["skill"], "course": row["course"], "days": int(row["days"]),
                                    "cost_usd": int(row["cost_usd"]), "topics": row["week_topics"]}
    assert prep_course("O-001")["days"] == 1 and prep_course("O-006") is None
    sap = load_courses()
    assert find()["one_skill_away"][0]["course"]["course"] != row["course"]
    assert len(sap[sap["skill"] == "SAP"]) == 2  # the general 4-week course and the job's 1-day prep


def test_page_carries_rachels_prep_course_only_on_o_001(client):
    jobs = _page(client)["jobs"]
    assert jobs["O-001"]["prep"] == prep_course("O-001")
    assert all(jobs[oid]["prep"] is None for oid in JOBS[1:])


def test_every_cached_extraction_matches_its_current_resume():
    for path in sorted((DATA_DIR / "resumes").glob("*.txt")):
        resume = path.read_text(encoding="utf-8")
        cached = load_cached(f"extract/{path.stem}.json")
        assert cached["source"] == "llm"
        assert cached["input_sha256"] == hashlib.sha256(resume.encode()).hexdigest(), path.stem
        validate_extraction({"skills": cached["skills"]}, resume)


# --- Certify -----------------------------------------------------------------------------------

def test_certifying_danielle_leaves_o_001_open_because_rachel_fills_it(client):
    body = client.post(f"/certify/{DANIELLE}", json={"course_completed": True}).get_json()
    assert body["certified"] is True and body["order_status"] == "Open"
    assert body["qualifies_for"] == DEMAND["O-001"][1]


def test_rachels_looks_forward_line_is_recounted_from_placement_history(results):
    [rachel] = results["O-001"]["proven"]
    ce = rachel["completion_evidence"]
    rows = [r for r in _rows("placement_history.csv")
            if int(r["contract_months"]) == 6 and float(r["avg_rating_before"]) >= ce["min_rating"]]
    assert ce["min_rating"] == 4.5
    assert (ce["finished"], ce["total"]) == (sum(int(r["finished"]) for r in rows), len(rows)) == (43, 48)


def test_page_entries_carry_the_pronoun_from_candidates_csv(client):
    pronouns = load_pronouns()
    for oid, job in _page(client)["jobs"].items():
        for g in ("proven", "one_skill_away", "not_proven", "new_to_rh"):
            for e in job[g]:
                assert e["pron"] == pronouns[e["candidate_id"]], (oid, e["candidate_id"])
