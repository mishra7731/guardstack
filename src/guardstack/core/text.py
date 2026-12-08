import math
from typing import Any


def normalize_text(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, str):
        normalized = value.replace("\u2028", "\n").replace("\u2029", "\n").strip()
        return normalized or None
    return value
