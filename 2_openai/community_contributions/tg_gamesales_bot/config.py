"""Loads all settings from the .env file. Everything you can configure lives here."""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)


def _require(name: str) -> str:
    """Return a required setting, or stop with a clear message if it's missing."""
    value = os.getenv(name, "").strip()
    if not value:
        sys.exit(
            f"\nMissing setting: {name}\n"
            "Copy .env.example to .env, fill it in, and run again. See README.md.\n"
        )
    return value


def _number(name: str, default, cast=float):
    """Return an optional numeric setting, or the default if it isn't set."""
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return cast(raw)
    except ValueError:
        sys.exit(f"\nSetting {name} must be a number, but it is: {raw!r}\n")


# --- Required ---
TELEGRAM_BOT_TOKEN = _require("TELEGRAM_BOT_TOKEN")
_require("OPENAI_API_KEY")  # the OpenAI library reads this one by itself
PUSHOVER_USER_KEY = _require("PUSHOVER_USER_KEY")
PUSHOVER_APP_TOKEN = _require("PUSHOVER_APP_TOKEN")
CONTACT_EMAIL = _require("CONTACT_EMAIL")  # sent to the price API so they can reach you

# --- Optional ---
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "").strip() or "gpt-4o-mini"
STORE_NAME = os.getenv("STORE_NAME", "").strip() or "GameZone"
MARKUP_PERCENT = max(0.0, _number("MARKUP_PERCENT", 0.0))
MAX_MESSAGES_PER_MINUTE = max(1, _number("MAX_MESSAGES_PER_MINUTE", 10, int))
