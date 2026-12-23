import os
from dotenv import load_dotenv

load_dotenv()

PROVIDERS = {
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "api_key": os.getenv("GOOGLE_API_KEY"),
        "models": [
            "gemini-helium",
            "gemini-4-hydrogen",
            "gemini-live-duplex-1",
            "gemini-3.8-flash",
            "gemini-3.6-flash",
            "gemini-3.5-flash-lite",
            "gemini-3.1-flash-lite",
        ],
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "api_key": os.getenv("GROQ_API_KEY"),
        "models": [
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "qwen/qwen3.8-27b",
        ],
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "api_key": os.getenv("OPENROUTER_API_KEY"),
        "models": [
            "openrouter/free",
        ],
    },
    "cloudflare": {
        "base_url": f"https://api.cloudflare.com/client/v4/accounts/{os.getenv('CLOUDFLARE_ACCOUNT_ID', '<ACCOUNT_ID>')}/ai/v1",
        "api_key": os.getenv("CLOUDFLARE_API_KEY"),
        "models": [
            "@cf/openai/gpt-oss-120b",
            "@cf/openai/gpt-oss-20b",
            "@cf/meta/llama-3.1-8b-instruct",
        ],
    },
    "ollama": {
        "base_url": "http://localhost:11434/v1",
        "api_key": os.getenv("OLLAMA_API_KEY", "ollama"),
        "models": [
            "smollm:135m",
        ],
    },
}