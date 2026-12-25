"""Model selection and per-provider settings.

Each agent's default model is the `llm` value in config/agents.yaml. A run can
override it with one model for every agent (MODEL) or a named profile from
config/models/ (MODELS). The model string's prefix picks the route, and
make_llm adds the settings that route needs in CrewAI 1.14.4.
"""
import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from crewai import LLM

AGENTS_YAML = Path(__file__).parent / "config" / "agents.yaml"
PROFILES_DIR = Path(__file__).parent / "config" / "models"


@dataclass(frozen=True)
class Route:
    name: str
    key_env: str | None
    settings: dict = field(default_factory=dict)


ROUTES = {
    # CrewAI defaults to 4096 output tokens, too few for Claude to think and then write a file.
    "anthropic": Route("Anthropic (direct)", "ANTHROPIC_API_KEY", {"max_tokens": 16000}),
    # Newer OpenAI reasoning models reject tools on Chat Completions; the Responses API accepts them.
    "openai": Route("OpenAI (direct)", "OPENAI_API_KEY", {"api": "responses"}),
    "openrouter": Route("OpenRouter", "OPENROUTER_API_KEY"),
    # Ollama's context size is set on the server (OLLAMA_CONTEXT_LENGTH), not per request.
    "ollama": Route("Ollama (local)", None),
}


def route_for(model: str) -> Route:
    prefix = model.split("/", 1)[0]
    if prefix not in ROUTES or "/" not in model:
        known = ", ".join(f"{p}/" for p in ROUTES)
        raise ValueError(f"Unsupported model '{model}'. Start it with one of: {known}")
    return ROUTES[prefix]


def make_llm(model: str) -> LLM:
    """Build a CrewAI LLM with the settings its route needs."""
    settings = dict(route_for(model).settings)
    if model.startswith("openrouter/") and "claude" in model:
        settings["max_tokens"] = 16000
    return LLM(model=model, **settings)


def load_profile(name: str) -> dict[str, str]:
    path = PROFILES_DIR / f"{name}.yaml"
    if not path.is_file():
        available = ", ".join(sorted(p.stem for p in PROFILES_DIR.glob("*.yaml"))) or "none"
        raise ValueError(f"No model profile '{name}'. Available: {available}")
    return yaml.safe_load(path.read_text()) or {}


def choose_models(defaults: dict[str, str]) -> dict[str, str]:
    """Pick each agent's model: MODEL wins, then the MODELS profile, then the YAML default."""
    single = os.getenv("MODEL")
    if single:
        return {agent: single for agent in defaults}
    profile_name = os.getenv("MODELS")
    profile = load_profile(profile_name) if profile_name else {}
    unknown = set(profile) - set(defaults)
    if unknown:
        raise ValueError(f"Profile '{profile_name}' names unknown agents: {', '.join(sorted(unknown))}")
    return {agent: profile.get(agent, default) for agent, default in defaults.items()}


def models_for_run() -> dict[str, str]:
    """Every agent's model for this run, from the agents.yaml defaults and any override."""
    agents = yaml.safe_load(AGENTS_YAML.read_text())
    return choose_models({name: cfg["llm"] for name, cfg in agents.items()})


def check_keys(models: dict[str, str]) -> None:
    """Stop before any agent runs if a route in use has no API key."""
    missing = sorted({r.key_env for r in map(route_for, models.values()) if r.key_env and not os.getenv(r.key_env)})
    if missing:
        raise SystemExit(f"Missing API key(s) in .env for the chosen models: {', '.join(missing)}")


def describe(models: dict[str, str]) -> str:
    width = max(map(len, models))
    lines = [f"  {agent:<{width}}  {model}  ({route_for(model).name})" for agent, model in models.items()]
    if any(m.startswith("ollama/") for m in models.values()):
        lines.append("  Note: give Ollama a context of 32K+ tokens, e.g. OLLAMA_CONTEXT_LENGTH=32768 ollama serve")
    return "Models for this run:\n" + "\n".join(lines)
