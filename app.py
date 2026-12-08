"""One Skill Away demo server. Stateless: it stores nothing between requests.

GET  /                      the page (a reload always starts from the beginning)
GET  /order?job=O-001       a job (default O-001), its proven matches and its status
GET  /one-skill-away?job=   one skill away, not proven, new to Robert Half, for that job
GET  /candidate/<id>        record rows, extracted skills with supporting lines, résumé text
GET  /worksample/<id>       the cached task for the candidate's missing skill (no answer key)
GET  /grade/<id>            the cached grade of the candidate's saved answer (one skill away only)
GET  /first-record/<id>     someone new to Robert Half: their graded sample, two weeks after it was
                            sent, and the first record entry it makes if it passed (not stored)
GET  /retest/<id>           the cached retest on the missed item and its grade
POST /certify/<id>          {course_completed} -> badge, or the reason it refused. The job is
                            filled only if it has no proven match; either way, how many open
                            jobs the certified skill now qualifies them for.

Each candidate applied to one job (data/jobs.json); every endpoint about a candidate works on
that job.

The site only replays data/cache: no LLM calls, no API key, no visitor answers.
"""

import json
from datetime import date, timedelta

from flask import Flask, abort, jsonify, render_template, request

from grading import CACHE_DIR, load_cached, task_file
from matching import (DEMO_JOB, certify_rule, contract_months, demand, find, finish_label, first_record_entry, job_of,
                      jobs_board, load_candidates, load_jobs, load_order, load_pronouns, order_facts, order_value,
                      prep_course, resume_card)
from predict import load_completion_model, load_model
from record import load_placements, work_record

BADGE = "Robert Half Certified"
SKIP_AHEAD = timedelta(days=14)  # "Demo: skip ahead two weeks": the badge is dated then
TASK_FIELDS = ("skill", "title", "instructions", "columns", "rows")

app = Flask(__name__, static_folder="public/static", static_url_path="/static")


def _candidate(candidate_id: str) -> dict:
    for c in load_candidates():
        if c["candidate_id"] == candidate_id:
            return c
    abort(404)


def _job(candidate_id: str) -> dict:
    """The job this candidate applied to."""
    order_id = job_of(candidate_id)
    if order_id is None:
        abort(404)
    return load_order(order_id)


def _order_arg() -> dict:
    order_id = request.args.get("job", DEMO_JOB)
    if order_id not in load_jobs():
        abort(404)
    return load_order(order_id)


def _entry(candidate_id: str) -> dict:
    """The candidate's entry from find() on their own job, whichever group it is in."""
    result = find(order=_job(candidate_id))
    for group in ("proven", "one_skill_away", "not_proven", "new_to_rh"):
        for e in result[group]:
            if e["candidate_id"] == candidate_id:
                return {**e, "group": group}
    abort(404)


def _cached(name: str) -> dict:
    if not (CACHE_DIR / name).exists():
        abort(404)
    return load_cached(name)


def _task(data: dict) -> dict:
    return {k: data[k] for k in TASK_FIELDS}


def _graded(data: dict, key: list[dict]) -> dict:
    """Grade plus the line to mark for each answer-key item: a found item on the line her answer
    named (either side of a duplicate), a missed one on the keyed line."""
    lines = {k["id"]: k["line"] for k in key}
    return {"answer": data["answer"], "result": data["result"],
            "marks": [{"line": f["line"], "status": "found", "kind": f["kind"], "week": f["week"]}
                      for f in data["result"]["found"]]
                     + [{"line": lines[m["id"]], "status": "missed", "kind": m["kind"], "week": m["week"]}
                        for m in data["result"]["missed"]]}


def _job_data(order: dict, result: dict, candidates: list[dict], n_placements: int, pronouns: dict) -> dict:
    """One job's part of the page: its applicants' résumé cards, what the analysis counts (the
    résumés it searches, the placement rows it checks, the skill moves the readiness model learned
    from, the past contracts of this length the completion model learned from), and find()'s groups.
    Each entry carries the candidate's pronoun for sentences; it is never a model input."""
    applicants = [c for c in candidates if c["candidate_id"] in order["applicants"]]
    scan = {"contractors": len(applicants), "placement_records": n_placements,
            "skill_moves": load_model()["training_rows"],
            "past_contracts": load_completion_model(contract_months(order))["training_rows"]}
    groups = {g: [{**e, "pron": pronouns.get(e["candidate_id"], "they")} for e in result[g]]
              for g in ("proven", "one_skill_away", "not_proven", "new_to_rh")}
    return {"order": order, "order_value": order_value(order),
            "facts": order_facts(order), "finish_label": finish_label(order),
            "resumes": [resume_card(c, order["must_know"]) for c in applicants],
            "scan": scan, "status": result["status"], "prep": prep_course(order["order_id"]), **groups}


