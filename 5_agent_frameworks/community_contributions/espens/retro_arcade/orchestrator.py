"""The orchestrator: a Google ADK agent that runs the whole Week 5 team as a loop.

The orchestrator is not a Python loop that calls the workers. It is itself an ADK
agent, given a goal (build a retro arcade with this team) and tools for the
mechanical parts: author the shared look, kick off each framework's builder, wait
for the team, play each finished game in a real browser to check it, and send a
builder back once to fix a game that does not work. The agent owns the decisions;
the tools own the mechanics.

The whole run lives on one event loop. The launch and wait tools spawn workers with
plain subprocess.Popen (no asyncio transports to outlive the loop), and the browser
QA closes its MCP toolset in-loop, so there is no "event loop is closed" teardown.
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
import live_board  # noqa: E402
import prompts  # noqa: E402
import preview
import qa_agent  # noqa: E402

_APP = "agent_loop"
_MAX_TURNS = 80  # bounds the outer loop so it cannot thrash; the happy path is far fewer
GAME_FILES = ("game.html", "game.css", "game.js")
WORKER_TIMEOUT = int(os.environ.get("WORKER_TIMEOUT_S", "300"))  # a worker hung past this is stopped so the run never stalls
QA_TIMEOUT = int(os.environ.get("QA_TIMEOUT_S", "150"))  # a browser QA wedged past this is given up on so the run never stalls
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def _read_title(game_html: Path) -> str:
    """The title the builder gave its game, read from game.html (empty if not found)."""
    try:
        match = _TITLE_RE.search(game_html.read_text(encoding="utf-8"))
    except OSError:
        return ""
    return match.group(1).strip() if match else ""


def is_built(folder: Path) -> bool:
    """True if all three game files exist in the folder and are non-empty."""
    return all((folder / f).exists() and (folder / f).stat().st_size for f in GAME_FILES)


def game_issues(folder: Path) -> list[str]:
    """Catch common integration errors before asking the browser agent to play."""
    js = (folder / "game.js").read_text(encoding="utf-8")
    issues = []
    if re.search(r"indexedDB\s*\.\s*open\s*\(", js):
        issues.append("Remove direct IndexedDB access. Only arcade.js initializes the database.")
    if re.search(r"""['"`]var\(--""", js):
        issues.append("Replace CSS var() strings in game.js with hex colors for Canvas.")
    if "Arcade.submit" not in js:
        issues.append("Call Arcade.submit on win or loss.")
    return issues


def _launch(goal_id: int, worker: dict, board_path: Path) -> subprocess.Popen:
    """Start one worker as a subprocess against the shared board.

    stdout and stderr go to DEVNULL: a worker's framework banner would otherwise tear
    the live board, and the worker only ever talks to us through the board. On POSIX,
    start_new_session puts the worker and its uv/npx/MCP tree in their own session so a
    timeout can stop the whole tree at once; on Windows the same job is done by
    taskkill /T in _terminate, so no new group is needed at launch.
    """
    argv = catalog.launch_argv(worker, goal_id, board_path)
    cwd = str((catalog.HERE / worker["file"]).resolve().parent)
    group = {} if sys.platform == "win32" else {"start_new_session": True}
    return subprocess.Popen(
        argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=cwd, env=config.worker_env(), **group
    )


def _terminate(proc: subprocess.Popen) -> None:
    """Stop a worker and its uv/npx/MCP child tree (used only when a worker overruns its
    timeout). On Windows taskkill /T kills the whole tree by pid; on POSIX a SIGTERM to
    the process group does the same."""
    try:
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except (ProcessLookupError, OSError):
        pass


class Team:
    """The orchestrator's working state: the discovered workers and what has been
    launched so far. The tools read and mutate this; the agent never sees it."""

    def __init__(self, language: str, workers: list[dict], site_dir: Path, board_path: Path) -> None:
        self.language = language
        self.shared_ready = False
        self.hub_ready = False
        self.verdicts: dict[str, str] = {}
        self.workers = workers
        self.site_dir = site_dir
        self.board_path = board_path
        self.by_key = {w["key"]: w for w in workers}
        self.by_slug = {w["slug"]: w for w in workers}
        self.objectives: dict[str, str] = {}  # slug -> the objective the orchestrator assigned
        self.registry: dict[int, dict] = {}  # goal id -> worker (with its objective), colours the live board
        self.pending: list[subprocess.Popen] = []  # launched but not yet waited for
        self.fixed: set[str] = set()  # slugs that have had their one fix

    def _built(self, slug: str) -> bool:
        return is_built(self.site_dir / slug)

    def status(self) -> str:
        lines = []
        for w in self.workers:
            slug = w["slug"]
            objective = self.objectives.get(slug)
            who = f"{w['name']} ({objective})" if objective else w["name"]
            lines.append(f"  {who} [{slug}/]: {'built' if self._built(slug) else 'NOT built'}")
        return "Team status:\n" + "\n".join(lines)

    def finished_games(self) -> list[dict]:
        """The built games as [{label, slug}], each labelled by the title its builder gave it."""
        games = []
        for worker in self.workers:
            slug = worker["slug"]
            if not self._built(slug):
                continue
            label = _read_title(self.site_dir / slug / "game.html") or self.objectives.get(slug) or worker["name"]
            games.append({"label": label, "slug": slug})
        return games


def make_tools(team: Team) -> list:
    """Build the orchestrator agent's tools as closures over the team state."""

    async def author_style() -> str:
        """Author the arcade's shared house style (common.css). Do this once, before
        the builders start."""
        if not team.shared_ready:
            await css_agent.author_style(team.language, team.site_dir)
            team.shared_ready = True
        return "Generated common.css and arcade.js. Builders can start."

    def launch_worker(framework: str) -> str:
        """Launch the catalog game assigned to this framework key."""
        worker = team.by_key.get(framework)
        if worker is None:
            return f"No builder named '{framework}'. Your team is: {', '.join(team.by_key)}."
        slug = worker["slug"]
        if slug in team.objectives:
            return f"{worker['name']} is already building a game on {team.objectives[slug]}."
        if not team.shared_ready:
            return "Call author_style before launching builders."
        objective = catalog.assignment(framework)
        team.objectives[slug] = objective
        (team.site_dir / slug).mkdir(parents=True, exist_ok=True)
        task = prompts.GAME_TASK.format(language=team.language, objective=objective, slug=slug)
        goal_id = board.add_goal(task)
        team.registry[goal_id] = {**worker, "objective": objective}
        team.pending.append(_launch(goal_id, worker, team.board_path))
        return f"Launched {worker['name']} to build {catalog.GAMES[framework][0]} (folder {slug}/)."

    async def wait_for_team() -> str:
        """Wait until every builder you have started has finished, watching the shared
        board fill in while they work. Returns which games are now built."""
        procs = team.pending
        team.pending = []
        if not procs:
            return team.status()
        started = time.monotonic()
        stopped = False
        with Live(live_board.render(team.registry), console=live_board.console, refresh_per_second=8) as live:
            while any(p.poll() is None for p in procs):
                live.update(live_board.render(team.registry))
                if not stopped and time.monotonic() - started > WORKER_TIMEOUT:
                    for p in procs:
                        if p.poll() is None:
                            _terminate(p)
                    stopped = True
                await asyncio.sleep(0.15)
            live.update(live_board.render(team.registry))
        return team.status()

    async def test_game(slug: str) -> str:
        """Open one finished game in a real browser and play it to judge whether it
        works. Watch the browser to see the game being played.

        Args:
            slug: the builder's folder name, which is its framework key, e.g. strands.
        """
        worker = team.by_slug.get(slug)
        if worker is None:
            return f"No game in folder '{slug}'. Folders: {', '.join(team.by_slug)}."
        team.verdicts[slug] = "UNVERIFIED"
        if not team._built(slug):
            missing = [f for f in GAME_FILES if not (team.site_dir / slug / f).exists() or not (team.site_dir / slug / f).stat().st_size]
            return f"{slug} is not built yet (missing or empty: {', '.join(missing)}). Wait for the team, or fix it."
        issues = game_issues(team.site_dir / slug)
        if issues:
            team.verdicts[slug] = "BROKEN"
            return f"{slug}: BROKEN. " + " ".join(issues)
        uri = f"{preview.URL}{slug}/game.html"
        live_board.console.print(f"Playing {worker['name']}'s game to check it", style=worker["colour"])
        try:
            verdict = await asyncio.wait_for(
                qa_agent.judge_game(team.language, team.objectives.get(slug, ""), uri),
                timeout=QA_TIMEOUT,
            )
        except Exception as exc:
            live_board.console.print(f"  could not finish checking {worker['name']} ({type(exc).__name__})", style="dim")
            return f"Could not finish checking {slug} ({type(exc).__name__}); leave it as built."
        if not verdict:
            live_board.console.print(f"  could not play {worker['name']} (browser unavailable)", style="dim")
            return f"Could not play {slug} (the browser may be unavailable); leave it as built."
        if verdict.get("works") is None:
            live_board.console.print(f"  {slug}: UNVERIFIED. {verdict['note']}", style="yellow")
            return f"{slug}: UNVERIFIED. {verdict['note']}"
        works = bool(verdict.get("works"))
        team.verdicts[slug] = "PASSED" if works else "BROKEN"
        note = verdict.get("note", "")
        live_board.console.print(f"  {worker['name']}: {'WORKS' if works else 'BROKEN'}. {note}", style="green" if works else "red")
        return f"{slug}: {'WORKS' if works else 'BROKEN'}. {note}"

    def relaunch_worker(framework: str, problem: str) -> str:
        """Send a framework's builder back to fix its game, once. Returns immediately;
        call wait_for_team afterwards. Each game gets at most one fix attempt.

        Args:
            framework: the framework key whose game is broken.
            problem: one short sentence describing what is broken.
        """
        worker = team.by_key.get(framework)
        if worker is None:
            return f"No builder named '{framework}'."
        slug = worker["slug"]
        if slug not in team.objectives:
            return "Launch the assigned game first."
        if slug in team.fixed:
            return f"{worker['name']} has already had its one fix; leaving its game as is."
        team.fixed.add(slug)
        team.verdicts.pop(slug, None)
        objective = team.objectives.get(slug, "")
        text = prompts.FIX_TASK.format(language=team.language, slug=slug, objective=objective, symptom=problem)
        goal_id = board.add_goal(text)
        team.registry[goal_id] = {**worker, "objective": objective}
        team.pending.append(_launch(goal_id, worker, team.board_path))
        return f"Sent {worker['name']} back to fix its game (folder {slug}/)."

    async def build_hub() -> str:
        """Author the themed home page (index.html) linking every finished game. Call
        this once, after the games are built and checked."""
        games = team.finished_games()
        if not games:
            return "No finished games to link yet; build some first."
        await css_agent.build_hub(team.language, games, team.site_dir)
        team.hub_ready = True
        return f"Authored index.html linking {len(games)} game(s): {', '.join(g['label'] for g in games)}."

    return [author_style, launch_worker, wait_for_team, test_game, relaunch_worker, build_hub]


def _build_agent(team: Team) -> LlmAgent:
    team_lines = "\n".join(
        f"- {w['name']} (framework key: {w['key']}, folder: {w['slug']}/) builds {catalog.GAMES[w['key']][0]}"
        for w in team.workers
    )
    instruction = prompts.ORCHESTRATOR_PROMPT.format(language=team.language, team=team_lines)
    return LlmAgent(name="orchestrator", model=config.adk_model(), instruction=instruction, tools=make_tools(team))


async def _run(team: Team) -> None:
    runner = InMemoryRunner(agent=_build_agent(team), app_name=_APP)
    try:
        session = await runner.session_service.create_session(app_name=_APP, user_id="orchestrator")
        async for event in runner.run_async(
            user_id="orchestrator",
            session_id=session.id,
            new_message=types.UserContent(
                "Design and build the arcade with your team: follow the assigned game briefs, get the games "
                "built and working, then assemble the home page."
            ),
            run_config=RunConfig(max_llm_calls=_MAX_TURNS),
        ):
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text and part.text.strip():
                        live_board.console.print(part.text.strip(), style="dim italic")
    except LlmCallsLimitExceededError:
        # The orchestrator used its whole turn budget. Stop cleanly and let the safety
        # net below finish the site; the games it did build are still on disk.
        print(f"\n  NOTE: the orchestrator reached its {_MAX_TURNS}-step budget; wrapping up with what is built.")
    except Exception as exc:
        # A transient model or network error (a DNS blip, a 5xx from the API) on the
        # orchestrator's own call would otherwise crash the whole run with a traceback.
        # The games are already built on disk, so stop cleanly and let the safety net
        # below finish the hub. The type is printed so a real fault is still visible.
        print(f"\n  NOTE: the orchestrator stopped early after an error ({type(exc).__name__}); wrapping up with what is built.")
    finally:
        try:
            await runner.close()
        except Exception:
            pass


def run(language: str, workers: list[dict], site_dir: Path, board_path: Path) -> Team:
    """Reset the shared board, then let the orchestrator agent build and check the arcade."""
    site_dir.mkdir(parents=True, exist_ok=True)
    board.reset_board()
    team = Team(language, workers, site_dir, board_path)
    asyncio.run(_run(team))
    if not team.shared_ready:
        raise RuntimeError("Shared assets were not generated. Check the gateway and retry.")
    if not team.hub_ready:
        games = team.finished_games()
        if not games:
            raise RuntimeError("No finished games available to generate the menu.")
        asyncio.run(css_agent.build_hub(language, games, site_dir))
    return team
