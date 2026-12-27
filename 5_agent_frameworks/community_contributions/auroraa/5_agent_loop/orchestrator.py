"""The orchestrator: a Google ADK agent that leads the Week 5 team until a measurable
objective is met.

The orchestrator is an ADK agent given a goal (ship the Applied AI & Agentic
Engineering tutor) and tools for the mechanics: author the house style, seed each
specialist's piece on the shared SQLite board, launch every seeded task at once, wait
for the team, play each piece in a real browser, refresh the hub, measure the tutor
against the objective, and send builders back to close specific gaps.

Two loops. The inner loop is the agent's own: it repeats send_back -> launch_team ->
wait_for_team -> test_piece -> build_hub -> check_objective. The outer loop is in
_run(): if the agent stops while the scorecard still shows gaps, it is handed the
scorecard and sent round again, up to MAX_ROUNDS. Done is a number, not a feeling.

State is a plain dict (no classes); the tools are closures over it.
"""

from __future__ import annotations

import asyncio
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

from quiet import silence

silence()

from google.adk.agents import LlmAgent  # noqa: E402
from google.adk.agents.invocation_context import LlmCallsLimitExceededError  # noqa: E402
from google.adk.agents.run_config import RunConfig  # noqa: E402
from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types  # noqa: E402
from rich.live import Live  # noqa: E402

import board  # noqa: E402
import catalog  # noqa: E402
import config  # noqa: E402
import css_agent  # noqa: E402
import curriculum  # noqa: E402
import live_board  # noqa: E402
import prompts  # noqa: E402
import qa_agent  # noqa: E402

_APP = "agent_loop"
_TURNS_PER_ROUND = int(os.environ.get("TURNS_PER_ROUND", "80"))  # LLM calls the orchestrator may make in one round
MAX_ROUNDS = int(os.environ.get("MAX_ROUNDS", "4"))  # outer-loop rounds before giving up on the objective
MAX_FIXES = int(os.environ.get("MAX_FIXES", "2"))  # fix attempts per builder
WORKER_TIMEOUT = int(os.environ.get("WORKER_TIMEOUT_S", "480"))  # a worker hung past this is stopped
QA_TIMEOUT = int(os.environ.get("QA_TIMEOUT_S", "150"))  # a wedged browser check is given up on
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


# ---------------------------------------------------------------------------
# Process mechanics (unchanged in spirit from the arcade).
# ---------------------------------------------------------------------------


def _read_title(html: Path) -> str:
    try:
        match = _TITLE_RE.search(html.read_text(encoding="utf-8"))
    except OSError:
        return ""
    return match.group(1).strip() if match else ""


def _launch(goal_id: int, worker: dict, board_path: Path) -> subprocess.Popen:
    """Start one worker on one board task. Output goes to DEVNULL so the live board stays
    clean; on POSIX the worker gets its own session so a timeout can stop its whole tree."""
    argv = catalog.launch_argv(worker, goal_id, board_path)
    cwd = str((catalog.HERE / worker["file"]).resolve().parent)
    group = {} if sys.platform == "win32" else {"start_new_session": True}
    return subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=cwd, **group)


def _terminate(proc: subprocess.Popen) -> None:
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except (ProcessLookupError, OSError):
        pass


# ---------------------------------------------------------------------------
# State: one dict the tools read and write. The agent never sees it directly.
# ---------------------------------------------------------------------------


def new_state(subject: str, workers: list[dict], site_dir: Path, board_path: Path) -> dict:
    return {
        "subject": subject,
        "workers": workers,
        "by_key": {w["key"]: w for w in workers},
        "site_dir": site_dir,
        "board_path": board_path,
        "focus": {},  # slug -> the focus the lead gave that builder
        "registry": {},  # goal id -> worker record (+ role, piece, kind), colours the live board
        "queued": [],  # [(goal_id, worker)] seeded on the board, not started yet
        "running": {},  # slug -> Popen
        "fixes": {},  # slug -> fix attempts used
        "qa": {},  # slug -> {"works", "note", "stamp"}
    }