def _page_data() -> dict:
    jobs, candidates = load_jobs(), load_candidates()
    results = {oid: find(order=job, candidates=candidates) for oid, job in jobs.items()}
    n_placements, pronouns = len(load_placements()), load_pronouns()
    # "Demo: skip ahead two weeks" lands here, so the badge is dated then.
    skip_ahead_to = (date.today() + SKIP_AHEAD).isoformat()
    # The first screen: every job and how many proven matches each has.
    return {"orders": jobs_board(jobs, results), "skip_ahead_to": skip_ahead_to, "first_job": DEMO_JOB,
            "jobs": {oid: _job_data(job, results[oid], candidates, n_placements, pronouns)
                     for oid, job in jobs.items()}}


@app.get("/")
def index():
    data_json = json.dumps(_page_data(), ensure_ascii=False).replace("</", "<\\/")
    return render_template("index.html", data_json=data_json)


@app.get("/order")
def order():
    order = _order_arg()
    result = find(order=order)
    return jsonify(order=order, order_value=order_value(order), proven=result["proven"], status=result["status"])


@app.get("/one-skill-away")
def one_skill_away():
    result = find(order=_order_arg())
    return jsonify({k: result[k] for k in ("one_skill_away", "not_proven", "new_to_rh", "status")})


@app.get("/candidate/<candidate_id>")
def candidate(candidate_id: str):
    c = _candidate(candidate_id)
    record = work_record(candidate_id)
    return jsonify(candidate_id=candidate_id, name=c["name"], title=c["title"],
                   years_experience=c["years_experience"], resume=c["resume"],
                   skills=c["extracted"], work_record=record, certified=False)


@app.get("/worksample/<candidate_id>")
def worksample(candidate_id: str):
    entry = _entry(candidate_id)
    if len(entry["missing"]) != 1:
        abort(404)
    task = _cached(task_file("worksample", entry["missing"][0]))
    if entry["missing"] != [task["skill"]]:
        abort(404)
    return jsonify(candidate_id=candidate_id, **_task(task))


@app.get("/grade/<candidate_id>")
def grade(candidate_id: str):
    entry = _entry(candidate_id)
    if entry["group"] == "new_to_rh" or len(entry["missing"]) != 1:
        abort(404)  # replay of the one-skill-away flow only; see /first-record
    key = _cached(task_file("worksample", entry["missing"][0]))["answer_key"]
    return jsonify(candidate_id=candidate_id, **_graded(_cached(f"grade_{candidate_id}.json"), key))


@app.get("/first-record/<candidate_id>")
def first_record(candidate_id: str):
    entry = _entry(candidate_id)
    if entry["group"] != "new_to_rh" or entry.get("path") != "work_sample":
        abort(404)
    task = _cached(task_file("worksample", entry["missing"][0]))
    data = _cached(f"grade_{candidate_id}.json")
    entry = first_record_entry(candidate_id, task["skill"], data["result"]["score"])
    return jsonify(candidate_id=candidate_id, **_graded(data, task["answer_key"]), first_record=entry)


@app.get("/retest/<candidate_id>")
def retest(candidate_id: str):
    entry = _entry(candidate_id)
    if len(entry["missing"]) != 1:
        abort(404)
    task = _cached(task_file("retest", entry["missing"][0]))
    graded = _cached(f"retest_grade_{candidate_id}.json")
    return jsonify(candidate_id=candidate_id, task=_task(task), passed=graded["passed"],
                   **_graded(graded, task["answer_key"]))


@app.post("/certify/<candidate_id>")
def certify(candidate_id: str):
    """Rechecks everything on every request: record bar, cached score, course, cached retest."""
    _candidate(candidate_id)
    body = request.get_json(silent=True) or {}
    record = work_record(candidate_id)
    grade_file = CACHE_DIR / f"grade_{candidate_id}.json"
    retest_file = CACHE_DIR / f"retest_grade_{candidate_id}.json"
    score = load_cached(grade_file.name)["result"]["score"] if grade_file.exists() else None
    retest_passed = retest_file.exists() and load_cached(retest_file.name)["passed"] is True
    ok, reason = certify_rule(record["summary"] if record else None, score,
                              body.get("course_completed") is True, retest_passed)
    if not ok:
        return jsonify(candidate_id=candidate_id, certified=False, reason=reason), 409
    # Certifying fills the job only when nobody proven is already there to submit.
    order = _job(candidate_id)
    result = find(order=order)
    skill = _entry(candidate_id)["missing"][0]  # passed the checks: one skill away
    return jsonify(candidate_id=candidate_id, certified=True, badge=BADGE, reason=reason,
                   order_status="Open" if result["proven"] else "Filled",
                   qualifies_for=demand(skill, order)["open_orders"], skill=skill)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
