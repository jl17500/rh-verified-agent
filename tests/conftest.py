import urllib.request

import pytest

from record import load_placements

DANIELLE, JESSICA, MARCUS = "C-1042", "C-1077", "C-1103"
RACHEL = "C-1015"  # O-001's proven match


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Tests never call the network."""
    def refuse(*args, **kwargs):
        raise AssertionError("a test tried to call the network")
    monkeypatch.setattr(urllib.request, "urlopen", refuse)


@pytest.fixture
def placements():
    return load_placements()
