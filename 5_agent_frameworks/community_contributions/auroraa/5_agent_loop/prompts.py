"""The prompts the agent loop sends to its agents, built as code from the curriculum.

Nothing here is a hand-written wall of text. Each prompt is assembled by a small
function from data: the team roster, each builder's role and piece, the measurable
objective in curriculum.py, and the ordered tool loop below. Change a role, a target
or a step in one place and every prompt that mentions it follows.
"""

from __future__ import annotations

import curriculum

# ---------------------------------------------------------------------------
# Small builders: every prompt below is made of these.
# ---------------------------------------------------------------------------


def section(title: str, body: list[str] | str) -> str:
    """A titled block of a prompt."""
    text = body if isinstance(body, str) else "\n".join(body)
    return f"## {title}\n{text}"


def bullets(items: list[str]) -> list[str]:
    return [f"- {item}" for item in items]


def numbered(items: list[str]) -> list[str]:
    return [f"{i}. {item}" for i, item in enumerate(items, start=1)]


def join(*blocks: str) -> str:
    return "\n\n".join(b for b in blocks if b)


# ---------------------------------------------------------------------------
# The orchestrator (Google ADK). Its loop is data: (tool, when and why) in order.
# ---------------------------------------------------------------------------

ORCHESTRATOR_LOOP = [
    ("author_style", "once, first: write the shared house style every piece inherits."),
    ("seed_task", "once per builder: put its piece on the shared board, with a focus you choose (learner level, running example, angle) so the pieces fit together as one course."),
    ("launch_team", "start every seeded task at once; the builders work in parallel."),
    ("wait_for_team", "block until the running builders finish, watching the board fill in."),
    ("test_piece", "play each built piece in a real browser. Re-test any piece whose files changed."),
    ("build_hub", "write or refresh the home page so it links every built piece."),
    ("check_objective", "measure the tutor against the objective. This is the only judge of done."),
    ("send_back", "for each gap a builder can close, seed a fix naming the exact gap, then launch_team, wait_for_team and test again."),
]

ORCHESTRATOR_RULES = [
    "You never write a piece yourself; builders build, you decide and verify.",
    "Judge by measurement: a piece counts only when check_objective says so, never because it was built.",
    "Repeat the loop (send_back -> launch_team -> wait_for_team -> test_piece -> build_hub -> check_objective) until check_objective reports OBJECTIVE MET.",
    "Batch fixes: send back every builder with a gap, then launch them together, so repairs also run in parallel.",
    "If a builder is out of fix attempts, or the browser cannot be reached, say so plainly and stop rather than looping on it.",
    "Finish with a short summary: the final scorecard numbers and what each builder delivered.",
]


def roster_lines(workers: list[dict]) -> list[str]:
    """One line per builder: framework, role, the piece it owns, its folder, its outcomes."""
    lines = []
    for w in workers:
        role = curriculum.ROLES[w["key"]]
        outcomes = ", ".join(role["outcomes"])
        lines.append(
            f"- {w['name']} (key: {w['key']}, folder: {w['slug']}/) is the {role['role']}. "
            f"Builds \"{role['piece']}\". Outcomes: {outcomes}."
        )
    return lines


def orchestrator_prompt(subject: str, workers: list[dict], max_fixes: int, max_rounds: int) -> str:
    """The ADK orchestrator's instruction, assembled from the roster, objective and loop."""
    return join(
        section("Role", (
            f"You are the lead of a team of AI agents, each built on a different framework. "
            f"Together you are shipping an interactive {subject} tutor: a small website of hands-on "
            f"learning pieces, one per specialist, joined by a home page."
        )),
        section("Team (each builder has one role and one piece)", roster_lines(workers)),
        section("Objective (measurable; check_objective computes it)",
                bullets(curriculum.objective_text(subject)) + ["The tutor is finished only when all of these hold at once."]),
        section("Loop (call your tools in this order)", numbered([f"{tool}: {why}" for tool, why in ORCHESTRATOR_LOOP])),
        section("Rules", bullets(ORCHESTRATOR_RULES + [
            f"Each builder gets at most {max_fixes} fix attempts. You have up to {max_rounds} rounds; after each round you will be shown the scorecard and asked to continue.",
        ])),
    )


KICKOFF = "Ship the tutor: seed every builder's piece, run the team in parallel, then loop until check_objective reports OBJECTIVE MET."


def continue_prompt(round_no: int, max_rounds: int, scorecard_text: str) -> str:
    """The message that sends the orchestrator round the loop again when the objective is not met."""
    return join(
        f"Round {round_no} of {max_rounds}. The objective is not met yet. Here is the current scorecard:",
        scorecard_text,
        "Close these gaps: send back the builders that own them, launch and wait, re-test what changed, "
        "refresh the hub, then call check_objective again.",
    )


# ---------------------------------------------------------------------------
# The builder tasks: what a worker reads off the shared board.
# ---------------------------------------------------------------------------

