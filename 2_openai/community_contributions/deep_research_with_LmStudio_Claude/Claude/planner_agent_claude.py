"""Planificación y utilidades comunes del Claude Agent SDK."""
import os
from pydantic import BaseModel, Field
from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

HOW_MANY_SEARCHES = 3

INSTRUCTIONS = (
    f"Eres un asistente de investigación útil. A partir de una consulta, "
    f"genera exactamente {HOW_MANY_SEARCHES} búsquedas web complementarias. "
    "Para cada búsqueda, indica el término y por qué es relevante."
)


class WebSearchItem(BaseModel):
    reason: str = Field(description="Por qué esta búsqueda es importante.")
    query: str = Field(description="Término de búsqueda web.")


class WebSearchPlan(BaseModel):
    searches: list[WebSearchItem] = Field(
        min_length=HOW_MANY_SEARCHES, max_length=HOW_MANY_SEARCHES,
        description="Búsquedas web necesarias para responder a la consulta."
    )


def agent_options(instructions: str, role: str, **kwargs):
    """Opciones por llamada: sin acceso al sistema de archivos ni MCP externos."""
    budget = os.getenv("CLAUDE_MAX_BUDGET_USD", "").strip()
    return ClaudeAgentOptions(
        system_prompt=instructions,
        model=os.getenv(f"CLAUDE_{role.upper()}_MODEL")
              or os.getenv("CLAUDE_MODEL") or "haiku",
        max_turns=int(os.getenv("CLAUDE_MAX_TURNS", "5")),
        max_budget_usd=float(budget) if budget else None,
        setting_sources=[],
        strict_mcp_config=True,
        **kwargs,
    )


def log_result(result: ResultMessage):
    if result.total_cost_usd is not None:
        print(f"Coste estimado de la llamada: USD {result.total_cost_usd:.6f}")


def validate_result(result: ResultMessage):
    if result.is_error or result.subtype != "success":
        raise RuntimeError(f"Claude terminó con: {result.subtype}")
    if getattr(result, "stop_reason", None) == "refusal":
        raise RuntimeError("Claude rechazó la solicitud.")


async def run_structured(prompt: str, instructions: str, role: str, schema):
    result = None
    options = agent_options(
        instructions, role, tools=[], allowed_tools=[],
        output_format={"type": "json_schema", "schema": schema.model_json_schema()},
    )
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, ResultMessage):
            log_result(message)
            validate_result(message)
            result = message
    if result is None or result.structured_output is None:
        raise RuntimeError("Claude no devolvió una salida estructurada.")
    return schema.model_validate(result.structured_output)


async def planner_agent(query_text: str) -> WebSearchPlan:
    return await run_structured(
        f"Consulta: {query_text}", INSTRUCTIONS, "planner", WebSearchPlan
    )
