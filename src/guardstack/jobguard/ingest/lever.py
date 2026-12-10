import logging
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote

import httpx
from bs4 import BeautifulSoup
from pydantic import ValidationError

from guardstack.jobguard.models import JobPosting

logger = logging.getLogger(__name__)


def fetch_raw(board: str) -> dict[str, Any] | list[Any]:
    url = f"https://api.lever.co/v0/postings/{quote(board, safe='')}?mode=json"
    response = httpx.get(url, timeout=20)
    response.raise_for_status()
    raw: Any = response.json()
    if not isinstance(raw, (dict, list)):
        raise ValueError("Lever response must be a JSON object or list")
    return raw


def parse(raw: dict[str, Any] | list[Any], board: str) -> list[JobPosting]:
    board = board.strip().lower()
    if not isinstance(raw, list):
        raise ValueError("Lever response must be a list of postings")

    postings: list[JobPosting] = []
    for job in raw:
        try:
            if not isinstance(job, dict):
                raise ValueError("Lever posting entry must be an object")

            external_id = str(job["id"])
            categories = job.get("categories") or {}
            if not isinstance(categories, dict):
                raise ValueError("Lever posting categories must be an object")

            sections = []
            for section in job.get("lists") or []:
                if not isinstance(section, dict):
                    continue
                heading = section.get("text") or ""
                body = BeautifulSoup(
                    section.get("content") or "", "html.parser"
                ).get_text("\n", strip=True)
                sections.append(f"{heading}\n{body}".strip())
            list_text = "\n".join(sections)
            description_html = job["description"]
            description_parts = [
                part
                for part in (
                    job.get("descriptionPlain"),
                    list_text,
                    job.get("additionalPlain"),
                )
                if isinstance(part, str) and part.strip()
            ]
            description_text = "\n".join(description_parts)

            workplace_type = job.get("workplaceType")
            remote = (
                True
                if workplace_type == "remote"
                else False
                if workplace_type in {"hybrid", "onsite"}
                else None
            )
            created_at = job.get("createdAt")
            posted_at = (
                datetime.fromtimestamp(created_at / 1000, tz=timezone.utc)
                if created_at is not None
                else None
            )

            postings.append(
                JobPosting(
                    id=f"lever:{board}:{external_id}",
                    source="lever",
                    company=board,
                    external_id=external_id,
                    title=job["text"],
                    location=categories.get("location"),
                    remote=remote,
                    department=categories.get("team"),
                    url=job["hostedUrl"],
                    description_text=description_text,
                    description_html=description_html,
                    posted_at=posted_at,
                )
            )
        except (KeyError, TypeError, ValueError, ValidationError) as exc:
            job_id = job.get("id") if isinstance(job, dict) else None
            logger.warning("skipping Lever job %s: %s", job_id, exc)
            continue

    return postings
