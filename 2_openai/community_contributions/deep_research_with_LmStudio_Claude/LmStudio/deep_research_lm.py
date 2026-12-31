"""Interfaz Gradio: briefing, informe y panel Dev Log en streaming."""
from common.config import load_config
load_config()

import gradio as gr
from common.dev_log import get_logger, stream_events
from common.research_settings import (
    ResearchSettings, PreparedResearch, MIN_SEARCHES, MAX_SEARCHES,
    MIN_WORDS, MAX_WORDS, DEFAULT_SEARCHES, DEFAULT_WORDS,
)
from .research_manager_lm import ResearchManager

logger = get_logger(__name__)


def append_log(history: str, entry: str) -> str:
    return (history + "\n" + entry).strip("\n")


def view(history: str, report: str, pending: PreparedResearch | None = None, busy: bool = False):
    """Orden de salidas de ambos eventos Gradio."""
    return (
        history,
        report,
        pending,
        gr.update(visible=pending is not None),
        pending.clarification_question if pending else "",
        "",  # Limpia el campo de respuesta al inicio de cada fase.
        gr.update(interactive=not busy),
        gr.update(interactive=not busy),
    )


async def prepare_and_run(query: str, searches: int, words: int, refine: bool, history: str):
    history = append_log(history or "", "──────── Nueva investigación ────────")
    report = ""
    yield view(history, report, busy=True)
    settings = ResearchSettings(searches, words, refine)

    async def work(publish):
        manager = ResearchManager()
        prepared = await manager.prepare(query, settings)
        if prepared.clarification_question:
            publish("question", prepared)
        else:
            async for chunk in manager.run(prepared.query, prepared.settings):
                publish("report", chunk)

    pending = None
    async for kind, value in stream_events(work):
        if kind == "log":
            history = append_log(history, value)
        elif kind == "report":
            report = value
        elif kind == "question":
            pending = value
        yield view(history, report, pending, busy=True)
    yield view(history, report, pending, busy=False)


async def continue_run(pending: PreparedResearch | None, answer: str, history: str):
    history = history or ""
    report = ""
    yield view(history, report, busy=True)
    if pending is None:
        history = append_log(history, "No hay ninguna investigación pendiente.")
        yield view(history, report)
        return

    async def work(publish):
        manager = ResearchManager()
        if answer.strip():
            logger.info("Aclaración recibida. Continuando investigación.")
        else:
            logger.info("Continuando sin aclaración adicional.")
        async for chunk in manager.run(pending.resolved_query(answer), pending.settings):
            publish("report", chunk)

    async for kind, value in stream_events(work):
        if kind == "log":
            history = append_log(history, value)
        elif kind == "report":
            report = value
        yield view(history, report, busy=True)
    yield view(history, report)


def build_ui():
    css = "#dev_log textarea { font-family: Consolas, monospace; overflow-y: auto; }"
    with gr.Blocks(css=css) as ui:
        gr.Markdown("# Deep Research — LM Studio")
        query = gr.Textbox(label="¿Qué quieres investigar?", lines=3)
        with gr.Row():
            searches = gr.Slider(MIN_SEARCHES, MAX_SEARCHES, value=DEFAULT_SEARCHES, step=1, label="Número de búsquedas")
            words = gr.Slider(MIN_WORDS, MAX_WORDS, value=DEFAULT_WORDS, step=100, label="Palabras aproximadas del informe")
        page_estimate = gr.Markdown(f"≈ {DEFAULT_WORDS / 300:.1f} páginas (estimación a 300 palabras por página).")
        words.change(lambda n: f"≈ {n / 300:.1f} páginas (estimación a 300 palabras por página).", words, page_estimate, queue=False)
        refine = gr.Checkbox(value=True, label="Preguntar si la consulta necesita aclaración")
        start = gr.Button("Investigar", variant="primary")
        pending = gr.State(None)
        with gr.Group(visible=False) as clarification:
            question = gr.Textbox(label="Pregunta del Refiner", interactive=False)
            answer = gr.Textbox(label="Tu aclaración (opcional)")
            proceed = gr.Button("Continuar", variant="primary")
        with gr.Row():
            with gr.Column(scale=3):
                gr.Markdown("## Informe")
                report = gr.Markdown()
            with gr.Column(scale=2):
                log = gr.Textbox(label="Dev Log", lines=22, max_lines=22, interactive=False,
                                 autoscroll=True, elem_id="dev_log")
        outputs = [log, report, pending, clarification, question, answer, start, proceed]
        # Un único trabajo LM a la vez, también si se pulsa Continuar.
        start.click(prepare_and_run, [query, searches, words, refine, log], outputs,
                    concurrency_limit=1, concurrency_id="lmstudio")
        proceed.click(continue_run, [pending, answer, log], outputs,
                      concurrency_limit=1, concurrency_id="lmstudio")
    return ui


if __name__ == "__main__":
    build_ui().queue().launch(inbrowser=True)
