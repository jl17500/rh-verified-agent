"""Two rankings of the same pool: by résumé keywords, and by Robert Half's work record.

Only candidates with a work record are ranked. Candidates new to Robert Half go into a
separate new_to_rh list and are never scored or ranked.
"""

import json

import pandas as pd

from predict import estimate, years_experience
from record import load_placements, work_record
from skills import DATA_DIR, canonical_skill

# Record score = avg rating + each extension and rehire request adds half a point, each early exit costs a full point.
EXTENSION_WEIGHT = 0.5
REHIRE_WEIGHT = 0.5
EARLY_EXIT_WEIGHT = 1.0


def _plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


# --- Loading ------------------------------------------------------------------------

def load_candidates() -> list[dict]:
    """All hand-written claims, sorted by candidate_id."""
    files = sorted((DATA_DIR / "claims").glob("*.json"))
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def job_order() -> dict:
    """Line 1: role and terms. Line 2: 'Must know: a, b, c'."""
    lines = (DATA_DIR / "job_order.txt").read_text(encoding="utf-8").strip().splitlines()
    title, *details = [p.strip() for p in lines[0].strip().rstrip(".").split(",")]
    must = lines[1].split(":", 1)[1] if len(lines) > 1 else ""
    return {"title": title, "details": details, "terms": [t.strip() for t in must.split(",") if t.strip()]}


def current_title(claims: dict) -> str:
    jobs = claims.get("jobs", [])
    job = next((j for j in jobs if j.get("is_current")), jobs[0] if jobs else {})
    return job.get("title", "")


# --- Matching and scoring -----------------------------------------------------------------

def terms_matched(claims: dict, terms: list[str]) -> list[str]:
    """Job-order terms that appear among the résumé's skills, via the alias table."""
    have = {canonical_skill(s).casefold() for j in claims.get("jobs", []) for s in j.get("skills_used", [])}
    return [t for t in terms if canonical_skill(t).casefold() in have]


def record_score(summary: dict) -> float:
    return round(summary["avg_rating"]
                 + EXTENSION_WEIGHT * summary["extensions"]
                 + REHIRE_WEIGHT * summary["rehire_requests"]
                 - EARLY_EXIT_WEIGHT * summary["early_exits"], 2)


def _base(claims: dict) -> dict:
    return {"candidate_id": claims["candidate_id"], "name": claims["name"],
            "title": current_title(claims), "years_experience": years_experience(claims)}


def split_pool(candidates: list[dict], placements: pd.DataFrame) -> tuple[list[tuple], list[dict]]:
    """(candidates with a work record, as (claims, record) pairs) and the new_to_rh list."""
    with_record, new_to_rh = [], []
    for claims in sorted(candidates, key=lambda c: c["candidate_id"]):
        record = work_record(claims["candidate_id"], placements)
        if record is None:
            new_to_rh.append({**_base(claims), "estimate": estimate(claims, placements)})
        else:
            with_record.append((claims, record))
    return with_record, new_to_rh


def _ranked(entries: list[dict]) -> list[dict]:
    entries.sort(key=lambda e: (-e["score"], e["candidate_id"]))
    for i, e in enumerate(entries, start=1):
        e["rank"] = i
    return entries


# --- The two rankings ------------------------------------------------------------------------

def rank_by_resume(candidates: list[dict] | None = None,
                   placements: pd.DataFrame | None = None) -> dict:
    candidates = load_candidates() if candidates is None else candidates
    placements = load_placements() if placements is None else placements
    terms = job_order()["terms"]
    pool, new_to_rh = split_pool(candidates, placements)

    entries = []
    for claims, _record in pool:
        matched = terms_matched(claims, terms)
        missing = [t for t in terms if t not in matched]
        reasons = [f"Matches {len(matched)} of {len(terms)} job-order terms"]
        if missing:
            reasons.append("Missing: " + ", ".join(missing))
        entries.append({**_base(claims), "score": len(matched), "matched": matched,
                        "missing": missing, "reasons": reasons})
    return {"mode": "resume", "ranked": _ranked(entries), "new_to_rh": new_to_rh}


def rank_with_record(candidates: list[dict] | None = None,
                     placements: pd.DataFrame | None = None) -> dict:
    candidates = load_candidates() if candidates is None else candidates
    placements = load_placements() if placements is None else placements
    pool, new_to_rh = split_pool(candidates, placements)

    entries = []
    for claims, record in pool:
        s = record["summary"]
        reasons = [
            f"Rated {s['avg_rating']:g}/5 across {_plural(s['placements'], 'placement')}",
            f"{_plural(s['extensions'], 'extension')} · {_plural(s['rehire_requests'], 'rehire request')}",
            f"{_plural(s['early_exits'], 'early exit')}",
        ]
        entries.append({**_base(claims), "score": record_score(s), "summary": s,
                        "evidence": record["rows"], "reasons": reasons})
    return {"mode": "record", "ranked": _ranked(entries), "new_to_rh": new_to_rh}
