"""Interfaz Gradio para Claude Agent SDK.

Instalación (Python 3.10+; comprueba requisitos de las versiones instaladas):
    pip install -U claude-agent-sdk "pydantic>=2" gradio python-dotenv resend

Archivo .env en el directorio del proyecto:
    ANTHROPIC_API_KEY=tu_clave
    CLAUDE_MODEL=haiku
    # CLAUDE_WRITER_MODEL=sonnet (opcional)
    # CLAUDE_MAX_BUDGET_USD=0.05 (opcional; estimación POR LLAMADA)
    CLAUDE_MAX_TURNS=5
    SEARCH_CONCURRENCY=3
    ENABLE_EMAIL=false
    # RESEND_API_KEY=...
    # EMAIL_FROM="ComplAI <onboarding@resend.dev>"
    # EMAIL_TO=tu-correo-verificado

Ejecutar:
    python deep_research_claude.py
"""
import gradio as gr

from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())#load_dotenv(override=False)


from research_manager_claude import ResearchManager


async def run(query: str):
    async for chunk in ResearchManager().run(query):
        yield chunk


def build_ui():
    with gr.Blocks() as ui:
        gr.Markdown("# Búsqueda Profunda — Claude Agent SDK")
        query_textbox = gr.Textbox(label="¿Sobre qué tema te gustaría investigar?")
        run_button = gr.Button("Ejecutar", variant="primary")
        report = gr.Markdown(label="Informe")
        run_button.click(fn=run, inputs=query_textbox, outputs=report)
        query_textbox.submit(fn=run, inputs=query_textbox, outputs=report)
    return ui


if __name__ == "__main__":
    build_ui().queue().launch(inbrowser=True)
