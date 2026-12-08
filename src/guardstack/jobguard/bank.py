from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from guardstack.jobguard.models import ExperienceItem


def load_bank(path: Path) -> list[ExperienceItem]:
    try:
        data: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"{path}: invalid YAML: {exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError("Experience bank must contain an 'items' list")

    items: list[ExperienceItem] = []
    seen_ids: set[str] = set()
    errors: list[str] = []

    for entry in data["items"]:
        item_id = (
            entry.get("id", "<missing>") if isinstance(entry, dict) else "<missing>"
        )
        try:
            item = ExperienceItem.model_validate(entry)
        except ValidationError as exc:
            errors.append(f"{item_id!r}: {exc}")
            continue

        if item.id in seen_ids:
            errors.append(f"{item.id!r}: duplicate id")
            continue

        seen_ids.add(item.id)
        items.append(item)

    if errors:
        raise ValueError("Invalid experience items:\n" + "\n".join(errors))

    return items
