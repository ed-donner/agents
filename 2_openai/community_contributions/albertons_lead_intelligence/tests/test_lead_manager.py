import asyncio

import pytest

import lead_manager
from lead_manager import PipelineStageError
from schemas import (
    LeadAssessment,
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


def make_findings(plan: SearchPlan) -> list[ResearchFinding]:
    return [
        ResearchFinding(
            query=task.query,
            summary=f"Synthetic evidence for {task.query}.",
            sources=[],
        )
        for task in plan.tasks
    ]


def make_assessment() -> LeadAssessment:
    return LeadAssessment(
        company_name="Example Company",
        industry="Retail",
        summary="The service may be relevant, but need is unverified.",
        fit_score=45,
        opportunities=["A possible inventory analytics use case"],
        risks=["Evidence remains limited"],
    )


def make_draft() -> OutreachDraft:
    return OutreachDraft(
        subject="A possible inventory analytics fit",
        body="If this is relevant, would a brief conversation be useful?",
        language="English",
    )


@pytest.mark.parametrize(
    "review",
    [
        ReviewResult(approved=True, issues=[]),
        ReviewResult(
            approved=False,
            issues=["A claim requires stronger evidence"],
        ),
    ],
)
def test_generate_lead_report_runs_stages_in_order_and_preserves_review(
    monkeypatch: pytest.MonkeyPatch,
    review: ReviewResult,
) -> None:
    request = make_request()
    plan = make_plan()
    findings = make_findings(plan)
    assessment = make_assessment()
    draft = make_draft()
    events: list[str] = []

    async def fake_plan_research(received_request: LeadRequest) -> SearchPlan:
        events.append("planning")
        assert received_request == request
        return plan

    async def fake_research_all(received_plan: SearchPlan) -> list[ResearchFinding]:
        events.append("research")
        assert received_plan == plan
        return findings

    async def fake_qualify_lead(
        received_request: LeadRequest,
        received_findings: list[ResearchFinding],
    ) -> LeadAssessment:
        events.append("qualification")
        assert received_request == request
        assert received_findings == findings
        return assessment

    async def fake_write_outreach(
        received_request: LeadRequest,
        received_findings: list[ResearchFinding],
        received_assessment: LeadAssessment,
    ) -> OutreachDraft:
        events.append("outreach")
        assert received_request == request
        assert received_findings == findings
        assert received_assessment == assessment
        return draft

    async def fake_review_outreach(
        received_request: LeadRequest,
        received_findings: list[ResearchFinding],
        received_assessment: LeadAssessment,
        received_draft: OutreachDraft,
    ) -> ReviewResult:
        events.append("review")
        assert received_request == request
        assert received_findings == findings
        assert received_assessment == assessment
        assert received_draft == draft
        return review

    monkeypatch.setattr(lead_manager, "plan_research", fake_plan_research)
    monkeypatch.setattr(lead_manager, "research_all", fake_research_all)
    monkeypatch.setattr(lead_manager, "qualify_lead", fake_qualify_lead)
    monkeypatch.setattr(lead_manager, "write_outreach", fake_write_outreach)
    monkeypatch.setattr(lead_manager, "review_outreach", fake_review_outreach)

    report = asyncio.run(lead_manager.generate_lead_report(request))

    assert events == ["planning", "research", "qualification", "outreach", "review"]
    assert report.request == request
    assert report.findings == findings
    assert report.assessment == assessment
    assert report.outreach == draft
    assert report.review == review


def test_invalid_input_is_rejected_before_agent_execution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    invalid_request = LeadRequest.model_construct(
        company_url="ftp://example.com",
        service_offering="short",
        language="French",
        max_searches=0,
    )
    called_stages: list[str] = []

    async def unexpected_plan(_: LeadRequest) -> SearchPlan:
        called_stages.append("planning")
        return make_plan()

    monkeypatch.setattr(lead_manager, "plan_research", unexpected_plan)

    with pytest.raises(PipelineStageError, match="input validation") as error:
        asyncio.run(lead_manager.generate_lead_report(invalid_request))

    assert error.value.stage == "input validation"
    assert called_stages == []


def test_invalid_search_plan_stops_before_research(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = make_request(max_searches=1)
    events: list[str] = []

    async def oversized_plan(_: LeadRequest) -> SearchPlan:
        events.append("planning")
        return make_plan(count=2)

    async def unexpected_research(_: SearchPlan) -> list[ResearchFinding]:
        events.append("research")
        return []

    monkeypatch.setattr(lead_manager, "plan_research", oversized_plan)
    monkeypatch.setattr(lead_manager, "research_all", unexpected_research)

    with pytest.raises(PipelineStageError, match="search plan validation") as error:
        asyncio.run(lead_manager.generate_lead_report(request))

    assert error.value.stage == "search plan validation"
    assert events == ["planning"]


def test_stage_failure_is_sanitized_and_stops_later_stages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = make_request()
    plan = make_plan()
    events: list[str] = []

    async def fake_plan_research(_: LeadRequest) -> SearchPlan:
        events.append("planning")
        return plan

    async def failed_research(_: SearchPlan) -> list[ResearchFinding]:
        events.append("research")
        raise RuntimeError("request payload or api-key=private-value")

    async def unexpected_qualification(
        _: LeadRequest,
        findings: list[ResearchFinding],
    ) -> LeadAssessment:
        events.append("qualification")
        assert findings == []
        return make_assessment()

    monkeypatch.setattr(lead_manager, "plan_research", fake_plan_research)
    monkeypatch.setattr(lead_manager, "research_all", failed_research)
    monkeypatch.setattr(
        lead_manager,
        "qualify_lead",
        unexpected_qualification,
    )

    with pytest.raises(PipelineStageError, match="web research") as error:
        asyncio.run(lead_manager.generate_lead_report(request))

    assert error.value.stage == "web research"
    assert "private-value" not in str(error.value)
    assert error.value.__cause__ is None
    assert events == ["planning", "research"]