PIECE_RULES = [
    "Pure vanilla HTML, CSS and JavaScript. No frameworks, no build step, no network calls, no external assets.",
    "Interactive first: the learner does things (step, toggle, drag, choose) and sees the result, not just reads.",
    "Invent all examples and simulated model or tool output yourself; nothing calls a real API.",
    "Give the piece a clear title in <title> and an <h1>.",
]


def piece_task(subject: str, worker: dict, focus: str, slug: str, min_checks: int) -> str:
    """The board task for one builder: its role, its piece, and the measurable bar."""
    role = curriculum.ROLES[worker["key"]]
    outcomes = [f'data-outcome="{key}": {text}' for key, text in role["outcomes"].items()]
    files = ", ".join(curriculum.PIECE_FILES)
    return join(
        f"You are the {role['role']} on a team building an interactive {subject} tutor. "
        f"Build your piece: \"{role['piece']}\".",
        section("What it is", role["brief"]),
        section("Focus from the lead", focus or "Pitch it at a working developer new to agents."),
        section("Learning outcomes (each must be taught AND tagged)", bullets(outcomes) + [
            f"In {curriculum.ENTRY}, mark the part of the page that teaches each outcome with that exact data-outcome attribute.",
        ]),
        section("Knowledge checks", bullets([
            f"Include at least {min_checks} short questions that test the outcomes, with instant right/wrong feedback using the .correct and .wrong classes.",
            f"Write each question as static markup in {curriculum.ENTRY} on an element with a data-check attribute (JavaScript may add behaviour, but the questions themselves are in the HTML so they can be counted).",
        ])),
        section("Rules", bullets(PIECE_RULES + [
            f"Write exactly three files into the folder \"{slug}/\": {files}.",
            f"{curriculum.ENTRY} links <link rel=\"stylesheet\" href=\"../common.css\"> before its own module.css, and has a small link back to ../index.html.",
            f"It must run by opening {curriculum.ENTRY} straight from disk (file://), so keep everything local and relative.",
        ])),
        "As your final step, read your three files back through your file tools to confirm they exist, every outcome is tagged and the checks are present, then mark the task done.",
    )


def fix_task(subject: str, worker: dict, slug: str, problems: str, min_checks: int) -> str:
    """The board task that sends one builder back to close specific gaps."""
    role = curriculum.ROLES[worker["key"]]
    return join(
        f"You are the {role['role']}. Your {subject} piece \"{role['piece']}\" in the folder \"{slug}/\" "
        f"does not meet the bar yet. The lead measured these problems:",
        problems,
        section("Fix it", bullets([
            f"Open {', '.join(curriculum.PIECE_FILES)} in \"{slug}/\" with your file tools, find the cause, and fix it.",
            f"Every outcome stays tagged with its data-outcome attribute: {', '.join(role['outcomes'])}.",
            f"Keep at least {min_checks} knowledge checks as static elements with a data-check attribute.",
            "Keep it working from file://, keep the ../common.css link and the link back to ../index.html.",
        ])),
        "As your final step, read the three files back to confirm the fix, then mark this task done.",
    )


# ---------------------------------------------------------------------------
# The art director's two jobs, and the QA tester.
# ---------------------------------------------------------------------------


def css_prompt(subject: str) -> str:
    return join(
        f"You are the art director for an interactive {subject} tutor. Write a single CSS file, common.css, "
        "setting one cohesive, modern house style every learning piece shares.",
        "\n".join(bullets([
            "A dark, technical theme (think a well-designed developer tool) with one confident accent colour, good web-safe typography and generous spacing.",
            "Reusable styles: page background, cards, panels, buttons, headings, code and pre blocks, a step indicator, and a clear feedback flash using the classes .correct and .wrong.",
            "Plain CSS only, with CSS custom properties on :root so a piece can reuse the palette.",
        ])),
        "Output only the CSS. No explanation, no markdown, no code fences.",
    )


def hub_prompt(subject: str, links: str) -> str:
    return join(
        f"You are building the home page of an interactive {subject} tutor. Write a single HTML file, index.html: "
        "a welcoming hub that frames the course and invites the learner into each piece.",
        "\n".join(bullets([
            "Link the shared house style in the head with <link rel=\"stylesheet\" href=\"common.css\">.",
            "A short introduction to the course, then the pieces as a learning path in the order given.",
            f"Link each piece to its folder exactly as listed here: {links}",
            "Self-contained and local: no frameworks, no external assets, opens straight from disk.",
        ])),
        "Output only the HTML document. No explanation, no markdown, no code fences.",
    )


def qa_prompt(subject: str, piece: str, uri: str) -> str:
    return join(
        f"You are the QA tester for an interactive {subject} learning piece: {piece}. "
        "Open it in the browser and decide whether it actually works.",
        f"The piece is here: {uri}",
        "Open it, look at what is on the screen, use one interactive control, answer one knowledge-check "
        "question, and check the browser console for errors. Then call report_game with whether it works and "
        "one short sentence on what you saw.",
        "Keep it quick: around five actions, then call report_game. Calling report_game is how you finish, so "
        "always end with it. It works if it loads with no console errors and responds when used; it is broken "
        "if it fails to load, throws errors, or does nothing when you interact.",
    )
