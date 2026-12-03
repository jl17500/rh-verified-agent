"""Retention estimate for candidates new to Robert Half, from similar past placements."""

import pandas as pd

from record import load_placements
from skills import REFERENCE_YEAR

DEFAULT_ROLE = "Senior Accountant"  # the job order's role
K_NEAREST = 3
ESTIMATE_LABEL = "Estimate from similar placements"


def years_experience(claims: dict) -> int | None:
    """Earliest start to latest end; a current job ends at REFERENCE_YEAR."""
    jobs = claims.get("jobs", [])
    starts = [j["start_year"] for j in jobs if j.get("start_year") is not None]
    ends = [REFERENCE_YEAR if j.get("is_current") else j.get("end_year") for j in jobs]
    ends = [e for e in ends if e is not None]
    if starts and ends:
        return max(ends) - min(starts)
    return claims.get("years_experience")


def nearest_placements(placements: pd.DataFrame, role: str, years: int,
                       exclude_id: str | None = None, k: int = K_NEAREST) -> pd.DataFrame:
    """Same role, closest years of experience. Ties: smaller gap first, then file row order."""
    df = placements.reset_index(drop=True)
    df = df[df["role"].str.casefold() == role.casefold()]
    if exclude_id:
        df = df[df["candidate_id"] != exclude_id]
    df = df.assign(gap=(df["years_experience"] - years).abs())
    return df.sort_values("gap", kind="mergesort").head(k)  # mergesort is stable


def retention_level(avg_months: float) -> str:
    if avg_months >= 12:
        return "High"
    if avg_months >= 6:
        return "Medium"
    return "Low"


def estimate(claims: dict, placements: pd.DataFrame | None = None, role: str = DEFAULT_ROLE) -> dict:
    """Nearest-3 retention estimate. Used only for candidates with no work record."""
    placements = load_placements() if placements is None else placements
    years = years_experience(claims)
    result = {"label": ESTIMATE_LABEL, "level": None, "avg_months": None, "basis": None,
              "years_experience": years, "neighbors": []}
    if years is None:
        result["basis"] = "No dates to measure experience"
        return result

    near = nearest_placements(placements, role, years, exclude_id=claims.get("candidate_id"))
    if near.empty:
        result["basis"] = f"No past {role} placements to compare with"
        return result

    avg = float(near["months_worked"].mean())
    result.update(
        level=retention_level(avg),
        avg_months=round(avg, 2),
        basis=f"{len(near)} similar past placements averaged {avg:.0f} months",
        neighbors=[
            {"candidate_id": str(r["candidate_id"]), "client": str(r["client"]),
             "years_experience": int(r["years_experience"]), "months_worked": int(r["months_worked"]),
             "client_rating": float(r["client_rating"]), "gap": int(r["gap"])}
            for r in near.to_dict("records")
        ],
    )
    return result
