# Lead Intelligence & Outreach

An educational foundation for an independent AI Lead Intelligence & Outreach
application. It is intended as a community contribution to the Agentic AI
Engineering course and may later integrate with a Next.js Commerce SaaS
application. Credit: Ed Donner's Agentic AI Engineering course.

## Planned architecture

Pydantic schemas define the validated inputs and outputs for lead research,
assessment, outreach drafting, and review. Later stages may add OpenAI Agents
SDK agents, search and business-data tools, guardrails, and a user interface.
This project currently contains schemas and offline schema tests only; it does
not implement agents, orchestration, configuration loading, or a UI.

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

The schema tests use synthetic data and do not call external APIs.
