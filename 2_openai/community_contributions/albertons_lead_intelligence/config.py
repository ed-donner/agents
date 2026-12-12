"""Project-local configuration for live agent execution."""

import os
from pathlib import Path

from agents import RunConfig
from dotenv import load_dotenv


PROJECT_ENV_FILE = Path(__file__).resolve().parent / ".env"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"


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


def validate_live_configuration() -> None:
    """Ensure the SDK can authenticate before starting a live run."""
    load_project_environment()
    if not os.getenv("OPENAI_API_KEY", "").strip():
        raise ConfigurationError(
            "OPENAI_API_KEY is required for live agent execution."
        )

    get_openai_model()
