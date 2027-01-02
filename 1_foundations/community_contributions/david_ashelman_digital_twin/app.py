import os

import gradio as gr
from dotenv import load_dotenv
from openai import OpenAI

from context import TWIN_SYSTEM_PROMPT
from tools import tools, handle_tool_calls
from styles import CSS, JS, EXAMPLES

load_dotenv()

MODEL_NAME = os.getenv("TWIN_MODEL", "gpt-5.4-mini")
MAX_TOOL_ROUNDS = 5
MAX_TOOL_CALLS = 10
MAX_MESSAGE_LENGTH = 8000
MAX_HISTORY_MESSAGES = 20
MAX_HISTORY_CHARS = 32000
MAX_COMPLETION_TOKENS = 4096
API_TIMEOUT = 30

openai = OpenAI(timeout=API_TIMEOUT, max_retries=0)
system = [{"role": "system", "content": TWIN_SYSTEM_PROMPT}]


def bounded_history(history):
    """Keep recent complete text messages within a character budget."""
    selected = []
    remaining = MAX_HISTORY_CHARS

    for item in reversed((history or [])[-MAX_HISTORY_MESSAGES:]):
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = item.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        if len(content) > remaining:
            break
        selected.append({"role": role, "content": content})
        remaining -= len(content)

    selected.reverse()
    # Avoid beginning retained history with an orphan assistant response.
    while selected and selected[0]["role"] == "assistant":
        selected.pop(0)
    return selected


def get_response(messages):
    return openai.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        tools=tools,
        max_completion_tokens=MAX_COMPLETION_TOKENS,
    )


def chat(message, history):
    if not isinstance(message, str) or not message.strip():
        return "Please enter a question about David's professional experience."

    if len(message) > MAX_MESSAGE_LENGTH:
        return "Please shorten your message and try again."

    messages = system + bounded_history(history) + [
        {"role": "user", "content": message}
    ]

    tool_rounds = 0
    total_tool_calls = 0
    completed = {}

    try:
        response = get_response(messages)

        while response.choices[0].finish_reason == "tool_calls":
            assistant_message = response.choices[0].message
            tool_calls = assistant_message.tool_calls or []

            if not tool_calls:
                return "I received an incomplete tool request. Please try again."

            if (tool_rounds >= MAX_TOOL_ROUNDS
                    or total_tool_calls + len(tool_calls) > MAX_TOOL_CALLS):
                return (
                    "Processing limit reached. Some earlier operations may "
                    "have completed; please avoid repeating contact details unnecessarily."
                )

            tool_rounds += 1
            total_tool_calls += len(tool_calls)

            messages.append(assistant_message)
            messages.extend(handle_tool_calls(tool_calls, completed))
            response = get_response(messages)

        return response.choices[0].message.content or (
            "I couldn't produce a complete answer. Please try a shorter question."
        )

    except Exception as exc:
        # Avoid exposing API errors, secrets or visitor content.
        print(f"Chat request failed: {type(exc).__name__}", flush=True)
        return (
            "The service could not complete this request. Please try again later. "
            "If you requested contact, an earlier notification may already have been submitted."
        )


if __name__ == "__main__":
    demo = gr.ChatInterface(
        chat,
        examples=EXAMPLES,
        cache_examples=False,
        title="David Ashelman | Digital Twin",
        description=(
            "Talk to David's AI twin about his career. "
            "Contact details you voluntarily share for follow-up are sent "
            "to David through a notification service."
        ),
        chatbot=gr.Chatbot(show_label=False),
    )
    # Local use stays on loopback; Render provides PORT for public binding.
    launch_options = {"css": CSS, "js": JS, "theme": gr.themes.Base()}
    if os.getenv("PORT"):
        launch_options.update(
            server_name="0.0.0.0",
            server_port=int(os.environ["PORT"]),
        )
    demo.launch(**launch_options)
