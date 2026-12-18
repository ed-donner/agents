"""Explicit orchestration for the lead intelligence pipeline."""

from collections.abc import Awaitable, Callable
from typing import TypeVar

from guardrails.input_guardrails import validate_lead_request
from guardrails.output_guardrails import (
    validate_assessment,
    validate_lead_report,
    validate_outreach_draft,
    validate_research_results,
    validate_review_result,
    validate_search_plan,
)
from lead_agents.outreach_agent import write_outreach
from lead_agents.planner_agent import plan_research
from lead_agents.qualification_agent import qualify_lead
from lead_agents.reviewer_agent import review_outreach
from research_executor import research_all
from schemas import LeadReport, LeadRequest


ResultT = TypeVar("ResultT")


class PipelineStageError(RuntimeError):
    """Sanitized stage-specific failure from report generation."""

    def __init__(self, stage: str) -> None:
        self.stage = stage
        super().__init__(f"Lead report generation failed during {stage}.")


def _validate_stage(
    stage: str,
    validator: Callable[..., ResultT],
    *args: object,
) -> ResultT:
    try:
        return validator(*args)
    except Exception:
        raise PipelineStageError(stage) from None


async def _run_agent_stage(
    stage: str,
    operation: Callable[..., Awaitable[ResultT]],
    *args: object,
) -> ResultT:
    try:
        return await operation(*args)
    except Exception:
        raise PipelineStageError(stage) from None


async def generate_lead_report(request: LeadRequest) -> LeadReport:
    """Run each validated pipeline stage and return a complete lead report."""
    validated_request = _validate_stage(
        "input validation",
        validate_lead_request,
        request,
    )

    plan = await _run_agent_stage(
        "research planning",
        plan_research,
        validated_request,
    )
    plan = _validate_stage(
        "search plan validation",
        validate_search_plan,
        validated_request,
        plan,
    )

    findings = await _run_agent_stage(
        "web research",
        research_all,
        plan,
    )
    findings = _validate_stage(
        "research result validation",
        validate_research_results,
        plan,
        findings,
    )

    assessment = await _run_agent_stage(
        "lead qualification",
        qualify_lead,
        validated_request,
        findings,
    )
    assessment = _validate_stage(
        "assessment validation",
        validate_assessment,
        assessment,
    )

    draft = await _run_agent_stage(
        "outreach writing",
        write_outreach,
        validated_request,
        findings,
        assessment,
    )
    draft = _validate_stage(
        "outreach validation",
        validate_outreach_draft,
        validated_request,
        draft,
    )

    review = await _run_agent_stage(
        "outreach review",
        review_outreach,
        validated_request,
        findings,
        assessment,
        draft,
    )
    review = _validate_stage(
        "review validation",
        validate_review_result,
        review,
    )

    report = LeadReport(
        request=validated_request,
        findings=findings,
        assessment=assessment,
        outreach=draft,
        review=review,
    )
    return _validate_stage("report validation", validate_lead_report, report)
