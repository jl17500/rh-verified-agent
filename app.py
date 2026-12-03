"""Verified Agent demo server.

GET  /                    the one-page UI
POST /verify/<candidate>  runs the real checks and retention prediction, returns JSON

Runs on the hand-written claim JSON in data/claims (no LLM yet).
"""

import json

from flask import Flask, abort, jsonify, render_template

from checks import DATA_DIR, FLAG, NO_RECORD, PASS, WARN, verify
from predict import predict, years_experience

CANDIDATES = {"a": "candidate_a", "b": "candidate_b", "c": "candidate_c"}
DEFAULT_CANDIDATE = "c"

app = Flask(__name__, static_folder="public/static", static_url_path="/static")


# --- Loading ------------------------------------------------------------------

def load_claims(key: str) -> dict:
    return json.loads((DATA_DIR / "claims" / f"{key}.json").read_text(encoding="utf-8"))


def load_resume(key: str) -> str:
    return (DATA_DIR / "resumes" / f"{CANDIDATES[key]}.txt").read_text(encoding="utf-8")


def job_order() -> dict:
    # "Contract Senior Accountant, 3 months, NYC hybrid, must know SAP and month-end close, $55/hr."
    text = (DATA_DIR / "job_order.txt").read_text(encoding="utf-8").strip().rstrip(".")
    title, *details = [p.strip() for p in text.split(",")]
    must = next((d for d in details if d.lower().startswith("must know")), None)
    terms = [d for d in details if d is not must]
    return {"title": title, "terms": terms, "must": must[0].upper() + must[1:] if must else None}


def location(resume: str) -> str:
    lines = resume.splitlines()
    return lines[1].split("|")[0].strip() if len(lines) > 1 else ""


def current_title(claims: dict) -> str:
    jobs = claims.get("jobs", [])
    job = next((j for j in jobs if j.get("is_current")), jobs[0] if jobs else {})
    return job.get("title", "")


def span(job: dict) -> str:
    start = job.get("start_year") or "?"
    end = "present" if job.get("is_current") else (job.get("end_year") or "?")
    return f"{start}–{end}"


# --- Turning verdicts into a timeline ---------------------------------------------

def _fact(source: str) -> tuple[str, str, int]:
    """'company_facts: Acme Corp, SAP, 2024' -> ('Acme Corp', 'SAP', 2024)."""
    company, software, year = source.split(": ", 1)[1].rsplit(", ", 2)
    return company, software, int(year)


def _node_status(statuses: list[str]) -> str:
    if FLAG in statuses:
        return FLAG
    if PASS in statuses:
        return PASS
    return WARN if statuses else "none"


def build_timeline(claims: dict, verdicts: list[dict] | None = None) -> list[dict]:
    """One node per job, then one per license. Without verdicts, nodes are 'pending'.

    check_skills emits one verdict per skill, job by job, and check_certs one per license,
    so verdicts are consumed in that same order.
    """
    it = iter(verdicts) if verdicts is not None else None
    nodes = []

    for job in claims.get("jobs", []):
        node = {"kind": "job", "title": job.get("company", ""), "role": job.get("title", ""),
                "span": span(job), "skills": job.get("skills_used", []), "lines": [],
                "no_record": [], "status": "pending"}
        if it is not None:
            statuses = []
            for skill in node["skills"]:
                v = next(it)
                statuses.append(v["status"])
                if v["status"] == WARN:
                    node["no_record"].append(skill)
                    continue
                company, software, year = _fact(v["source"])
                if v["status"] == FLAG:
                    node["lines"].append({
                        "status": FLAG, "text": f"{skill} used in this role",
                        "record": f"{company} adopted {software} in {year} · source: company records"})
                else:
                    note = (f"in use since {year}" if year <= job["start_year"]
                            else f"adopted {year}, during this role")
                    node["lines"].append({"status": PASS, "text": f"{skill} · {note}"})
            node["status"] = _node_status(statuses)
        nodes.append(node)

    for cert in claims.get("certifications", []):
        ctype, number, state = cert.get("type", ""), cert.get("number") or "—", cert.get("state") or ""
        node = {"kind": "license", "title": f"{ctype} license", "role": f"No. {number}",
                "span": state, "skills": [], "lines": [], "no_record": [], "status": "pending"}
        if it is not None:
            v = next(it)
            node["status"] = v["status"]
            if v["status"] == PASS:
                node["lines"].append({"status": PASS, "text": f"Found in the {state} license registry"})
            elif v["status"] == FLAG:
                node["lines"].append({
                    "status": FLAG, "text": f"Licensed {ctype} in {state}",
                    "record": f"No license {number} on file · source: license registry"})
            else:
                node["no_record"].append(f"{ctype} license")
        nodes.append(node)

    if it is not None and next(it, None) is not None:
        raise ValueError("verdicts and claims are out of step")
    return nodes


# --- Routes ---------------------------------------------------------------------------

@app.get("/")
def index():
    candidates = []
    for key in CANDIDATES:
        claims = load_claims(key)
        resume = load_resume(key)
        nodes = build_timeline(claims)
        candidates.append({
            "key": key, "name": claims["name"], "title": current_title(claims),
            "years": years_experience(claims), "location": location(resume), "resume": resume,
            "nodes": nodes,
        })
    data = {"default": DEFAULT_CANDIDATE, "job": job_order(), "candidates": candidates}
    data_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return render_template("index.html", data_json=data_json)


@app.post("/verify/<key>")
def verify_candidate(key: str):
    if key not in CANDIDATES:
        abort(404)
    claims = load_claims(key)
    verdicts = verify(claims)
    prediction = predict(claims, verdicts=verdicts)

    flags = sum(v["status"] == FLAG for v in verdicts)
    passed = sum(v["status"] == PASS for v in verdicts)
    warns = [v for v in verdicts if v["status"] == WARN]
    nodes = build_timeline(claims, verdicts)

    retention = None
    if prediction["level"] is not None:
        past = prediction["past_placement"]
        evidence = (f"Placed by Robert Half · rated {past['client_rating']}/5 · "
                    f"stayed {past['months_stayed']} months" if past
                    else "No previous Robert Half placements")
        retention = {"level": prediction["level"], "reason": prediction["basis"], "evidence": evidence}

    return jsonify(
        nodes=nodes,
        summary={
            "checked": passed + flags, "passed": passed, "flags": flags,
            "no_record": [s for n in nodes for s in n["no_record"]],
            "no_record_label": ("had no record to check" if all(v["reason"] == NO_RECORD for v in warns)
                                else "could not be checked"),
        },
        retention=retention,
        certifiable=flags == 0,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
