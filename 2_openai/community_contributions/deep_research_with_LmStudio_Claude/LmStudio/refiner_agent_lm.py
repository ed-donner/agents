"""Evalúa si una consulta requiere una aclaración antes de investigar."""
from pydantic import BaseModel, Field
from common.run_agent import run_agent_async

INSTRUCTIONS = (
    "Evalúa la consulta, sin contestarla ni realizar búsquedas. "
    "Solo pide una aclaración si la respuesta cambiaría de forma importante "
    "según un dato ausente (fecha o periodo, país o región, sector, público, "
    "plataforma o restricciones relevantes). Si la consulta es suficientemente "
    "clara o admite una suposición razonable, no hagas preguntas. "
    "No preguntes por número de búsquedas ni extensión; Python ya los ha fijado. "
    "Si es necesario, formula una sola pregunta breve y concreta en español. "
    "Devuelve needs_clarification=false y question='' si no es necesario. "
    "No reformules ni cambies la intención de la consulta."
)


class ClarificationResult(BaseModel):
    needs_clarification: bool = Field(description="Si es útil preguntar antes de investigar.")
    question: str = Field(description="Una pregunta concreta, o cadena vacía si no es necesaria.")


async def refiner_agent(query: str) -> ClarificationResult:
    result = await run_agent_async(
        INSTRUCTIONS,
        f"Consulta del usuario: {query}",
        output_type=ClarificationResult,
        config={"temperature": 0.1, "maxTokens": 1500},
    )
    return result.output
