"""The curriculum and the objective: what the tutor teaches, who builds which piece,
and the measurable bar that says the tutor is finished.

Everything here is data plus plain functions (no classes). The orchestrator reads it
to seed the board, the prompts read it to brief each builder, and scorecard() reads
the files on disk to measure progress. The objective is not a feeling the orchestrator
has: it is a set of numbers scorecard() computes, and the loop runs until they all hit
their targets (or the round budget runs out).
"""

from __future__ import annotations

import re
from pathlib import Path

SUBJECT = "Applied AI & Agentic Engineering"

# Every piece is three files in its own folder; module.html is the entry point.
PIECE_FILES = ("module.html", "module.css", "module.js")
ENTRY = "module.html"

# One role per framework: the specialist each builder plays, the piece it owns, and
# the learning outcomes that piece must cover. Outcome keys are what the scorecard
# looks for in module.html as data-outcome="<key>", so they double as the rubric.
ROLES = {
    "strands": {
        "role": "Foundations Lecturer",
        "piece": "The Agent Loop, Step by Step",
        "brief": (
            "An interactive step-through of one agent run: the model reads a goal, plans, "
            "calls a tool, reads the observation and decides whether to stop. The learner "
            "steps forward and back, swaps the goal, or breaks a tool to see the loop react."
        ),
        "outcomes": {
            "agent-loop": "Explain the plan, act, observe cycle an agent repeats until it stops",
            "tool-calling": "Read a tool call and its result the way the model sees them",
            "stop-conditions": "Name what ends a loop: goal met, step budget, or an error",
        },
    },
    "pydantic": {
        "role": "Structured Outputs Coach",
        "piece": "Schema Forge",
        "brief": (
            "A workbench where the learner defines a small output schema, then watches "
            "simulated model replies get validated against it: valid ones pass, broken ones "
            "are rejected with the exact field error and retried with that error as feedback."
        ),
        "outcomes": {
            "structured-output": "Explain why agents return typed, schema-shaped output instead of free text",
            "validation": "Spot which field breaks a schema and why",
            "retry-on-error": "Describe how a validation error is fed back to the model for a retry",
        },
    },
    "maf": {
        "role": "Multi-Agent Architect",
        "piece": "Orchestration Patterns Lab",
        "brief": (
            "A simulator of multi-agent patterns: sequential pipeline, handoff, group chat and "
            "orchestrator-workers. The learner picks a pattern and a task, then watches "
            "messages flow between agents and compares cost, latency and failure points."
        ),
        "outcomes": {
            "orchestration-patterns": "Tell apart sequential, handoff, group chat and orchestrator-worker designs",
            "shared-state": "Explain how agents coordinate through shared state such as a task board",
            "pattern-tradeoffs": "Choose a pattern for a task and justify it by cost, latency and reliability",
        },
    },
    "agno": {
        "role": "Memory & Knowledge Engineer",
        "piece": "RAG & Memory Workbench",
        "brief": (
            "A hands-on retrieval lab: the learner chunks a short document, runs a query, sees "
            "chunks ranked by a simple similarity score, and watches what lands in the context "
            "window. A second panel contrasts short-term session memory with long-term memory."
        ),
        "outcomes": {
            "chunking": "Explain how chunk size and overlap change what can be retrieved",
            "retrieval-ranking": "Read a ranked retrieval result and see why a chunk scored high",
            "agent-memory": "Contrast short-term session memory with long-term memory",
        },
    },
    "mastra": {
        "role": "Evals & Production Engineer",
        "piece": "Guardrails & Evals Arena",
        "brief": (
            "An arena where the learner runs a small eval set against simulated agent answers, "
            "scores them, and switches guardrails on and off to catch a prompt injection and an "
            "unsafe tool call, with a running tally of quality, cost and latency."
        ),
        "outcomes": {
            "evals": "Build a small eval set and read its scores",
            "guardrails": "Explain how input and output guardrails catch a prompt injection",
            "production-tradeoffs": "Weigh quality against cost and latency for a deployed agent",
        },
    },
}

# The measurable objective. Each target is checked by scorecard() against the files on
# disk and the browser QA verdicts; the tutor is done only when every one is met.
TARGETS = {
    "pieces_built": 1.0,  # share of assigned pieces with all three files present and non-empty
    "outcomes_covered": 1.0,  # share of required outcomes tagged data-outcome in module.html
    "min_checks_per_piece": 3,  # knowledge-check questions (data-check) in every piece
    "qa_pass_rate": 1.0,  # share of pieces passing a browser check on their current files
    "hub_coverage": 1.0,  # share of built pieces linked from the hub index.html
}

_OUTCOME_RE = re.compile(r'data-outcome\s*=\s*["\']([^"\']+)["\']', re.IGNORECASE)
_CHECK_RE = re.compile(r"<[^>]*\sdata-check(?:\s|=|>|/)", re.IGNORECASE)


