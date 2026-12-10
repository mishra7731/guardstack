import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from guardstack.jobguard.ingest import greenhouse, lever

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def load_fixture(name: str):
    return json.loads((FIXTURE_DIR / name).read_text(encoding="utf-8"))


def test_greenhouse_parse_maps_fields_and_unescapes_html():
    raw = {
        "jobs": [
            {
                "id": 123,
                "title": "Engineer",
                "location": {"name": "Remote - US"},
                "departments": [{"name": "Engineering"}],
                "absolute_url": "https://boards.greenhouse.io/acme/jobs/123",
                "first_published": "2025-01-02T03:04:05Z",
                "content": "&lt;p&gt;Build &amp;amp; test&lt;/p&gt;",
            }
        ]
    }

    [posting] = greenhouse.parse(raw, "acme")

    assert posting.id == "greenhouse:acme:123"
    assert posting.remote is True
    assert posting.department == "Engineering"
    assert posting.description_html == "<p>Build &amp; test</p>"
    assert posting.description_text == "Build & test"


def test_greenhouse_parse_uses_none_for_unspecified_remote():
    raw = {
        "jobs": [
            {
                "id": 123,
                "title": "Engineer",
                "location": {"name": "Salt Lake City"},
                "absolute_url": "https://boards.greenhouse.io/acme/jobs/123",
                "content": "<p>Build software</p>",
            }
        ]
    }

    [posting] = greenhouse.parse(raw, "acme")

    assert posting.remote is None


def test_lever_parse_maps_workplace_type_and_timestamp():
    raw = [
        {
            "id": "abc-123",
            "text": "Engineer",
            "categories": {"location": "Remote", "team": "Platform"},
            "hostedUrl": "https://jobs.lever.co/acme/abc-123",
            "createdAt": 1735787045000,
            "workplaceType": "hybrid",
            "description": "<p>Build software</p>",
            "descriptionPlain": "Build software",
            "lists": [{"text": "Requirements", "content": "<ul><li>Python</li></ul>"}],
            "additionalPlain": "Benefits included",
        }
    ]

    [posting] = lever.parse(raw, "acme")

    assert posting.id == "lever:acme:abc-123"
    assert posting.remote is False
    assert posting.department == "Platform"
    assert posting.description_text == (
        "Build software\nRequirements\nPython\nBenefits included"
    )
    assert posting.posted_at == datetime.fromtimestamp(
        1735787045000 / 1000, tz=timezone.utc
    )


def test_fetch_raw_raises_for_http_errors(monkeypatch):
    class Response:
        def raise_for_status(self):
            raise RuntimeError("HTTP error")

        def json(self):
            return {"jobs": []}

    def fake_get(url, *, timeout):
        assert timeout == 20
        assert url.endswith("/acme/jobs?content=true")
        return Response()

    monkeypatch.setattr(greenhouse.httpx, "get", fake_get)

    with pytest.raises(RuntimeError, match="HTTP error"):
        greenhouse.fetch_raw("acme")


def test_fixture_posting_counts_match_parsed_counts():
    greenhouse_raw = load_fixture("greenhouse_sample.json")
    lever_raw = load_fixture("lever_sample.json")

    assert len(greenhouse.parse(greenhouse_raw, "ScaleAI")) == len(
        greenhouse_raw["jobs"]
    )
    assert len(lever.parse(lever_raw, "DeleteMe")) == len(lever_raw)


def test_fixture_descriptions_are_clean_text_and_html():
    greenhouse_posts = greenhouse.parse(
        load_fixture("greenhouse_sample.json"), "ScaleAI"
    )
    lever_posts = lever.parse(load_fixture("lever_sample.json"), "DeleteMe")

    assert all("<" not in posting.description_text for posting in greenhouse_posts)
    assert all("<" not in posting.description_text for posting in lever_posts)
    assert all(
        "&lt;" not in (posting.description_html or "") for posting in greenhouse_posts
    )


def test_first_lever_list_heading_is_in_description_text():
    raw = load_fixture("lever_sample.json")
    postings = lever.parse(raw, "DeleteMe")

    first_heading = raw[0]["lists"][0]["text"]
    assert first_heading in postings[0].description_text


def test_mapped_fixture_jobs_have_expected_values_and_lowercase_ids():
    greenhouse_posts = greenhouse.parse(
        load_fixture("greenhouse_sample.json"), "ScaleAI"
    )
    lever_posts = lever.parse(load_fixture("lever_sample.json"), "DeleteMe")

    greenhouse_post = next(
        post for post in greenhouse_posts if post.external_id == "4720573005"
    )
    assert greenhouse_post.id == "greenhouse:scaleai:4720573005"
    assert greenhouse_post.title == "Frontier Agents Engineer (Applied AI)"
    assert greenhouse_post.location == "San Francisco, CA"
    assert greenhouse_post.remote is None
    assert greenhouse_post.department == "Enterprise Engineering"
    assert str(greenhouse_post.url) == (
        "https://job-boards.greenhouse.io/scaleai/jobs/4720573005"
    )
    assert greenhouse_post.posted_at.isoformat() == "2026-07-31T19:25:12-04:00"

    lever_post = next(
        post
        for post in lever_posts
        if post.external_id == "8667ee32-1e6f-48c3-a6d7-59badf83a2bc"
    )
    assert lever_post.id == ("lever:deleteme:8667ee32-1e6f-48c3-a6d7-59badf83a2bc")
    assert lever_post.title == "Senior Software Engineer"
    assert lever_post.location == "United States"
    assert lever_post.remote is True
    assert lever_post.department == "Engineering"
    assert str(lever_post.url) == (
        "https://jobs.lever.co/deleteme/8667ee32-1e6f-48c3-a6d7-59badf83a2bc"
    )
    assert lever_post.posted_at == datetime(
        2026, 12, 9, 1, 44, 25, 693000, tzinfo=timezone.utc
    )


def test_lever_skips_bad_job_and_logs_warning(caplog):
    raw = [
        {
            "id": "good-1",
            "text": "Engineer",
            "hostedUrl": "https://jobs.lever.co/acme/good-1",
            "description": "<p>x</p>",
            "descriptionPlain": "Real description",
        },
        {
            "id": "bad-1",
            "text": "Missing URL",
            "description": "<p>x</p>",
            "descriptionPlain": "Real description",
        },
    ]
    postings = lever.parse(raw, "acme")
    assert [p.external_id for p in postings] == ["good-1"]
    assert "bad-1" in caplog.text
