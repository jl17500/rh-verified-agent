"""Who can fill the order: proven matches, one skill away, not proven, and new to Robert Half.

Rules (SPEC.md section 3):
- Proven match: every must-know skill AND the record bar (avg rating >= 4.0, 0 early exits).
- One skill away: exactly one must-know skill missing, the record bar met, and a course for it.
- Not proven: has a work record that misses the bar (or more than one skill short).
- New to Robert Half: no placements. Never scored or ranked. If one skill short with a course,
  they take the same work sample; a pass becomes their first record entry.
- Certify: record bar, work sample >= 3 of 4, course completed, retest passed on the missed item.
"""

import json
import re

import pandas as pd

from predict import (completion, completion_evidence, completion_features, completion_reason, evidence,
                     load_completion_model, load_model, load_placement_history, load_transitions, readiness,
                     years_experience)
from record import load_placements, meets_record_bar, work_record
from skills import AS_OF, DATA_DIR, GAPS, canonical_skill

PASS_SCORE, SAMPLE_ITEMS = 3, 4
NEW_TO_RH_NOTE = "Same path: pass a work sample, and it becomes your first record entry."
RH_MARKER = "via Robert Half"

# "Title | Company, City, ST | 2019 – 2021" (en dash or hyphen; end may be Present)
_JOB_LINE = re.compile(
    r"^(?P<title>[^|\n]+?)\s*\|\s*(?P<company>[^,|\n]+),[^|\n]*\|\s*"
    r"(?P<start>\d{4})\s*[–-]\s*(?P<end>\d{4}|Present)\s*$", re.MULTILINE)


# --- Loading -------------------------------------------------------------------------------

DEMO_JOB = "O-001"  # the job the walkthrough opens; the default everywhere an order is not named


def load_jobs(path=DATA_DIR / "jobs.json") -> dict:
    """The open jobs this demo can open, by order id, each with its own applicants."""
    jobs = json.loads(path.read_text(encoding="utf-8"))
    return {order_id: {"order_id": order_id, **job} for order_id, job in jobs.items()}


def load_order(order_id: str = DEMO_JOB) -> dict:
    return load_jobs()[order_id]


def job_of(candidate_id: str, jobs: dict | None = None) -> str | None:
    """The job a candidate applied to (each candidate applies to one job)."""
    jobs = load_jobs() if jobs is None else jobs
    return next((oid for oid, j in jobs.items() if candidate_id in j["applicants"]), None)


JOB_TYPES = ("Contract", "Contract-to-hire", "Permanent")
# Sample assumption, not a Robert Half figure: a permanent placement earns a fee of 25% of the
# first-year salary.
PERM_FEE_RATE = 0.25
# A permanent job has no contract length. Its Looks forward bar, "Stays past the first 6 months",
# reuses the 6-month completion model and its evidence (contractors who finished 6 months).
PERM_MONTHS = 6


def contract_months(order: dict) -> int:
    """The months the completion model looks at: the contract (for contract-to-hire, the contract
    before the hire), or PERM_MONTHS for a permanent job."""
    if order["type"] == "Permanent":
        return PERM_MONTHS
    return int(order["terms"].split()[0])


def order_facts(order: dict) -> str:
    """The line above the job title."""
    if order["type"] == "Permanent":
        return f"Permanent · {order['location']} · ${order['salary'] // 1000}K salary"
    then = ", then permanent" if order["type"] == "Contract-to-hire" else ""
    return f"{contract_months(order)}-month contract{then} · {order['location']} · {order['rate']} bill rate"


def finish_label(order: dict) -> str:
    """The Looks forward completion bar's label."""
    if order["type"] == "Permanent":
        return f"Stays past the first {PERM_MONTHS} months"
    return f"Finishes the {contract_months(order)}-month contract"


def load_pronouns(path=DATA_DIR / "candidates.csv") -> dict:
    """For display only (she/he in a sentence); never a model input."""
    return dict(pd.read_csv(path)[["candidate_id", "pronoun"]].itertuples(index=False))


def load_courses(path=DATA_DIR / "courses.csv") -> pd.DataFrame:
    return pd.read_csv(path)


def load_open_orders(path=DATA_DIR / "open_orders.csv") -> pd.DataFrame:
    """Synthetic open orders; must_know is a ";"-separated list; opened is YYYY-MM-DD."""
    return pd.read_csv(path)


