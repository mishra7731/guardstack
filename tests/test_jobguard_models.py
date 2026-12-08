from datetime import UTC

import pytest
from pydantic import ValidationError

from guardstack.jobguard.models import ExperienceItem, JobPosting


def test_job_posting_accepts_inference_fields_and_sets_fetched_at():
    posting = JobPosting.model_validate(
        {
            "id": "lever:acme:123",
            "source": "lever",
            "company": "acme",
            "external_id": "123",
            "title": "QA Engineer",
            "location": None,
            "remote": True,
            "department": "Engineering",
            "url": "https://jobs.example.com/acme/123",
            "description_text": "Build and maintain automated tests.",
            "description_html": "<p>Build and maintain automated tests.</p>",
        }
    )

    assert posting.remote is True
    assert posting.fetched_at.tzinfo == UTC


def test_job_posting_rejects_wrong_stable_id_and_extra_fields():
    with_values = {
        "id": "wrong:acme:123",
        "source": "lever",
        "company": "acme",
        "external_id": "123",
        "title": "QA Engineer",
        "url": "https://jobs.example.com/acme/123",
        "description_text": "Build and maintain automated tests.",
    }

    try:
        JobPosting.model_validate(with_values)
    except ValidationError:
        pass
    else:
        raise AssertionError("a mismatched stable id should be rejected")

    with_values["id"] = "lever:acme:123"
    with_values["unknown_field"] = "value"

    try:
        JobPosting.model_validate(with_values)
    except ValidationError:
        pass
    else:
        raise AssertionError("unexpected fields should be rejected")


def test_experience_item_normalizes_skills():
    item = ExperienceItem(
        id="enosis-ci-01",
        kind="role",
        source="Enosis Solutions — Software QA Engineer",
        text="Cut regression time 40%",
        skills=["PyTHON", "  CI/CD  "],
        metrics=["cut regression time 40%"],
        tags=["qa", "ai"],
    )

    assert item.skills == ["python", "ci/cd"]
    assert item.start is None
    assert item.end is None


def test_job_posting_rejects_empty_title():
    with pytest.raises(ValidationError):
        JobPosting.model_validate(
            {
                "id": "lever:acme:1",
                "source": "lever",
                "company": "acme",
                "external_id": "1",
                "title": "   ",
                "url": "https://jobs.example.com/1",
                "description_text": "Real description.",
            }
        )


def test_experience_item_rejects_end_before_start():
    with pytest.raises(ValidationError):
        ExperienceItem(
            id="x-01",
            kind="role",
            source="Acme",
            text="Did a thing",
            start="2024-05-01",
            end="2023-01-01",
        )


def test_experience_item_rejects_misspelled_tag():
    with pytest.raises(ValidationError):
        ExperienceItem(
            id="x-02",
            kind="role",
            source="Acme",
            text="Did a thing",
            tags=["secuirty"],
        )


def test_experience_item_lowercases_tags():
    item = ExperienceItem(
        id="x-03",
        kind="role",
        source="Acme",
        text="Did a thing",
        tags=["AI", " Security "],
    )
    assert item.tags == ["ai", "security"]


def test_certification_kind_validates():
    item = ExperienceItem(
        id="security-plus-2021",
        kind="certification",
        source="CompTIA",
        text="Earned CompTIA Security+ certification",
        skills=["comptia-security-plus"],
        tags=["security", "it"],
    )

    assert item.kind == "certification"


def test_description_text_normalizes_unicode_line_separator():
    posting = JobPosting.model_validate(
        {
            "id": "lever:acme:1",
            "source": "lever",
            "company": "acme",
            "external_id": "1",
            "title": "QA Engineer",
            "url": "https://jobs.example.com/1",
            "description_text": "Build\u2028secure tests",
        }
    )

    assert "\u2028" not in posting.description_text
    assert posting.description_text == "Build\nsecure tests"


def test_description_text_rejects_cleaned_empty_text():
    with pytest.raises(ValidationError):
        JobPosting.model_validate(
            {
                "id": "lever:acme:1",
                "source": "lever",
                "company": "acme",
                "external_id": "1",
                "title": "QA Engineer",
                "url": "https://jobs.example.com/1",
                "description_text": "\u2028 ",
            }
        )
