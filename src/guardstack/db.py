from typing import Any

import psycopg

from guardstack.config import settings
from guardstack.jobguard.models import ExperienceItem, JobPosting

_UPSERT_POSTINGS = """
INSERT INTO job_postings (
    id, source, company, external_id, title, location, remote, department,
    url, description_text, description_html, posted_at, fetched_at
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (id) DO UPDATE SET
    source = EXCLUDED.source,
    company = EXCLUDED.company,
    external_id = EXCLUDED.external_id,
    title = EXCLUDED.title,
    location = EXCLUDED.location,
    remote = EXCLUDED.remote,
    department = EXCLUDED.department,
    url = EXCLUDED.url,
    description_text = EXCLUDED.description_text,
    description_html = EXCLUDED.description_html,
    posted_at = EXCLUDED.posted_at,
    fetched_at = EXCLUDED.fetched_at
"""

_UPSERT_ITEMS = """
INSERT INTO experience_items (
    id, kind, source, text, skills, metrics, start, "end", evidence_url, tags
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (id) DO UPDATE SET
    kind = EXCLUDED.kind,
    source = EXCLUDED.source,
    text = EXCLUDED.text,
    skills = EXCLUDED.skills,
    metrics = EXCLUDED.metrics,
    start = EXCLUDED.start,
    "end" = EXCLUDED."end",
    evidence_url = EXCLUDED.evidence_url,
    tags = EXCLUDED.tags
"""


def get_conn() -> psycopg.Connection[Any]:
    return psycopg.connect(settings.database_url)


def upsert_postings(conn: psycopg.Connection[Any], postings: list[JobPosting]) -> int:
    rows = [
        (
            posting.id,
            posting.source,
            posting.company,
            posting.external_id,
            posting.title,
            posting.location,
            posting.remote,
            posting.department,
            str(posting.url),
            posting.description_text,
            posting.description_html,
            posting.posted_at,
            posting.fetched_at,
        )
        for posting in postings
    ]
    if not rows:
        return 0

    with conn.cursor() as cursor:
        cursor.executemany(_UPSERT_POSTINGS, rows)
    return len(rows)


def upsert_items(conn: psycopg.Connection[Any], items: list[ExperienceItem]) -> int:
    rows = [
        (
            item.id,
            item.kind,
            item.source,
            item.text,
            item.skills,
            item.metrics,
            item.start,
            item.end,
            str(item.evidence_url) if item.evidence_url else None,
            item.tags,
        )
        for item in items
    ]
    if not rows:
        return 0

    with conn.cursor() as cursor:
        cursor.executemany(_UPSERT_ITEMS, rows)
    return len(rows)
