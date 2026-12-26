"""General-purpose sandbox tools, in the style of Claude Code.

Agents get file tools that work on the sandbox folder and one run_command tool
that runs any shell command inside a Docker container. The container stays up
for the whole crew run, so anything installed in one command is still there in
the next. Only the sandbox folder is mounted, and no API keys enter it.
"""
import os
import shutil
import subprocess
from pathlib import Path

from crewai.tools import tool

SANDBOX_DIR = Path(__file__).parents[3] / "sandbox"
IMAGE = "dev-team-agents-sandbox:1"
CONTAINER = "dev-team-agents-sandbox"
APP_PORT = os.getenv("SANDBOX_PORT", "8000")

# Node 22 on Debian, plus uv (which installs any Python version on demand).
# Agents can apt-get install other toolchains, such as PHP or Go, as needed.
DOCKERFILE = """
FROM node:22-bookworm
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/
ENV UV_LINK_MODE=copy CI=true npm_config_yes=true DEBIAN_FRONTEND=noninteractive
WORKDIR /workspace
"""

SKIP_DIRS = {"node_modules", ".venv", "venv", ".git", "__pycache__", "dist", "build",
             ".next", ".nuxt", ".angular", "vendor", ".pytest_cache", ".mypy_cache"}
MAX_LIST_ENTRIES = 400
MAX_READ_CHARS = 100_000
MAX_OUTPUT_CHARS = 12_000
DEFAULT_TIMEOUT = 300
MAX_TIMEOUT = 900


class SandboxError(Exception):
    pass


def _docker(*args: str, timeout: int = 600, input: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout, input=input)


def _ensure_image() -> None:
    if _docker("image", "inspect", IMAGE).returncode == 0:
        return
    print(f"Building sandbox image {IMAGE} (first run only)...")
    result = _docker("build", "-t", IMAGE, "-", input=DOCKERFILE, timeout=1200)
    if result.returncode != 0:
        raise SandboxError(f"Could not build the sandbox image:\n{result.stderr[-3000:]}")


def stop_sandbox() -> None:
    """Remove the sandbox container if it exists."""
    _docker("rm", "-f", CONTAINER)


def start_sandbox() -> None:
    """Wipe the sandbox folder and start a fresh container with it mounted at /workspace."""
    if _docker("info").returncode != 0:
        raise SandboxError("Docker is not running. Start Docker Desktop and try again.")
    _ensure_image()
    stop_sandbox()
    if SANDBOX_DIR.exists():
        shutil.rmtree(SANDBOX_DIR)
    SANDBOX_DIR.mkdir(parents=True)

    base = ["run", "-d", "--name", CONTAINER, "--memory", "4g", "--cpus", "4",
            "-v", f"{SANDBOX_DIR}:/workspace", "-w", "/workspace"]
    tail = [IMAGE, "sleep", "infinity"]
    result = _docker(*base, "-p", f"127.0.0.1:{APP_PORT}:8000", *tail)
    port_busy = ("port is already allocated" in result.stderr
                 or "ports are not available" in result.stderr)
    if result.returncode != 0 and port_busy:
        print(f"Port {APP_PORT} is busy; starting the sandbox without publishing it.")
        stop_sandbox()
        result = _docker(*base, *tail)
    if result.returncode != 0:
        raise SandboxError(f"Could not start the sandbox container:\n{result.stderr[-3000:]}")


def _resolve(path: str) -> Path:
    """Map a sandbox-relative path to the real path, refusing anything outside the sandbox."""
    root = SANDBOX_DIR.resolve()
    target = (root / path).resolve()
    if target != root and root not in target.parents:
        raise SandboxError(f"Path is outside the sandbox: {path}. Use a path relative to the sandbox root.")
    return target