def order_value(order: dict) -> int:
    """What the job earns. A contract or contract-to-hire job bills the client bill rate x 40 h x
    52 weeks / 12 x months; a permanent placement earns its fee, salary x PERM_FEE_RATE."""
    if order["type"] == "Permanent":
        return round(order["salary"] * PERM_FEE_RATE)
    rate = float(order["rate"].replace("$", "").split("/")[0].replace(",", ""))
    return round(rate * 40 * 52 / 12 * contract_months(order))


def months_before(iso_date: str, months: int) -> pd.Timestamp:
    return pd.Timestamp(iso_date) - pd.DateOffset(months=months)


def load_bench(path=DATA_DIR / "bench.csv") -> pd.DataFrame:
    """Synthetic contractors on the bench; skills is a ";"-separated list."""
    return pd.read_csv(path)


def _skill_set(text: str) -> set[str]:
    return {s.strip().casefold() for s in str(text).split(";") if s.strip()}


def demand(skill: str, order: dict, open_orders: pd.DataFrame | None = None,
           bench: pd.DataFrame | None = None) -> dict:
    """How much one skill matters beyond this order, counted from the files.
    open_orders: open orders that list the skill as must-know (this order included).
    one_course_away: bench contractors who meet the record bar and miss only this skill."""
    open_orders = load_open_orders() if open_orders is None else open_orders
    bench = load_bench() if bench is None else bench
    key = skill.casefold()
    n = int(open_orders["must_know"].map(lambda m: key in _skill_set(m)).sum())
    others = {s.casefold() for s in order["must_know"]} - {key}
    k = 0
    for _, r in bench.iterrows():
        has = _skill_set(r["skills"])
        ok, _ = meets_record_bar({"avg_rating": float(r["avg_rating"]), "early_exits": int(r["early_exits"])})
        k += ok and others <= has and key not in has
    return {"skill": skill, "open_orders": n, "one_course_away": int(k)}


def demand_trend(skill: str, open_orders: pd.DataFrame | None = None) -> dict:
    """Open orders listing the skill now, and how many of them were already open six months
    before AS_OF (by their opened date). Counts only; no forecast."""
    open_orders = load_open_orders() if open_orders is None else open_orders
    key = skill.casefold()
    wants = open_orders["must_know"].map(lambda m: key in _skill_set(m))
    then = months_before(AS_OF, 6)
    return {"open_now": int(wants.sum()),
            "open_six_months_ago": int((wants & (pd.to_datetime(open_orders["opened"]) <= then)).sum()),
            "six_months_ago": then.strftime("%B")}


def parse_resume(text: str) -> dict:
    """Name from the first line; jobs from the 'Title | Company, City | YYYY – YYYY' lines."""
    name = text.strip().splitlines()[0].split(",")[0].strip().title()
    jobs = []
    for m in _JOB_LINE.finditer(text):
        end = m["end"]
        jobs.append({"title": m["title"].strip(), "company": m["company"].strip(),
                     "start_year": int(m["start"]), "end_year": None if end == "Present" else int(end),
                     "via_robert_half": RH_MARKER in m["title"]})
    return {"name": name, "jobs": jobs}


def load_extraction(candidate_id: str) -> dict:
    return json.loads((DATA_DIR / "cache" / "extract" / f"{candidate_id}.json").read_text(encoding="utf-8"))


def load_candidates() -> list[dict]:
    """Every résumé in data/resumes, with skills from the cached extraction, sorted by id."""
    candidates = []
    for path in sorted((DATA_DIR / "resumes").glob("*.txt")):
        candidate_id = path.stem
        text = path.read_text(encoding="utf-8")
        parsed = parse_resume(text)
        extracted = load_extraction(candidate_id)["skills"]
        candidates.append({
            "candidate_id": candidate_id,
            "name": parsed["name"],
            "title": parsed["jobs"][0]["title"].split(" (")[0] if parsed["jobs"] else "",
            "years_experience": years_experience(parsed["jobs"]),
            "skills": sorted({canonical_skill(s["skill"]) for s in extracted}),
            "extracted": extracted,
            "jobs": parsed["jobs"],
            "resume": text,
        })
    return candidates


def resume_summary(text: str) -> str:
    """The SUMMARY paragraph of a résumé, as one line."""
    lines = text.splitlines()
    start = lines.index("SUMMARY") + 1
    out = []
    for line in lines[start:]:
        if not line.strip():
            break
        out.append(line.strip())
    return " ".join(out)


