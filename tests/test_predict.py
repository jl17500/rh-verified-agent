from predict import (LIKELY, POSSIBLE, REFERENCE_YEAR, TRAINED_ON, evidence, like_her, load_transitions,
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


DANIELLE_FEATURES = {"avg_rating_before": 4.8, "years_experience": 10, "had_adjacent_skill": 1,
                     "weeks_to_learn": 2}


def _like_her(t):
    return (_pair(t) & (t["had_adjacent_skill"] == 1) & (t["avg_rating_before"] >= 4.5)
            & (t["weeks_to_learn"] <= 2))


def test_like_her_is_built_from_her_model_inputs():
    assert like_her(DANIELLE_FEATURES) == {"had_adjacent_skill": 1, "min_rating": 4.5, "max_weeks": 2}


def test_evidence_line_is_counted_from_the_file():
    t = load_transitions()
    rows = t[_like_her(t)]
    n, m = len(rows), int(rows["rated_4_plus_after"].sum())
    ev = evidence(GAP, DANIELLE_FEATURES, t)
    assert (ev["total"], ev["rated_4_plus"], ev["pair_rows"]) == (n, m, int(_pair(t).sum()))
    who = "contractor" if n == 1 else "contractors"
    verb = "was" if m == 1 else "were"
    assert ev["line"] == (f"Of {n} {who} like her who moved from manual close to SAP automation, "
                          f"{m} {verb} rated 4.0+ afterwards · {TRAINED_ON}")


def test_evidence_counts_only_contractors_like_her():
    t = load_transitions()
    unlike = _pair(t) & ~_like_her(t)
    assert unlike.any()
    changed = t.copy()
    changed.loc[unlike, "rated_4_plus_after"] = 1  # rows unlike her never count
    assert evidence(GAP, DANIELLE_FEATURES, changed) == evidence(GAP, DANIELLE_FEATURES, t)
    for col, value in (("avg_rating_before", 4.4), ("weeks_to_learn", 3), ("had_adjacent_skill", 0)):
        moved = t.copy()
        moved.loc[_like_her(t), col] = value  # one input off: the row stops counting
        assert evidence(GAP, DANIELLE_FEATURES, moved)["total"] == 0, col


def test_evidence_follows_the_rows():
    t = load_transitions()
    all_good = t.copy()
    all_good.loc[_pair(t), "rated_4_plus_after"] = 1
    ev = evidence(GAP, DANIELLE_FEATURES, all_good)
    assert ev["rated_4_plus"] == ev["total"]


def test_present_uses_reference_year():
    jobs = [{"start_year": 2020, "end_year": None}, {"start_year": 2016, "end_year": 2020}]
    assert years_experience(jobs) == REFERENCE_YEAR - 2016
