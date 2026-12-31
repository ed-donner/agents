"""Agente de planificación con cantidad de búsquedas por ejecución."""
from functools import lru_cache
from pydantic import BaseModel, Field, create_model

from common.run_agent import run_agent_async
from common.research_settings import (
    ResearchSettings, DEFAULT_SEARCHES, MIN_SEARCHES, MAX_SEARCHES,
)

HOW_MANY_SEARCHES = DEFAULT_SEARCHES  # Solo un valor por defecto, no estado mutable.

INSTRUCTIONS = (
    "Eres un asistente de investigación útil. Genera exactamente {count} "
    "búsquedas web complementarias para responder a la consulta. "
    "Para cada búsqueda indica el término y por qué es relevante. "
    "Evita duplicados. Respeta el esquema JSON."
)


class WebSearchItem(BaseModel):
    reason: str = Field(description="Por qué es importante la búsqueda.")
    query: str = Field(description="Término de búsqueda web.")


class WebSearchPlan(BaseModel):
    searches: list[WebSearchItem] = Field(min_length=MIN_SEARCHES, max_length=MAX_SEARCHES)


@lru_cache(maxsize=MAX_SEARCHES - MIN_SEARCHES + 1)
def plan_schema(count: int) -> type[WebSearchPlan]:
    # Además del prompt, el esquema exige exactamente N elementos.
    return create_model(
        f"WebSearchPlan_{count}",
        __base__=WebSearchPlan,
        searches=(list[WebSearchItem], Field(min_length=count, max_length=count)),
    )


async def planner_agent(query: str, how_many_searches: int = HOW_MANY_SEARCHES) -> WebSearchPlan:
    settings = ResearchSettings(searches=how_many_searches)
    result = await run_agent_async(
        INSTRUCTIONS.format(count=settings.searches),
        f"Consulta: {query}",
        output_type=plan_schema(settings.searches),
        config={"temperature": 0.2, "maxTokens": settings.planner_max_tokens},
    )
    return result.output
