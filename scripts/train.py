"""Fit the readiness model on data/transitions.csv and write data/model.json.

Dev only: needs scikit-learn (requirements-dev.txt). The app reads model.json and scores in
plain Python, so scikit-learn is never deployed. No accuracy figure is written.

Predicts rated_4_plus_after: 1 if the client rated the contractor 4.0+ on their first
placement after adding the skill.

Run:  python scripts/train.py
"""

import csv
import json
from pathlib import Path

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression

SEED = 27
ROOT = Path(__file__).resolve().parent.parent
TRANSITIONS = ROOT / "data" / "transitions.csv"
OUT = ROOT / "data" / "model.json"

FEATURES = ["avg_rating_before", "years_experience", "had_adjacent_skill", "weeks_to_learn"]
TARGET = "rated_4_plus_after"


def load_rows(path: Path = TRANSITIONS) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def fit(rows: list[dict]) -> dict:
    X = np.array([[float(r[c]) for c in FEATURES] for r in rows])
    y = np.array([int(r[TARGET]) for r in rows])
    mean, std = X.mean(axis=0), X.std(axis=0)
    model = LogisticRegression(random_state=SEED, max_iter=1000).fit((X - mean) / std, y)
    return {
        "target": TARGET,
        "features": FEATURES,
        "mean": [round(float(v), 6) for v in mean],
        "std": [round(float(v), 6) for v in std],
        "coef": [round(float(v), 6) for v in model.coef_[0]],
        "intercept": round(float(model.intercept_[0]), 6),
        "training_rows": len(rows),
        "seed": SEED,
        "sklearn_version": sklearn.__version__,
        "note": "Trained on sample placements (synthetic transitions.csv).",
    }


if __name__ == "__main__":
    model = fit(load_rows())
    OUT.write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8", newline="")
    print(f"Wrote {OUT.name} from {model['training_rows']} rows")