def _trim(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
    if len(text) <= limit:
        return text
    head, tail = limit // 3, limit - limit // 3
    skipped = len(text) - head - tail
    return f"{text[:head]}\n\n... [{skipped} characters omitted] ...\n\n{text[-tail:]}"


@tool("list_files")
def list_files(path: str = ".") -> str:
    """
    List files under a folder of the sandbox, recursively, as paths relative to the sandbox root.
    Skips dependency and build folders such as node_modules, .venv, dist and build.

    Args:
        path: Folder relative to the sandbox root. Defaults to the root.
    Returns:
        One path per line (folders end with /), or a message if the folder is empty or missing.
    """
    try:
        start = _resolve(path)
    except SandboxError as e:
        return str(e)
    if not start.is_dir():
        return f"No such folder in the sandbox: {path}"
    root = SANDBOX_DIR.resolve()
    entries: list[str] = []
    for dirpath, dirnames, filenames in os.walk(start):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel = Path(dirpath).relative_to(root)
        for d in dirnames:
            entries.append(f"{rel / d}/")
        for f in sorted(filenames):
            entries.append(str(rel / f))
        if len(entries) > MAX_LIST_ENTRIES:
            return "\n".join(entries[:MAX_LIST_ENTRIES]) + f"\n... more than {MAX_LIST_ENTRIES} entries; list a subfolder."
    return "\n".join(entries) if entries else f"The folder {path} is empty."


@tool("read_file")
def read_file(path: str) -> str:
    """
    Read a text file from the sandbox.

    Args:
        path: File path relative to the sandbox root, e.g. "backend/app/main.py".
    Returns:
        The file's contents (very large files are shortened in the middle), or an error message.
    """
    try:
        target = _resolve(path)
    except SandboxError as e:
        return str(e)
    if not target.is_file():
        return f"No such file in the sandbox: {path}"
    try:
        return _trim(target.read_text(), MAX_READ_CHARS)
    except UnicodeDecodeError:
        return f"{path} is not a text file."


@tool("write_file")
def write_file(path: str, content: str) -> str:
    """
    Create or overwrite a file in the sandbox, creating any missing folders.
    To change part of an existing file, prefer edit_file.

    Args:
        path: File path relative to the sandbox root, e.g. "frontend/src/App.tsx".
        content: The full text to write.
    Returns:
        A confirmation, or an error message.
    """
    try:
        target = _resolve(path)
    except SandboxError as e:
        return str(e)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    return f"Wrote {len(content)} characters to {path}."


@tool("edit_file")
def edit_file(path: str, old_text: str, new_text: str) -> str:
    """
    Replace one exact piece of text in a sandbox file. old_text must appear exactly once;
    include enough surrounding lines to make it unique.

    Args:
        path: File path relative to the sandbox root.
        old_text: The exact text to replace, including whitespace.
        new_text: The replacement text.
    Returns:
        A confirmation, or an error message explaining why nothing was changed.
    """
    try:
        target = _resolve(path)
    except SandboxError as e:
        return str(e)
    if not target.is_file():
        return f"No such file in the sandbox: {path}"
    text = target.read_text()
    count = text.count(old_text)
    if count == 0:
        return f"old_text was not found in {path}. Nothing changed. Read the file and copy the text exactly."
    if count > 1:
        return f"old_text appears {count} times in {path}. Nothing changed. Include more surrounding text."
    target.write_text(text.replace(old_text, new_text, 1))
    return f"Edited {path}."


@tool("run_command")
def run_command(command: str, workdir: str = ".", timeout_seconds: int = DEFAULT_TIMEOUT) -> str:
    """
    Run a shell command (bash) inside the sandbox container, where the sandbox is /workspace.
    Use it to scaffold projects, install packages, build, and run tests: for example
    "uv init --app backend", "npm create vite@latest frontend -- --template react-ts", "npm test".
    The container has Node 22, npm, and uv (use uv to get Python); apt-get works for anything else.
    Commands cannot be interactive: always pass flags such as --yes, --defaults or --no-interaction.
    Never start a server or watcher that keeps running (dev servers, --watch); it will hit the timeout.

    Args:
        command: The bash command to run.
        workdir: Folder relative to the sandbox root to run it in. Defaults to the root.
        timeout_seconds: Maximum run time, up to 900. Defaults to 300.
    Returns:
        The exit code and the combined output (long output is shortened in the middle).
    """
    try:
        cwd = _resolve(workdir)
    except SandboxError as e:
        return str(e)
    if not cwd.is_dir():
        return f"No such folder in the sandbox: {workdir}"
    limit = max(1, min(int(timeout_seconds), MAX_TIMEOUT))
    rel = cwd.relative_to(SANDBOX_DIR.resolve()).as_posix()
    container_cwd = "/workspace" if rel == "." else f"/workspace/{rel}"
    try:
        result = _docker("exec", "-w", container_cwd, CONTAINER,
                         "timeout", "-k", "5", str(limit), "bash", "-lc", f"exec 2>&1\n{command}",
                         timeout=limit + 30)
    except subprocess.TimeoutExpired:
        return f"The command did not finish within {limit} seconds and was stopped."
    if "No such container" in result.stderr or "is not running" in result.stderr:
        return "The sandbox container is not running. It is started at the beginning of each crew run."
    output = (result.stdout or "") + (result.stderr or "")
    note = f"\n(The command was stopped after {limit} seconds.)" if result.returncode == 124 else ""
    return f"Exit code: {result.returncode}{note}\n\n{_trim(output) or '(no output)'}"


sandbox_tools = [list_files, read_file, write_file, edit_file, run_command]


def _never_cache(*_args, **_kwargs) -> bool:
    return False


# Sandbox state changes between calls, so caching tool results would feed agents stale data.
for _t in sandbox_tools:
    _t.cache_function = _never_cache
