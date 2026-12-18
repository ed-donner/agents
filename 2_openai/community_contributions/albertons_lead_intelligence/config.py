"""Project-local configuration for live agent execution."""

import asyncio
import os
from pathlib import Path

from agents import Agent, RunConfig, Runner
from agents.result import RunResult
from dotenv import load_dotenv


PROJECT_ENV_FILE = Path(__file__).resolve().parent / ".env"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
MAX_AGENT_RUNTIME_SECONDS = 120


class ConfigurationError(RuntimeError):
    """Raised when required live execution configuration is missing."""


def load_project_environment() -> None:
    """Load only this project directory's optional .env file."""
    load_dotenv(dotenv_path=PROJECT_ENV_FILE, override=False)


def get_openai_model() -> str:
    """Return the configured model or the economical structured-output default."""
    load_project_environment()
    model = os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL).strip()
    if not model:
        raise ConfigurationError("OPENAI_MODEL must not be empty.")
    return model


def create_run_config() -> RunConfig:
    """Disable sensitive input and output payloads in agent traces."""
    return RunConfig(trace_include_sensitive_data=False)


async def run_agent_bounded(
    runner: type[Runner],
    agent: Agent[None],
    input_text: str,
    *,
    max_turns: int,
) -> RunResult:
    """Run one agent with trace-payload suppression and a wall-clock limit."""
    return await asyncio.wait_for(
        runner.run(
            agent,
            input_text,
            max_turns=max_turns,
            run_config=create_run_config(),
        ),
        timeout=MAX_AGENT_RUNTIME_SECONDS,
    )


def validate_live_configuration() -> None:
    """Ensure the SDK can authenticate before starting a live run."""
    load_project_environment()
    if not os.getenv("OPENAI_API_KEY", "").strip():
        raise ConfigurationError(
            "OPENAI_API_KEY is required for live agent execution."
        )

    get_openai_model()
