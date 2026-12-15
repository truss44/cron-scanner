from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def sample_crontab() -> Path:
    return ROOT / "sample_crontab.txt"


@pytest.fixture
def demo_crontab() -> Path:
    return ROOT / "docs" / "screenshots" / "demo_crontab.txt"
