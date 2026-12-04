"""The completion model: will this contractor finish a 6-month contract, from their own record."""
import csv
import json

import pytest

import app as server
from conftest import DANIELLE, JESSICA, MARCUS
from matching import find, load_candidates
from predict import completion, load_completion_model, readiness_label
from scripts import make_placement_history, train_completion
from skills import DATA_DIR

FEATURES = ["avg_rating_before", "early_exits_before", "extensions_before", "years_experience"]
STRONG = {"avg_rating_before": 4.8, "early_exits_before": 0, "extensions_before": 4, "years_experience": 10}
WEAK = {"avg_rating_before": 3.0, "early_exits_before": 3, "extensions_before": 0, "years_experience": 10}


def _text(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def _record_from_csv(candidate_id):
    """The four features, recounted straight from placements.csv and the résumé years."""
    with (DATA_DIR / "placements.csv").open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["candidate_id"] == candidate_id]
    [cand] = [c for c in load_candidates() if c["candidate_id"] == candidate_id]
    return rows, {
        "avg_rating_before": round(sum(float(r["client_rating"]) for r in rows) / len(rows), 2),
        "early_exits_before": sum(int(r["months_worked"]) < int(r["contract_months"]) for r in rows),
        "extensions_before": sum(r["extended"] == "yes" for r in rows),
        "years_experience": cand["years_experience"],
    }


@pytest.fixture
def client():
    server.app.config["TESTING"] = True
    with server.app.test_client() as c:
        yield c


def test_history_csv_is_reproducible_from_the_script():
    assert _text(DATA_DIR / "placement_history.csv") == make_placement_history.to_csv_text(
        make_placement_history.build_rows())


def test_history_has_no_client_name_age_or_address_column():
    header = _text(DATA_DIR / "placement_history.csv").splitlines()[0].split(",")
    assert header == ["contractor_id", "avg_rating_before", "early_exits_before", "extensions_before",
                      "years_experience", "contract_months", "finished"]
    for banned in ("client", "name", "age", "address", "fit", "personality"):
        assert not any(banned in col for col in header)


def test_model_json_is_reproducible_from_the_history():
    saved = load_completion_model()
    refit = train_completion.fit(train_completion.load_rows())
    assert refit["features"] == saved["features"]
    assert refit["training_rows"] == saved["training_rows"]
    for key in ("coef", "mean", "std"):
        assert refit[key] == pytest.approx(saved[key], abs=1e-4)
    assert refit["intercept"] == pytest.approx(saved["intercept"], abs=1e-4)


def test_model_uses_only_the_four_record_features_on_six_month_rows():
    model = load_completion_model()
    assert model["features"] == FEATURES
    assert model["contract_months"] == 6
    six = [r for r in make_placement_history.build_rows() if int(r["contract_months"]) == 6]
    assert model["training_rows"] == len(six)


def test_model_json_has_no_accuracy_figure():
    text = json.dumps(load_completion_model()).lower()
    assert "accuracy" not in text and "auc" not in text and "score" not in text


def test_a_weak_record_scores_lower_than_a_strong_one():
    assert completion(WEAK)["p"] < completion(STRONG)["p"]


def test_each_extra_early_exit_lowers_the_score():
    ps = [completion({**STRONG, "early_exits_before": n})["p"] for n in range(4)]
    assert ps == sorted(ps, reverse=True) and len(set(ps)) == 4


def test_label_is_the_fixed_threshold_on_the_models_own_p():
    for features in (STRONG, WEAK):
        out = completion(features)
        assert out["label"] == readiness_label(out["p"])


@pytest.mark.parametrize("candidate_id", [DANIELLE, JESSICA])
def test_find_label_is_the_models_own_output_on_their_record(candidate_id):
    _, features = _record_from_csv(candidate_id)
    result = find()
    [entry] = [e for g in ("one_skill_away", "not_proven") for e in result[g] if e["candidate_id"] == candidate_id]
    expected = completion(features)
    assert (entry["completion"]["p"], entry["completion"]["label"]) == (expected["p"], expected["label"])


def test_endpoint_carries_the_same_labels(client):
    body = client.get("/one-skill-away").get_json()
    [danielle] = body["one_skill_away"]
    [jessica] = body["not_proven"]
    for entry, cid in ((danielle, DANIELLE), (jessica, JESSICA)):
        expected = completion(_record_from_csv(cid)[1])
        assert entry["completion"]["label"] == expected["label"]
        assert entry["completion"]["p"] == expected["p"]


@pytest.mark.parametrize("candidate_id", [DANIELLE, JESSICA])
def test_reason_counts_finished_contracts_from_placements_csv(candidate_id):
    rows, _ = _record_from_csv(candidate_id)
    finished = sum(int(r["months_worked"]) >= int(r["contract_months"]) for r in rows)
    result = find()
    [entry] = [e for g in ("one_skill_away", "not_proven") for e in result[g] if e["candidate_id"] == candidate_id]
    assert entry["completion"]["reason"] == f"Finished {finished} of {len(rows)} contracts"


def test_marcus_has_no_record_so_no_completion_label():
    [marcus] = find()["new_to_rh"]
    assert marcus["candidate_id"] == MARCUS and "completion" not in marcus
