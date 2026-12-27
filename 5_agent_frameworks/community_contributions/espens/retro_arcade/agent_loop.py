"""Build the retro arcade. Use --dry-run to preview the catalog without model calls."""

from __future__ import annotations

import argparse
import os
import sys
import webbrowser
from importlib.util import find_spec
from threading import Event
from pathlib import Path

from dotenv import load_dotenv

# The orchestrator prints the agents' own words, which can include characters beyond
# the Windows console's default code page (an emoji in a summary, for instance). Make
# stdout UTF-8 so that text renders rather than crashing the run on Windows.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

load_dotenv(override=True)

HERE = Path(__file__).resolve().parent
SITE = HERE / "site"
BOARD_PATH = SITE / "board.sqlite"

# Workers inherit the shared board path when launched.
os.environ["BOARD_PATH"] = str(BOARD_PATH)

import catalog  # noqa: E402
import preview  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a retro arcade with the Week 5 team.")
    parser.add_argument("--language", default="English", help="game interface language")
    parser.add_argument("--preview", action="store_true", help="serve the existing arcade without model calls")
    parser.add_argument("--skip", nargs="*", choices=catalog.GAMES, default=[], help="worker keys to leave out, e.g. --skip agno mastra")
    parser.add_argument("--dry-run", action="store_true", help="show the plan; do not run the agent")
    parser.add_argument("--no-open", action="store_true", help="do not open the finished site in a browser")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    workers = catalog.discover(skip=tuple(args.skip))
    if not workers:
        raise SystemExit("No worker files found. Build at least one framework's worker first.")

    print(f"Planning a retro arcade with {len(workers)} builders:")
    for worker in workers:
        print(f"  {worker['name']:<28} -> {catalog.assignment(worker['key'])}")
    if args.dry_run:
        print("\nDry run: stopping before the agent runs.")
        return

    if not args.preview:
        if find_spec("litellm") is None:
            raise SystemExit("Run with the ADK model adapter using uv run --with litellm==1.106.2 agent_loop.py")
        import config
        import orchestrator
        config.validate_gateway()
    elif not (SITE / "index.html").is_file():
        raise SystemExit("No generated arcade yet. Run without --preview to build it.")
    server = preview.start(SITE.resolve())
    try:
        if not args.preview:
            team = orchestrator.run(args.language, workers, SITE, BOARD_PATH)
            for w in workers:
                built = orchestrator.is_built(SITE / w["slug"])
                verdict = team.verdicts.get(w["slug"], "UNVERIFIED")
                print(w["name"], verdict if built else "INCOMPLETE")
            if args.no_open:
                print("Use --preview to serve the arcade.")
                return
        print(f"Arcade at {preview.URL}  (Ctrl+C to stop)", flush=True)
        if not args.no_open:
            webbrowser.open(preview.URL)
        Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
