"""The worker manifest: which framework builds which game, how to launch it, and
the colour it flies on the live board.

Discovery is just "is the file there". A student who skipped a day has no worker
file for that framework, so its game is quietly left out and the team is smaller.
Worker paths are relative to the Week 5 folder. The two gateway adapters live here.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[3]

# One record per framework, in the order they were taught. key is also the slug,
# the folder its game is built into; file is relative to this folder; colour is a
# rich colour for the live board; runner picks the launcher (Python or Node).
WORKERS = [
    {"key": "strands", "name": "AWS Strands", "colour": "cyan", "file": "2_strands_pydantic/strands_worker.py", "runner": "python"},
    {"key": "pydantic", "name": "Pydantic AI", "colour": "green", "file": "2_strands_pydantic/pydantic_worker.py", "runner": "python"},
    {"key": "maf", "name": "Microsoft Agent Framework", "colour": "magenta", "file": "3_maf_agno/maf_worker.py", "runner": "python"},
    {"key": "agno", "name": "Agno", "colour": "yellow", "file": "3_maf_agno/agno_worker.py", "runner": "python"},
    {"key": "mastra", "name": "Mastra", "colour": "blue", "file": "4_mastra/worker.ts", "runner": "node"},
]


def discover(skip: tuple[str, ...] = ()) -> list[dict]:
    """Return available builders with stable game folders."""
    found = []
    for worker in WORKERS:
        if worker["key"] in skip:
            continue
        if (HERE / worker["file"]).exists():
            found.append({**worker, "slug": worker["key"]})
    return found


def launch_argv(worker: dict, task_id: int, board_path: Path) -> list[str]:
    """Reuse this Python environment and the course Mastra installation."""
    path = (HERE / worker["file"]).resolve()
    if worker["runner"] == "python":
        if worker["key"] == "maf":
            path = Path(__file__).with_name("maf_adapter.py").resolve()
        return [sys.executable, str(path), str(task_id), str(board_path)]
    adapter = Path(__file__).with_name("mastra.mts")
    return [shutil.which("node") or "node", "--import", "tsx", str(adapter), str(task_id), str(board_path)]


# One brief per framework. Adjust the lineup here before running the builders.
GAMES = {
    "strands": ("Neon Serpent", "Collect glowing cells, grow longer and dodge your own trail."),
    "pydantic": ("Brick Blast", "Bounce a ball off a paddle and chain hits across neon brick walls."),
    "maf": ("Galaxy Defender", "Dodge waves of alien drones and defend an orbital station."),
    "agno": ("Turbo Highway", "Weave through traffic and beat the timer at each checkpoint."),
    "mastra": ("Cannon Circuit", "Knock down carnival targets with a limited number of shots. "
               "Adjust elevation and power independently, then fire a standard ball, a bouncing "
               "rubber ball or a heavy ball that breaks barriers. Use gravity and visible arcs. "
               "Reward accuracy and unused shots. Add obstacles as stages progress."),
}

CONTROLS = {
    "strands": "Arrow keys steer.",
    "pydantic": "Left/right move the paddle, Space launches the ball.",
    "maf": "Arrow keys move, Space fires.",
    "agno": "Left/right steer, Up accelerates, Down brakes.",
    "mastra": "Up/down adjust angle, left/right adjust power, 1/2/3 select ammo, Space fires.",
}


def assignment(key: str) -> str:
    title, brief = GAMES[key]
    return f"{title} — {brief} {CONTROLS[key]}"
