"""Readiness to add one skill, the chance of finishing the contract, and the evidence behind
readiness. Plain Python: no scikit-learn.

Readiness (data/model.json) is a logistic regression fitted by scripts/train.py on
data/transitions.csv. It predicts rated_4_plus_after: whether the client rated the contractor
4.0+ on their first placement after adding the skill.

Completion (data/completion_model.json, and completion_model_3m.json for 3-month jobs) is a
logistic regression fitted by scripts/train_completion.py on the rows of
data/placement_history.csv with the job's contract length. It predicts whether the contractor
finishes a contract of that length, from their own record only.

Both use the same fixed thresholds. No accuracy figure is shown.
"""

import json
import math

import pandas as pd

from record import RECORD_BAR_RATING
from skills import DATA_DIR, REFERENCE_YEAR

LIKELY, POSSIBLE = 0.70, 0.40  # label thresholds, fixed before the data was generated
SOURCE = "In the sample data"


def load_model(path=DATA_DIR / "model.json") -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def completion_model_path(months: int = 6):
    """One model per contract length: completion_model.json (6 months), completion_model_3m.json."""
    return DATA_DIR / ("completion_model.json" if months == 6 else f"completion_model_{months}m.json")


def load_completion_model(months: int = 6) -> dict:
    return json.loads(completion_model_path(months).read_text(encoding="utf-8"))


def load_transitions(path=DATA_DIR / "transitions.csv") -> pd.DataFrame:
    return pd.read_csv(path)


def load_placement_history(path=DATA_DIR / "placement_history.csv") -> pd.DataFrame:
    return pd.read_csv(path)


def readiness_label(p: float) -> str:
    if p >= LIKELY:
        return "Likely"
    if p >= POSSIBLE:
        return "Possible"
    return "Unlikely"


def _logistic(features: dict, model: dict) -> float:
    """A saved logistic regression, scored by hand: standardise, weight, sigmoid."""
    z = model["intercept"]
    for name, mean, std, coef in zip(model["features"], model["mean"], model["std"], model["coef"]):
        z += coef * (float(features[name]) - mean) / std
    return 1 / (1 + math.exp(-z))


def readiness(features: dict, model: dict | None = None) -> dict:
    """features: avg_rating_before, years_experience, had_adjacent_skill, weeks_to_learn."""
    p = _logistic(features, load_model() if model is None else model)
    return {"p": round(p, 4), "label": readiness_label(p)}


def completion_features(summary: dict, years: int) -> dict:
    """The completion model's inputs, all from the contractor's own record."""
    return {"avg_rating_before": summary["avg_rating"], "early_exits_before": summary["early_exits"],
            "extensions_before": summary["extensions"], "years_experience": years}


def completion(features: dict, model: dict | None = None) -> dict:
    """features: avg_rating_before, early_exits_before, extensions_before, years_experience."""
    p = _logistic(features, load_completion_model() if model is None else model)
    return {"p": round(p, 4), "label": readiness_label(p)}


def completion_reason(summary: dict) -> str:
    """One line from the record: contracts finished (not left early) out of all placements."""
    n = summary["placements"]
    return f"Finished {n - summary['early_exits']} of {n} contract{'s' if n != 1 else ''}"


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
    line = (f"{SOURCE}, {good} of {total} similar contractors were rated {RECORD_BAR_RATING:.1f}+ "
            f"after learning a new skill.")
    return {"total": total, "rated_4_plus": good, "like_her": f, "line": line}


def completion_evidence(features: dict, history: pd.DataFrame | None = None, months: int | None = None) -> dict:
    """Contracts of the order's length in placement_history.csv taken by contractors like her:
    rated at least her rating minus RATING_BAND before (the same band as evidence()).
    Counted straight from the file."""
    df = load_placement_history() if history is None else history
    months = load_completion_model()["contract_months"] if months is None else months
    min_rating = round(float(features["avg_rating_before"]) - RATING_BAND, 1)
    rows = df[(df["contract_months"] == months) & (df["avg_rating_before"] >= min_rating)]
    return {"total": len(rows), "finished": int(rows["finished"].sum()),
            "min_rating": min_rating, "contract_months": months}


def years_experience(jobs: list[dict]) -> int | None:
    """Earliest start to latest end; a job running to Present ends at REFERENCE_YEAR."""
    starts = [j["start_year"] for j in jobs if j.get("start_year") is not None]
    ends = [REFERENCE_YEAR if j.get("end_year") is None else j["end_year"] for j in jobs]
    if not starts:
        return None
    return max(ends) - min(starts)
