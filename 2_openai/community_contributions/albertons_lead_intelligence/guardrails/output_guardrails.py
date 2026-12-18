"""Deterministic validation for agent and pipeline outputs."""

from pydantic import BaseModel

from guardrails.input_guardrails import validate_lead_request
from schemas import (
    LeadAssessment,
    LeadReport,
    LeadRequest,
    OutreachDraft,
    ResearchFinding,
    ReviewResult,
    SearchPlan,
)


def _validation_data(value: object) -> object:
    """Revalidate existing Pydantic instances instead of trusting their state."""
    if isinstance(value, BaseModel):
        return value.model_dump(mode="python", warnings=False)
    return value


def validate_search_plan(
    request: LeadRequest,
    plan: object,
) -> SearchPlan:
    """Validate a plan and enforce its request-specific task limit."""
    validated_request = validate_lead_request(request)
    validated_plan = SearchPlan.model_validate(_validation_data(plan))
    if len(validated_plan.tasks) > validated_request.max_searches:
        raise ValueError("Search plan exceeds the requested search limit.")
    return validated_plan


def validate_research_results(
    plan: SearchPlan,
    findings: object,
) -> list[ResearchFinding]:
    """Validate finding count and query order against the original plan."""
    validated_plan = SearchPlan.model_validate(_validation_data(plan))
    if not isinstance(findings, list):
        raise ValueError("Research results must be a list.")

    validated_findings = [
        ResearchFinding.model_validate(_validation_data(finding))
        for finding in findings
    ]
    if len(validated_findings) != len(validated_plan.tasks):
        raise ValueError("Research result count does not match the search plan.")

    for index, (task, finding) in enumerate(
        zip(validated_plan.tasks, validated_findings)
    ):
        if finding.query != task.query:
            raise ValueError(
                f"Research result {index + 1} does not match its planned query."
            )

    return validated_findings


def validate_assessment(assessment: object) -> LeadAssessment:
    """Validate the assessment and enforce the public fit-score boundaries."""
    validated_assessment = LeadAssessment.model_validate(
        _validation_data(assessment)
    )
    if not 0 <= validated_assessment.fit_score <= 100:
        raise ValueError("Assessment fit score must be between 0 and 100.")
    return validated_assessment


def validate_outreach_draft(
    request: LeadRequest,
    draft: object,
) -> OutreachDraft:
    """Validate an outreach draft and enforce the requested language."""
    validated_request = validate_lead_request(request)
    validated_draft = OutreachDraft.model_validate(_validation_data(draft))
    if validated_draft.language != validated_request.language:
        raise ValueError("Outreach language does not match the request.")
    return validated_draft


def validate_review_result(review: object) -> ReviewResult:
    """Validate approval/issues consistency for the review result."""
    validated_review = ReviewResult.model_validate(_validation_data(review))
    if validated_review.approved and validated_review.issues:
        raise ValueError("An approved review must have an empty issues list.")
    if not validated_review.approved and not validated_review.issues:
        raise ValueError("A rejected review must include at least one issue.")
    return validated_review


def validate_lead_report(report: object) -> LeadReport:
    """Validate complete report structure and its cross-field invariants."""
    validated_report = LeadReport.model_validate(_validation_data(report))
    validated_request = validate_lead_request(validated_report.request)
    if not 1 <= len(validated_report.findings) <= validated_request.max_searches:
        raise ValueError("Report findings are outside the requested search limit.")

    assessment = validate_assessment(validated_report.assessment)
    outreach = validate_outreach_draft(
        validated_request,
        validated_report.outreach,
    )
    review = validate_review_result(validated_report.review)
    return LeadReport(
        request=validated_request,
        findings=validated_report.findings,
        assessment=assessment,
        outreach=outreach,
        review=review,
    )
