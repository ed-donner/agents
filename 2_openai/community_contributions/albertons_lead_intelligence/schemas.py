"""Pydantic schemas for lead research and outreach data."""

from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    HttpUrl,
    StrictBool,
    WithJsonSchema,
)


def _strip_text(value: object) -> object:
    """Trim text before validating URL and language values."""
    if isinstance(value, str):
        return value.strip()
    return value


SupportedLanguage = Annotated[
    Literal["English", "German", "Hungarian", "Serbian"],
    BeforeValidator(_strip_text),
]
LeadUrl = Annotated[
    HttpUrl,
    BeforeValidator(_strip_text),
    WithJsonSchema({"type": "string", "minLength": 1, "maxLength": 2083}),
]
NonEmptyText = Annotated[str, Field(min_length=1)]


class SchemaModel(BaseModel):
    """Shared string normalization for schema fields and list items."""

    model_config = ConfigDict(str_strip_whitespace=True)


class LeadRequest(SchemaModel):
    company_url: LeadUrl
    service_offering: str = Field(min_length=10, max_length=2000)
    language: SupportedLanguage = "English"
    max_searches: int = Field(default=3, strict=True, ge=1, le=8)


class SearchTask(SchemaModel):
    query: NonEmptyText = Field(max_length=500)
    purpose: NonEmptyText = Field(max_length=500)


class SearchPlan(SchemaModel):
    tasks: list[SearchTask] = Field(min_length=1, max_length=8)


class ResearchSource(SchemaModel):
    title: NonEmptyText
    url: LeadUrl
    snippet: NonEmptyText


class ResearchFinding(SchemaModel):
    query: NonEmptyText
    summary: NonEmptyText
    sources: list[ResearchSource]


class LeadAssessment(SchemaModel):
    company_name: NonEmptyText
    industry: NonEmptyText
    summary: NonEmptyText
    fit_score: int = Field(
        strict=True,
        ge=0,
        le=100,
        description="Estimated service compatibility, not purchase probability.",
    )
    opportunities: list[NonEmptyText]
    risks: list[NonEmptyText]


class OutreachDraft(SchemaModel):
    subject: NonEmptyText = Field(max_length=200)
    body: NonEmptyText = Field(max_length=5000)
    language: SupportedLanguage


class ReviewResult(SchemaModel):
    approved: StrictBool
    issues: list[NonEmptyText]


class LeadReport(SchemaModel):
    request: LeadRequest
    findings: list[ResearchFinding]
    assessment: LeadAssessment
    outreach: OutreachDraft
    review: ReviewResult
