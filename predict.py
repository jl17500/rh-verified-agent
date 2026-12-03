"""Retention prediction from Robert Half's past placements. Plain Python, no LLM."""

import pandas as pd

from checks import DATA_DIR, REFERENCE_YEAR, has_flags, verify

DEFAULT_ROLE = "Senior Accountant"  # the job order's role
K_NEAREST = 3


def load_placements(path=DATA_DIR / "placements.csv") -> pd.DataFrame:
    return pd.read_csv(path)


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
                       exclude_name: str | None = None, k: int = K_NEAREST) -> pd.DataFrame:
    """Same role, closest years of experience. Ties: smaller gap first, then file row order."""
    df = placements.reset_index(drop=True)
    df = df[df["role"].str.casefold() == role.casefold()]
    if exclude_name:
        df = df[df["name"].str.casefold() != exclude_name.casefold()]
    df = df.assign(gap=(df["years_experience"] - years).abs())
    return df.sort_values("gap", kind="mergesort").head(k)  # mergesort is stable


def retention_level(avg_months: float) -> str:
    if avg_months >= 12:
        return "High"
    if avg_months >= 6:
        return "Medium"
    return "Low"


def past_placement(placements: pd.DataFrame, name: str) -> dict | None:
    match = placements[placements["name"].str.casefold() == (name or "").casefold()]
    if match.empty:
        return None
    row = match.iloc[0].to_dict()
    row["line"] = (f"Past Robert Half placement: rated {row['client_rating']}/5, "
                   f"stayed {row['months_stayed']} months")
    return row


def predict(claims: dict, placements: pd.DataFrame | None = None, role: str = DEFAULT_ROLE,
            verdicts: list[dict] | None = None) -> dict:
    placements = load_placements() if placements is None else placements
    verdicts = verify(claims) if verdicts is None else verdicts
    name = claims.get("name", "")
    result = {"level": None, "avg_months": None, "basis": None, "neighbors": [],
              "past_placement": past_placement(placements, name),
              "years_experience": years_experience(claims)}

    if has_flags(verdicts):
        result["basis"] = "Not predicted: failed verification"
        return result

    years = result["years_experience"]
    if years is None:
        result["basis"] = "Not predicted: no dates to measure experience"
        return result

    near = nearest_placements(placements, role, years, exclude_name=name)
    if near.empty:
        result["basis"] = f"Not predicted: no past {role} placements"
        return result

    avg = float(near["months_stayed"].mean())
    result.update(
        level=retention_level(avg),
        avg_months=avg,
        basis=f"{len(near)} similar past placements averaged {avg:.0f} months",
        neighbors=near[["name", "years_experience", "months_stayed", "client_rating", "gap"]]
        .to_dict("records"),
    )
    return result
