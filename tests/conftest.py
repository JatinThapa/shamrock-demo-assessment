import json
from pathlib import Path

import pytest

SAMPLES = Path(__file__).resolve().parent.parent / "data" / "samples"


@pytest.fixture
def sample():
    def load(name):
        return json.loads((SAMPLES / name).read_text())
    return load
