import pytest

from record import load_placements

DANIELLE, JESSICA, MARCUS = "C-1042", "C-1077", "C-1103"


@pytest.fixture
def placements():
    return load_placements()
