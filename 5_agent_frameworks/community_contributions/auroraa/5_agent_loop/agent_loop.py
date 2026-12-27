"""The agent loop: a Google ADK orchestrator that leads the Week 5 team until a
measurable objective is met.

Same team as the arcade: the ADK orchestrator and the five framework workers on one
shared SQLite board. New domain: an interactive Applied AI & Agentic Engineering
tutor. Each framework plays a specialist role and owns one piece (see curriculum.py).
The orchestrator seeds every piece on the board, launches the builders in parallel,
plays each piece in a real browser, measures the tutor against the objective, and
keeps sending builders back until the scorecard says it is done.

    uv run agent_loop.py                        # the full tutor from every worker you have
    uv run agent_loop.py --skip agno            # leave a framework out
    uv run agent_loop.py --max-rounds 6         # allow more outer-loop rounds
    uv run agent_loop.py --dry-run              # show roles, objective and prompt; spend nothing
    uv run agent_loop.py --no-open              # build it but do not open the browser at the end
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

load_dotenv(override=True)
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")

import config  # noqa: E402

HERE = Path(__file__).resolve().parent
SITE = HERE / "tutor_site"  # a new folder, so the Spanish arcade in site/ is left as it was
BOARD_PATH = SITE / "board.sqlite"  # the workers write into the board file's folder

os.environ["BOARD_PATH"] = str(BOARD_PATH)
os.environ["WORKER_MODEL"] = config.WORKER_MODEL


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build an Applied AI & Agentic Engineering tutor with the Week 5 team.")
    parser.add_argument("--subject", default=None, help="course title (default: Applied AI & Agentic Engineering)")
    parser.add_argument("--skip", nargs="*", default=[], help="worker keys to leave out, e.g. --skip agno mastra")
    parser.add_argument("--max-rounds", type=int, default=None, help="outer-loop rounds before giving up (default 4)")
    parser.add_argument("--max-fixes", type=int, default=None, help="fix attempts per builder (default 2)")
    parser.add_argument("--dry-run", action="store_true", help="show the plan and the orchestrator prompt; do not run")
    parser.add_argument("--no-open", action="store_true", help="do not open the finished site in a browser")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    # Loop limits are read by orchestrator at import, so set them before importing it.
    if args.max_rounds:
        os.environ["MAX_ROUNDS"] = str(args.max_rounds)
    if args.max_fixes:
        os.environ["MAX_FIXES"] = str(args.max_fixes)

    import catalog
    import curriculum
    import prompts

    subject = args.subject or curriculum.SUBJECT
    workers = catalog.discover(skip=tuple(args.skip))
    if not workers:
        raise SystemExit("No worker files found. Build at least one framework's worker first.")

    print(f"Assembling the {subject} tutor with {len(workers)} specialists:")
    for w in workers:
        role = curriculum.ROLES[w["key"]]
        print(f"  {w['name']:<26} {role['role']:<28} -> \"{role['piece']}\" ({w['slug']}/)")
    print("\nObjective (the loop runs until every line holds):")
    for line in curriculum.objective_text(subject):
        print(f"  - {line}")

    if args.dry_run:
        rounds = int(os.environ.get("MAX_ROUNDS", "4"))
        fixes = int(os.environ.get("MAX_FIXES", "2"))
        print("\n--- Orchestrator prompt (built in prompts.py) ---\n")
        print(prompts.orchestrator_prompt(subject, workers, fixes, rounds))
        print("\nDry run: stopping before the agent runs.")
        return

    import orchestrator
    import qa_agent

    print(f"\n{config.ORCHESTRATOR_MODEL} is leading the team. Watch the board fill in:\n")
    state = orchestrator.run(subject, workers, SITE, BOARD_PATH)

    print("\nFinal scorecard:")
    print(curriculum.format_scorecard(state["card"]))

    index = SITE / "index.html"
    print("\nOpen the tutor:")
    print(f"  {index.resolve().as_uri()}")
    if not args.no_open:
        qa_agent.open_site(index)


if __name__ == "__main__":
    main()
