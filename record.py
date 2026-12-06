"""Robert Half's work record for a candidate, and the record bar a proven match must clear."""

import pandas as pd

from skills import DATA_DIR

RECORD_BAR_RATING = 4.0  # a proven match averages at least this client rating, with no early exits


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
            # One decimal, like the client ratings themselves (4.6, 4.8, ...).
            "avg_rating": round(sum(r["client_rating"] for r in rows) / len(rows), 1),
            "placements": len(rows),
            "extensions": sum(r["extended"] for r in rows),
            "rehire_requests": sum(r["rehire_request"] for r in rows),
            "early_exits": sum(r["ended_early"] for r in rows),
        },
        "rows": rows,
    }


def meets_record_bar(summary: dict | None) -> tuple[bool, str]:
    """Average client rating >= 4.0 and no early exits. None means no work record yet."""
    if summary is None:
        return False, "No Robert Half work record yet"
    rating, exits = summary["avg_rating"], summary["early_exits"]
    line = f"Rated {rating:g}/5 · {exits} early exit{'s' if exits != 1 else ''}"
    if rating >= RECORD_BAR_RATING and exits == 0:
        return True, line
    return False, f"{line} (needs {RECORD_BAR_RATING:.1f}+ and none)"
