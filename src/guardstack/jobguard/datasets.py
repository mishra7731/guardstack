from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from guardstack.core.text import normalize_text

OPTIONAL_TEXT_FIELDS = (
    "location",
    "department",
    "salary_range",
    "company_profile",
    "description",
    "requirements",
    "benefits",
    "employment_type",
    "required_experience",
    "required_education",
    "industry",
    "function",
)


class KaggleJobRow(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    job_id: int | None = Field(default=None, ge=1)
    title: str = Field(min_length=1)
    location: str | None = None
    department: str | None = None
    salary_range: str | None = None
    company_profile: str | None = None
    description: str | None = None
    requirements: str | None = None
    benefits: str | None = None
    telecommuting: bool | None = None
    has_company_logo: bool | None = None
    has_questions: bool | None = None
    employment_type: str | None = None
    required_experience: str | None = None
    required_education: str | None = None
    industry: str | None = None
    function: str | None = None
    fraudulent: bool

    @model_validator(mode="before")
    @classmethod
    def normalize_optional_text(cls, data: Any) -> Any:
        if not isinstance(data, Mapping):
            return data

        normalized = dict(data)
        for field_name in OPTIONAL_TEXT_FIELDS:
            if field_name in normalized:
                normalized[field_name] = normalize_text(normalized[field_name])
        return normalized
