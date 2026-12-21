"""OpenAI-compatible gateway shared by the arcade agents."""
import os
from pathlib import Path
from types import SimpleNamespace

from google.adk.models.lite_llm import LiteLlm

if Path(__file__).with_name("llm_gateway_local.py").is_file():
    import llm_gateway_local as llm_gateway
else:
    llm_gateway = SimpleNamespace(
        model=os.getenv("LLM_GATEWAY_MODEL"),
        base_url=os.getenv("LLM_GATEWAY_BASE_URL"),
        api_key=os.getenv("LLM_GATEWAY_API_KEY"),
    )


def validate_gateway():
    if not all((llm_gateway.model, llm_gateway.base_url, llm_gateway.api_key)):
        raise SystemExit("Set LLM_GATEWAY_MODEL, LLM_GATEWAY_BASE_URL and LLM_GATEWAY_API_KEY.")


def adk_model() -> LiteLlm:
    validate_gateway()
    return LiteLlm(model=f"openai/{llm_gateway.model}", api_base=llm_gateway.base_url,
                   api_key=llm_gateway.api_key, _skip_mcp_handler=True)


def worker_env() -> dict[str, str]:
    validate_gateway()
    return {
        **{key: value for key, value in os.environ.items()
           if key in {"PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "SystemRoot", "TEMP", "TMP",
                      "TMPDIR", "APPDATA", "LOCALAPPDATA", "LANG", "LC_ALL", "BOARD_PATH",
                      "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "NODE_EXTRA_CA_CERTS", "VIRTUAL_ENV",
                      "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "COMSPEC", "PATHEXT"}},
        "WORKER_MODEL": llm_gateway.model,
        "OPENAI_BASE_URL": llm_gateway.base_url,
        "OPENAI_API_KEY": llm_gateway.api_key,
        "PYTHON_DOTENV_DISABLED": "1",
    }
