import json
import os
from pathlib import Path

import gradio as gr
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

from context import build_messages, build_system_prompt, load_pdf_text, load_text_file
from tools import execute_tool_call, get_enabled_tools


PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
MODEL_NAME = "gpt-4o-mini"


def request_llm_response(
    client: OpenAI,
    model: str,
    messages: list[dict[str, str]],
    enabled_tools: list[dict[str, object]] | None = None,
    contact_consent: bool = False,
) -> str:
    """Run up to three rounds of tool calls and return the final answer."""
    conversation = list(messages)
    enabled_tools = enabled_tools or []
    enabled_tool_names = {tool["function"]["name"] for tool in enabled_tools}
    tool_failed = False
    for round_number in range(4):
        request = {"model": model, "messages": conversation}
        if enabled_tools:
            request["tools"] = enabled_tools
            request["tool_choice"] = "none" if round_number == 3 else "auto"
        try:
            response = client.chat.completions.create(**request)
        except OpenAIError as error:
            raise gr.Error(
                "The AI request failed. Check the API key and model configuration, "
                "then try again."
            ) from error

        assistant_message = response.choices[0].message
        tool_calls = assistant_message.tool_calls
        if not tool_calls:
            if assistant_message.content is None:
                raise gr.Error("The AI service returned no text. Please try again.")
            if tool_failed:
                raise gr.Error(
                    "A requested action failed. Check the local records before retrying."
                )
            return assistant_message.content
        if round_number == 3:
            raise gr.Error("The tool-call limit was reached. Please try again.")

        conversation.append(assistant_message)
        for tool_call in tool_calls:
            result = execute_tool_call(
                tool_call.function.name,
                tool_call.function.arguments,
                contact_consent,
                enabled_tool_names,
            )
            if not result["ok"]:
                tool_failed = True
            conversation.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

    raise gr.Error("The tool-call limit was reached. Please try again.")


def load_profile_context(enable_profile_pdf: bool = False) -> str:
    """Load the approved summary and an explicitly enabled local profile PDF."""
    parts = [load_text_file(DATA_DIR / "summary.txt")]
    pdf_path = DATA_DIR / "profile.pdf"

    if enable_profile_pdf and pdf_path.exists():
        parts.append(load_pdf_text(pdf_path))

    return "\n\n".join(parts)


def main() -> None:
    load_dotenv(PROJECT_DIR / ".env")
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is missing. Copy .env.example to .env and add your key."
        )

    enable_profile_pdf = (
        os.getenv("ENABLE_PROFILE_PDF", "false").strip().lower() == "true"
    )
    enable_contact_capture = (
        os.getenv("ENABLE_CONTACT_CAPTURE", "false").strip().lower() == "true"
    )
    enable_unknown_question_logging = (
        os.getenv("ENABLE_UNKNOWN_QUESTION_LOGGING", "false").strip().lower()
        == "true"
    )
    enabled_tools = get_enabled_tools(
        enable_contact_capture, enable_unknown_question_logging
    )
    profile_context = load_profile_context(enable_profile_pdf)
    system_prompt = build_system_prompt(
        profile_context,
        enable_contact_capture,
        enable_unknown_question_logging,
    )
    client = OpenAI(api_key=api_key)

    def chat(
        message: str,
        history: list[dict[str, str]],
        contact_consent: bool = False,
    ) -> str:
        messages = build_messages(system_prompt, history, message)
        model = os.getenv("OPENAI_MODEL", MODEL_NAME)
        return request_llm_response(
            client,
            model,
            messages,
            enabled_tools=enabled_tools,
            contact_consent=contact_consent and enable_contact_capture,
        )

    description = (
        "Chat messages and profile context are sent to the configured LLM provider. "
        "Avoid sharing sensitive information."
    )
    additional_inputs = None
    additional_inputs_accordion = None
    if enable_contact_capture:
        description += (
            " If you choose to provide contact details, they are sent to the LLM "
            "provider and stored locally only with your consent."
        )
        additional_inputs = [
            gr.Checkbox(
                value=False,
                label=(
                    "I consent to send my name, email and optional message to the "
                    "LLM provider and save them locally."
                ),
            )
        ]
        additional_inputs_accordion = gr.Accordion(
            label="Optional contact consent", open=True
        )
    if enable_unknown_question_logging:
        description += (
            " Brief descriptions of unanswered professional questions are stored "
            "locally."
        )

    gr.ChatInterface(
        chat,
        title="Albert's AI Digital Twin",
        description=description,
        additional_inputs=additional_inputs,
        additional_inputs_accordion=additional_inputs_accordion,
    ).launch()


if __name__ == "__main__":
    main()
