#!/usr/bin/env python
"""Run the dev team on requirements given at run time.

    uv run run_crew specs/todo-app.md                # requirements from a file
    uv run run_crew "A to-do app with ..."           # requirements as text
    uv run run_crew                                  # type them in the terminal
    uv run run_crew specs/todo-app.md --models cheaper
    uv run run_crew specs/todo-app.md --model openai/gpt-5.5

`crewai run` passes no arguments, so it always asks in the terminal, and the
model choice comes from the MODEL and MODELS environment variables instead.
"""
import argparse
import os
import sys
import warnings
from pathlib import Path

import dev_team_agents.patch  # noqa: F401  (applies the CrewAI MCP fix on import)
from dev_team_agents.crew import DevTeam
from dev_team_agents.llm import check_keys, describe, models_for_run
from dev_team_agents.crew import approvals_on
from dev_team_agents.tools.sandbox_tools import SANDBOX_DIR, start_sandbox

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="run_crew", description="Plan, design, build and test an app from requirements.")
    parser.add_argument("requirements", nargs="*", help="a file with the requirements, or the requirements as text")
    parser.add_argument("--model", help="one model for every agent, e.g. anthropic/claude-opus-5-5")
    parser.add_argument("--models", help="a profile from config/models/, e.g. best or cheaper")
    return parser.parse_args()


def get_requirements(words: list[str]) -> str:
    """A file path or text from the command line; otherwise read them from the terminal or a pipe."""
    if words:
        text = " ".join(words)
        path = Path(text).expanduser()
        return path.read_text() if path.is_file() else text
    if sys.stdin.isatty():
        print("Describe what to build. Blank lines are fine; press Ctrl-D on an empty line to finish:")
    return sys.stdin.read()


def run():
    args = parse_args()
    if args.model:
        os.environ["MODEL"] = args.model
    if args.models:
        os.environ["MODELS"] = args.models

    try:
        models = models_for_run()
        print(describe(models))
    except ValueError as e:
        raise SystemExit(str(e))
    check_keys(models)

    requirements = get_requirements(args.requirements).strip()
    if not requirements:
        raise SystemExit("No requirements given, so there is nothing to build.")
    lines = len(requirements.splitlines())
    print(f"\nRequirements received ({lines} line{'s' if lines != 1 else ''}). Starting the sandbox...")

    os.chdir(SANDBOX_DIR.parent)  # task output files are written relative to the project folder
    start_sandbox()
    if approvals_on():
        print("The run pauses twice for your approval: after the PRD (sandbox/docs/prd.md) and after the mockups "
              "(open sandbox/design/index.html). Type feedback to revise, or press Enter to approve.\n")
    try:
        DevTeam().crew().kickoff(inputs={"requirements": requirements})
    except Exception as e:
        raise Exception(f"An error occurred while running the crew: {e}")


def replay():
    """Replay the crew execution from a specific task: replay <task_id>."""
    try:
        DevTeam().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise Exception(f"An error occurred while replaying the crew: {e}")
