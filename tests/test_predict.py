from predict import (LIKELY, POSSIBLE, REFERENCE_YEAR, TRAINED_ON, evidence, like_her, load_transitions,
                     readiness, readiness_label, years_experience)


def test_label_thresholds():
    assert readiness_label(LIKELY) == "Likely"
    assert readiness_label(LIKELY - 0.0001) == "Possible"
    assert readiness_label(POSSIBLE) == "Possible"
    assert readiness_label(POSSIBLE - 0.0001) == "Unlikely"


def test_readiness_is_plain_python_logistic():
    model = {"features": ["x"], "mean": [0.0], "std": [1.0], "coef": [1.0], "intercept": 0.0}
    assert readiness({"x": 0}, model) == {"p": 0.5, "label": "Possible"}


DANIELLE_FEATURES = {"avg_rating_before": 4.8, "years_experience": 10, "had_adjacent_skill": 1,
                     "weeks_to_learn": 2}


def _like_her(t):
    """Every skill move, not one pair: the rows the model learned from."""
    return (t["had_adjacent_skill"] == 1) & (t["avg_rating_before"] >= 4.5)


def test_like_her_is_built_from_her_model_inputs():
    assert like_her(DANIELLE_FEATURES) == {"had_adjacent_skill": 1, "min_rating": 4.5}


def test_evidence_line_is_counted_from_the_file():
    t = load_transitions()
    rows = t[_like_her(t)]
    n, m = len(rows), int(rows["rated_4_plus_after"].sum())
    assert rows["added_skill"].nunique() > 1  # across all skill moves
    ev = evidence(DANIELLE_FEATURES, t)
    assert (ev["total"], ev["rated_4_plus"]) == (n, m)
    assert ev["line"] == (f"Across all skill moves, {m} of {n} contractors like her (4.5★+, already had "
                          f"the adjacent skill) were rated 4.0+ afterwards · {TRAINED_ON}")


def test_evidence_counts_only_contractors_like_her():
    t = load_transitions()
    unlike = ~_like_her(t)
    assert unlike.any()
    changed = t.copy()
    changed.loc[unlike, "rated_4_plus_after"] = 1  # rows unlike her never count
    assert evidence(DANIELLE_FEATURES, changed) == evidence(DANIELLE_FEATURES, t)
    for col, value in (("avg_rating_before", 4.4), ("had_adjacent_skill", 0)):
        moved = t.copy()
        moved.loc[_like_her(t), col] = value  # one input off: the row stops counting
        assert evidence(DANIELLE_FEATURES, moved)["total"] == 0, col


def test_evidence_follows_the_rows():
    t = load_transitions()
    all_good = t.copy()
    all_good["rated_4_plus_after"] = 1
    ev = evidence(DANIELLE_FEATURES, all_good)
    assert ev["rated_4_plus"] == ev["total"] > 0


def test_present_uses_reference_year():
    jobs = [{"start_year": 2020, "end_year": None}, {"start_year": 2016, "end_year": 2020}]
    assert years_experience(jobs) == REFERENCE_YEAR - 2016