def objective_text(subject: str = SUBJECT, targets: dict = TARGETS) -> list[str]:
    """The objective as plain lines, shared by the prompt and the console."""
    return [
        f"Every assigned piece is built (target {targets['pieces_built']:.0%}).",
        f"Every required learning outcome is tagged in its piece (target {targets['outcomes_covered']:.0%}).",
        f"Every piece has at least {targets['min_checks_per_piece']} knowledge-check questions.",
        f"Every piece passes a browser check on its current files (target {targets['qa_pass_rate']:.0%}).",
        f"The hub links every built piece (target {targets['hub_coverage']:.0%}).",
    ]


def fingerprint(folder: Path) -> tuple:
    """A cheap signature of a piece's files, so a QA verdict goes stale when they change."""
    sig = []
    for name in PIECE_FILES:
        path = folder / name
        sig.append((name, path.stat().st_mtime_ns, path.stat().st_size) if path.exists() else (name, 0, 0))
    return tuple(sig)


def is_built(folder: Path) -> bool:
    """True if all three piece files exist and are non-empty."""
    return all((folder / f).exists() and (folder / f).stat().st_size for f in PIECE_FILES)


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def inspect_piece(site_dir: Path, slug: str, qa: dict) -> dict:
    """Measure one piece: built, outcomes found and missing, check count, QA state."""
    folder = site_dir / slug
    required = list(ROLES.get(slug, {}).get("outcomes", {}))
    html = _read(folder / ENTRY)
    found = set(_OUTCOME_RE.findall(html))
    verdict = qa.get(slug)
    if not is_built(folder):
        qa_state = "untested"
    elif verdict is None or verdict.get("works") is None:
        qa_state = "untested" if verdict is None else "unverified"
    elif verdict.get("stamp") != fingerprint(folder):
        qa_state = "stale"
    else:
        qa_state = "pass" if verdict["works"] else "fail"
    return {
        "slug": slug,
        "built": is_built(folder),
        "outcomes_required": required,
        "outcomes_missing": [k for k in required if k not in found],
        "checks": len(_CHECK_RE.findall(html)),
        "qa": qa_state,
        "qa_note": (verdict or {}).get("note", ""),
    }


def scorecard(site_dir: Path, slugs: list[str], qa: dict, targets: dict = TARGETS) -> dict:
    """Measure the whole tutor against the objective. Returns metrics, per-piece rows,
    the list of gaps (each naming a piece and what to fix), and met (all targets hit)."""
    rows = [inspect_piece(site_dir, slug, qa) for slug in slugs]
    n = len(rows) or 1
    built = [r for r in rows if r["built"]]
    required = sum(len(r["outcomes_required"]) for r in rows) or 1
    covered = sum(len(r["outcomes_required"]) - len(r["outcomes_missing"]) for r in rows if r["built"])
    hub = _read(site_dir / "index.html")
    linked = [r for r in built if f"{r['slug']}/{ENTRY}" in hub]

    metrics = {
        "pieces_built": len(built) / n,
        "outcomes_covered": covered / required,
        "min_checks_per_piece": min((r["checks"] for r in rows), default=0),
        "qa_pass_rate": sum(r["qa"] == "pass" for r in rows) / n,
        "hub_coverage": (len(linked) / len(built)) if built else 0.0,
    }
    gaps = []
    for r in rows:
        s = r["slug"]
        if not r["built"]:
            gaps.append(f"{s}: not built")
            continue
        if r["outcomes_missing"]:
            gaps.append(f"{s}: missing outcome tags {', '.join(r['outcomes_missing'])}")
        if r["checks"] < targets["min_checks_per_piece"]:
            gaps.append(f"{s}: only {r['checks']} knowledge checks, needs {targets['min_checks_per_piece']}")
        if r["qa"] != "pass":
            note = f" ({r['qa_note']})" if r["qa_note"] and r["qa"] in ("fail", "unverified") else ""
            gaps.append(f"{s}: browser check {r['qa']}{note}")
    if built and metrics["hub_coverage"] < targets["hub_coverage"]:
        unlinked = [r["slug"] for r in built if r not in linked]
        gaps.append(f"hub: does not link {', '.join(unlinked)}")
    met = all(metrics[k] >= targets[k] for k in targets) and not gaps
    return {"metrics": metrics, "rows": rows, "gaps": gaps, "met": met}


def format_scorecard(card: dict, targets: dict = TARGETS) -> str:
    """The scorecard as compact text for the orchestrator agent and the console."""
    lines = ["OBJECTIVE MET" if card["met"] else "OBJECTIVE NOT MET", "Metrics (actual / target):"]
    for key, target in targets.items():
        actual = card["metrics"][key]
        shown = f"{actual:.0%} / {target:.0%}" if isinstance(target, float) else f"{actual} / {target}"
        mark = "ok" if actual >= target else "--"
        lines.append(f"  [{mark}] {key}: {shown}")
    lines.append("Pieces:")
    for r in card["rows"]:
        outcomes = f"{len(r['outcomes_required']) - len(r['outcomes_missing'])}/{len(r['outcomes_required'])}"
        lines.append(
            f"  {r['slug']}: built={'yes' if r['built'] else 'no'} outcomes={outcomes} "
            f"checks={r['checks']} qa={r['qa']}"
        )
    if card["gaps"]:
        lines.append("Gaps to close:")
        lines.extend(f"  - {g}" for g in card["gaps"])
    return "\n".join(lines)
