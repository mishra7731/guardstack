import psycopg
import pytest

from guardstack.db import get_conn, upsert_postings
from guardstack.jobguard.models import JobPosting


def db_available() -> bool:
    try:
        get_conn().close()
        return True
    except psycopg.OperationalError:
        return False


pytestmark = pytest.mark.skipif(not db_available(), reason="Postgres not running")


def test_upsert_postings_updates_instead_of_duplicating():
    posting = JobPosting(
        id="lever:testco:int-1",
        source="lever",
        company="testco",
        external_id="int-1",
        title="Original title",
        url="https://jobs.example.com/int-1",
        description_text="Build software",
    )
    updated = posting.model_copy(update={"title": "Updated title"})

    conn = get_conn()
    try:
        upsert_postings(conn, [posting])
        upsert_postings(conn, [updated])
        with conn.cursor() as cur:
            cur.execute(
                "SELECT count(*), max(title) FROM job_postings WHERE id = %s",
                (posting.id,),
            )
            count, title = cur.fetchone()
        assert count == 1
        assert title == "Updated title"
    finally:
        conn.rollback()
        conn.close()
