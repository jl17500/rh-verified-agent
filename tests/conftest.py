import copy
import json

import pytest

from checks import DATA_DIR


def _load(key: str) -> dict:
    return json.loads((DATA_DIR / "claims" / f"{key}.json").read_text(encoding="utf-8"))


@pytest.fixture
def claims():
    """Fresh deep copies of the hand-written claims, so tests can mutate them."""
    return lambda key: copy.deepcopy(_load(key))
