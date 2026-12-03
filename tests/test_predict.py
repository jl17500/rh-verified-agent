import copy

import pandas as pd

from predict import (REFERENCE_YEAR, nearest_placements, predict, retention_level,
                     years_experience)


def test_tie_break_is_years_gap_then_row_order():
    df = pd.DataFrame({
        "name": ["Row0", "Row1", "Row2", "Row3", "Row4"],
        "role": ["Senior Accountant"] * 5,
        "years_experience": [5, 7, 6, 7, 5],
        "months_stayed": [1, 2, 3, 4, 5],
    })
    picked = nearest_placements(df, "Senior Accountant", 6)
    # gap 0: Row2; gap 1 (Row0, Row1, Row3, Row4): first two in file order.
    assert list(picked["name"]) == ["Row2", "Row0", "Row1"]
    assert list(nearest_placements(df, "Senior Accountant", 6)["name"]) == list(picked["name"])


def test_present_uses_reference_year():
    claims = {"jobs": [{"start_year": 2020, "end_year": None, "is_current": True}]}
    assert years_experience(claims) == REFERENCE_YEAR - 2020


def test_retention_thresholds():
    assert retention_level(12) == "High"
    assert retention_level(11.9) == "Medium"
    assert retention_level(6) == "Medium"
    assert retention_level(5.9) == "Low"


def test_candidate_a_is_high_and_own_placement_is_shown_not_used(claims):
    result = predict(claims("a"))
    assert result["level"] == "High"
    assert "Danielle Okafor" not in [n["name"] for n in result["neighbors"]]
    assert result["past_placement"]["client_rating"] == 4.8
    assert result["past_placement"]["months_stayed"] == 14


def test_candidate_b_is_medium(claims):
    result = predict(claims("b"))
    assert result["level"] == "Medium"
    assert result["past_placement"] is None


def test_flagged_candidate_gets_no_prediction(claims):
    result = predict(claims("c"))
    assert result["level"] is None
    assert result["neighbors"] == []

    a, c = claims("a"), claims("c")
    a["jobs"].append(copy.deepcopy(next(j for j in c["jobs"] if j["company"] == "Acme Corp")))
    assert predict(a)["level"] is None
