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

The central `lead_manager.generate_lead_report` orchestrates:
`LeadRequest` → Research Planner Agent → `SearchPlan` →
`research_executor.research_all` → concurrent `search_task` calls →
`ResearchFinding` results → Lead Qualification Agent → `LeadAssessment` →
Outreach Writer → `OutreachDraft` → Review Agent → `ReviewResult` →
`LeadReport`. The Gradio dashboard calls this pipeline without duplicating
orchestration. Email sending and database integration are not implemented.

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

## Lead qualification

The Lead Qualification Agent consumes the validated `LeadRequest` and the
research findings; it does not perform additional searches. It treats request
fields, summaries, and source snippets as untrusted evidence, distinguishes the
target company from its customers and ecosystem, and avoids inferring business
need or purchase intent without support. Opportunities are qualified as
possibilities, while risks include competitive concerns and evidence gaps.
Empty findings and findings without sources are accepted, but the agent is
instructed to score them conservatively and state what remains unknown.

The existing `LeadAssessment` schema is unchanged. The internal structured
qualification output contains four strict integer score components: service
relevance (0–30), evidence of business need (0–30), target company compatibility
(0–20), and evidence quality and coverage (0–20). Python sums these validated
components to calculate `fit_score` and appends the deterministic breakdown to
the model's natural-language rationale. The score is a service-fit estimate,
not purchase probability. Component selection remains a model judgment based
on the quality and coverage of upstream research, not a guarantee of accuracy.

## Outreach and review

The Outreach Writer uses the request, findings, and assessment to produce a
concise, professional B2B email in the requested language. It is instructed to
ground factual claims in the findings, describe opportunities as hypotheses
when appropriate, avoid invented contact details, credentials, testimonials,
results, needs, and purchase intentions, and use a low-pressure call to action.
The function validates that the draft's language matches the request. It does
not send email or perform additional searches.

The Review Agent checks evidence grounding, target-company accuracy, service
relevance, professional tone, requested language, unsupported or misleading
claims, invented personal information, and manipulative or spam-like content.
The application enforces that approved reviews have no issues and rejected
reviews include at least one issue. A model's approval is not human approval;
review the draft and findings before use. The agents can miss factual or
contextual problems, and no automatic rewrite loop is performed.

## Pipeline orchestration and guardrails

`generate_lead_report` validates the request before calling any agent, then
executes planning, research, qualification, writing, review, and final report
validation in order. Research remains concurrent within the existing executor.
Each stage stops the pipeline on failure; errors identify the failed stage but
omit exception details and input payloads. There are no automatic retries.
Rejected reviews remain in a valid `LeadReport`; rejection is not a pipeline
failure.

Application-level guardrails reuse the Pydantic models and check the request's
search limit, finding count and query order, assessment score bounds, draft
language, review consistency, and complete report structure. The installed
Agents SDK 0.15.1 also provides input and output guardrail hooks that run inside
`Runner` and raise tripwire exceptions. They are not attached here: validating
the request before the first Runner call and checking relationships across
pipeline stages are clearer application-level responsibilities, and agent
output schemas already perform Pydantic validation. These checks do not prove
factual accuracy or prevent every prompt injection; external research remains
untrusted evidence and requires human judgment.

## Gradio dashboard and tracing

The local dashboard in `app.py` accepts a company URL, service offering,
outreach language, and search limit, then calls the existing
`generate_lead_report` pipeline. Its Overview, Research, Outreach, and Review
tabs display the validated report. Research-derived values are rendered in
plain text or the structured JSON component, not interpolated into custom HTML.
The dashboard does not invent progress, send email, or turn a rejected review
into an approved one. A new execution replaces prior output; input and pipeline
errors are shown without displaying exception payloads. The Generate button is
limited to one active submission.

Start the dashboard from this project directory with Python 3.12+:

```powershell
python app.py
```

It binds to `127.0.0.1` with Gradio sharing disabled. Nothing runs until the
Generate button is pressed. For a live smoke test, configure the project-local
`.env` as described below, start the dashboard, and submit a test request.
This sends requests to the configured OpenAI model and uses hosted web search;
it can incur model-token and web-search costs. No live request is needed for
the offline tests.

The complete pipeline runs inside one named OpenAI Agents SDK trace:
**Lead Intelligence Report**. The agents' Runner spans attach to this active
workflow trace; the app does not create per-stage workflow traces or attach
custom metadata. Each agent run uses the SDK's
`RunConfig(trace_include_sensitive_data=False)` setting to omit sensitive
input/output payloads from trace spans. To inspect runs, sign in to the OpenAI
dashboard and open its **Traces** view; allow time for trace export after a run.

Trace suppression is not a privacy guarantee: operational metadata, timing,
trace identifiers, and other SDK/provider fields may still be recorded. The
company request and research content are still sent to the configured model
and hosted search service to perform the requested work. Do not submit
information you are not authorized to share, and review the current provider
data and retention policies before live use.

## Planner configuration

Copy `.env.example` to `.env` in this project directory and provide an
`OPENAI_API_KEY`. `OPENAI_MODEL` is optional and defaults to `gpt-4o-mini`, a
cost-conscious model that supports structured outputs. The model can be
overridden in `.env` or the process environment. The configuration loader reads
only this project's `.env`; environment variables already set by the process
take precedence. Check current model availability and pricing before live use.

Configuration is validated when `plan_research`, `search_task`, `qualify_lead`,
`write_outreach`, or `review_outreach` is called, not when modules are imported
or an agent is constructed. `generate_lead_report` delegates to these
configured stages. Do not commit `.env`.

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
execute the full pipeline. It sends requests to the configured OpenAI model and
uses the hosted web-search tool; it is documentation only and has not been run
as part of this change. It does not send the draft.

```powershell
python -c "import asyncio; from schemas import LeadRequest; from lead_manager import generate_lead_report; request = LeadRequest(company_url='https://example.com', service_offering='Inventory analytics for growing retailers'); print(asyncio.run(generate_lead_report(request)).model_dump_json(indent=2))"
```

Live use incurs configured-model token charges and hosted web-search costs.
Check current model and web-search pricing before running the smoke test. A
human must review the draft and supporting evidence before any use.
