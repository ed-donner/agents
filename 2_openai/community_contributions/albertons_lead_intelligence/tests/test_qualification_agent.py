import asyncio
import json
from types import SimpleNamespace

import pytest
from agents import Agent
from agents.agent_output import AgentOutputSchema
from pydantic import ValidationError

import config
from lead_agents import qualification_agent
from schemas import LeadAssessment, LeadRequest, ResearchFinding, ResearchSource


SCORE_LIMITS = {
    "service_relevance": 30,
    "business_need": 30,
    "company_compatibility": 20,
    "evidence_quality": 20,
}


def make_request() -> LeadRequest:
    return LeadRequest(
        company_url="https://example.com",
        service_offering="Inventory analytics for growing retailers",
    )


def make_finding(
    sources: list[ResearchSource] | None = None,
) -> ResearchFinding:
    return ResearchFinding(
        query="Example Company products and operations",
        summary="Verified evidence is limited for this synthetic test.",
        sources=sources or [],
    )


def make_output(
    components: tuple[int, int, int, int] = (18, 16, 12, 17),
) -> qualification_agent.QualificationOutput:
    service_relevance, business_need, compatibility, evidence_quality = components
    return qualification_agent.QualificationOutput(
        company_name="Example Company",
        industry="Retail",
        summary=(
            "Evidence confirms a relevant product area, but does not establish "
            "a current need. This is a hypothesis pending direct validation."
        ),
        opportunities=["A possible inventory visibility use case"],
        risks=["Current demand and purchase intent have not been verified"],
        score_breakdown=qualification_agent.ScoreBreakdown(
            service_relevance=service_relevance,
            business_need=business_need,
            company_compatibility=compatibility,
            evidence_quality=evidence_quality,
        ),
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
        assert agent.output_type is qualification_agent.QualificationOutput
        assert max_turns == qualification_agent.MAX_AGENT_TURNS
        assert getattr(run_config, "trace_include_sensitive_data") is False
        if captured is not None:
            captured["agent"] = agent
            captured["input"] = input
            captured["max_turns"] = max_turns
            captured["trace_include_sensitive_data"] = getattr(
                run_config, "trace_include_sensitive_data"
            )
        return SimpleNamespace(final_output=final_output)

    monkeypatch.setattr(qualification_agent.Runner, "run", fake_run)


def test_agent_configuration_and_sdk_structured_output_schema(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    agent = qualification_agent.create_qualification_agent()
    schema = AgentOutputSchema(qualification_agent.QualificationOutput).json_schema()

    assert agent.name == "Lead Qualification Agent"
    assert agent.model == "test-model"
    assert agent.output_type is qualification_agent.QualificationOutput
    assert agent.tools == []
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    breakdown_schema = schema["$defs"]["ScoreBreakdown"]
    assert breakdown_schema["additionalProperties"] is False
    breakdown_fields = breakdown_schema["properties"]
    for field, maximum in SCORE_LIMITS.items():
        assert breakdown_fields[field]["type"] == "integer"
        assert breakdown_fields[field]["minimum"] == 0
        assert breakdown_fields[field]["maximum"] == maximum
        assert field in breakdown_schema["required"]


def test_agent_can_be_constructed_without_api_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent = qualification_agent.create_qualification_agent(
        model="offline-test-model"
    )

    assert agent.output_type is qualification_agent.QualificationOutput


def test_qualification_instructions_calibrate_need_and_evidence() -> None:
    instructions = " ".join(
        qualification_agent.QUALIFICATION_INSTRUCTIONS.split()
    )

    assert "Industry relevance alone does not establish a target company's business need." in instructions
    assert "merchant/customer demand attributed to a platform" in instructions
    assert "documented existing solutions and company policies" in instructions
    assert "Missing or conflicting evidence should reduce" in instructions
    assert "not a purchase probability" in instructions
    assert "Do not add arbitrary caps" in instructions


def test_qualify_lead_serializes_untrusted_inputs_and_returns_public_assessment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = make_request()
    finding = make_finding(
        [
            ResearchSource(
                title="Example source",
                url="https://example.com/research",
                snippet="Synthetic source evidence.",
            )
        ]
    )
    output = make_output()
    captured: dict[str, object] = {}
    config_validated = False

    def fake_validate_configuration() -> None:
        nonlocal config_validated
        config_validated = True

    monkeypatch.setattr(
        qualification_agent,
        "validate_live_configuration",
        fake_validate_configuration,
    )
    mock_runner(monkeypatch, output, captured)

    assessment = asyncio.run(
        qualification_agent.qualify_lead(request, [finding])
    )

    assert config_validated is True
    assert isinstance(assessment, LeadAssessment)
    assert set(assessment.model_dump()) == {
        "company_name",
        "industry",
        "summary",
        "fit_score",
        "opportunities",
        "risks",
    }
    assert assessment.fit_score == 63
    assert assessment.summary.startswith(output.summary)
    assert (
        "Score breakdown: service relevance 18/30; "
        "evidence of business need 16/30; "
        "target company compatibility 12/20; "
        "evidence quality and coverage 17/20; total 63/100."
    ) in assessment.summary

    serialized_input = str(captured["input"])
    assert serialized_input.startswith(
        qualification_agent.QUALIFICATION_INPUT_MARKER
    )
    payload = json.loads(
        serialized_input.removeprefix(
            qualification_agent.QUALIFICATION_INPUT_MARKER
        )
    )
    assert payload == {
        "request": json.loads(request.model_dump_json()),
        "findings": [json.loads(finding.model_dump_json())],
    }


def test_qualify_lead_handles_empty_findings_conservatively(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = make_output((0, 0, 0, 0))
    captured: dict[str, object] = {}
    monkeypatch.setattr(
        qualification_agent, "validate_live_configuration", lambda: None
    )
    mock_runner(monkeypatch, output, captured)

    assessment = asyncio.run(
        qualification_agent.qualify_lead(make_request(), [])
    )

    payload = json.loads(
        str(captured["input"]).removeprefix(
            qualification_agent.QUALIFICATION_INPUT_MARKER
        )
    )
    assert payload["findings"] == []
    assert assessment.fit_score == 0


def test_qualify_lead_accepts_findings_without_sources(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    finding = make_finding()
    output = make_output((5, 0, 4, 0))
    captured: dict[str, object] = {}
    monkeypatch.setattr(
        qualification_agent, "validate_live_configuration", lambda: None
    )
    mock_runner(monkeypatch, output, captured)

    assessment = asyncio.run(
        qualification_agent.qualify_lead(make_request(), [finding])
    )

    payload = json.loads(
        str(captured["input"]).removeprefix(
            qualification_agent.QUALIFICATION_INPUT_MARKER
        )
    )
    assert payload["findings"][0]["sources"] == []
    assert assessment.fit_score == 9


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("service_relevance", 0),
        ("service_relevance", 30),
        ("business_need", 0),
        ("business_need", 30),
        ("company_compatibility", 0),
        ("company_compatibility", 20),
        ("evidence_quality", 0),
        ("evidence_quality", 20),
    ],
)
def test_score_breakdown_accepts_each_component_boundary(
    field: str,
    value: int,
) -> None:
    scores = {name: 0 for name in SCORE_LIMITS}
    scores[field] = value

    breakdown = qualification_agent.ScoreBreakdown.model_validate(scores)

    assert getattr(breakdown, field) == value


@pytest.mark.parametrize("field", list(SCORE_LIMITS))
@pytest.mark.parametrize("value", [True, 1.0, "1"])
def test_score_breakdown_requires_strict_integers(
    field: str,
    value: object,
) -> None:
    scores: dict[str, object] = {name: 0 for name in SCORE_LIMITS}
    scores[field] = value

    with pytest.raises(ValidationError):
        qualification_agent.ScoreBreakdown.model_validate(scores)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("service_relevance", -1),
        ("service_relevance", 31),
        ("business_need", -1),
        ("business_need", 31),
        ("company_compatibility", -1),
        ("company_compatibility", 21),
        ("evidence_quality", -1),
        ("evidence_quality", 21),
    ],
)
def test_score_breakdown_rejects_out_of_range_components(
    field: str,
    value: int,
) -> None:
    scores = {name: 0 for name in SCORE_LIMITS}
    scores[field] = value

    with pytest.raises(ValidationError):
        qualification_agent.ScoreBreakdown.model_validate(scores)


