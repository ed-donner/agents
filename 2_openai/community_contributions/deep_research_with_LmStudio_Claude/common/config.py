import os
from pathlib import Path
from dotenv import load_dotenv

COURSE_ROOT = Path(__file__).resolve().parents[4]
ENV_PATH = COURSE_ROOT / ".env"

def load_config() -> None:
    print("Ruta .env:", ENV_PATH)
    print("Existe .env:", ENV_PATH.exists())

    load_dotenv(ENV_PATH)

    print("ENABLE_EMAIL:", os.getenv("ENABLE_EMAIL"))
    print("RESEND_API_KEY configurada:",
          bool(os.getenv("RESEND_API_KEY")))