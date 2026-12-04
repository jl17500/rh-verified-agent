"""Fit the completion model on data/placement_history.csv and write data/completion_model.json.

Dev only: needs scikit-learn (requirements-dev.txt). The app scores it in plain Python.
No accuracy figure is written.

Predicts `finished`: whether the contractor finished a contract of the order's length
(6 months), from their own record before it. Only rows of that length are used.

Run:  python scripts/train_completion.py
"""

import csv
import json
from pathlib import Path

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression

SEED = 27
CONTRACT_MONTHS = 6  # the demo order's length (job_order.json: "6 months")
ROOT = Path(__file__).resolve().parent.parent
HISTORY = ROOT / "data" / "placement_history.csv"
OUT = ROOT / "data" / "completion_model.json"

FEATURES = ["avg_rating_before", "early_exits_before", "extensions_before", "years_experience"]
TARGET = "finished"


def load_rows(path: Path = HISTORY, months: int = CONTRACT_MONTHS) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if int(r["contract_months"]) == months]


def fit(rows: list[dict]) -> dict:
    X = np.array([[float(r[c]) for c in FEATURES] for r in rows])
    y = np.array([int(r[TARGET]) for r in rows])
    mean, std = X.mean(axis=0), X.std(axis=0)
    model = LogisticRegression(random_state=SEED, max_iter=1000).fit((X - mean) / std, y)
    return {
        "target": TARGET,
        "features": FEATURES,
        "contract_months": CONTRACT_MONTHS,
        "mean": [round(float(v), 6) for v in mean],
        "std": [round(float(v), 6) for v in std],
        "coef": [round(float(v), 6) for v in model.coef_[0]],
        "intercept": round(float(model.intercept_[0]), 6),
        "training_rows": len(rows),
        "seed": SEED,
        "sklearn_version": sklearn.__version__,
        "note": "Trained on sample placements (synthetic placement_history.csv, 6-month rows).",
    }


if __name__ == "__main__":
    model = fit(load_rows())
    OUT.write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8", newline="")
    print(f"Wrote {OUT.name} from {model['training_rows']} rows")
