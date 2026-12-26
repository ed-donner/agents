# Dev Team Agents

A CrewAI team of six agents that turns your requirements into a working app, in any stack.
The project lives at https://github.com/lb0ss/dev_team_agents.
It extends the Week 3 engineering team from Ed Donner's agents course in three ways:

1. **Any stack.** Agents get Claude Code style tools (read, write and edit files, and run any shell command) in a
   Docker container that stays up for the whole run, so they scaffold, install, build and test with real commands.
2. **A product manager and a UI/UX designer** plan and design before anyone codes, and the run pauses for you to
   approve the PRD and the HTML mockups.
3. **Model routing.** Each agent's model connects directly to Anthropic or OpenAI by default, or through OpenRouter or
   a local Ollama model if you choose, with the settings each provider needs.

## The team

| Agent | Produces |
|---|---|
| Product Manager | `docs/prd.md`: user stories with numbered acceptance criteria (you approve) |
| UI/UX Designer | `design/`: HTML mockups and design notes (you approve) |
| Tech Lead | `docs/design.md`: stack, layout, commands and the API contract |
| Backend Engineer | `backend/` |
| Frontend Engineer | `frontend/` |
| Test Engineer | tests and `docs/test-report.md`, one row per acceptance criterion |

Everything is written to `sandbox/`, which is wiped at the start of each run.

## Run it

Needs Docker Desktop running, [uv](https://docs.astral.sh/uv/), and API keys in `.env` for the models you use
(`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, and `OPENROUTER_API_KEY` only if you choose OpenRouter models).

```bash
uv sync
uv run run_crew specs/todo-app.md                  # requirements from a file
uv run run_crew "A habit tracker with a calendar"  # or as text
uv run run_crew                                    # or type them (Ctrl-D to finish)
```

Choose models per run without editing anything:

```bash
uv run run_crew specs/todo-app.md --models cheaper           # a profile in config/models/
uv run run_crew specs/todo-app.md --model openai/gpt-5.5     # one model for every agent
MODELS=cheaper crewai run                                    # crewai run takes no arguments
```

Model prefixes: `anthropic/`, `openai/`, `openrouter/`, `ollama/`. The run prints each agent's model first and stops
if a key is missing. Set `APPROVALS=off` to skip the two approval pauses.

To try the app the team built, start it inside the sandbox container with
`docker exec -it dev-team-agents-sandbox bash start.sh`. It is published on `localhost:8000` when that port is free
(set `SANDBOX_PORT` to use another).

The project repo also has offline tests (no model calls): `uv run pytest`. The `run_command` tests need Docker
running and are skipped otherwise.
