import json

import pytest

from predict import load_model, readiness
from scripts import make_transitions, train
from skills import DATA_DIR

DANIELLE_FEATURES = {"avg_rating_before": 4.8, "years_experience": 10,
                     "had_adjacent_skill": 1, "weeks_to_learn": 2}
WEAK_FEATURES = {"avg_rating_before": 3.2, "years_experience": 2,
                 "had_adjacent_skill": 0, "weeks_to_learn": 6}


def _text(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def test_transitions_csv_is_reproducible_from_the_script():
    assert _text(DATA_DIR / "transitions.csv") == make_transitions.to_csv_text(make_transitions.build_rows())


def test_transitions_shape():
    rows = make_transitions.build_rows()
    assert len(rows) == 400
    demo = [r for r in rows if (r["from_skill"], r["added_skill"]) == make_transitions.DEMO_PAIR]
    assert len(demo) == 14


def test_model_json_is_reproducible_from_transitions():
    saved = load_model()
    refit = train.fit(train.load_rows())
    assert refit["features"] == saved["features"]
    assert refit["training_rows"] == saved["training_rows"] == 400
    for key in ("coef", "mean", "std"):
        assert refit[key] == pytest.approx(saved[key], abs=1e-4)
    assert refit["intercept"] == pytest.approx(saved["intercept"], abs=1e-4)


def test_model_json_has_no_accuracy_figure():
    text = json.dumps(load_model()).lower()
    assert "accuracy" not in text and "auc" not in text and "score" not in text


def test_danielle_is_not_unlikely_and_beats_the_weak_profile():
    danielle, weak = readiness(DANIELLE_FEATURES), readiness(WEAK_FEATURES)
    assert danielle["label"] != "Unlikely"
    assert danielle["p"] > weak["p"]


def test_weak_profile_is_unlikely():
    assert readiness(WEAK_FEATURES)["label"] == "Unlikely"


def test_rating_and_adjacency_push_readiness_up():
    model = load_model()
    coef = dict(zip(model["features"], model["coef"]))
    assert coef["avg_rating_before"] > 0 and coef["had_adjacent_skill"] > 0


def test_model_gives_more_than_one_label_on_its_training_rows():
    model = load_model()
    labels = {readiness(r, model)["label"] for r in train.load_rows()}
    assert len(labels) > 1
