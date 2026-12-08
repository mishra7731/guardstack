from guardstack.core.text import normalize_text


def test_normalize_text_none_stays_none():
    assert normalize_text(None) is None


def test_normalize_text_nan_becomes_none():
    assert normalize_text(float("nan")) is None


def test_normalize_text_whitespace_becomes_none():
    assert normalize_text(" ") is None


def test_normalize_text_replaces_unicode_line_separator():
    assert normalize_text("a\u2028b") == "a\nb"
