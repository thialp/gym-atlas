from pathlib import Path

import pytest
from gym_atlas.build import build_database


@pytest.fixture
def con():
    connection = build_database()
    yield connection
    connection.close()


FIXTURE_SAMPLES = Path(__file__).resolve().parent / "fixtures" / "samples"


@pytest.fixture
def con_fixture():
    """Database built with the test fixture gym as the sample input."""
    connection = build_database(samples_dir=str(FIXTURE_SAMPLES))
    yield connection
    connection.close()
