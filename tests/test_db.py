from datetime import date, datetime, timezone

from guardstack import db
from guardstack.jobguard.models import ExperienceItem, JobPosting


class FakeCursor:
    def __init__(self):
        self.sql = None
        self.rows = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def executemany(self, sql, rows):
        self.sql = sql
        self.rows = rows


class FakeConnection:
    def __init__(self):
        self.fake_cursor = FakeCursor()

    def cursor(self):
        return self.fake_cursor


def test_get_conn_uses_central_database_setting(monkeypatch):
    expected_url = "postgresql://example/db"
    monkeypatch.setattr(db.settings, "database_url", expected_url)
    monkeypatch.setattr(db.psycopg, "connect", lambda url: url)

    assert db.get_conn() == expected_url


def test_upsert_postings_passes_values_and_updates_fetched_at():
    conn = FakeConnection()
    posting = JobPosting(
        id="lever:acme:123",
        source="lever",
        company="acme",
        external_id="123",
        title="Engineer",
        url="https://jobs.example.com/123",
        description_text="Build software",
        fetched_at=datetime(2026, 12, 14, tzinfo=timezone.utc),
    )

    assert db.upsert_postings(conn, [posting]) == 1
    assert "ON CONFLICT (id) DO UPDATE SET" in conn.fake_cursor.sql
    assert "fetched_at = EXCLUDED.fetched_at" in conn.fake_cursor.sql
    assert "%s" in conn.fake_cursor.sql
    assert conn.fake_cursor.rows == [
        (
            "lever:acme:123",
            "lever",
            "acme",
            "123",
            "Engineer",
            None,
            None,
            None,
            "https://jobs.example.com/123",
            "Build software",
            None,
            None,
            datetime(2026, 12, 14, tzinfo=timezone.utc),
        )
    ]


def test_upsert_items_quotes_end_and_converts_evidence_url():
    conn = FakeConnection()
    item = ExperienceItem(
        id="role-01",
        kind="role",
        source="Acme",
        text="Built a service",
        skills=["python"],
        metrics=["handled 10 jobs"],
        start=date(2024, 1, 1),
        end=date(2024, 12, 31),
        evidence_url="https://github.com/acme/project",
        tags=["swe"],
    )

    assert db.upsert_items(conn, [item]) == 1
    assert '"end"' in conn.fake_cursor.sql
    assert '"end" = EXCLUDED."end"' in conn.fake_cursor.sql
    assert conn.fake_cursor.rows[0][8] == "https://github.com/acme/project"


def test_upsert_functions_return_zero_without_opening_cursor():
    class NoCursorConnection:
        def cursor(self):
            raise AssertionError("cursor should not be opened for empty input")

    conn = NoCursorConnection()

    assert db.upsert_postings(conn, []) == 0
    assert db.upsert_items(conn, []) == 0
