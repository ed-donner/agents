"""ADK game tester with one bounded Playwright MCP session per game."""

from __future__ import annotations

import asyncio
import os
from urllib.parse import urlsplit

from google.adk.agents import LlmAgent
from google.adk.agents.invocation_context import LlmCallsLimitExceededError
from google.adk.agents.run_config import RunConfig
from google.adk.runners import InMemoryRunner
from google.adk.tools import ToolContext
from google.genai import types
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import config
import prompts

_APP = "agent_loop"
_KEYS = {
    "strands": ["ArrowRight"],
    "pydantic": ["Space", "ArrowRight"],
    "maf": ["ArrowRight", "Space"],
    "agno": ["ArrowUp", "ArrowRight"],
    "mastra": ["ArrowUp", "ArrowRight", "2", "Space"],
}

# Keep images in Chrome. Send only a small frame fingerprint and visible HUD text.
_OBSERVE = """() => {
  const canvas = document.querySelector('canvas');
  let frame = null;
  if (canvas) {
    const sample = document.createElement('canvas');
    sample.width = sample.height = 64;
    const ctx = sample.getContext('2d');
    ctx.drawImage(canvas, 0, 0, 64, 64);
    frame = ctx.getImageData(0, 0, 64, 64).data.reduce((h,c) => (h * 31 + c) | 0, 0);
  }
  const hud = document.body.innerText.replace(/\\s+/g, ' ').slice(0, 400);
  return {frame, hud, menuFocused: !!document.activeElement.closest('a[href]')};
}"""


async def _play(uri: str) -> dict:
    slug = urlsplit(uri).path.split("/")[-2]
    args = ["-y", "@playwright/mcp@0.0.88", "--browser", "chrome", "--isolated",
            "--snapshot-mode", "none", "--image-responses", "omit"]
    if os.getenv("QA_HEADLESS") == "1":
        args.append("--headless")
    server = StdioServerParameters(command="npx", args=args)
    with open(os.devnull, "w") as errors:
        async with stdio_client(server, errlog=errors) as streams, ClientSession(*streams) as browser:
            await browser.initialize()

            async def call(name, **kwargs):
                result = await browser.call_tool(name, kwargs)
                if result.isError:
                    raise RuntimeError(f"Browser command failed: {name}")
                return "\n".join(part.text for part in result.content if part.type == "text")

            await call("browser_navigate", url=uri)
            observations = {}
            for label, keys in [
                ("initial", []), ("start", ["Enter"]), ("play", _KEYS[slug]),
                ("pause", ["p"]), ("resume", ["p"]), ("reset", ["r"]),
            ]:
                for key in keys:
                    await call("browser_press_key", key=key)
                await asyncio.sleep(0.12)
                state = await call("browser_evaluate", function=_OBSERVE)
                observations[label] = state.split("### Ran")[0][:650]
            for _ in range(8):
                await call("browser_press_key", key="Tab")
                focus = await call("browser_evaluate", function="() => !!document.activeElement.closest('a[href]')")
                if "true" in focus.split("### Ran")[0]:
                    break
            observations["menu_focus"] = focus.split("### Ran")[0][:100]
            observations["console"] = (await call("browser_console_messages", level="error"))[:500]
            return observations


async def judge_game(language: str, objective: str, uri: str) -> dict | None:
    """Give the agent a keyboard test tool and require an explicit verdict."""
    verdict = {}
    evidence = {}

    async def play_game() -> dict:
        """Test start, game controls, pause, resume, restart and Tab in isolated Chrome."""
        if not evidence:
            evidence.update(await _play(uri))
        return evidence

    def report_game(works: bool, note: str, tool_context: ToolContext) -> dict:
        """Report a pass or a concrete failure after playing. Summarize the evidence in note."""
        if not evidence:
            return {"error": "Call play_game first."}
        tool_context.actions.skip_summarization = True
        verdict.update(works=works, note=note)
        return {"recorded": True}

    agent = LlmAgent(name="qa_tester", model=config.adk_model(),
                     instruction="Call play_game once, assess the observations, then call report_game.",
                     tools=[play_game, report_game])
    runner = InMemoryRunner(agent=agent, app_name=_APP)
    try:
        session = await runner.session_service.create_session(app_name=_APP, user_id="qa")
        prompt = prompts.QA_PROMPT.format(language=language, objective=objective)
        async for _ in runner.run_async(user_id="qa", session_id=session.id,
                                        new_message=types.UserContent(prompt),
                                        run_config=RunConfig(max_llm_calls=5)):
            pass  # Drain the runner so ADK closes its tracing spans in this task.
    except LlmCallsLimitExceededError:
        pass
    finally:
        await runner.close()
    return verdict or {"works": None, "note": "No explicit browser verdict."}
