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
            "min_rating": round(float(features["avg_rating_before"]) - RATING_BAND, 1)}


def evidence(features: dict, transitions: pd.DataFrame | None = None) -> dict:
    """Every transitions row (all skill moves: the data the model learned from) for contractors
    like her: same adjacent-skill flag and rated at least min_rating before the move.
    Counted straight from the file."""
    df = load_transitions() if transitions is None else transitions
    f = like_her(features)
    rows = df[(df["had_adjacent_skill"] == f["had_adjacent_skill"]) & (df["avg_rating_before"] >= f["min_rating"])]
    total, good = len(rows), int(rows["rated_4_plus_after"].sum())
    adjacent = "already had the adjacent skill" if f["had_adjacent_skill"] else "without the adjacent skill"
    line = (f"Across all skill moves, {good} of {total} contractors like her ({f['min_rating']:g}★+, {adjacent}) "
            f"were rated {RECORD_BAR_RATING:.1f}+ afterwards · {TRAINED_ON}")
    return {"total": total, "rated_4_plus": good, "like_her": f, "line": line}


def years_experience(jobs: list[dict]) -> int | None:
    """Earliest start to latest end; a job running to Present ends at REFERENCE_YEAR."""
    starts = [j["start_year"] for j in jobs if j.get("start_year") is not None]
    ends = [REFERENCE_YEAR if j.get("end_year") is None else j["end_year"] for j in jobs]
    if not starts:
        return None
    return max(ends) - min(starts)
