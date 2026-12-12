import pytest
from pydantic import ValidationError

from guardrails.output_guardrails import (
    validate_assessment,
    validate_lead_report,
    validate_outreach_draft,
    validate_research_results,
    validate_review_result,
    validate_search_plan,
)
from schemas import (
    LeadAssessment,
    LeadReport,
    LeadRequest,
    OutreachDraft,
    ResearchFinding,
    ReviewResult,
    SearchPlan,
    SearchTask,
)


def make_request(max_searches: int = 2) -> LeadRequest:
    return LeadRequest(
        company_url="https://example.com",
        service_offering="Inventory analytics for growing retailers",
        max_searches=max_searches,
    )


def make_plan(count: int = 2) -> SearchPlan:
    return SearchPlan(
        tasks=[
            SearchTask(
                query=f"Research query {index}",
                purpose=f"Find evidence for topic {index}",
            )
            for index in range(count)
        ]
    )


def make_findings() -> list[ResearchFinding]:
    return [
        ResearchFinding(
            query=f"Research query {index}",
            summary=f"Synthetic evidence summary {index}.",
            sources=[],
        )
        for index in range(2)
    ]


def make_assessment(fit_score: int = 50) -> LeadAssessment:
    return LeadAssessment(
        company_name="Example Company",
        industry="Retail",
        summary="Synthetic evidence-based assessment.",
        fit_score=fit_score,
        opportunities=["A possible use case"],
        risks=["Evidence remains limited"],
    )


def make_draft(language: str = "English") -> OutreachDraft:
    return OutreachDraft(
        subject="A possible inventory analytics fit",
        body="If this is relevant, would a brief conversation be useful?",
        language=language,
    )


def make_report(
    *,
    findings: list[ResearchFinding] | None = None,
    fit_score: int = 50,
    language: str = "English",
    review: ReviewResult | None = None,
) -> LeadReport:
    return LeadReport(
        request=make_request(),
        findings=findings if findings is not None else make_findings(),
        assessment=make_assessment(fit_score),
        outreach=make_draft(language),
        review=review or ReviewResult(approved=True, issues=[]),
    )


def test_validate_search_plan_enforces_request_specific_limit() -> None:
    request = make_request(max_searches=1)
    valid_plan = make_plan(count=1)
    oversized_plan = make_plan(count=2)

    assert validate_search_plan(request, valid_plan) == valid_plan

    with pytest.raises(ValueError, match="search limit"):
        validate_search_plan(request, oversized_plan)


def test_validate_research_results_checks_count_and_query_order() -> None:
    plan = make_plan()
    findings = make_findings()

    assert validate_research_results(plan, findings) == findings

    with pytest.raises(ValueError, match="count"):
        validate_research_results(plan, findings[:1])

    reversed_findings = list(reversed(findings))
    with pytest.raises(ValueError, match="planned query"):
        validate_research_results(plan, reversed_findings)


def test_validate_research_results_rejects_invalid_finding_structure() -> None:
    with pytest.raises(ValidationError):
        validate_research_results(
            make_plan(count=1),
            [{"query": "Research query 0", "summary": "Missing sources"}],
        )


@pytest.mark.parametrize("fit_score", [0, 100])
def test_validate_assessment_accepts_score_boundaries(fit_score: int) -> None:
    assessment = make_assessment(fit_score)

    assert validate_assessment(assessment) == assessment


def test_validate_assessment_rejects_out_of_range_constructed_score() -> None:
    invalid_assessment = LeadAssessment.model_construct(
        company_name="Example Company",
        industry="Retail",
        summary="Invalid score for guardrail test.",
        fit_score=101,
        opportunities=[],
        risks=[],
    )

    with pytest.raises(ValidationError):
        validate_assessment(invalid_assessment)


def test_validate_outreach_draft_enforces_requested_language() -> None:
    request = make_request()
    matching_draft = make_draft("English")
    mismatching_draft = make_draft("German")

    assert validate_outreach_draft(request, matching_draft) == matching_draft

    with pytest.raises(ValueError, match="language"):
        validate_outreach_draft(request, mismatching_draft)


def test_validate_review_result_enforces_approval_consistency() -> None:
    approved = ReviewResult(approved=True, issues=[])
    rejected = ReviewResult(approved=False, issues=["Unsupported claim"])

    assert validate_review_result(approved) == approved
    assert validate_review_result(rejected) == rejected

    with pytest.raises(ValueError, match="empty issues list"):
        validate_review_result(
            ReviewResult(approved=True, issues=["A problem remains"])
        )
    with pytest.raises(ValueError, match="at least one issue"):
        validate_review_result(ReviewResult(approved=False, issues=[]))


def test_validate_lead_report_checks_structure_and_cross_field_consistency() -> None:
    report = make_report(
        review=ReviewResult(
            approved=False,
            issues=["A claim needs supporting evidence"],
        )
    )

    validated = validate_lead_report(report)

    assert validated == report
    assert validated.review.approved is False
    assert validated.review.issues


def test_validate_lead_report_rejects_incomplete_or_inconsistent_report() -> None:
    with pytest.raises(ValidationError):
        validate_lead_report({"request": make_request().model_dump()})

    wrong_language_report = make_report(language="German")
    with pytest.raises(ValueError, match="language"):
        validate_lead_report(wrong_language_report)

    too_many_findings_report = make_report(
        findings=make_findings() + [make_findings()[0]]
    )
    with pytest.raises(ValueError, match="search limit"):
        validate_lead_report(too_many_findings_report)
