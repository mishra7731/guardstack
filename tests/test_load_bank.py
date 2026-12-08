import pytest

from guardstack.jobguard.bank import load_bank


def test_load_bank_reads_two_items(tmp_path):
    bank_path = tmp_path / "bank.yaml"
    bank_path.write_text(
        """
items:
  - id: role-01
    kind: role
    source: Acme
    text: Built a reliable service
    tags: [swe]
  - id: project-01
    kind: project
    source: Portfolio
    text: Created a data dashboard
    tags: [data]
""".strip(),
        encoding="utf-8",
    )

    items = load_bank(bank_path)

    assert len(items) == 2
    assert [item.id for item in items] == ["role-01", "project-01"]


def test_load_bank_rejects_duplicate_id(tmp_path):
    bank_path = tmp_path / "bank.yaml"
    bank_path.write_text(
        """
items:
  - id: duplicate-01
    kind: role
    source: Acme
    text: Built a first service
  - id: duplicate-01
    kind: role
    source: Acme
    text: Built a second service
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplicate-01"):
        load_bank(bank_path)


def test_load_bank_error_names_item_with_invalid_kind(tmp_path):
    bank_path = tmp_path / "bank.yaml"
    bank_path.write_text(
        """
items:
  - id: invalid-kind-01
    kind: employment
    source: Acme
    text: Built a reliable service
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="invalid-kind-01"):
        load_bank(bank_path)


def test_load_bank_rejects_missing_items_key(tmp_path):
    bank_path = tmp_path / "bank.yaml"
    bank_path.write_text("title: Missing items", encoding="utf-8")

    with pytest.raises(ValueError, match="items"):
        load_bank(bank_path)


def test_load_bank_raises_when_file_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_bank(tmp_path / "nope.yaml")


def test_load_bank_reports_all_errors(tmp_path):
    bank = tmp_path / "bank.yaml"
    bank.write_text(
        "items:\n"
        "  - {id: a, kind: wrong, source: S, text: T, tags: [ai]}\n"
        "  - {id: b, kind: alsowrong, source: S, text: T, tags: [ai]}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError) as exc_info:
        load_bank(bank)
    assert "'a'" in str(exc_info.value)
    assert "'b'" in str(exc_info.value)


def test_load_bank_names_file_on_bad_yaml(tmp_path):
    bank = tmp_path / "bank.yaml"
    bank.write_text("items:\n  - id: a\n    kind: [unclosed\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid YAML"):
        load_bank(bank)


def test_load_bank_reports_duplicate_and_invalid_together(tmp_path):
    bank = tmp_path / "bank.yaml"
    bank.write_text(
        "items:\n"
        "  - {id: a, kind: role, source: S, text: T}\n"
        "  - {id: a, kind: role, source: S, text: T}\n"
        "  - {id: b, kind: wrong, source: S, text: T}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError) as exc_info:
        load_bank(bank)
    message = str(exc_info.value)
    assert "duplicate" in message
    assert "'b'" in message
