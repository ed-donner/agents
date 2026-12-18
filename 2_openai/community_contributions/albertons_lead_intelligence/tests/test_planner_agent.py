import asyncio
import json
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

import config
from lead_agents import planner_agent
from schemas import LeadRequest, SearchPlan, SearchTask


def make_request(max_searches: int = 3) -> LeadRequest:
    return LeadRequest(
        company_url="https://example.com",
        service_offering="Inventory analytics for growing retailers",
        max_searches=max_searches,
    )


def make_plan(count: int = 1) -> SearchPlan:
    return SearchPlan(
        tasks=[
            SearchTask(
                query=f"Example Company research area {index}",
                purpose=f"Find evidence for research area {index}",
            )
            for index in range(count)
        ]
    )


def test_agent_uses_structured_output_and_configured_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    agent = planner_agent.create_research_planner_agent()

    assert agent.name == "Research Planner"
    assert agent.model == "test-model"
    assert agent.output_type is SearchPlan


def test_agent_can_be_constructed_without_api_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent = planner_agent.create_research_planner_agent(
        model="offline-test-model"
    )

    assert agent.output_type is SearchPlan


def test_config_loads_only_the_explicit_project_env_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, object]] = []

    def fake_load_dotenv(
        *, dotenv_path: object, override: bool
    ) -> bool:
        calls.append({"dotenv_path": dotenv_path, "override": override})
        return True

    monkeypatch.setattr(config, "load_dotenv", fake_load_dotenv)

    config.load_project_environment()

    assert calls == [
        {"dotenv_path": config.PROJECT_ENV_FILE, "override": False}
    ]


def test_missing_api_key_fails_without_exposing_credentials(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(config.ConfigurationError, match="OPENAI_API_KEY"):
        config.validate_live_configuration()

    assert capsys.readouterr().out == ""


def test_default_model_is_configurable_and_non_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    assert config.get_openai_model() == config.DEFAULT_OPENAI_MODEL

    monkeypatch.setenv("OPENAI_MODEL", "custom-model")
    assert config.get_openai_model() == "custom-model"

    monkeypatch.setenv("OPENAI_MODEL", "  ")
    with pytest.raises(config.ConfigurationError, match="OPENAI_MODEL"):
        config.get_openai_model()


def test_agent_run_config_disables_sensitive_trace_payloads() -> None:
    assert config.create_run_config().trace_include_sensitive_data is False


def test_agent_run_has_a_wall_clock_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "MAX_AGENT_RUNTIME_SECONDS", 0.01)

    async def slow_run(*_args: object, **_kwargs: object) -> SimpleNamespace:
        del _args, _kwargs
        await asyncio.sleep(0.1)
        return SimpleNamespace(final_output=None)

    monkeypatch.setattr(planner_agent.Runner, "run", slow_run)

    with pytest.raises(TimeoutError):
        asyncio.run(
            config.run_agent_bounded(
                planner_agent.Runner,
                planner_agent.create_research_planner_agent(),
                "offline timeout test",
                max_turns=1,
            )
        )


def test_planner_instructions_separate_outreach_language_from_geography() -> None:
    instructions = " ".join(planner_agent.PLANNER_INSTRUCTIONS.split())

    assert "does not indicate the target company's country or market" in instructions
    assert "Never infer a geographic market from the requested language alone." in instructions
    assert "target company distinct from its customers, merchants, partners" in instructions


def test_plan_research_serializes_request_and_returns_plan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "offline-test-key")
    request = make_request()
    expected_plan = make_plan()
    captured: dict[str, object] = {}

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
        return SimpleNamespace(final_output=expected_plan)

    monkeypatch.setattr(planner_agent.Runner, "run", fake_run)

    result = asyncio.run(planner_agent.plan_research(request))

    assert result == expected_plan
    assert captured["max_turns"] == planner_agent.MAX_AGENT_TURNS
    assert captured["trace_include_sensitive_data"] is False
    serialized_input = str(captured["input"])
    assert serialized_input.startswith(planner_agent.REQUEST_JSON_MARKER)
    request_json = serialized_input.removeprefix(
        planner_agent.REQUEST_JSON_MARKER
    )
    assert json.loads(request_json) == json.loads(request.model_dump_json())


def test_plan_research_rejects_task_count_above_request_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "offline-test-key")

    async def fake_run(
        agent: object,
        input: str,
        *,
        max_turns: int,
        run_config: object,
    ) -> SimpleNamespace:
        assert agent is not None
        assert input.startswith(planner_agent.REQUEST_JSON_MARKER)
        assert max_turns == planner_agent.MAX_AGENT_TURNS
        assert getattr(run_config, "trace_include_sensitive_data") is False
        return SimpleNamespace(final_output=make_plan(count=2))

    monkeypatch.setattr(planner_agent.Runner, "run", fake_run)

    with pytest.raises(ValueError, match="allows 1 to 1"):
        asyncio.run(planner_agent.plan_research(make_request(max_searches=1)))


def test_plan_research_rejects_invalid_structured_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "offline-test-key")

    async def fake_run(
        agent: object,
        input: str,
        *,
        max_turns: int,
        run_config: object,
    ) -> SimpleNamespace:
        assert agent is not None
        assert input.startswith(planner_agent.REQUEST_JSON_MARKER)
        assert max_turns == planner_agent.MAX_AGENT_TURNS
        assert getattr(run_config, "trace_include_sensitive_data") is False
        return SimpleNamespace(final_output="not a search plan")

    monkeypatch.setattr(planner_agent.Runner, "run", fake_run)

    with pytest.raises(ValidationError):
        asyncio.run(planner_agent.plan_research(make_request()))


def test_plan_research_propagates_runner_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_project_environment", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "offline-test-key")

    async def fake_run(
        agent: object,
        input: str,
        *,
        max_turns: int,
        run_config: object,
    ) -> SimpleNamespace:
        assert agent is not None
        assert input.startswith(planner_agent.REQUEST_JSON_MARKER)
        assert max_turns == planner_agent.MAX_AGENT_TURNS
        assert getattr(run_config, "trace_include_sensitive_data") is False
        raise RuntimeError("simulated runner failure")

    monkeypatch.setattr(planner_agent.Runner, "run", fake_run)

    with pytest.raises(RuntimeError, match="simulated runner failure"):
        asyncio.run(planner_agent.plan_research(make_request()))