@pytest.mark.parametrize(
    ("components", "expected_total"),
    [
        ((0, 0, 0, 0), 0),
        ((30, 30, 20, 20), 100),
    ],
)
def test_qualify_lead_calculates_minimum_and_maximum_totals(
    monkeypatch: pytest.MonkeyPatch,
    components: tuple[int, int, int, int],
    expected_total: int,
) -> None:
    monkeypatch.setattr(
        qualification_agent, "validate_live_configuration", lambda: None
    )
    mock_runner(monkeypatch, make_output(components))

    assessment = asyncio.run(
        qualification_agent.qualify_lead(make_request(), [])
    )

    assert assessment.fit_score == expected_total


def test_qualify_lead_rejects_invalid_structured_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        qualification_agent, "validate_live_configuration", lambda: None
    )
    mock_runner(
        monkeypatch,
        {
            "company_name": "Example Company",
            "industry": "Retail",
            "summary": "Insufficient structured output.",
        },
    )

    with pytest.raises(ValidationError):
        asyncio.run(qualification_agent.qualify_lead(make_request(), []))


def test_qualify_lead_propagates_runner_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        qualification_agent, "validate_live_configuration", lambda: None
    )

    async def fake_run(
        agent: object,
        input: str,
        *,
        max_turns: int,
        run_config: object,
    ) -> SimpleNamespace:
        assert isinstance(agent, Agent)
        assert agent.output_type is qualification_agent.QualificationOutput
        assert input.startswith(qualification_agent.QUALIFICATION_INPUT_MARKER)
        assert max_turns == qualification_agent.MAX_AGENT_TURNS
        assert getattr(run_config, "trace_include_sensitive_data") is False
        raise RuntimeError("simulated runner failure")

    monkeypatch.setattr(qualification_agent.Runner, "run", fake_run)

    with pytest.raises(RuntimeError, match="simulated runner failure"):
        asyncio.run(qualification_agent.qualify_lead(make_request(), []))
