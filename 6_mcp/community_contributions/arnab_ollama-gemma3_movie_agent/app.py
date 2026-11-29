"""Gradio chat UI for the Movie MCP server with a local Ollama model."""

import os
from pathlib import Path

import gradio as gr
from agents import Agent, OpenAIChatCompletionsModel, Runner, set_tracing_disabled
from agents.mcp import MCPServerStdio
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv(override=True)
set_tracing_disabled(True)

APP_DIR = Path(__file__).resolve().parent
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:latest")

movie_params = {
    "command": "uv",
    "args": ["run", "movie_server.py"],
    "cwd": str(APP_DIR),
}

ollama_model = OpenAIChatCompletionsModel(
    model=OLLAMA_MODEL,
    openai_client=AsyncOpenAI(base_url=OLLAMA_BASE_URL, api_key="ollama"),
)

INSTRUCTIONS = """
You are a movie assistant that helps users get movie information.
Always call get_movie_details_tool for a new movie name — do not reuse an earlier search.

After the tool returns:
- Write a complete markdown reply covering every returned title
- Include year, runtime, and ratings when present
- Embed poster/image URLs as markdown images: ![title](url)
You may also call show_images, then still write the full text reply.

Never end on a tool call. The user must always see a finished answer.
"""


def _user_text(message) -> str:
    if isinstance(message, dict):
        return str(message.get("text") or message.get("content") or "").strip()
    return str(message or "").strip()


def _agent_text(result) -> str:
    output = getattr(result, "final_output", None)
    if output:
        return str(output)
    return "The model finished without a text reply. Try the search again."


async def run_movie_agent(user_message: str) -> str:
    async with MCPServerStdio(
        params=movie_params, client_session_timeout_seconds=120
    ) as movie_server:
        agent = Agent(
            name="movie_assistant",
            instructions=INSTRUCTIONS,
            model=ollama_model,
            mcp_servers=[movie_server],
        )
        result = await Runner.run(agent, user_message, max_turns=8)
        return _agent_text(result)


async def chat(message, history):
    user_message = _user_text(message)
    if not user_message:
        yield "Please type a movie name or question."
        return

    yield "Searching movies…"
    try:
        yield await run_movie_agent(user_message)
    except Exception as exc:
        yield f"Search failed: {exc}"


demo = gr.ChatInterface(
    fn=chat,
    chatbot=gr.Chatbot(
        height=700,
        min_height=500,
        render_markdown=True,
        autoscroll=True,
        placeholder="Ask about a movie…",
    ),
    title="Movie MCP Assistant",
    description=(
        f"Chat with a local **{OLLAMA_MODEL}** model that calls the Movie MCP server. "
        "Ask for a movie by name to fetch details and images."
    ),
    examples=[
        "Get the details of the movie The Prestige",
        "Search for The Dark Knight",
        "Find Inception and show posters",
    ],
)

if __name__ == "__main__":
    demo.launch(show_error=True)
