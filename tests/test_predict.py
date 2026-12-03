from predict import (LIKELY, POSSIBLE, REFERENCE_YEAR, TRAINED_ON, evidence, load_transitions,
                     readiness, readiness_label, years_experience)
from skills import GAPS

GAP = GAPS["AI-assisted reconciliation"]


def test_label_thresholds():
    assert readiness_label(LIKELY) == "Likely"
    assert readiness_label(LIKELY - 0.0001) == "Possible"
    assert readiness_label(POSSIBLE) == "Possible"
    assert readiness_label(POSSIBLE - 0.0001) == "Unlikely"


def test_readiness_is_plain_python_logistic():
    model = {"features": ["x"], "mean": [0.0], "std": [1.0], "coef": [1.0], "intercept": 0.0}
    assert readiness({"x": 0}, model) == {"p": 0.5, "label": "Possible"}


def test_evidence_line_is_counted_from_the_file():
    t = load_transitions()
    pair = t[(t["from_skill"] == GAP["from_skill"]) & (t["added_skill"] == GAP["added_skill"])]
    ev = evidence(GAP, t)
    assert ev["total"] == len(pair) == 14
    assert ev["rated_4_plus"] == int(pair["rated_4_plus_after"].sum())
    assert ev["line"] == (f"{len(pair)} contractors moved from manual close to SAP automation; "
                          f"{ev['rated_4_plus']} rated 4.0+ afterwards · {TRAINED_ON}")


def test_evidence_follows_the_rows():
    t = load_transitions()
    is_pair = (t["from_skill"] == GAP["from_skill"]) & (t["added_skill"] == GAP["added_skill"])
    all_good = t.copy()
    all_good.loc[is_pair, "rated_4_plus_after"] = 1
    assert evidence(GAP, all_good)["rated_4_plus"] == 14


def test_present_uses_reference_year():
    jobs = [{"start_year": 2020, "end_year": None}, {"start_year": 2016, "end_year": 2020}]
    assert years_experience(jobs) == REFERENCE_YEAR - 2016
