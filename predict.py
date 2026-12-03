"""Readiness to add one skill, and the evidence behind it. Plain Python: no scikit-learn.

The model (data/model.json) is a logistic regression fitted by scripts/train.py on
data/transitions.csv. It predicts rated_4_plus_after: whether the client rated the contractor
4.0+ on their first placement after adding the skill. No accuracy figure is shown.
"""

import json
import math

import pandas as pd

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


def evidence(gap: dict, transitions: pd.DataFrame | None = None) -> dict:
    """Every transitions row for the gap's exact (from_skill, added_skill) pair, counted."""
    df = load_transitions() if transitions is None else transitions
    rows = df[(df["from_skill"] == gap["from_skill"]) & (df["added_skill"] == gap["added_skill"])]
    total, good = len(rows), int(rows["rated_4_plus_after"].sum())
    line = (f"{total} contractors moved from {gap['from_label']} to {gap['added_skill']}; "
            f"{good} rated 4.0+ afterwards · {TRAINED_ON}")
    return {"total": total, "rated_4_plus": good, "line": line}


def years_experience(jobs: list[dict]) -> int | None:
    """Earliest start to latest end; a job running to Present ends at REFERENCE_YEAR."""
    starts = [j["start_year"] for j in jobs if j.get("start_year") is not None]
    ends = [REFERENCE_YEAR if j.get("end_year") is None else j["end_year"] for j in jobs]
    if not starts:
        return None
    return max(ends) - min(starts)