def resume_highlights(text: str, n: int = 2) -> list[str]:
    """The first n bullet lines of the résumé, in its own order (most recent job first)."""
    return [line.strip()[2:] for line in text.splitlines() if line.strip().startswith("- ")][:n]


def resume_card(candidate: dict, must_know: list[str]) -> dict:
    """What the résumé alone says: built from the résumé file and its cached skill extraction."""
    have = {s.casefold() for s in candidate["skills"]}
    claimed = [s for s in must_know if canonical_skill(s).casefold() in have]
    return {"candidate_id": candidate["candidate_id"], "name": candidate["name"], "title": candidate["title"],
            "years_experience": candidate["years_experience"], "summary": resume_summary(candidate["resume"]),
            "highlights": resume_highlights(candidate["resume"]), "skills": claimed, "of": len(must_know),
            "jobs": [{"title": j["title"], "company": j["company"],
                      "years": f"{j['start_year']} – {j['end_year'] or 'Present'}"} for j in candidate["jobs"]]}


# --- Rules ---------------------------------------------------------------------------------

def missing_skills(candidate: dict, must_know: list[str]) -> list[str]:
    have = {s.casefold() for s in candidate["skills"]}
    return [s for s in must_know if canonical_skill(s).casefold() not in have]


def has_adjacent_skill(candidate: dict, gap: dict | None) -> bool:
    have = {s.casefold() for s in candidate["skills"]}
    return bool(gap) and all(canonical_skill(r).casefold() in have for r in gap["requires"])


def _general(courses: pd.DataFrame) -> pd.DataFrame:
    """Courses open to anyone; a row with an order_id is prep for that one job."""
    return courses[courses["order_id"].isna()] if "order_id" in courses else courses


def _course(courses: pd.DataFrame, skill: str) -> dict | None:
    general = _general(courses)
    match = general[general["skill"].str.casefold() == skill.casefold()]
    if match.empty:
        return None
    r = match.iloc[0]
    return {"skill": r["skill"], "course": r["course"], "weeks": int(r["weeks"]),
            "cost_usd": int(r["cost_usd"]), "week_topics": r["week_topics"]}


def prep_course(order_id: str, courses: pd.DataFrame | None = None) -> dict | None:
    """Optional prep for one job (courses.csv rows with that order_id): a short course on the
    client's own setup for someone who already has every skill. It does not move the start date."""
    courses = load_courses() if courses is None else courses
    if "order_id" not in courses:
        return None
    match = courses[courses["order_id"] == order_id]
    if match.empty:
        return None
    r = match.iloc[0]
    return {"skill": r["skill"], "course": r["course"], "days": int(r["days"]),
            "cost_usd": int(r["cost_usd"]), "topics": r["week_topics"]}


def readiness_reason(features: dict, gap: dict | None = None) -> str:
    """A short reason beside the label, built from the same inputs the model scored."""
    related = gap["from_skill"] if gap else "a related skill"
    adjacent = f"already does {related}" if features["had_adjacent_skill"] else f"does not yet do {related}"
    return (f"Rated {features['avg_rating_before']:g}, {adjacent}, and the course takes "
            f"{features['weeks_to_learn']} weeks.")


def _base(c: dict, must_know: list[str], missing: list[str]) -> dict:
    return {"candidate_id": c["candidate_id"], "name": c["name"], "title": c["title"],
            "years_experience": c["years_experience"],
            "has": len(must_know) - len(missing), "of": len(must_know), "missing": missing}


