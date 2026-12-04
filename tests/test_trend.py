"""Demand trend counted from dated open orders, Marcus's first record, the order value, skip-ahead date."""
import csv
from datetime import date, timedelta

import pytest

import app as server
from conftest import DANIELLE, MARCUS
from matching import demand_trend, find, first_record_entry, load_order, order_value
from skills import AS_OF, DATA_DIR

AI = "AI-assisted reconciliation"


@pytest.fixture
def client():
    server.app.config["TESTING"] = True
    with server.app.test_client() as c:
        yield c


def _orders_listing(skill):
    with (DATA_DIR / "open_orders.csv").open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f)
                if skill.casefold() in {s.strip().casefold() for s in r["must_know"].split(";")}]


def test_every_open_order_has_an_opened_date_on_or_before_as_of():
    with (DATA_DIR / "open_orders.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows and all(date.fromisoformat(r["opened"]) <= date.fromisoformat(AS_OF) for r in rows)


def test_trend_counts_match_the_csv():
    rows = _orders_listing(AI)
    six_months_ago = date(2026, 6, 1)  # AS_OF 2026-12-01 minus six months
    assert date.fromisoformat(AS_OF) == date(2026, 12, 1)
    then = sum(date.fromisoformat(r["opened"]) <= six_months_ago for r in rows)
    assert demand_trend(AI) == {"open_now": len(rows), "open_six_months_ago": then, "six_months_ago": "June"}


def test_danielle_carries_the_trend_and_it_agrees_with_demand():
    [danielle] = find()["one_skill_away"]
    assert danielle["trend"] == demand_trend(AI)
    assert danielle["trend"]["open_now"] == danielle["demand"]["open_orders"]


def test_order_value_is_bill_rate_times_hours_times_months():
    order = load_order()
    assert order["rate"] == "$55/hr" and order["terms"].startswith("6")
    assert order_value(order) == 55 * 40 * 52 * 6 / 12 == 57200


def test_page_data_carries_the_order_value_and_skip_ahead_date(client):
    page = client.get("/").get_data(as_text=True)
    assert '"order_value": 57200' in page
    assert f'"skip_ahead_to": "{(date.today() + timedelta(days=14)).isoformat()}"' in page


def test_marcus_first_record_comes_from_his_cached_grade(client):
    body = client.get(f"/first-record/{MARCUS}").get_json()
    task = server._cached("worksample.json")
    graded = server._cached(f"grade_{MARCUS}.json")
    assert body["result"]["score"] == graded["result"]["score"]
    assert body["first_record"] == first_record_entry(MARCUS, task["skill"], graded["result"]["score"])


def test_marcus_misses_a_different_error_than_danielle(client):
    his = client.get(f"/first-record/{MARCUS}").get_json()
    hers = client.get(f"/grade/{DANIELLE}").get_json()
    missed = lambda body: {m["kind"] for m in body["marks"] if m["status"] == "missed"}
    assert missed(his) and missed(hers) and missed(his) != missed(hers)


def test_first_record_is_only_for_someone_new(client):
    assert client.get(f"/first-record/{DANIELLE}").status_code == 404


def test_marcus_still_cannot_be_certified(client):
    assert client.post(f"/certify/{MARCUS}", json={"course_completed": True}).status_code == 409
