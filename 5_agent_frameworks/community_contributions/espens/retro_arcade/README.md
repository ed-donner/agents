# Retro Arcade agent loop

By [Espen Solberg](https://github.com/espensolberg), based on Ed Donner’s [Week 5 agent loop](../../../5_agent_loop).

I wanted to see if five different agent frameworks could build games that felt like they belonged in the same 1990s arcade. My starting point was a cannon game where you choose a projectile and adjust the angle and power of each shot. Mastra gets that assignment.

The ADK orchestrator gives Strands, Pydantic AI, Microsoft Agent Framework, Agno and Mastra one [game brief](catalog.py) each. They share a keyboard layout, a menu and an IndexedDB leaderboard. Browser QA can request one repair per game.

## Setup

Use the course checkout with uv, Python 3.12, Node 24 and Chrome. Run `npm ci` in [4_mastra](../../../4_mastra), then return to this directory. The workers use npx for filesystem tools. Chrome QA uses Playwright MCP.

Set `LLM_GATEWAY_MODEL` (bare model ID), `LLM_GATEWAY_BASE_URL` (API base including any required path) and `LLM_GATEWAY_API_KEY` in the untracked repository-root `.env`. Use an OpenAI-compatible Chat Completions gateway with tool calling. An optional ignored `llm_gateway_local.py` exporting `model`, `base_url` and `api_key` takes precedence.

## Run

```sh
uv run agent_loop.py --dry-run
uv run --with litellm==1.106.2 agent_loop.py
uv run agent_loop.py --preview
```

The first command lists assignments. The second adds the ADK adapter for this run and makes paid model calls. Append `--skip strands pydantic maf agno` for Mastra alone. Stop the server with Ctrl+C before using the third command to reopen existing output without model calls.

Generation replaces files in the ignored `site/` directory. Review generated code before sharing or running it. The menu and games use the same origin at http://127.0.0.1:8795/ so names and scores persist in this browser profile. Use a test name when checking generated games.
