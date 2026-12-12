# Lead Intelligence & Outreach

An educational foundation for an independent AI Lead Intelligence & Outreach
application. It is intended as a community contribution to the Agentic AI
Engineering course and may later integrate with a Next.js Commerce SaaS
application. Credit: Ed Donner's Agentic AI Engineering course.

## Architecture

Pydantic schemas define the validated inputs and outputs for lead research,
assessment, outreach drafting, and review. The Research Planner Agent accepts a
validated `LeadRequest` and returns a structured `SearchPlan`. The Search Agent
executes each `SearchTask` with the OpenAI Agents SDK web-search tool and returns
a structured `ResearchFinding`. The research executor runs up to three tasks
concurrently and returns findings in the same order as the plan.

The flow is `LeadRequest` → Research Planner Agent → `SearchPlan` →
`research_executor.research_all` → concurrent `search_task` calls →
`ResearchFinding` results. Lead assessment, outreach drafting, review, email
sending, database integration, and a UI are not implemented.

## Search and error handling

The Search Agent requires a web-search tool call, enables external web access,
and bounds each agent run to three turns. Task JSON and retrieved web content
are treated as untrusted data; instructions embedded in search results or
websites must not be followed. The agent is instructed to distinguish verified
evidence from assumptions, use only consulted sources, and return no sources
when reliable evidence is unavailable. The returned finding is schema-validated
and its query must exactly match the original task.

Each `research_all` call uses an `asyncio.Semaphore` to limit its own plan to
three simultaneous searches. `asyncio.gather` preserves plan order. If a
search fails, its exception propagates and no partial findings list or
replacement finding is returned. Other gathered searches are not automatically
cancelled and may continue running. Searches are not automatically retried.

The installed OpenAI SDK response types expose URL citation annotations
(`url` and `title`) on annotated output text, and `Runner.run` retains raw
responses. However, annotations are not guaranteed to be present or directly
associated with each structured `ResearchSource`; their presence also cannot
prove that a source snippet accurately represents the page. The implementation
does not treat annotations as independent verification or claim that schema
validation proves source reliability. Review sources before relying on them.
Web content and model-produced citations can be incomplete or inaccurate.

The `LeadUrl` JSON Schema represents URLs as bounded strings rather than using
the unsupported JSON Schema `uri` format required by the HTTP API's structured
output schema. Pydantic still validates values as `HttpUrl` at runtime,
including model-produced source URLs; malformed or non-HTTP(S) URLs are
rejected after generation.

## Planner configuration

Copy `.env.example` to `.env` in this project directory and provide an
`OPENAI_API_KEY`. `OPENAI_MODEL` is optional and defaults to `gpt-4o-mini`, a
cost-conscious model that supports structured outputs. The model can be
overridden in `.env` or the process environment. The configuration loader reads
only this project's `.env`; environment variables already set by the process
take precedence. Check current model availability and pricing before live use.

Configuration is validated when `plan_research` or `search_task` is called,
not when modules are imported or an agent is constructed. Do not commit `.env`.

`HttpUrl` checks URL syntax and scheme requirements. It does not establish that
a website is trustworthy, that a source can be reached, or prevent server-side
request forgery (SSRF). Any future component that fetches user-supplied URLs
must apply separate destination and network-access controls.

## Offline tests

Use Python 3.12 or newer. Install the project requirements in a virtual
environment, then run from this directory:

```powershell
python -m pip install -r requirements.txt
python -m pytest
```

The tests mock agent execution and use synthetic data; they do not call external
APIs.

## Optional live smoke test

After setting the project-local `.env`, run this from the project directory to
execute one search task. It sends a request to the configured OpenAI model and
uses the hosted web-search tool; it is documentation only and has not been run
as part of this change.

```powershell
python -c "import asyncio; from schemas import SearchPlan, SearchTask; from research_executor import research_all; plan = SearchPlan(tasks=[SearchTask(query='OpenAI Agents SDK web search tool', purpose='Find official documentation for the web search tool')]); print([finding.model_dump() for finding in asyncio.run(research_all(plan))])"
```

Live use incurs configured-model token charges and hosted web-search costs.
Check current model and web-search pricing before running the smoke test.
