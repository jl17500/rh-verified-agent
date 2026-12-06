"""The cached work samples, grades and retests for the four jobs after O-001. Each job's
one-skill-away person misses one error kind, retests on that kind and passes; certifying them
fills the job, since none of these jobs has a proven match. No network."""
import json

import pytest

import app as server
from grading import (InvalidOutput, load_cached, score, task_file, validate_judgements,
                     validate_retest_new_case, validate_worksample)
from scripts import make_cache
from skills import DATA_DIR

# job: (skill, one-skill-away person, the kind they miss, new person who takes the sample, the kind they miss)
JOBS = {
    "O-006": ("AI bank-feed matching", "C-2061", "duplicate match", "C-2104", "vendor mismatch"),
    "O-009": ("AI-assisted intercompany matching", "C-2142", "amount mismatch", "C-2190", "currency mismatch"),
    "O-012": ("AI cash application review", "C-2211", "customer mismatch", None, None),
    "O-015": ("AI invoice capture review", "C-2302", "currency mismatch", None, None),
}
TWO_SHORT = ["C-2245", "C-2333"]  # Nadia, Sofia: two skills short, so no work sample
SKILLS = [v[0] for v in JOBS.values()]
TAKERS = [(v[0], v[1], v[2]) for v in JOBS.values()] + [(v[0], v[3], v[4]) for v in JOBS.values() if v[3]]


@pytest.fixture
def client():
    server.app.config["TESTING"] = True
    with server.app.test_client() as c:
        yield c


def _task(kind, skill):
    return load_cached(task_file(kind, skill))


def _answer(name):
    return (DATA_DIR / "answers" / name).read_text(encoding="utf-8").strip()


# --- Each cache matches its current inputs ------------------------------------------------------

@pytest.mark.parametrize("skill", SKILLS)
def test_work_sample_matches_its_prompt_and_plants_the_four_kinds(skill):
    ws = _task("worksample", skill)
    prompt = make_cache.task_prompt(*make_cache.worksample_spec(skill), skill)
    assert ws["skill"] == skill
    assert ws["input_sha256"] == make_cache.input_sha256(prompt), f"{skill} work sample is stale"
    validate_worksample(ws, 4, (8, 8), {1, 2}, kinds=make_cache.SKILL_SPECS[skill]["kinds"])


@pytest.mark.parametrize("skill", SKILLS)
def test_retest_matches_its_prompt_and_is_a_new_case_of_the_missed_kind(skill):
    rt, ws = _task("retest", skill), _task("worksample", skill)
    kind = rt["retest_kind"]
    prompt = make_cache.task_prompt(*make_cache.retest_spec(skill, kind), skill)
    assert rt["input_sha256"] == make_cache.input_sha256(prompt), f"{skill} retest is stale"
    validate_worksample(rt, 1, (4, 4), {1, 2}, kinds={kind: make_cache.SKILL_SPECS[skill]["kinds"][kind]})
    validate_retest_new_case(rt, ws, kind)


@pytest.mark.parametrize("skill, cid, missed", TAKERS)
def test_grade_matches_its_answer_and_the_score_is_recounted(skill, cid, missed):
    ws, grade = _task("worksample", skill), load_cached(f"grade_{cid}.json")
    text = make_cache.answer_text(f"{cid}_worksample.txt")
    assert grade["answer"] == text == _answer(f"{cid}_worksample.txt")
    assert grade["input_sha256"] == make_cache.input_sha256(text), f"grade_{cid}.json is stale"
    judged = validate_judgements({"items": grade["judgements"]}, ws["answer_key"])
    assert score(judged, ws["answer_key"], text, ws["rows"]) == grade["result"]
    assert (grade["result"]["score"], grade["result"]["out_of"]) == (3, 4)
    [m] = grade["result"]["missed"]
    assert m["kind"] == missed and m["unverified"] is False


@pytest.mark.parametrize("skill, cid, missed", TAKERS[:4])
def test_retest_targets_the_missed_kind_and_the_pass_is_recounted(skill, cid, missed):
    rt, grade = _task("retest", skill), load_cached(f"retest_grade_{cid}.json")
    [m] = load_cached(f"grade_{cid}.json")["result"]["missed"]
    assert rt["retest_kind"] == m["kind"] == missed and rt["retests"] == m["id"]
    text = make_cache.answer_text(f"{cid}_retest.txt")
    assert grade["answer"] == text and grade["input_sha256"] == make_cache.input_sha256(text)
    judged = validate_judgements({"items": grade["judgements"]}, rt["answer_key"])
    assert score(judged, rt["answer_key"], text, rt["rows"]) == grade["result"]
    assert grade["passed"] is True and grade["result"]["score"] == 1


def test_the_new_person_misses_a_different_kind_from_the_one_skill_away_person():
    for skill, away, away_miss, new, new_miss in JOBS.values():
        if new:
            assert new_miss != away_miss


# --- The endpoints, per job -------------------------------------------------------------------

