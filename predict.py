"""Readiness to add one skill, and the evidence behind it. Plain Python: no scikit-learn.

The model (data/model.json) is a logistic regression fitted by scripts/train.py on
data/transitions.csv. It predicts rated_4_plus_after: whether the client rated the contractor
4.0+ on their first placement after adding the skill. No accuracy figure is shown.
"""

import json
import math

import pandas as pd

from record import RECORD_BAR_RATING
from skills import DATA_DIR, REFERENCE_YEAR

LIKELY, POSSIBLE = 0.70, 0.40  # label thresholds, fixed before the data was generated
TRAINED_ON = "trained on sample placements"


def load_model(path=DATA_DIR / "model.json") -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_transitions(path=DATA_DIR / "transitions.csv") -> pd.DataFrame:
    return pd.read_csv(path)


def readiness_label(p: float) -> str:
    if p >= LIKELY:
        return "Likely"
    if p >= POSSIBLE:
        return "Possible"
    return "Unlikely"


def readiness(features: dict, model: dict | None = None) -> dict:
    """features: avg_rating_before, years_experience, had_adjacent_skill, weeks_to_learn."""
    model = load_model() if model is None else model
    z = model["intercept"]
    for name, mean, std, coef in zip(model["features"], model["mean"], model["std"], model["coef"]):
        z += coef * (float(features[name]) - mean) / std
    p = 1 / (1 + math.exp(-z))
    return {"p": round(p, 4), "label": readiness_label(p)}


RATING_BAND = 0.3  # "like her": rated within 0.3 of her (4.8 -> 4.5+)


def like_her(features: dict) -> dict:
    """The filter behind the evidence line, built from the same inputs the model scored."""
    return {"had_adjacent_skill": int(features["had_adjacent_skill"]),
            "min_rating": round(float(features["avg_rating_before"]) - RATING_BAND, 1),
            "max_weeks": int(features["weeks_to_learn"])}


def evidence(gap: dict, features: dict, transitions: pd.DataFrame | None = None) -> dict:
    """Transitions rows for the gap's exact (from_skill, added_skill) pair, counting only
    contractors like her: same adjacent-skill flag, rated at least min_rating before the move,
    and a course no longer than hers. Counted straight from the file."""
    df = load_transitions() if transitions is None else transitions
    f = like_her(features)
    pair = df[(df["from_skill"] == gap["from_skill"]) & (df["added_skill"] == gap["added_skill"])]
    rows = pair[(pair["had_adjacent_skill"] == f["had_adjacent_skill"])
                & (pair["avg_rating_before"] >= f["min_rating"])
                & (pair["weeks_to_learn"] <= f["max_weeks"])]
    total, good = len(rows), int(rows["rated_4_plus_after"].sum())
    who = "contractor" if total == 1 else "contractors"
    line = (f"Of {total} {who} like her who moved from {gap['from_label']} to {gap['added_skill']}, "
            f"{good} {'was' if good == 1 else 'were'} rated {RECORD_BAR_RATING:.1f}+ afterwards · {TRAINED_ON}")
    return {"total": total, "rated_4_plus": good, "pair_rows": len(pair), "like_her": f, "line": line}


def years_experience(jobs: list[dict]) -> int | None:
    """Earliest start to latest end; a job running to Present ends at REFERENCE_YEAR."""
    starts = [j["start_year"] for j in jobs if j.get("start_year") is not None]
    ends = [REFERENCE_YEAR if j.get("end_year") is None else j["end_year"] for j in jobs]
    if not starts:
        return None
    return max(ends) - min(starts)
