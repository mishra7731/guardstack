from pathlib import Path

import pytest

from guardstack.jobguard.bank import load_bank

# FIXTURE_BANKS = sorted(Path("tests/fixtures/banks").glob("*.yaml"))
# REAL_BANK = Path("experience/bank.yaml")
TESTS_DIR = Path(__file__).parent
FIXTURE_BANKS = sorted((TESTS_DIR / "fixtures" / "banks").glob("*.yaml"))
REAL_BANK = TESTS_DIR.parent / "experience" / "bank.yaml"
ALL_BANKS = FIXTURE_BANKS + ([REAL_BANK] if REAL_BANK.exists() else [])


def test_fixture_banks_found():
    assert FIXTURE_BANKS, "no fixture banks found"


@pytest.mark.parametrize("path", ALL_BANKS, ids=lambda p: p.name)
def test_bank_items_validate(path):
    assert load_bank(path)  # every item passes ExperienceItem


@pytest.mark.parametrize("path", ALL_BANKS, ids=lambda p: p.name)
def test_bank_ids_are_unique(path):
    ids = [item.id for item in load_bank(path)]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("path", ALL_BANKS, ids=lambda p: p.name)
def test_every_item_has_a_tag(path):
    untagged = [item.id for item in load_bank(path) if not item.tags]
    assert not untagged, f"items with no tags: {untagged}"


@pytest.mark.parametrize("path", ALL_BANKS, ids=lambda p: p.name)
def test_metrics_are_descriptive(path):
    bad = [
        (item.id, metric)
        for item in load_bank(path)
        for metric in item.metrics
        if not any(ch.isalpha() for ch in metric)
    ]
    assert not bad, f"metrics with no description: {bad}"


@pytest.mark.skipif(not REAL_BANK.exists(), reason="private bank not present")
def test_real_bank_validates():
    items = load_bank(REAL_BANK)
    assert items
    ids = [item.id for item in items]
    assert len(ids) == len(set(ids))
