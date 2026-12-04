"""Generate data/placement_history.csv once: synthetic placements, each with the contractor's
record *before* it and whether they finished it.

Why a generated file and not placements.csv: each sample row there is a single placement, so it
has no prior record, and its own `extended` flag gives away whether it finished.

Each row's prior record is drawn first; then the outcome is drawn from one fixed rule
(written here before any contractor was scored; no row is set by hand):
    log-odds = 1.2 + 1.1*(avg_rating_before - 4.0) - 0.9*early_exits_before
               + 0.25*extensions_before + 0.03*years_experience - 0.08*(contract_months - 6)
    finished ~ Bernoulli(sigmoid(log-odds))

No client, name, age, address, fit or personality fields exist.

Run:  python scripts/make_placement_history.py
"""

import csv
import io
import math
import random
from pathlib import Path

SEED = 27
N_ROWS = 600
LENGTHS = (3, 6, 12)
OUT = Path(__file__).resolve().parent.parent / "data" / "placement_history.csv"

COLUMNS = ["contractor_id", "avg_rating_before", "early_exits_before", "extensions_before",
           "years_experience", "contract_months", "finished"]

TRUE_RULE = {"intercept": 1.2, "avg_rating_before": 1.1, "early_exits_before": -0.9,
             "extensions_before": 0.25, "years_experience": 0.03, "contract_months": -0.08}


def _clip(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _outcome(rng: random.Random, rating: float, exits: int, extensions: int, years: int, months: int) -> int:
    z = (TRUE_RULE["intercept"] + TRUE_RULE["avg_rating_before"] * (rating - 4.0)
         + TRUE_RULE["early_exits_before"] * exits + TRUE_RULE["extensions_before"] * extensions
         + TRUE_RULE["years_experience"] * years + TRUE_RULE["contract_months"] * (months - 6))
    return int(rng.random() < 1 / (1 + math.exp(-z)))


def build_rows(seed: int = SEED, n: int = N_ROWS) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for i in range(1, n + 1):
        prior = rng.randint(1, 10)                       # placements before this one
        rating = round(rng.uniform(2.8, 5.0), 1)
        p_exit = _clip(0.45 - 0.18 * (rating - 2.8), 0.02, 0.6)
        exits = sum(rng.random() < p_exit for _ in range(prior))
        p_ext = _clip(0.10 + 0.20 * (rating - 2.8), 0.05, 0.6)
        extensions = sum(rng.random() < p_ext for _ in range(prior - exits))
        years = rng.randint(prior // 2 + 1, 20)
        months = rng.choice(LENGTHS)
        rows.append({
            "contractor_id": f"P-{i:04d}", "avg_rating_before": rating, "early_exits_before": exits,
            "extensions_before": extensions, "years_experience": years, "contract_months": months,
            "finished": _outcome(rng, rating, exits, extensions, years, months),
        })
    return rows


def to_csv_text(rows: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


if __name__ == "__main__":
    OUT.write_text(to_csv_text(build_rows()), encoding="utf-8", newline="")
    print(f"Wrote {N_ROWS} rows to {OUT.name}")
