import pandas as pd

from conftest import MARCUS
from predict import (ESTIMATE_LABEL, REFERENCE_YEAR, estimate, nearest_placements,
                     retention_level, years_experience)


def test_tie_break_is_years_gap_then_row_order():
    df = pd.DataFrame({
        "candidate_id": ["H-0", "H-1", "H-2", "H-3", "H-4"],
        "role": ["Senior Accountant"] * 5,
        "years_experience": [5, 7, 6, 7, 5],
        "months_worked": [1, 2, 3, 4, 5],
    })
    picked = nearest_placements(df, "Senior Accountant", 6)
    # gap 0: H-2; gap 1 (H-0, H-1, H-3, H-4): first two in file order.
    assert list(picked["candidate_id"]) == ["H-2", "H-0", "H-1"]


def test_present_uses_reference_year():
    claims = {"jobs": [{"start_year": 2020, "end_year": None, "is_current": True}]}
    assert years_experience(claims) == REFERENCE_YEAR - 2020


def test_retention_thresholds():
    assert retention_level(12) == "High"
    assert retention_level(11.9) == "Medium"
    assert retention_level(6) == "Medium"
    assert retention_level(5.9) == "Low"


def test_marcus_estimate_uses_anonymous_history(claims, placements):
    result = estimate(claims(MARCUS), placements)
    assert result["label"] == ESTIMATE_LABEL
    assert result["level"] == "Medium"
    assert all(n["candidate_id"].startswith("H-") for n in result["neighbors"])
