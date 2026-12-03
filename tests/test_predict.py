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


def _pair(t):
    return (t["from_skill"] == GAP["from_skill"]) & (t["added_skill"] == GAP["added_skill"])


def test_evidence_line_is_counted_from_the_file():
    t = load_transitions()
    pair = t[_pair(t)]
    met_bar = pair[pair["avg_rating_before"] >= 4.0]
    n, m = len(met_bar), int(met_bar["rated_4_plus_after"].sum())
    ev = evidence(GAP, t)
    assert (ev["total"], ev["rated_4_plus"], ev["pair_rows"]) == (n, m, len(pair))
    assert ev["line"] == (f"Of the {n} contractors rated 4.0+ who moved from manual close to "
                          f"SAP automation, {m} were rated 4.0+ afterwards · {TRAINED_ON}")


def test_evidence_counts_only_contractors_who_met_the_bar_before():
    t = load_transitions()
    below_bar = _pair(t) & (t["avg_rating_before"] < 4.0)
    assert below_bar.any()
    changed = t.copy()
    changed.loc[below_bar, "rated_4_plus_after"] = 1  # rows below the bar never count
    assert evidence(GAP, changed) == evidence(GAP, t)
    changed.loc[below_bar, "avg_rating_before"] = 4.0  # lift them to the bar: now they count
    assert evidence(GAP, changed)["total"] == _pair(t).sum()


def test_evidence_follows_the_rows():
    t = load_transitions()
    all_good = t.copy()
    all_good.loc[_pair(t), "rated_4_plus_after"] = 1
    ev = evidence(GAP, all_good)
    assert ev["rated_4_plus"] == ev["total"]


def test_present_uses_reference_year():
    jobs = [{"start_year": 2020, "end_year": None}, {"start_year": 2016, "end_year": 2020}]
    assert years_experience(jobs) == REFERENCE_YEAR - 2016
