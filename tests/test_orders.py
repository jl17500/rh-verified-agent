"""The first screen: every open order and its count of proven matches."""
import csv
import json
import re

import pytest

import app as server
from matching import find, load_order, open_orders_board
from skills import DATA_DIR


@pytest.fixture
def client():
    server.app.config["TESTING"] = True
    with server.app.test_client() as c:
        yield c


def _csv_orders():
    with (DATA_DIR / "open_orders.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _as_order(row, base):
    """An open_orders.csv row in job_order.json's shape, so find() can run on it."""
    return {**base, "title": row["title"], "location": row["location"],
            "must_know": [s.strip() for s in row["must_know"].split(";") if s.strip()]}


def test_board_lists_every_open_order_in_file_order():
    rows, board = _csv_orders(), open_orders_board()
    assert [o["order_id"] for o in board] == [r["order_id"] for r in rows]
    for o, r in zip(board, rows):
        assert (o["title"], o["location"], o["opened"]) == (r["title"], r["location"], r["opened"])
        assert o["must_know"] == [s.strip() for s in r["must_know"].split(";") if s.strip()]


def test_each_orders_proven_count_is_what_find_returns_for_that_order():
    base = load_order()
    for o, r in zip(open_orders_board(), _csv_orders()):
        assert o["proven"] == len(find(order=_as_order(r, base))["proven"]), o["order_id"]


def test_the_demo_order_is_o_001_and_has_no_proven_match():
    demo = [o for o in open_orders_board() if o["demo"]]
    assert [o["order_id"] for o in demo] == ["O-001"]
    order = load_order()
    assert (demo[0]["title"], demo[0]["location"], demo[0]["must_know"]) == (order["title"], order["location"], order["must_know"])
    assert demo[0]["proven"] == len(find()["proven"]) == 0


def test_page_data_carries_the_board(client):
    page = client.get("/").get_data(as_text=True)
    data = json.loads(re.search(r'<script id="page-data" type="application/json">(.*?)</script>', page, re.S).group(1))
    assert data["orders"] == open_orders_board()
