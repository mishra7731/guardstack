from datetime import UTC, date, datetime
from typing import Any, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)

from guardstack.core.text import normalize_text


class JobPosting(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str
    source: Literal["greenhouse", "lever", "manual"]
    company: str
    external_id: str
    title: str = Field(min_length=1)
    location: str | None = None
    remote: bool | None = None
    department: str | None = None
    url: HttpUrl
    description_text: str = Field(min_length=1)
    description_html: str | None = None
    posted_at: datetime | None = None
    fetched_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC)
    )

    @field_validator("description_text", mode="before")
    @classmethod
    def clean_description(cls, value: Any) -> Any:        
        return normalize_text(value)
    
    @model_validator(mode="after")
    def validate_stable_id(self) -> Self:
        expected_id = f"{self.source}:{self.company}:{self.external_id}"
        if self.id != expected_id:
            raise ValueError(
                f"id must be the stable key {expected_id!r}"
            )
        return self

class ExperienceItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str
    kind: Literal["role", "project", "education", "leadership", "certification"]
    source: str = Field(min_length=1)                     
    text: str = Field(min_length=1) 
    skills: list[str] = Field(default_factory=list)
    metrics: list[str] = Field(default_factory=list)
    start: date | None = None
    end: date | None = None
    evidence_url: HttpUrl | None = None
    tags: list[
        Literal["ai", "swe", "data", "data-eng", "security", "it", "qa"]
    ] = Field(default_factory=list)

    @field_validator("skills")
    @classmethod
    def normalize_skills(cls, values: list[str]) -> list[str]:
        return [v.strip().lower() for v in values if v.strip()]

    @field_validator("tags", mode="before")
    @classmethod
    def normalize_tags(cls, values: list[str]) -> list[str]:
        return [v.strip().lower() for v in values if v.strip()]
    
    @model_validator(mode="after")                      
    def validate_date_order(self) -> Self:               
        if self.start and self.end and self.end < self.start:            
            raise ValueError("end date cannot be before start date")      
        return self   

