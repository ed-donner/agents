"""Generate the shared style, browser logic and menu through the course ADK agent."""
from __future__ import annotations

from quiet import silence

silence()

from google.adk.agents import LlmAgent  # noqa: E402
from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types  # noqa: E402

import catalog  # noqa: E402
import config  # noqa: E402
import prompts  # noqa: E402

_APP = "agent_loop"


async def _generate(prompt, required):
    for _ in range(2):
        text = await _ask(prompt)
        if text and all(token in text for token in required):
            return text
        prompt += "\nRegenerate the complete file. Required tokens: " + ", ".join(required)
    raise ValueError("Agent output did not meet the shared arcade contract")


async def author_style(language, site_dir):
    site_dir.mkdir(parents=True, exist_ok=True)
    css = await _generate(prompts.CSS_PROMPT, [":root", "--ink", "--cyan", ":focus-visible"])
    js = await _generate(prompts.ARCADE_PROMPT.format(language=language),
                         ["indexedDB", "Arcade", "submit", "profile", "scores"])
    (site_dir / "common.css").write_text(css, encoding="utf-8")
    (site_dir / "arcade.js").write_text(js, encoding="utf-8")


async def build_hub(language, games, site_dir):
    paths = [g["slug"] + "/game.html" for g in games]
    links = "\n".join(f"{path}: {catalog.GAMES[g['slug']][0]}. {catalog.CONTROLS[g['slug']]}"
                      for path, g in zip(paths, games))
    prompt = prompts.HUB_PROMPT.format(language=language, links=links)
    html = await _generate(prompt, [*paths, "common.css", "arcade.js", "profile", "scores", "data-game"])
    (site_dir / "index.html").write_text(html, encoding="utf-8")


async def _ask(prompt: str) -> str:
    """Run one stateless ADK agent turn and return its text, stripped of code fences."""
    agent = LlmAgent(
        name="art_director",
        model=config.adk_model(),
        instruction="You are a precise front-end designer. Return only the file contents asked for.",
    )
    runner = InMemoryRunner(agent=agent, app_name=_APP)
    try:
        session = await runner.session_service.create_session(app_name=_APP, user_id="orchestrator")
        parts: list[str] = []
        async for event in runner.run_async(
            user_id="orchestrator", session_id=session.id, new_message=types.UserContent(prompt)
        ):
            if event.content and event.content.parts:
                parts.extend(p.text for p in event.content.parts if p.text)
        return _strip_fences("".join(parts))
    finally:
        # Close the runner inside the loop. google-genai's client teardown otherwise
        # raises a harmless AttributeError on aclose during GC; closing here and
        # letting that quirk go quietly keeps the console clean.
        try:
            await runner.close()
        except Exception:
            pass


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        lines = lines[1:]  # drop the opening ```lang line
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text
