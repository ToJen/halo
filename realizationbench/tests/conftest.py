import json
from pathlib import Path

import pytest

SEEDS = Path(__file__).resolve().parent.parent / "seeds" / "reference_examples.jsonl"


def load_seeds() -> list[dict]:
    return [json.loads(line) for line in SEEDS.read_text().splitlines() if line.strip()]


@pytest.fixture(scope="session")
def seeds() -> list[dict]:
    return load_seeds()


@pytest.fixture(scope="session")
def by_id(seeds) -> dict[str, dict]:
    return {row["id"]: row for row in seeds}
