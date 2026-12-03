"""Generate data/transitions.csv once: synthetic contractors who added a skill, and how it went.

Every outcome is drawn from one fixed rule (no row is set by hand):
    log-odds = -9 + 1.8*avg_rating_before + 1.5*had_adjacent_skill
               + 0.05*years_experience - 0.15*weeks_to_learn
    rated_4_plus_after ~ Bernoulli(sigmoid(log-odds))

The demo pair ("manual close in SAP" -> "SAP automation") has exactly DEMO_ROWS rows by
design; how many of them rated 4.0+ afterwards is whatever the draw gives.

Run:  python scripts/make_transitions.py
"""

import csv
import io
import math
import random
from pathlib import Path

SEED = 27
N_ROWS = 400
DEMO_PAIR = ("manual close in SAP", "SAP automation")
DEMO_ROWS = 14
OUT = Path(__file__).resolve().parent.parent / "data" / "transitions.csv"

COLUMNS = ["contractor_id", "from_skill", "added_skill", "avg_rating_before", "years_experience",
           "had_adjacent_skill", "weeks_to_learn", "rated_4_plus_after"]

# (from_skill, added_skill, adjacent?) - adjacent means the skill they had is a close step to the new one.
OTHER_PAIRS = [
    ("Excel reporting", "Power BI reporting", 1),
    ("QuickBooks", "NetSuite", 1),
    ("manual AP processing", "AP automation", 1),
    ("Oracle EBS", "SAP", 1),
    ("bookkeeping", "SAP automation", 0),
    ("accounts payable", "variance analysis", 0),
    ("payroll", "intercompany accounting", 0),
    ("audit", "SAP automation", 0),
    ("billing", "Power BI reporting", 0),
]

TRUE_RULE = {"intercept": -9.0, "avg_rating_before": 1.8, "had_adjacent_skill": 1.5,
             "years_experience": 0.05, "weeks_to_learn": -0.15}


def _outcome(rng: random.Random, rating: float, adjacent: int, years: int, weeks: int) -> int:
    z = (TRUE_RULE["intercept"] + TRUE_RULE["avg_rating_before"] * rating
         + TRUE_RULE["had_adjacent_skill"] * adjacent + TRUE_RULE["years_experience"] * years
         + TRUE_RULE["weeks_to_learn"] * weeks)
    return int(rng.random() < 1 / (1 + math.exp(-z)))


def build_rows(seed: int = SEED, n: int = N_ROWS) -> list[dict]:
    rng = random.Random(seed)
    pairs = [(*DEMO_PAIR, 1)] * DEMO_ROWS
    pairs += [OTHER_PAIRS[i % len(OTHER_PAIRS)] for i in range(n - DEMO_ROWS)]
    rng.shuffle(pairs)

    rows = []
    for i, (from_skill, added_skill, adjacent) in enumerate(pairs, start=1):
        rating = round(rng.uniform(2.8, 5.0), 1)
        years = rng.randint(1, 15)
        weeks = rng.randint(1, 8)
        rows.append({
            "contractor_id": f"T-{i:04d}", "from_skill": from_skill, "added_skill": added_skill,
            "avg_rating_before": rating, "years_experience": years, "had_adjacent_skill": adjacent,
            "weeks_to_learn": weeks, "rated_4_plus_after": _outcome(rng, rating, adjacent, years, weeks),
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
