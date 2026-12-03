"""Robert Half Work Record demo server.

GET  /                     the one-page UI
GET  /rank?record=0|1      ranking by résumé (0) or by work record (1), plus the new_to_rh group
GET  /candidate/<id>       work record, evidence rows and claims vs. record (or the estimate)
POST /certify/<id>         certify a candidate whose work record supports their résumé

All logic is plain Python on the synthetic data in data/. No LLM calls.
"""

import json

from flask import Flask, abort, jsonify, render_template, request

from predict import estimate, years_experience
from ranking import current_title, job_order, load_candidates, rank_by_resume, rank_with_record
from record import certify_check, claims_vs_record, load_placements, work_record
from skills import DATA_DIR

BADGE = "Robert Half Certified"
CERTIFIED: set[str] = set()  # in memory: resets when the server restarts

app = Flask(__name__, static_folder="public/static", static_url_path="/static")


def _claims(candidate_id: str) -> dict:
    for claims in load_candidates():
        if claims["candidate_id"] == candidate_id:
            return claims
    abort(404)


def _resume(candidate_id: str) -> str:
    path = DATA_DIR / "resumes" / f"{candidate_id}.txt"
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _location(resume: str) -> str:
    lines = resume.splitlines()
    return lines[1].split("|")[0].strip() if len(lines) > 1 else ""


@app.get("/")
def index():
    candidates = [{"candidate_id": c["candidate_id"], "name": c["name"], "title": current_title(c)}
                  for c in load_candidates()]
    data = {"job": job_order(), "candidates": candidates}
    data_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return render_template("index.html", data_json=data_json)


@app.get("/rank")
def rank():
    with_record = request.args.get("record", "0") == "1"
    result = rank_with_record() if with_record else rank_by_resume()
    for entry in result["ranked"]:
        entry["certified"] = entry["candidate_id"] in CERTIFIED
    return jsonify(result)


@app.get("/candidate/<candidate_id>")
def candidate(candidate_id: str):
    claims = _claims(candidate_id)
    placements = load_placements()
    resume = _resume(candidate_id)
    record = work_record(candidate_id, placements)
    certifiable, certify_reason = certify_check(claims, placements)
    return jsonify(
        candidate_id=candidate_id, name=claims["name"], title=current_title(claims),
        years_experience=years_experience(claims), location=_location(resume), resume=resume,
        work_record=record,
        claims_vs_record=claims_vs_record(claims, record["rows"]) if record else [],
        estimate=None if record else estimate(claims, placements),
        certifiable=certifiable, certify_reason=certify_reason,
        certified=candidate_id in CERTIFIED,
    )


@app.post("/certify/<candidate_id>")
def certify(candidate_id: str):
    claims = _claims(candidate_id)
    ok, reason = certify_check(claims)
    if not ok:
        return jsonify(candidate_id=candidate_id, certified=False, reason=reason), 409
    CERTIFIED.add(candidate_id)
    return jsonify(candidate_id=candidate_id, certified=True, badge=BADGE, reason=reason)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
