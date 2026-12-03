"""Robert Half's work record for a candidate, and how it compares with their résumé claims."""

import pandas as pd

from skills import DATA_DIR, normalize_company

WEAK_RATING = 3.5  # a placement rated below this counts against the matching résumé claim

MATCHES = "matches record"
WEAKER = "weaker than claimed"
NO_RECORD = "no record"


def load_placements(path=DATA_DIR / "placements.csv") -> pd.DataFrame:
    df = pd.read_csv(path, dtype={"candidate_id": str, "client": str, "role": str})
    for col in ("extended", "rehire_request"):
        df[col] = df[col].astype(str).str.strip().str.lower().eq("yes")
    return df


def _row(r: dict) -> dict:
    """One placement as plain Python values, with ended_early and a readable record line."""
    contract, worked = int(r["contract_months"]), int(r["months_worked"])
    rating, extended, rehire = float(r["client_rating"]), bool(r["extended"]), bool(r["rehire_request"])
    ended_early = worked < contract
    if ended_early:
        tenure = f"left after {worked} of {contract} months"
    elif extended:
        tenure = f"{contract}-month contract, extended to {worked} months"
    else:
        tenure = f"{contract}-month contract completed"
    parts = [tenure, f"rated {rating:g}/5"]
    if not extended:  # an extension is already named in the tenure
        parts.append("not extended")
    parts.append("rehire requested" if rehire else "no rehire request")
    return {
        "candidate_id": str(r["candidate_id"]), "client": str(r["client"]), "role": str(r["role"]),
        "years_experience": int(r["years_experience"]), "start_year": int(r["start_year"]),
        "contract_months": contract, "months_worked": worked, "client_rating": rating,
        "extended": extended, "rehire_request": rehire, "ended_early": ended_early,
        "record": " · ".join(parts),
    }


def placement_rows(candidate_id: str, placements: pd.DataFrame | None = None) -> list[dict]:
    placements = load_placements() if placements is None else placements
    match = placements[placements["candidate_id"] == candidate_id]
    return [_row(r) for r in match.to_dict("records")]


def work_record(candidate_id: str, placements: pd.DataFrame | None = None) -> dict | None:
    """Summary plus evidence rows, or None when Robert Half has never placed this candidate."""
    rows = placement_rows(candidate_id, placements)
    if not rows:
        return None
    return {
        "candidate_id": candidate_id,
        "summary": {
            "avg_rating": round(sum(r["client_rating"] for r in rows) / len(rows), 2),
            "placements": len(rows),
            "extensions": sum(r["extended"] for r in rows),
            "rehire_requests": sum(r["rehire_request"] for r in rows),
            "early_exits": sum(r["ended_early"] for r in rows),
        },
        "rows": rows,
    }


def _is_weak(row: dict) -> bool:
    return row["client_rating"] < WEAK_RATING or row["ended_early"]


def claims_vs_record(claims: dict, rows: list[dict]) -> list[dict]:
    """One result per résumé job: matches record, weaker than claimed, or no record."""
    by_client: dict[str, list[dict]] = {}
    for r in rows:
        by_client.setdefault(normalize_company(r["client"]), []).append(r)

    results = []
    for job in claims.get("jobs", []):
        company = job.get("company", "")
        evidence = by_client.get(normalize_company(company), [])
        if not evidence:
            status = NO_RECORD
        elif any(_is_weak(r) for r in evidence):
            status = WEAKER
        else:
            status = MATCHES
        results.append({
            "company": company, "title": job.get("title", ""), "claim": job.get("claim", ""),
            "status": status, "record": " | ".join(r["record"] for r in evidence) or None,
            "rows": evidence,
        })
    return results


def certify_check(claims: dict, placements: pd.DataFrame | None = None) -> tuple[bool, str]:
    """Certify only candidates with a work record and no claim weaker than that record."""
    record = work_record(claims["candidate_id"], placements)
    if record is None:
        return False, "No Robert Half work record to certify against"
    weaker = [c for c in claims_vs_record(claims, record["rows"]) if c["status"] == WEAKER]
    if weaker:
        n = len(weaker)
        return False, f"{n} résumé claim{'s' if n != 1 else ''} weaker than the work record"
    return True, "Work record supports the résumé"
