import pytest
from agents.agent_output import AgentOutputSchema
from pydantic import ValidationError

from schemas import (
    LeadAssessment,
    LeadReport,
    LeadRequest,
    OutreachDraft,
    ResearchFinding,
    ResearchSource,
    ReviewResult,
    SearchPlan,
    SearchTask,
)


def make_report() -> LeadReport:
    return LeadReport(
        request={
            "company_url": "https://example.com",
            "service_offering": "Inventory analytics for growing retailers",
        },
        findings=[
            {
                "query": "Example Company retail operations",
                "summary": "Synthetic finding for schema tests.",
                "sources": [
                    {
                        "title": "Example source",
                        "url": "https://example.com/research",
                        "snippet": "Synthetic source text.",
                    }
                ],
            }
        ],
        assessment={
            "company_name": "Example Company",
            "industry": "Retail",
            "summary": "Synthetic assessment for schema tests.",
            "fit_score": 72,
            "opportunities": ["Improve inventory visibility"],
            "risks": ["The available evidence is limited"],
        },
        outreach={
            "subject": "Inventory analytics opportunity",
            "body": "Hello, this synthetic message describes a possible service fit.",
            "language": "English",
        },
        review={"approved": True, "issues": []},
    )


def test_lead_request_defaults_and_normalizes_text() -> None:
    request = LeadRequest(
        company_url="  https://example.com  ",
        service_offering="  Inventory analytics for growing retailers  ",
        language=" German ",
    )

    assert str(request.company_url) == "https://example.com/"
    assert request.service_offering == "Inventory analytics for growing retailers"
    assert request.language == "German"
    assert request.max_searches == 3


def test_required_fields_are_required() -> None:
    with pytest.raises(ValidationError):
        LeadRequest.model_validate({})

    with pytest.raises(ValidationError):
        SearchTask.model_validate({"query": "market"})


def test_text_fields_and_list_items_are_trimmed() -> None:
    source = ResearchSource(
        title="  Example source  ",
        url="https://example.com",
        snippet="  Synthetic source text.  ",
    )
    assessment = LeadAssessment(
        company_name="  Example Company  ",
        industry="  Retail  ",
        summary="  Synthetic assessment.  ",
        fit_score=50,
        opportunities=["  Improve inventory visibility  "],
        risks=[],
    )
    review = ReviewResult(approved=True, issues=["  Needs human review  "])

    assert source.title == "Example source"
    assert source.snippet == "Synthetic source text."
    assert assessment.company_name == "Example Company"
    assert assessment.opportunities == ["Improve inventory visibility"]
    assert review.issues == ["Needs human review"]


@pytest.mark.parametrize(
    ("model", "data"),
    [
        (LeadRequest, {"company_url": "https://example.com"}),
        (LeadRequest, {
            "company_url": "https://example.com",
            "service_offering": "   ",
        }),
        (SearchTask, {"query": "   ", "purpose": "research"}),
        (SearchTask, {"query": "market", "purpose": "   "}),
        (ResearchSource, {"title": "   ", "url": "https://example.com", "snippet": "text"}),
        (ResearchSource, {"title": "title", "url": "https://example.com", "snippet": "   "}),
        (ResearchFinding, {"query": "   ", "summary": "summary", "sources": []}),
        (LeadAssessment, {
            "company_name": "Example",
            "industry": "Retail",
            "summary": " ",
            "fit_score": 50,
            "opportunities": [],
            "risks": [],
        }),
        (LeadAssessment, {
            "company_name": "Example",
            "industry": "Retail",
            "summary": "summary",
            "fit_score": 50,
            "opportunities": ["  "],
            "risks": [],
        }),
        (LeadAssessment, {
            "company_name": "Example",
            "industry": "Retail",
            "summary": "summary",
            "fit_score": 50,
            "opportunities": [],
            "risks": ["  "],
        }),
        (OutreachDraft, {"subject": " ", "body": "body", "language": "English"}),
        (OutreachDraft, {"subject": "subject", "body": " ", "language": "English"}),
        (ReviewResult, {"approved": True, "issues": ["  "]}),
    ],
)
def test_required_text_rejects_empty_or_whitespace(
    model: type, data: dict[str, object]
) -> None:
    with pytest.raises(ValidationError):
        model.model_validate(data)


@pytest.mark.parametrize("language", ["French", "english", "", "  "])
def test_unsupported_languages_are_rejected(language: str) -> None:
    with pytest.raises(ValidationError):
        LeadRequest(
            company_url="https://example.com",
            service_offering="Inventory analytics for retailers",
            language=language,
        )


@pytest.mark.parametrize("url", ["not a url", "ftp://example.com", "https://"])
def test_invalid_urls_are_rejected(url: str) -> None:
    with pytest.raises(ValidationError):
        LeadRequest(
            company_url=url,
            service_offering="Inventory analytics for retailers",
        )


@pytest.mark.parametrize("url", ["http://example.com", "https://example.com"])
def test_research_source_accepts_http_urls(url: str) -> None:
    source = ResearchSource(
        title="Example source",
        url=url,
        snippet="Synthetic source text.",
    )

    assert str(source.url).startswith(url)


@pytest.mark.parametrize("url", ["not a url", "ftp://example.com", "mailto:a@example.com"])
def test_research_source_rejects_non_http_urls(url: str) -> None:
    with pytest.raises(ValidationError):
        ResearchSource(
            title="Example source",
            url=url,
            snippet="Synthetic source text.",
        )