def slugs(state: dict) -> list[str]:
    return [w["slug"] for w in state["workers"]]


def measure(state: dict) -> dict:
    return curriculum.scorecard(state["site_dir"], slugs(state), state["qa"])


def finished_pieces(state: dict) -> list[dict]:
    """Built pieces as [{label, slug}] in roster order, labelled by their own title."""
    pieces = []
    for w in state["workers"]:
        folder = state["site_dir"] / w["slug"]
        if curriculum.is_built(folder):
            label = _read_title(folder / curriculum.ENTRY) or curriculum.ROLES[w["key"]]["piece"]
            pieces.append({"label": label, "slug": w["slug"]})
    return pieces


def _register(state: dict, goal_id: int, worker: dict, kind: str) -> None:
    role = curriculum.ROLES[worker["key"]]
    state["registry"][goal_id] = {**worker, "role": role["role"], "piece": role["piece"], "kind": kind}
    state["queued"].append((goal_id, worker))


# ---------------------------------------------------------------------------
# The orchestrator's tools.
# ---------------------------------------------------------------------------


def make_tools(state: dict) -> list:

    async def author_style() -> str:
        """Author the tutor's shared house style (common.css). Do this once, first."""
        await css_agent.author_style(state["subject"], state["site_dir"])
        return "Authored common.css, the shared house style."

    def seed_task(framework: str, focus: str) -> str:
        """Seed one builder's piece on the shared board as a pending task. It does not
        start the builder; call launch_team once every piece is seeded.

        Args:
            framework: the framework key, one of strands, pydantic, maf, agno, mastra.
            focus: your direction for this piece so the course hangs together, e.g. the
                learner level, a running example shared across pieces, or an angle to stress.
        """
        worker = state["by_key"].get(framework)
        if worker is None:
            return f"No builder named '{framework}'. Your team is: {', '.join(state['by_key'])}."
        slug = worker["slug"]
        if slug in state["focus"]:
            return f"{worker['name']} already has its piece seeded."
        state["focus"][slug] = focus
        (state["site_dir"] / slug).mkdir(parents=True, exist_ok=True)
        task = prompts.piece_task(state["subject"], worker, focus, slug, curriculum.TARGETS["min_checks_per_piece"])
        goal_id = board.add_goal(task)
        _register(state, goal_id, worker, "build")
        role = curriculum.ROLES[framework]
        return f"Seeded task #{goal_id}: {worker['name']} as {role['role']} builds \"{role['piece']}\"."

    def launch_team() -> str:
        """Start every seeded task at once, so the builders work in parallel. Returns
        immediately; call wait_for_team next."""
        if not state["queued"]:
            return "Nothing is seeded. Seed tasks (or send builders back) first."
        started = []
        for goal_id, worker in state["queued"]:
            state["running"][worker["slug"]] = _launch(goal_id, worker, state["board_path"])
            started.append(worker["name"])
        state["queued"] = []
        live_board.console.print(f"Launched {len(started)} builder(s) in parallel: {', '.join(started)}", style="bold")
        return f"Launched {len(started)} builder(s) in parallel: {', '.join(started)}."

    async def wait_for_team() -> str:
        """Wait until every running builder has finished, painting the shared board live
        while they work. Returns the scorecard afterwards."""
        procs = list(state["running"].values())
        if procs:
            started = time.monotonic()
            stopped = False
            with Live(live_board.render(state["registry"]), console=live_board.console, refresh_per_second=8) as live:
                while any(p.poll() is None for p in procs):
                    live.update(live_board.render(state["registry"]))
                    if not stopped and time.monotonic() - started > WORKER_TIMEOUT:
                        for p in procs:
                            if p.poll() is None:
                                _terminate(p)
                        stopped = True
                    await asyncio.sleep(0.15)
                live.update(live_board.render(state["registry"]))
            state["running"] = {}
        return curriculum.format_scorecard(measure(state))

    async def test_piece(slug: str) -> str:
        """Open one built piece in a real browser and use it to judge whether it works.
        The verdict is tied to the piece's current files; if they change it goes stale.

        Args:
            slug: the builder's folder name, which is its framework key, e.g. strands.
        """
        worker = state["by_key"].get(slug)
        if worker is None:
            return f"No piece in folder '{slug}'. Folders: {', '.join(slugs(state))}."
        folder = state["site_dir"] / slug
        if not curriculum.is_built(folder):
            return f"{slug} is not built yet; it needs {', '.join(curriculum.PIECE_FILES)}."
        stamp = curriculum.fingerprint(folder)
        piece = curriculum.ROLES[slug]["piece"]
        uri = (folder / curriculum.ENTRY).resolve().as_uri()
        live_board.console.print(f"Testing {worker['name']}'s piece \"{piece}\" in the browser", style=worker["colour"])
        try:
            verdict = await asyncio.wait_for(qa_agent.judge_piece(state["subject"], piece, uri), timeout=QA_TIMEOUT)
        except Exception as exc:
            verdict = None
            note = f"could not finish checking ({type(exc).__name__})"
        else:
            note = "browser unavailable" if not verdict else verdict.get("note", "")
        if not verdict:
            state["qa"][slug] = {"works": None, "note": note, "stamp": stamp}
            live_board.console.print(f"  {worker['name']}: UNVERIFIED. {note}", style="dim")
            return f"{slug}: UNVERIFIED ({note}). It cannot count as passing until a browser check succeeds."
        works = bool(verdict.get("works"))
        state["qa"][slug] = {"works": works, "note": note, "stamp": stamp}
        live_board.console.print(f"  {worker['name']}: {'WORKS' if works else 'BROKEN'}. {note}",
                                 style="green" if works else "red")
        return f"{slug}: {'WORKS' if works else 'BROKEN'}. {note}"

    def send_back(framework: str, problems: str) -> str:
        """Seed a fix task for one builder, naming the exact gaps it must close (copy them
        from check_objective or test_piece). Does not start it; call launch_team after
        sending back everyone who needs a fix, so repairs run in parallel.

        Args:
            framework: the framework key whose piece has gaps.
            problems: the specific gaps to close, e.g. "missing outcome tags evals;
                browser check fail (button does nothing)".
        """
        worker = state["by_key"].get(framework)
        if worker is None:
            return f"No builder named '{framework}'."
        slug = worker["slug"]
        if slug in state["running"] or any(w["slug"] == slug for _, w in state["queued"]):
            return f"{worker['name']} already has work queued or running."
        used = state["fixes"].get(slug, 0)
        if used >= MAX_FIXES:
            return f"{worker['name']} has used all {MAX_FIXES} fix attempts; leave its piece as is."
        state["fixes"][slug] = used + 1
        task = prompts.fix_task(state["subject"], worker, slug, problems, curriculum.TARGETS["min_checks_per_piece"])
        goal_id = board.add_goal(task)
        _register(state, goal_id, worker, f"fix {used + 1}/{MAX_FIXES}")
        return f"Seeded fix task #{goal_id} for {worker['name']} (attempt {used + 1} of {MAX_FIXES})."

    async def build_hub() -> str:
        """Write or refresh the home page (index.html) linking every built piece. Call it
        again whenever a new piece gets built."""
        pieces = finished_pieces(state)
        if not pieces:
            return "No built pieces to link yet."
        await css_agent.build_hub(state["subject"], pieces, state["site_dir"])
        return f"Authored index.html linking {len(pieces)} piece(s): {', '.join(p['label'] for p in pieces)}."

    def check_objective() -> str:
        """Measure the tutor against the objective: pieces built, outcomes covered,
        knowledge checks, browser pass rate, hub coverage. Returns OBJECTIVE MET or the
        exact gaps still open, each naming the piece that owns it."""
        card = measure(state)
        text = curriculum.format_scorecard(card)
        live_board.console.print(text, style="green" if card["met"] else "yellow")
        return text

    return [author_style, seed_task, launch_team, wait_for_team, test_piece, send_back, build_hub, check_objective]


