import copy
import json

import pytest

from record import load_placements
from skills import DATA_DIR

DANIELLE, JESSICA, MARCUS = "C-1042", "C-1077", "C-1103"


def _load(candidate_id: str) -> dict:
    return json.loads((DATA_DIR / "claims" / f"{candidate_id}.json").read_text(encoding="utf-8"))


@pytest.fixture
def claims():
    """Fresh deep copies of the hand-written claims, so tests can mutate them."""
    return lambda candidate_id: copy.deepcopy(_load(candidate_id))


@pytest.fixture
def placements():
    return load_placements()


@pytest.fixture
def client():
    import app as server
    server.CERTIFIED.clear()
    server.app.config["TESTING"] = True
    with server.app.test_client() as c:
        yield c
    server.CERTIFIED.clear()