def test_research_finding_url_schema_is_compatible_with_sdk_output() -> None:
    pydantic_schema = ResearchFinding.model_json_schema()
    sdk_schema = AgentOutputSchema(ResearchFinding).json_schema()

    pydantic_url_schema = pydantic_schema["$defs"]["ResearchSource"][
        "properties"
    ]["url"]
    sdk_url_schema = sdk_schema["$defs"]["ResearchSource"]["properties"]["url"]

    for url_schema in (pydantic_url_schema, sdk_url_schema):
        assert url_schema["type"] == "string"
        assert "format" not in url_schema
        assert url_schema["minLength"] == 1
        assert url_schema["maxLength"] == 2083

    assert sdk_schema["additionalProperties"] is False
    assert sdk_schema["$defs"]["ResearchSource"]["additionalProperties"] is False


def test_service_offering_length_boundaries() -> None:
    LeadRequest(
        company_url="https://example.com",
        service_offering="x" * 10,
    )
    LeadRequest(
        company_url="https://example.com",
        service_offering="x" * 2000,
    )

    for offering in ("x" * 9, "x" * 2001):
        with pytest.raises(ValidationError):
            LeadRequest(
                company_url="https://example.com",
                service_offering=offering,
            )


@pytest.mark.parametrize(
    ("field", "length", "valid"),
    [
        ("query", 500, True),
        ("query", 501, False),
        ("purpose", 500, True),
        ("purpose", 501, False),
    ],
)
def test_search_task_text_length_limits(field: str, length: int, valid: bool) -> None:
    data = {"query": "x", "purpose": "y"}
    data[field] = "x" * length

    if valid:
        SearchTask.model_validate(data)
    else:
        with pytest.raises(ValidationError):
            SearchTask.model_validate(data)


@pytest.mark.parametrize(
    ("field", "length", "valid"),
    [
        ("subject", 200, True),
        ("subject", 201, False),
        ("body", 5000, True),
        ("body", 5001, False),
    ],
)
def test_outreach_text_length_limits(field: str, length: int, valid: bool) -> None:
    data = {"subject": "Subject", "body": "Body", "language": "English"}
    data[field] = "x" * length

    if valid:
        OutreachDraft.model_validate(data)
    else:
        with pytest.raises(ValidationError):
            OutreachDraft.model_validate(data)


@pytest.mark.parametrize("max_searches", [1, 8])
def test_search_limit_boundaries_are_valid(max_searches: int) -> None:
    request = LeadRequest(
        company_url="https://example.com",
        service_offering="Inventory analytics for retailers",
        max_searches=max_searches,
    )

    assert request.max_searches == max_searches


@pytest.mark.parametrize("max_searches", [0, 9])
def test_search_limit_out_of_range_is_rejected(max_searches: int) -> None:
    with pytest.raises(ValidationError):
        LeadRequest(
            company_url="https://example.com",
            service_offering="Inventory analytics for retailers",
            max_searches=max_searches,
        )


@pytest.mark.parametrize("max_searches", [True, "3", 3.0])
def test_search_limit_requires_a_strict_integer(max_searches: object) -> None:
    with pytest.raises(ValidationError):
        LeadRequest(
            company_url="https://example.com",
            service_offering="Inventory analytics for retailers",
            max_searches=max_searches,
        )


def test_search_plan_requires_between_one_and_eight_tasks() -> None:
    task = {"query": "retail operations", "purpose": "understand the market"}

    for count in (1, 8):
        plan = SearchPlan(tasks=[task] * count)
        assert len(plan.tasks) == count

    for count in (0, 9):
        with pytest.raises(ValidationError):
            SearchPlan(tasks=[task] * count)


@pytest.mark.parametrize("fit_score", [0, 100])
def test_fit_score_boundaries_are_valid(fit_score: int) -> None:
    assessment = LeadAssessment(
        company_name="Example Company",
        industry="Retail",
        summary="Synthetic assessment.",
        fit_score=fit_score,
        opportunities=[],
        risks=[],
    )

    assert assessment.fit_score == fit_score


@pytest.mark.parametrize("fit_score", [-1, 101, True, "72", 72.0])
def test_fit_score_range_and_type_are_enforced(fit_score: object) -> None:
    with pytest.raises(ValidationError):
        LeadAssessment(
            company_name="Example Company",
            industry="Retail",
            summary="Synthetic assessment.",
            fit_score=fit_score,
            opportunities=[],
            risks=[],
        )


@pytest.mark.parametrize("approved", [1, 0, "true", None])
def test_review_approval_requires_a_strict_boolean(approved: object) -> None:
    with pytest.raises(ValidationError):
        ReviewResult(approved=approved, issues=[])


def test_research_finding_allows_no_sources() -> None:
    finding = ResearchFinding(
        query="Example Company",
        summary="No evidence was available.",
        sources=[],
    )

    assert finding.sources == []


def test_nested_models_are_validated() -> None:
    with pytest.raises(ValidationError):
        ResearchFinding(
            query="Example Company",
            summary="Synthetic finding.",
            sources=[{"title": "Missing URL", "snippet": "Synthetic text"}],
        )

    with pytest.raises(ValidationError):
        SearchPlan(tasks=[{"query": " ", "purpose": "research"}])


def test_models_round_trip_through_json() -> None:
    request = LeadRequest(
        company_url="https://example.com",
        service_offering="Inventory analytics for retailers",
    )

    restored = LeadRequest.model_validate_json(request.model_dump_json())

    assert restored == request


def test_complete_lead_report_uses_synthetic_data() -> None:
    report = make_report()
    restored = LeadReport.model_validate_json(report.model_dump_json())

    assert restored == report