@pytest.mark.parametrize("oid", list(JOBS))
def test_each_job_replays_test_grade_and_retest(client, oid):
    skill, cid, missed, _, _ = JOBS[oid]
    ws = client.get(f"/worksample/{cid}").get_json()
    assert len(ws["rows"]) == 8 and "answer_key" not in ws
    graded = client.get(f"/grade/{cid}").get_json()
    marks = sorted(m["status"] for m in graded["marks"])
    assert marks == ["found", "found", "found", "missed"]
    [m] = [m for m in graded["marks"] if m["status"] == "missed"]
    assert m["kind"] == missed
    rt = client.get(f"/retest/{cid}").get_json()
    assert rt["passed"] is True and len(rt["task"]["rows"]) == 4 and "answer_key" not in rt["task"]


@pytest.mark.parametrize("oid", list(JOBS))
def test_certifying_fills_a_job_with_no_proven_match(client, oid):
    skill, cid, _, _, _ = JOBS[oid]
    assert client.post(f"/certify/{cid}", json={}).status_code == 409  # course not done
    body = client.post(f"/certify/{cid}", json={"course_completed": True}).get_json()
    assert body["certified"] is True and body["order_status"] == "Filled" and body["skill"] == skill


@pytest.mark.parametrize("oid", ["O-006", "O-009"])
def test_a_new_person_one_skill_short_gets_a_first_record(client, oid):
    _, _, _, cid, missed = JOBS[oid]
    body = client.get(f"/first-record/{cid}").get_json()
    assert body["result"]["score"] == 3 and body["first_record"]
    assert [m["kind"] for m in body["result"]["missed"]] == [missed]
    assert client.get(f"/grade/{cid}").status_code == 404  # the first record is their only grade


@pytest.mark.parametrize("cid", TWO_SHORT)
def test_two_skills_short_get_no_work_sample_or_first_record(client, cid):
    assert client.get(f"/worksample/{cid}").status_code == 404
    assert client.get(f"/first-record/{cid}").status_code == 404
    assert not (DATA_DIR / "cache" / f"grade_{cid}.json").exists()


# --- The checks that kept unreadable tasks out ----------------------------------------------------

def _copy(task):
    return json.loads(json.dumps(task))


def _row(task, kind):
    [k] = [k for k in task["answer_key"] if k["kind"] == kind]
    return k, next(r for r in task["rows"] if r["line"] == k["line"])


def test_a_party_error_the_table_does_not_show_is_rejected():
    ws = _copy(_task("worksample", "AI cash application review"))
    k, row = _row(ws, "customer mismatch")
    row["matched_to"] = "INV-2204"  # no customer named: the error cannot be seen
    k["evidence_terms"] = [row["gl_entry"]]
    with pytest.raises(InvalidOutput, match="names no other party"):
        validate_worksample(ws, 4, (8, 8), {1, 2}, kinds=make_cache.SKILL_SPECS["AI cash application review"]["kinds"])


def test_a_correct_row_matched_to_another_party_is_rejected():
    ws = _copy(_task("worksample", "AI bank-feed matching"))
    [ok] = [r for r in ws["rows"] if r["line"] == 8]
    ok["matched_to"] = "INV-1108-BAYVIEW"  # a Harlow payment on a Bayview item, but not keyed
    with pytest.raises(InvalidOutput, match="names a party its description does not"):
        validate_worksample(ws, 4, (8, 8), {1, 2}, kinds=make_cache.SKILL_SPECS["AI bank-feed matching"]["kinds"])


def test_an_evidence_term_on_other_rows_is_rejected():
    ws = _copy(_task("worksample", "AI invoice capture review"))
    k, _ = _row(ws, "amount mismatch")
    k["evidence_terms"] = ["USD"]  # on every row: a quote about any row would count
    with pytest.raises(InvalidOutput, match="also on line"):
        validate_worksample(ws, 4, (8, 8), {1, 2}, kinds=make_cache.SKILL_SPECS["AI invoice capture review"]["kinds"])


def test_a_reference_matched_on_three_rows_is_rejected():
    skill = "AI cash application review"
    rt = _copy(_task("retest", skill))
    kind = rt["retest_kind"]
    rows = rt["rows"]
    rows[0]["matched_to"] = rows[1]["matched_to"] = rows[3]["matched_to"]
    rows[0]["description"] = rows[1]["description"] = rows[3]["description"]
    with pytest.raises(InvalidOutput, match="is matched on lines"):
        validate_worksample(rt, 1, (4, 4), {1, 2}, kinds={kind: make_cache.SKILL_SPECS[skill]["kinds"][kind]})


def test_a_retest_that_repeats_the_work_sample_row_is_rejected():
    skill = "AI invoice capture review"
    rt, ws = _copy(_task("retest", skill)), _task("worksample", skill)
    kind = rt["retest_kind"]
    _, new = _row(rt, kind)
    _, old = _row(ws, kind)
    new.update({c: old[c] for c in ("description", "gl_amount", "gl_currency", "matched_amount", "matched_currency")})
    with pytest.raises(InvalidOutput):
        validate_retest_new_case(rt, ws, kind)
