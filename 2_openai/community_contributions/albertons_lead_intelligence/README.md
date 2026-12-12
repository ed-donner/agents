# Lead Intelligence & Outreach

An educational foundation for an independent AI Lead Intelligence & Outreach
application. It is intended as a community contribution to the Agentic AI
Engineering course and may later integrate with a Next.js Commerce SaaS
application. Credit: Ed Donner's Agentic AI Engineering course.

## Planned architecture

Pydantic schemas define the validated inputs and outputs for lead research,
assessment, outreach drafting, and review. The Research Planner Agent accepts a
validated `LeadRequest` and returns a structured `SearchPlan`. It creates
research tasks but does not search the web.

The input flow is `LeadRequest` → JSON request data → Research Planner Agent →
validated `SearchPlan`. Later stages may execute those tasks, assess the lead,
draft outreach, and review it. Those stages are not implemented yet; neither
are web-search tools, email sending, database integration, or a UI.

## Planner configuration

Copy `.env.example` to `.env` in this project directory and provide an
`OPENAI_API_KEY`. `OPENAI_MODEL` is optional and defaults to `gpt-4o-mini`, a
cost-conscious model that supports structured outputs. The model can be
overridden in `.env` or the process environment. The configuration loader reads
only this project's `.env`; environment variables already set by the process
take precedence. Check current model availability and pricing before live use.

Configuration is validated when `plan_research` is called, not when modules
are imported or the agent is constructed. Do not commit `.env`.

`HttpUrl` checks URL syntax and scheme requirements. It does not establish that
a website is trustworthy or prevent server-side request forgery (SSRF). Any
future component that fetches user-supplied URLs must apply separate destination
and network-access controls.

Request-specific search limits and consistency between supplied research
evidence and later results are intentionally left for future orchestration work.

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

After setting the project-local `.env`, run this from the project directory.
This sends a request to the configured OpenAI model; it is documentation only
and has not been run as part of this change.

```powershell
python -c "import asyncio; from schemas import LeadRequest; from lead_agents.planner_agent import plan_research; request = LeadRequest(company_url='https://example.com', service_offering='Inventory analytics for growing retailers'); print(asyncio.run(plan_research(request)).model_dump_json(indent=2))"
```
