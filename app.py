"""One Skill Away demo server. Stateless: it stores nothing between requests.

GET  /                      the page (a reload always starts from the beginning)
GET  /order                 the order, proven matches (none) and its status
GET  /one-skill-away        one skill away, not proven, new to Robert Half
GET  /candidate/<id>        record rows, extracted skills with supporting lines, résumé text
GET  /worksample/<id>       the cached task for the candidate's missing skill (no answer key)
GET  /grade/<id>            the cached grade of the candidate's saved answer (one skill away only)
GET  /first-record/<id>     someone new to Robert Half: their graded sample, two weeks after it was
                            sent, and the first record entry it makes if it passed (not stored)
GET  /retest/<id>           the cached retest on the missed item and its grade
POST /certify/<id>          {course_completed} -> badge, or the reason it refused

The site only replays data/cache: no LLM calls, no API key, no visitor answers.
"""

import json
from datetime import date, timedelta

from flask import Flask, abort, jsonify, render_template, request

from grading import CACHE_DIR, load_cached
from matching import (certify_rule, find, first_record_entry, load_candidates, load_order, open_orders_board,
                      order_value, resume_card)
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


def _entry(candidate_id: str) -> dict:
    """The candidate's entry from find(), whichever group it is in."""
    result = find()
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


def _page_data() -> dict:
    result = find()
    order = load_order()
    # "Demo: skip ahead two weeks" lands here, so the badge is dated then.
    skip_ahead_to = (date.today() + SKIP_AHEAD).isoformat()
    candidates = load_candidates()
    # What each résumé alone says (the résumé tab), and what the analysis counts: the résumés
    # matching searches, the placement rows it checks, the skill moves the readiness model learned from,
    # and the past contracts the completion model learned from.
    resumes = [resume_card(c, order["must_know"]) for c in candidates]
    scan = {"contractors": len(candidates), "placement_records": len(load_placements()),
            "skill_moves": load_model()["training_rows"],
            "past_contracts": load_completion_model()["training_rows"]}
    # The first screen: every open order and how many proven matches each has.
    return {"orders": open_orders_board(order, candidates), "order": order, "order_value": order_value(order),
            "skip_ahead_to": skip_ahead_to,
            "resumes": resumes, "scan": scan, "status": result["status"], **result}


@app.get("/")
def index():
    data_json = json.dumps(_page_data(), ensure_ascii=False).replace("</", "<\\/")
    return render_template("index.html", data_json=data_json)


@app.get("/order")
def order():
    result = find()
    order = load_order()
    return jsonify(order=order, order_value=order_value(order), proven=result["proven"], status=result["status"])


@app.get("/one-skill-away")
def one_skill_away():
    result = find()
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
    task = _cached("worksample.json")
    if entry["missing"] != [task["skill"]]:
        abort(404)
    return jsonify(candidate_id=candidate_id, **_task(task))


@app.get("/grade/<candidate_id>")
def grade(candidate_id: str):
    if _entry(candidate_id)["group"] == "new_to_rh":
        abort(404)  # replay of the one-skill-away flow only; see /first-record
    key = _cached("worksample.json")["answer_key"]
    return jsonify(candidate_id=candidate_id, **_graded(_cached(f"grade_{candidate_id}.json"), key))


@app.get("/first-record/<candidate_id>")
def first_record(candidate_id: str):
    if _entry(candidate_id)["group"] != "new_to_rh":
        abort(404)
    task = _cached("worksample.json")
    data = _cached(f"grade_{candidate_id}.json")
    entry = first_record_entry(candidate_id, task["skill"], data["result"]["score"])
    return jsonify(candidate_id=candidate_id, **_graded(data, task["answer_key"]), first_record=entry)


@app.get("/retest/<candidate_id>")
def retest(candidate_id: str):
    _candidate(candidate_id)
    task = _cached("retest.json")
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
    return jsonify(candidate_id=candidate_id, certified=True, badge=BADGE, reason=reason,
                   order_status="Filled")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
