from pathlib import Path

import pytest
import yaml

from guardstack.jobguard.models import ExperienceItem

FIXTURE_BANKS = sorted(Path("tests/fixtures/banks").glob("*.yaml"))
REAL_BANK = Path("experience/bank.yaml")


def load_items(path: Path) -> list[ExperienceItem]:
    data = yaml.safe_load(path.read_text())
    return [ExperienceItem.model_validate(item) for item in data["items"]]


@pytest.mark.parametrize("path", FIXTURE_BANKS, ids=lambda p: p.name)
def test_bank_items_validate(path):
    assert load_items(path)  # every item passes ExperienceItem


@pytest.mark.parametrize("path", FIXTURE_BANKS, ids=lambda p: p.name)
def test_bank_ids_are_unique(path):
    ids = [item.id for item in load_items(path)]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("path", FIXTURE_BANKS, ids=lambda p: p.name)
def test_every_item_has_a_tag(path):
    untagged = [item.id for item in load_items(path) if not item.tags]
    assert not untagged, f"items with no tags: {untagged}"


@pytest.mark.parametrize("path", FIXTURE_BANKS, ids=lambda p: p.name)
def test_metrics_are_descriptive(path):
    bad = [
        (item.id, metric)
        for item in load_items(path)
        for metric in item.metrics
        if not any(ch.isalpha() for ch in metric)
    ]
    assert not bad, f"metrics with no description: {bad}"


@pytest.mark.skipif(not REAL_BANK.exists(), reason="private bank not present")
def test_real_bank_validates():
    items = load_items(REAL_BANK)
    assert items
    ids = [item.id for item in items]
    assert len(ids) == len(set(ids))
