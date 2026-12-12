import asyncio
import json
from types import SimpleNamespace

import pytest
from agents import Agent
from pydantic import ValidationError

import config
from lead_agents import outreach_agent
from schemas import (
    LeadAssessment,
    LeadRequest,
    OutreachDraft,
    ResearchFinding,
    ResearchSource,
)


def make_request(language: str = "English") -> LeadRequest:
    return LeadRequest(
        company_url="https://example.com",
        service_offering="Inventory analytics for growing retailers",
        language=language,
    )


def make_finding() -> ResearchFinding:
    return ResearchFinding(
        query="Example Company products and operations",
        summary="The company describes inventory management products.",
        sources=[
            ResearchSource(
                title="Company product page",
                url="https://example.com/products",
                snippet="The company lists inventory management software.",
            )
        ],
    )


def make_assessment() -> LeadAssessment:
    return LeadAssessment(
        company_name="Example Company",
        industry="Retail technology",
        summary="There may be relevance, but current need is unverified.",
        fit_score=58,
        opportunities=["A possible inventory analytics use case"],
        risks=["No evidence establishes active purchase intent"],
    )


def make_draft(language: str = "English") -> OutreachDraft:
    return OutreachDraft(
        subject="A possible inventory analytics fit",
        body=(
            "Hello,\n\nYour published product information mentions inventory "
            "management. If improving inventory analytics is relevant to your "
            "team, would a brief conversation be useful?\n\nBest regards"
        ),
        language=language,
    )


def test_agent_uses_configured_model_and_structured_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    agent = outreach_agent.create_outreach_agent()

    assert agent.name == "Lead Outreach Writer"
    assert agent.model == "test-model"
    assert agent.output_type is OutreachDraft
    assert agent.tools == []


def test_agent_can_be_constructed_without_api_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent = outreach_agent.create_outreach_agent(model="offline-test-model")

    assert agent.output_type is OutreachDraft


def test_outreach_instructions_apply_language_to_subject_and_body() -> None:
    instructions = " ".join(outreach_agent.OUTREACH_INSTRUCTIONS.split())
    assert (
        "Write both the subject and the full body in that language"
        in instructions
    )


def test_write_outreach_serializes_inputs_and_returns_structured_draft(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = make_request()
    finding = make_finding()
    assessment = make_assessment()
    expected_draft = make_draft()
    captured: dict[str, object] = {}
    config_validated = False

    def fake_validate_configuration() -> None:
        nonlocal config_validated
        config_validated = True

    async def fake_run(
        agent: object,
        input: str,
        *,
        max_turns: int,
        run_config: object,
    ) -> SimpleNamespace:
        captured["agent"] = agent
        captured["input"] = input
        captured["max_turns"] = max_turns
        captured["trace_include_sensitive_data"] = getattr(
            run_config, "trace_include_sensitive_data"
        )
        return SimpleNamespace(final_output=expected_draft)

    monkeypatch.setattr(
        outreach_agent,
        "validate_live_configuration",
        fake_validate_configuration,
    )
    monkeypatch.setattr(outreach_agent.Runner, "run", fake_run)

    draft = asyncio.run(
        outreach_agent.write_outreach(request, [finding], assessment)
    )

    assert config_validated is True
    assert draft == expected_draft
    assert captured["max_turns"] == outreach_agent.MAX_AGENT_TURNS
    assert captured["trace_include_sensitive_data"] is False
    assert isinstance(captured["agent"], Agent)
    assert captured["agent"].output_type is OutreachDraft
    serialized_input = str(captured["input"])
    assert serialized_input.startswith(outreach_agent.OUTREACH_INPUT_MARKER)
    payload = json.loads(
        serialized_input.removeprefix(outreach_agent.OUTREACH_INPUT_MARKER)
    )
    assert payload == {
        "request": json.loads(request.model_dump_json()),
        "findings": [json.loads(finding.model_dump_json())],
        "assessment": json.loads(assessment.model_dump_json()),
    }


def test_write_outreach_rejects_language_mismatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        outreach_agent, "validate_live_configuration", lambda: None
    )

    async def fake_run(
        agent: object,
        input: str,
        *,
        max_turns: int,
        run_config: object,
    ) -> SimpleNamespace:
        assert isinstance(agent, Agent)
        assert input.startswith(outreach_agent.OUTREACH_INPUT_MARKER)
        assert max_turns == outreach_agent.MAX_AGENT_TURNS
        assert getattr(run_config, "trace_include_sensitive_data") is False
        return SimpleNamespace(final_output=make_draft(language="German"))

    monkeypatch.setattr(outreach_agent.Runner, "run", fake_run)

    with pytest.raises(ValueError, match="does not match"):
        asyncio.run(
            outreach_agent.write_outreach(
                make_request(), [make_finding()], make_assessment()
            )
        )


def test_write_outreach_rejects_invalid_structured_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        outreach_agent, "validate_live_configuration", lambda: None
    )

    async def fake_run(
        agent: object,
        input: str,
        *,
        max_turns: int,
        run_config: object,
    ) -> SimpleNamespace:
        assert isinstance(agent, Agent)
        assert input.startswith(outreach_agent.OUTREACH_INPUT_MARKER)
        assert max_turns == outreach_agent.MAX_AGENT_TURNS
        assert getattr(run_config, "trace_include_sensitive_data") is False
        return SimpleNamespace(
            final_output={"subject": "Missing body and language"}
        )

    monkeypatch.setattr(outreach_agent.Runner, "run", fake_run)

    with pytest.raises(ValidationError):
        asyncio.run(
            outreach_agent.write_outreach(
                make_request(), [make_finding()], make_assessment()
            )
        )


def test_write_outreach_propagates_runner_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        outreach_agent, "validate_live_configuration", lambda: None
    )

    async def fake_run(
        agent: object,
        input: str,
        *,
        max_turns: int,
        run_config: object,
    ) -> SimpleNamespace:
        assert isinstance(agent, Agent)
        assert input.startswith(outreach_agent.OUTREACH_INPUT_MARKER)
        assert max_turns == outreach_agent.MAX_AGENT_TURNS
        assert getattr(run_config, "trace_include_sensitive_data") is False
        raise RuntimeError("simulated runner failure")

    monkeypatch.setattr(outreach_agent.Runner, "run", fake_run)

    with pytest.raises(RuntimeError, match="simulated runner failure"):
        asyncio.run(
            outreach_agent.write_outreach(
                make_request(), [make_finding()], make_assessment()
            )
        )