def find(order: dict | None = None, candidates: list[dict] | None = None,
         placements: pd.DataFrame | None = None, courses: pd.DataFrame | None = None,
         model: dict | None = None, transitions: pd.DataFrame | None = None,
         open_orders: pd.DataFrame | None = None, bench: pd.DataFrame | None = None,
         completion_model: dict | None = None) -> dict:
    order = load_order() if order is None else order
    candidates = load_candidates() if candidates is None else candidates
    placements = load_placements() if placements is None else placements
    courses = load_courses() if courses is None else courses
    model = load_model() if model is None else model
    transitions = load_transitions() if transitions is None else transitions
    # The completion model and its evidence are for contracts of this job's length.
    completion_model = load_completion_model(contract_months(order)) if completion_model is None else completion_model
    history = load_placement_history()
    must_know = order["must_know"]
    if "applicants" in order:  # only the people who applied to this job
        candidates = [c for c in candidates if c["candidate_id"] in order["applicants"]]

    result = {"proven": [], "one_skill_away": [], "not_proven": [], "new_to_rh": []}
    for c in sorted(candidates, key=lambda c: c["candidate_id"]):
        missing = missing_skills(c, must_know)
        course = _course(courses, missing[0]) if len(missing) == 1 else None
        record = work_record(c["candidate_id"], placements)
        entry = _base(c, must_know, missing)

        if record is None:  # never scored or ranked
            entry.update(path="work_sample" if course else None, course=course, note=NEW_TO_RH_NOTE)
            result["new_to_rh"].append(entry)
            continue

        summary = record["summary"]
        ok, reason = meets_record_bar(summary)
        entry["summary"] = summary
        # Will they finish a contract of this length? From their own record only.
        entry["completion"] = {**completion(completion_features(summary, c["years_experience"]), completion_model),
                               "reason": completion_reason(summary)}
        if not ok:
            result["not_proven"].append({**entry, "reason": reason})
        elif not missing:
            # Looks forward for a proven match is only the completion bar and its average.
            result["proven"].append({**entry, "reason": reason, "completion_evidence": completion_evidence(
                {"avg_rating_before": summary["avg_rating"]}, history, completion_model["contract_months"])})
        elif course:
            gap = GAPS.get(missing[0])
            features = {"avg_rating_before": summary["avg_rating"],
                        "years_experience": c["years_experience"],
                        "had_adjacent_skill": int(has_adjacent_skill(c, gap)),
                        "weeks_to_learn": course["weeks"]}
            result["one_skill_away"].append({
                **entry, "reason": reason, "course": course, "features": features,
                "readiness": readiness(features, model),
                "readiness_reason": readiness_reason(features, gap),
                "evidence": evidence(features, transitions),
                "completion_evidence": completion_evidence(features, history, completion_model["contract_months"]),
                "demand": demand(missing[0], order, open_orders, bench),
                "trend": demand_trend(missing[0], open_orders),
            })
        else:
            n = len(missing)
            result["not_proven"].append({**entry, "reason": f"Missing {n} must-know skills" if n > 1
                                         else f"No course for {missing[0]}"})

    # A proven match is ready to submit; the job is filled only once the recruiter submits them.
    n = len(result["proven"])
    result["status"] = f"Proven matches: {n} · {'ready to fill' if n else 'order at risk'}"
    return result


def first_record_entry(candidate_id: str, skill: str, score: int) -> dict | None:
    """A passed work sample becomes a first record entry (returned, not stored: the server is stateless)."""
    if score < PASS_SCORE:
        return None
    return {"candidate_id": candidate_id, "source": "work sample", "skill": skill,
            "score": score, "out_of": SAMPLE_ITEMS,
            "record": f"Work sample · {skill} · {score} of {SAMPLE_ITEMS}"}


def certify_rule(record_summary: dict | None, score: int | None, course_completed: bool,
                 retest_passed: bool) -> tuple[bool, str]:
    """All four must hold. record_summary is None for someone with no Robert Half placement."""
    if record_summary is None:
        return False, "Not certifiable yet: needs a first Robert Half placement"
    ok, reason = meets_record_bar(record_summary)
    if not ok:
        return False, reason
    if score is None:
        return False, "Work sample not taken yet"
    if score < PASS_SCORE:
        return False, f"Work sample scored {score} of {SAMPLE_ITEMS} (needs {PASS_SCORE})"
    if not course_completed:
        return False, "Course not completed"
    if not retest_passed:
        return False, "Retest on the missed item not passed"
    return True, "Record, work sample, course and retest all check out"


def jobs_board(jobs: dict | None = None, results: dict | None = None,
               open_orders: pd.DataFrame | None = None) -> list[dict]:
    """The first screen: each job in jobs.json, in file order, with its opened date from
    open_orders.csv and its count of proven matches (find() on that job's applicants)."""
    jobs = load_jobs() if jobs is None else jobs
    open_orders = load_open_orders() if open_orders is None else open_orders
    opened = dict(zip(open_orders["order_id"], open_orders["opened"]))
    board = []
    for order_id, job in jobs.items():
        proven = (results[order_id] if results else find(order=job))["proven"]
        board.append({"order_id": order_id, "title": job["title"], "type": job["type"], "location": job["location"],
                      "opened": opened[order_id], "must_know": job["must_know"],
                      "proven": len(proven), "clickable": True})
    return board
