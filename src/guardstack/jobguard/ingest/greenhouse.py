import html
import logging
from typing import Any
from urllib.parse import quote

import httpx
from bs4 import BeautifulSoup
from pydantic import ValidationError

from guardstack.jobguard.models import JobPosting

logger = logging.getLogger(__name__)


def fetch_raw(board: str) -> dict[str, Any] | list[Any]:
    url = (
        "https://boards-api.greenhouse.io/v1/boards/"
        f"{quote(board, safe='')}/jobs?content=true"
    )
    response = httpx.get(url, timeout=20)
    response.raise_for_status()
    raw: Any = response.json()
    if not isinstance(raw, (dict, list)):
        raise ValueError("Greenhouse response must be a JSON object or list")
    return raw


def parse(raw: dict[str, Any] | list[Any], board: str) -> list[JobPosting]:
    board = board.strip().lower()
    if not isinstance(raw, dict) or not isinstance(raw.get("jobs"), list):
        raise ValueError("Greenhouse response must contain a 'jobs' list")

    postings = []
    for job in raw["jobs"]:
        try:
            if not isinstance(job, dict):
                raise ValueError("Greenhouse job entry must be an object")

            external_id = str(job["id"])
            location_data = job.get("location") or {}
            location = (
                location_data.get("name") if isinstance(location_data, dict) else None
            )
            departments = job.get("departments") or []
            department = (
                departments[0].get("name")
                if departments and isinstance(departments[0], dict)
                else None
            )
            description_html = html.unescape(job["content"])
            description_text = BeautifulSoup(description_html, "html.parser").get_text(
                "\n", strip=True
            )

            postings.append(
                JobPosting(
                    id=f"greenhouse:{board}:{external_id}",
                    source="greenhouse",
                    company=board,
                    external_id=external_id,
                    title=job["title"],
                    location=location,
                    remote=(
                        True if location and "remote" in location.lower() else None
                    ),
                    department=department,
                    url=job["absolute_url"],
                    description_text=description_text,
                    description_html=description_html,
                    posted_at=job.get("first_published"),
                )
            )
        except (KeyError, TypeError, ValueError, ValidationError) as exc:
            job_id = job.get("id") if isinstance(job, dict) else None
            logger.warning("skipping Greenhouse job %s: %s", job_id, exc)
            continue

    return postings
