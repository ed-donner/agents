import json
import os

import requests
from dotenv import load_dotenv

# Deployment environment variables take precedence over local .env values.
load_dotenv()

pushover_user = os.getenv("PUSHOVER_USER")
pushover_token = os.getenv("PUSHOVER_TOKEN")
pushover_url = "https://api.pushover.net/1/messages.json"

PUSH_TIMEOUT = 10
MAX_PUSH_LENGTH = 1024


def push(text):
    """Return only after Pushover confirms API acceptance."""
    if not pushover_user or not pushover_token:
        raise RuntimeError("Notification service is not configured.")

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Notification must contain text.")

    if len(text) > MAX_PUSH_LENGTH:
        raise ValueError("Notification exceeds the service message limit.")

    response = requests.post(
        pushover_url,
        data={
            "token": pushover_token,
            "user": pushover_user,
            "message": text,
        },
        timeout=PUSH_TIMEOUT,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or payload.get("status") != 1:
        raise RuntimeError("Notification service did not confirm acceptance.")


def record_user_details(email="", name="Name not provided", notes="", phone=""):
    """Retain Ed's positional email/name/notes interface; add optional phone."""
    if not all(isinstance(value, str) for value in (email, name, notes, phone)):
        return "Contact information must be supplied as text."

    if not email.strip() and not phone.strip():
        return "Please provide an email address or phone number."

    # Preserve the contact values verbatim, including phone formatting.
    # No rigid phone-number validation.
    text = (
        f"Professional contact request\n"
        f"Name: {name}\n"
        f"Email: {email}\n"
        f"Phone: {phone}"
    )
    if len(text) > MAX_PUSH_LENGTH:
        return "The contact details are too long. Please provide shorter details."

    if notes.strip():
        remaining = MAX_PUSH_LENGTH - len(text) - len("\nNotes: ")
        if remaining > 0:
            text += "\nNotes: " + notes[:remaining]

    push(text)
    return "Contact request successfully submitted to David's notification service."


def record_unknown_question(question):
    if not isinstance(question, str) or not question.strip():
        return "Please provide a relevant professional question."

    prefix = "Unanswered professional question: "
    # Bound the notification without cutting any contact details.
    push(prefix + question[:MAX_PUSH_LENGTH - len(prefix)])
    return "Professional question submitted to David's notification service."


record_user_details_json = {
    "name": "record_user_details",
    "description": (
        "Record a visitor's own contact details when voluntarily provided "
        "and the visitor requests or agrees to professional follow-up "
        "from David Ashelman. Accept an email address, telephone number, "
        "or both. Never invent missing information."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "email": {"type": "string", "description": "The visitor's email address"},
            "name": {"type": "string", "description": "The visitor's name, if provided"},
            "phone": {
                "type": "string",
                "description": "The visitor's telephone number, preserving its original formatting",
            },
            "notes": {
                "type": "string",
                "description": (
                    "Optional professional context the visitor agrees to share "
                    "for follow-up. Exclude unrelated or sensitive information."
                ),
            },
        },
        "required": [],
        "additionalProperties": False,
    },
}

record_unknown_question_json = {
    "name": "record_unknown_question",
    "description": (
        "Record a relevant professional question about David Ashelman "
        "that cannot be answered using the knowledge base. Do not record "
        "unrelated questions, credentials, or sensitive personal information."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "question": {
                "type": "string",
                "description": "The unanswered professional question, without personal details",
            },
        },
        "required": ["question"],
        "additionalProperties": False,
    },
}

tools = [
    {"type": "function", "function": record_user_details_json},
    {"type": "function", "function": record_unknown_question_json},
]

# Explicit registry: do not dispatch using globals().
# Retain Ed's existing registry name, tool_map.
tool_map = {
    "record_user_details": record_user_details,
    "record_unknown_question": record_unknown_question,
}


def handle_tool_calls(tool_calls, completed=None):
    """Return one result per tool call, including failures.

    completed is an optional per-request cache to avoid repeating identical
    calls within the current chat turn.
    """
    if completed is None:
        completed = {}

    results = []
    for tool_call in tool_calls:
        tool_name = tool_call.function.name
        try:
            arguments = json.loads(tool_call.function.arguments)
            tool = tool_map.get(tool_name)

            if tool is None:
                result = "Unsupported tool requested."
            elif not isinstance(arguments, dict):
                result = "Tool arguments must be a JSON object."
            else:
                print(f"Tool called: {tool_name}", flush=True)
                cache_key = (tool_name, json.dumps(arguments, sort_keys=True))
                if cache_key in completed:
                    result = completed[cache_key]
                else:
                    result = tool(**arguments)
                    completed[cache_key] = result

        except Exception as exc:
            # Do not log exception text, arguments, credentials or contact data.
            print(f"Tool execution failed: {type(exc).__name__}", flush=True)
            result = (
                "Unable to confirm the requested operation. "
                "Do not claim that it succeeded."
            )

        results.append({
            "role": "tool",
            "content": json.dumps(result, ensure_ascii=False),
            "tool_call_id": tool_call.id,
        })

    return results
