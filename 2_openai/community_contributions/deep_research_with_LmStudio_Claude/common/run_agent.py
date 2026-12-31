"""Ejecución genérica y reutilizable de agentes con LM Studio."""
import asyncio
import os
from typing import Callable, TypeVar, Generic, Literal

import json
from pydantic import BaseModel, ValidationError

import lmstudio as lms
from pydantic import BaseModel

MODEL_OA = "openai/gpt-oss-20b"
MODEL_qwen = "qwen2.5-coder-0.5b-qwq-draft"

T = TypeVar("T", bound=BaseModel)
OutputT = TypeVar("OutputT")

class AgentResult(BaseModel, Generic[OutputT]):
    output: OutputT
    mode: Literal["text", "structured", "tools"]
    

def parse_structured_result(result, output_type):
    parsed = result.parsed

    # Caso 1: LM Studio devuelve un diccionario.
    if not isinstance(parsed, str):
        return output_type.model_validate(parsed)

    # Caso 2: devuelve un JSON como texto.
    for text in (result.content, parsed):
        if not isinstance(text, str):
            continue

        try:
            return output_type.model_validate_json(text)
        except ValidationError:
            pass

    # Caso 3: devuelve razonamiento seguido de JSON.
    decoder = json.JSONDecoder()

    for pos in range(len(parsed) - 1, -1, -1):
        if parsed[pos] == "{":
            try:
                obj, _ = decoder.raw_decode(parsed[pos:])
                return output_type.model_validate(obj)

            except (json.JSONDecodeError, ValidationError):
                continue

    raise ValueError(
        f"No se encontró un JSON válido para {output_type.__name__}"
    )


def run_agent(
    instructions: str,
    task: str,
    model: str | None = None,
    *,
    output_type: type[T] | None = None,
    tools: list[Callable] | None = None,
    config: dict | None = None,
    max_rounds: int = 4,
    require_text: bool = True,
) ->  AgentResult[ str ] | AgentResult[T]:#->str | T:
    """Ejecuta un agente en uno de tres modos: texto, Pydantic o herramientas.

    Modelo explícito > LMSTUDIO_MODEL > MODEL_OA.
    Si el identificador es "", utiliza un modelo ya cargado.
    Para combinar herramientas y salida estructurada, realiza dos llamadas:
    primero tools y después output_type.
    """
    if tools and output_type is not None:
        raise ValueError("Usa tools u output_type, no ambos en la misma llamada.")
    if max_rounds < 1:
        raise ValueError("max_rounds debe ser positivo.")

    model_key = model if model is not None else os.getenv("LMSTUDIO_MODEL", MODEL_OA)
    chat = lms.Chat(instructions)
    chat.add_user_message(task)
    prediction_options = {"config": config} if config is not None else {}
    

    # El cliente queda acotado a la llamada y se cierra al terminar.
    with lms.Client() as client:
        llm = client.llm.model(model_key) if model_key else client.llm.model()
        print("Context Length:", llm.get_context_length())
        if output_type is not None:
            result = llm.respond(chat, response_format=output_type, **prediction_options)
            print(f"[STRUCTURED] Tipo: {output_type.__name__}")
            print("[STRUCTURED] Estadísticas:", result.stats)
            print("[STRUCTURED] Stop reason:", result.stats.stop_reason)
            print("[STRUCTURED] Tipo recibido:", type(result.parsed).__name__)
            try:
                data = parse_structured_result(result, output_type)
            except ValueError:
                print("[ERROR JSON] Final de la respuesta:")
                print(repr(result.content[-500:]))
                raise            
            return AgentResult(output=data, mode="structured")

        if not tools:
            result = llm.respond(chat, **prediction_options)
            #return result.content
            return AgentResult(output=result.content, mode="text")

        predictions = []

        def check_round(round_index: int):
            if round_index >= max_rounds:
                raise RuntimeError("Límite de rondas de herramientas alcanzado.")

        llm.act(
            chat, tools,
            on_message=chat.append,
            on_prediction_completed=lambda result: predictions.append(result.content),
            on_round_start=check_round,
            **prediction_options,
        )
        final_text = (predictions[-1] or "").strip() if predictions else ""
        if require_text and not final_text:
            raise RuntimeError("El modelo no devolvió una respuesta de texto final.")
        #return final_text
        return AgentResult(output=final_text, mode="tools")


async def run_agent_async(*args, **kwargs):
    """Versión asíncrona: no bloquea el event loop de Gradio."""
    return await asyncio.to_thread(run_agent, *args, **kwargs)
