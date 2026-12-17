import json
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent / "data"
STORAGE_LOCK = threading.Lock()
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$")
PERSONAL_DATA_PATTERN = re.compile(
    r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|(?<!\w)\+?\d[\d ()-]{7,}\d(?!\w)"
)


def save_record(file_path: Path, record: dict[str, object]) -> None:
    """Append a record, leaving invalid or unreadable files untouched."""
    with STORAGE_LOCK:
        try:
            with file_path.open("r", encoding="utf-8") as file:
                records = json.load(file)
        except FileNotFoundError:
            records = []
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError(f"Invalid JSON in {file_path.name}; file not changed.") from error

        if not isinstance(records, list):
            raise ValueError(f"Expected a JSON array in {file_path.name}; file not changed.")

        records.append(record)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=file_path.parent,
                prefix=".record-",
                suffix=".tmp",
                delete=False,
            ) as file:
                temporary_path = Path(file.name)
                json.dump(records, file, ensure_ascii=False, indent=2)
                file.write("\n")
            os.replace(temporary_path, file_path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)


def record_contact_request(
    name: str, email: str, consent: bool, message: str = ""
) -> dict[str, object]:
    """Save contact details only when explicit consent is true."""
    if consent is not True:
        raise ValueError("Explicit consent is required to record contact details.")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        raise ValueError("A name of at most 100 characters is required.")
    if (
        not isinstance(email, str)
        or len(email.strip()) > 254
        or ".." in email.strip()
        or not EMAIL_PATTERN.fullmatch(email.strip())
    ):
        raise ValueError("A valid email address is required.")
    if not isinstance(message, str) or len(message.strip()) > 500:
        raise ValueError("The optional message must be at most 500 characters.")

    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "name": name.strip(),
        "email": email.strip(),
        "message": message.strip(),
        "consent": True,
    }
    save_record(DATA_DIR / "contact_requests.json", record)
    return {"ok": True, "message": "Contact request saved locally."}


def record_unknown_question(question: str) -> dict[str, object]:
    """Save a short question description without obvious contact details."""
    if (
        not isinstance(question, str)
        or not question.strip()
        or len(question.strip()) > 240
    ):
        raise ValueError("A question description of at most 240 characters is required.")
    if PERSONAL_DATA_PATTERN.search(question):
        raise ValueError("Question descriptions must not contain contact details.")

    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "question": question.strip(),
    }
    save_record(DATA_DIR / "unknown_questions.json", record)
    return {"ok": True, "message": "Unknown question saved locally."}


TOOL_SCHEMAS = {
    "record_contact_request": {
        "type": "function",
        "function": {
            "name": "record_contact_request",
            "description": (
                "Record a visitor's contact request only after the visitor consents "
                "to sending contact details to the LLM provider and saving them locally."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Visitor's name."},
                    "email": {"type": "string", "description": "Visitor's email address."},
                    "consent": {
                        "type": "boolean",
                        "description": "Visitor consent checkbox is checked for this turn.",
                    },
                    "message": {
                        "type": "string",
                        "description": "Optional message supplied by the visitor.",
                    },
                },
                "required": ["name", "email", "consent"],
                "additionalProperties": False,
            },
        },
    },
    "record_unknown_question": {
        "type": "function",
        "function": {
            "name": "record_unknown_question",
            "description": (
                "Call before answering any professional question whose answer is not "
                "in the profile, including an unspecified consulting rate. Record a "
                "brief, non-sensitive description without personal or contact details."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {
                        "type": "string",
                        "description": "Short non-sensitive question description.",
                    }
                },
                "required": ["question"],
                "additionalProperties": False,
            },
        },
    },
}


def get_enabled_tools(
    enable_contact_capture: bool,
    enable_unknown_question_logging: bool,
) -> list[dict[str, object]]:
    """Return schemas only for the locally enabled features."""
    enabled_names = []
    if enable_contact_capture:
        enabled_names.append("record_contact_request")
    if enable_unknown_question_logging:
        enabled_names.append("record_unknown_question")
    return [TOOL_SCHEMAS[name] for name in enabled_names]


def execute_tool_call(
    name: str,
    arguments_json: str,
    contact_consent: bool,
    enabled_tool_names: set[str],
) -> dict[str, object]:
    """Parse and dispatch one allowlisted tool call, returning a safe result."""
    tool_map = {
        "record_contact_request": record_contact_request,
        "record_unknown_question": record_unknown_question,
    }
    if name not in tool_map:
        return {"ok": False, "error": "Unknown tool."}
    if name not in enabled_tool_names:
        return {"ok": False, "error": "Tool is disabled."}

    try:
        arguments = json.loads(arguments_json)
    except (json.JSONDecodeError, TypeError):
        return {"ok": False, "error": "Invalid tool arguments: expected JSON."}
    if not isinstance(arguments, dict):
        return {"ok": False, "error": "Invalid tool arguments: expected an object."}
    if name == "record_contact_request" and contact_consent is not True:
        return {"ok": False, "error": "Visitor consent checkbox is required."}

    try:
        return tool_map[name](**arguments)
    except TypeError:
        return {
            "ok": False,
            "error": "Invalid tool arguments; record not saved.",
        }
    except ValueError as error:
        return {"ok": False, "error": str(error)}
    except OSError:
        return {"ok": False, "error": "Local storage failed; record not saved."}
