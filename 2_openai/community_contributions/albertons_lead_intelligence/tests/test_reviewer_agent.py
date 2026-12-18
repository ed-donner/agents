import asyncio
import json
from types import SimpleNamespace

import pytest
from agents import Agent
from pydantic import ValidationError

import config
from lead_agents import reviewer_agent
from schemas import (
    LeadAssessment,
    LeadRequest,
    OutreachDraft,
    ResearchFinding,
    ReviewResult,
)


def make_request() -> LeadRequest:
    return LeadRequest(
        company_url="https://example.com",
        service_offering="Inventory analytics for growing retailers",
        language="English",
    )


def make_finding() -> ResearchFinding:
    return ResearchFinding(
        query="Example Company products and operations",
        summary="Evidence is limited in this synthetic review test.",
        sources=[],
    )


def make_assessment() -> LeadAssessment:
    return LeadAssessment(
        company_name="Example Company",
        industry="Retail",
        summary="The service may be relevant, but need is unverified.",
        fit_score=35,
        opportunities=["A possible inventory analytics use case"],
        risks=["Limited evidence"],
    )


def make_draft() -> OutreachDraft:
    return OutreachDraft(
        subject="A possible analytics fit",
        body=(
            "Hello,\n\nIf inventory analytics is relevant to your team, "
            "would a brief conversation be useful?\n\nBest regards"
        ),
        language="English",
    )


def mock_runner(
    monkeypatch: pytest.MonkeyPatch,
    final_output: object,
    captured: dict[str, object] | None = None,
) -> None:
    async def fake_run(
        agent: object,
        input: str,
        *,
        max_turns: int,
        run_config: object,
    ) -> SimpleNamespace:
        assert isinstance(agent, Agent)
        assert agent.output_type is ReviewResult
        assert max_turns == reviewer_agent.MAX_AGENT_TURNS
        assert getattr(run_config, "trace_include_sensitive_data") is False
        if captured is not None:
            captured["agent"] = agent
            captured["input"] = input
            captured["max_turns"] = max_turns
            captured["trace_include_sensitive_data"] = getattr(
                run_config, "trace_include_sensitive_data"
            )
        return SimpleNamespace(final_output=final_output)

    monkeypatch.setattr(reviewer_agent.Runner, "run", fake_run)


def test_agent_uses_configured_model_and_review_schema(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    agent = reviewer_agent.create_reviewer_agent()

    assert agent.name == "Lead Outreach Reviewer"
    assert agent.model == "test-model"
    assert agent.output_type is ReviewResult
    assert agent.tools == []
    instructions = " ".join(reviewer_agent.REVIEWER_INSTRUCTIONS.split())
    for criterion in (
        "evidence grounding",
        "target-company accuracy",
        "service relevance",
        "requested language of both subject and body",
        "misleading claims",
        "invented personal information",
        "unjustified promises",
        "geographic references",
        "low-pressure call to action",
        "spam-like content",
    ):
        assert criterion in instructions
    assert "Do not require competitor mentions merely for balance." in (
        instructions
    )


def test_agent_can_be_constructed_without_api_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent = reviewer_agent.create_reviewer_agent(model="offline-test-model")

    assert agent.output_type is ReviewResult


def test_review_outreach_serializes_context_and_accepts_valid_approval(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = make_request()
    finding = make_finding()
    assessment = make_assessment()
    draft = make_draft()
    expected_review = ReviewResult(approved=True, issues=[])
    captured: dict[str, object] = {}
    config_validated = False

    def fake_validate_configuration() -> None:
        nonlocal config_validated
        config_validated = True

    monkeypatch.setattr(
        reviewer_agent,
        "validate_live_configuration",
        fake_validate_configuration,
    )
    mock_runner(monkeypatch, expected_review, captured)

    result = asyncio.run(
        reviewer_agent.review_outreach(
            request, [finding], assessment, draft
        )
    )

    assert config_validated is True
    assert result == expected_review
    serialized_input = str(captured["input"])
    assert serialized_input.startswith(reviewer_agent.REVIEW_INPUT_MARKER)
    payload = json.loads(
        serialized_input.removeprefix(reviewer_agent.REVIEW_INPUT_MARKER)
    )
    assert payload == {
        "request": json.loads(request.model_dump_json()),
        "findings": [json.loads(finding.model_dump_json())],
        "assessment": json.loads(assessment.model_dump_json()),
        "draft": json.loads(draft.model_dump_json()),
    }


def test_review_outreach_accepts_rejection_with_meaningful_issue(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    expected_review = ReviewResult(
        approved=False,
        issues=["The draft asserts an unverified inventory problem."],
    )
    monkeypatch.setattr(
        reviewer_agent, "validate_live_configuration", lambda: None
    )
    mock_runner(monkeypatch, expected_review)

    result = asyncio.run(
        reviewer_agent.review_outreach(
            make_request(), [make_finding()], make_assessment(), make_draft()
        )
    )

    assert result == expected_review


@pytest.mark.parametrize(
    ("approved", "issues", "error"),
    [
        (True, ["A concern remains"], "must have an empty issues list"),
        (False, [], "must include at least one issue"),
    ],
)
def test_review_outreach_rejects_inconsistent_approval(
    monkeypatch: pytest.MonkeyPatch,
    approved: bool,
    issues: list[str],
    error: str,
) -> None:
    monkeypatch.setattr(
        reviewer_agent, "validate_live_configuration", lambda: None
    )
    mock_runner(monkeypatch, ReviewResult(approved=approved, issues=issues))

    with pytest.raises(ValueError, match=error):
        asyncio.run(
            reviewer_agent.review_outreach(
                make_request(), [make_finding()], make_assessment(), make_draft()
            )
        )


def test_review_outreach_rejects_invalid_structured_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        reviewer_agent, "validate_live_configuration", lambda: None
    )
    mock_runner(monkeypatch, {"approved": "yes", "issues": []})

    with pytest.raises(ValidationError):
        asyncio.run(
            reviewer_agent.review_outreach(
                make_request(), [make_finding()], make_assessment(), make_draft()
            )
        )


def test_review_outreach_propagates_runner_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        reviewer_agent, "validate_live_configuration", lambda: None
    )

    async def fake_run(
        agent: object,
        input: str,
        *,
        max_turns: int,
        run_config: object,
    ) -> SimpleNamespace:
        assert isinstance(agent, Agent)
        assert agent.output_type is ReviewResult
        assert input.startswith(reviewer_agent.REVIEW_INPUT_MARKER)
        assert max_turns == reviewer_agent.MAX_AGENT_TURNS
        assert getattr(run_config, "trace_include_sensitive_data") is False
        raise RuntimeError("simulated runner failure")

    monkeypatch.setattr(reviewer_agent.Runner, "run", fake_run)

    with pytest.raises(RuntimeError, match="simulated runner failure"):
        asyncio.run(
            reviewer_agent.review_outreach(
                make_request(), [make_finding()], make_assessment(), make_draft()
            )
        )