# ---------------------------------------------------------------------------
# The run: the agent's inner loop, wrapped in an outer loop on the objective.
# ---------------------------------------------------------------------------


def _build_agent(state: dict) -> LlmAgent:
    instruction = prompts.orchestrator_prompt(state["subject"], state["workers"], MAX_FIXES, MAX_ROUNDS)
    return LlmAgent(name="orchestrator", model=config.ORCHESTRATOR_MODEL, instruction=instruction, tools=make_tools(state))


def _can_progress(state: dict, card: dict) -> bool:
    """False when every open gap belongs to a builder with no fix attempts left (and the
    hub is linked), so another round could not change anything."""
    for gap in card["gaps"]:
        owner = gap.split(":", 1)[0]
        if owner == "hub" or state["fixes"].get(owner, 0) < MAX_FIXES:
            return True
        if "untested" in gap or "stale" in gap:
            return True  # a re-test, not a fix, may close it
    return False


async def _turn(runner, session_id: str, message: str) -> None:
    async for event in runner.run_async(
        user_id="orchestrator",
        session_id=session_id,
        new_message=types.UserContent(message),
        run_config=RunConfig(max_llm_calls=_TURNS_PER_ROUND),
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text and part.text.strip():
                    live_board.console.print(part.text.strip(), style="dim italic")


async def _run(state: dict) -> dict:
    runner = InMemoryRunner(agent=_build_agent(state), app_name=_APP)
    card = measure(state)
    try:
        session = await runner.session_service.create_session(app_name=_APP, user_id="orchestrator")
        message = prompts.KICKOFF
        for round_no in range(1, MAX_ROUNDS + 1):
            live_board.console.rule(f"Round {round_no} of {MAX_ROUNDS}")
            try:
                await _turn(runner, session.id, message)
            except LlmCallsLimitExceededError:
                print(f"\n  NOTE: round {round_no} used its {_TURNS_PER_ROUND}-call budget.")
            card = measure(state)
            if card["met"]:
                live_board.console.print(f"\nObjective met in round {round_no}.", style="bold green")
                break
            if not _can_progress(state, card):
                live_board.console.print("\nNo builder has fix attempts left for the open gaps; stopping.", style="bold yellow")
                break
            if round_no < MAX_ROUNDS:
                message = prompts.continue_prompt(round_no + 1, MAX_ROUNDS, curriculum.format_scorecard(card))
        else:
            live_board.console.print(f"\nReached {MAX_ROUNDS} rounds without meeting the objective.", style="bold yellow")
    except Exception as exc:
        # A transient model or network error should not crash the run; what is built stays on disk.
        print(f"\n  NOTE: the orchestrator stopped early after an error ({type(exc).__name__}); wrapping up with what is built.")
    finally:
        for proc in state["running"].values():
            if proc.poll() is None:
                _terminate(proc)
        try:
            await runner.close()
        except Exception:
            pass
    return card


def _ensure_site(state: dict) -> None:
    """A non-LLM safety net so the site always has a look and a front door linking every built piece."""
    site = state["site_dir"]
    if not (site / "common.css").exists():
        css_agent.write_template_style(site)
    hub = (site / "index.html").read_text(encoding="utf-8") if (site / "index.html").exists() else ""
    pieces = finished_pieces(state)
    if not hub or any(f"{p['slug']}/{curriculum.ENTRY}" not in hub for p in pieces):
        css_agent.write_template_hub(state["subject"], pieces, site)
        print("  NOTE: the hub was missing or did not link every piece; wrote the plain template instead.")


def run(subject: str, workers: list[dict], site_dir: Path, board_path: Path) -> dict:
    """Reset the shared board, let the orchestrator loop until the objective is met,
    and return the final state with its scorecard under "card"."""
    site_dir.mkdir(parents=True, exist_ok=True)
    board.reset_board()
    state = new_state(subject, workers, site_dir, board_path)
    asyncio.run(_run(state))
    _ensure_site(state)
    state["card"] = measure(state)
    return state
