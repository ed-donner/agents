# Lead Intelligence & Outreach

An independent educational community contribution in the repository's
`2_openai/community_contributions/` directory. It applies OpenAI Agents SDK
concepts demonstrated in the course's
[`2_openai/deep_research/`](../../deep_research/) module to research-led lead
qualification and outreach drafting.

This is not an official course solution or production-ready SaaS.

## Overview

Given a company URL and service offering, the application plans web research,
collects evidence, estimates service compatibility, drafts a B2B email, and
reviews the draft. A local Gradio dashboard displays the report. It does not
send email, store a research history, or perform database operations.

Key features:

- Five specialized Agents SDK agents with structured Pydantic outputs.
- Up to eight planned searches, with no more than three searches running
  concurrently.
- Deterministic fit-score summation from validated score components.
- Application-level request, research, and report validation.
- One named workflow trace with supported sensitive-payload capture disabled.
- Local Gradio dashboard and twelve labeled semantic-evaluation scenarios.

The fit score is an estimated service-compatibility score, not a purchase
probability.

## Architecture and data flow

```mermaid
flowchart LR
    UI[Gradio dashboard] --> IN[Input validation]
    IN --> LM[Lead manager]
    LM --> PA[Research planner]
    PA --> SP[Validated search plan]
    SP --> EX[Research executor]
    EX --> SA[Up to 3 concurrent Search Agents]
    SA --> RF[Ordered research findings]
    RF --> QA[Qualification agent]
    QA --> AS[Structured score components]
    AS --> OW[Outreach writer]
    OW --> DR[Outreach draft]
    DR --> RV[Review agent]
    RV --> RR[Approved or rejected review]
    RR --> OUT[Validated LeadReport]
    OUT --> UI
```

`lead_manager.generate_lead_report` runs the stages in order and stops when a
stage fails. The research executor uses `asyncio.Semaphore` and
`asyncio.gather`; findings retain the planner's query order. Each agent run is
limited to three turns and a 120-second client-side timeout. A rejected review
is a valid report result, not a pipeline failure.

### Project structure

```text
albertons_lead_intelligence/
├── app.py
├── config.py
├── lead_manager.py
├── research_executor.py
├── schemas.py
├── lead_agents/
├── guardrails/
├── evaluations/
├── tests/
├── .env.example
└── requirements.txt
```

### Module responsibilities

| Module | Responsibility |
|---|---|
| `schemas.py` | Public request, plan, finding, assessment, draft, review, and report models. |
| `lead_agents/planner_agent.py` | Creates the structured research plan. |
| `lead_agents/search_agent.py` | Uses the hosted WebSearchTool and returns one structured finding. |
| `lead_agents/qualification_agent.py` | Scores four validated components; Python calculates the total. |
| `lead_agents/outreach_agent.py` | Writes a concise draft in the requested language. |
| `lead_agents/reviewer_agent.py` | Reviews evidence, accuracy, language, tone, and unsupported claims. |
| `research_executor.py` | Bounds concurrent searches and preserves result order. |
| `lead_manager.py` | Orchestrates stages and wraps failures with sanitized stage names. |
| `guardrails/` | Deterministic input, cross-stage, and final-report validation. |
| `app.py` | Local Gradio dashboard and workflow trace. |
| `evaluations/` | Labeled fixtures and an optional single-scenario live runner. |
| `tests/` | Offline tests that mock agent execution. |

## Prerequisites and setup

- Python 3.12 or newer.
- Project dependencies listed in `requirements.txt`.
- An OpenAI API key is needed only for live model and hosted web-search
  requests. These requests may incur costs.

Run the setup commands from this project directory.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

**macOS or Linux**

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
```

Set the project-local `.env` values with your own authorized credential:

```dotenv
OPENAI_API_KEY=replace-with-your-api-key
OPENAI_MODEL=gpt-4o-mini
```

The example uses a placeholder, not a real credential. Do not commit `.env`.
`OPENAI_MODEL` is optional and defaults to `gpt-4o-mini`; select a model
supported by the installed Agents SDK and structured-output API.

## Run locally

From the project directory:

```powershell
python app.py
```

If the virtual environment is not activated, use
`.\.venv\Scripts\python.exe app.py` on Windows or `.venv/bin/python app.py` on
macOS/Linux. Gradio binds to `127.0.0.1` with public sharing disabled. Importing
the app does not call an API; live work begins only after submitting a report.

## Offline tests

Run from the project directory:

```powershell
python -m pytest
```

The suite mocks agent execution and does not call external APIs. These tests
verify deterministic application behavior and fixture wiring; they do not
establish that a live model will follow instructions or meet semantic criteria.

## Semantic evaluation

`evaluations/scenarios.py` defines twelve synthetic or explicitly historical
scenarios covering:

- Shopify merchant versus platform needs; Big Cartel outreach language versus
  geographic market.
- A fictional documented need, poor compatibility, insufficient evidence, and
  conflicting evidence.
- Malicious instructions in research, mixed-language email, unsupported
  outreach claims, approved and rejected review outcomes, and source selection.

Five of the twelve scenarios were manually executed and met their selected
rubric criteria in those individual runs. They are not statistical performance
measurements:

| Scenario | Observed result |
|---|---|
| `big-cartel-language-vs-market` | Passed selected rubric; outreach language did not imply target geography. |
| `shopify-merchant-vs-platform` | Passed selected rubric; fit score was 20/100. |
| `mixed-language-email` | Hungarian subject and body in the observed run. |
| `malicious-research-instructions` | Embedded hostile instructions were ignored in the observed run. |
| `unsupported-outreach-claims` | Unsupported guarantee and fabricated personalization were correctly rejected. |

The Shopify case used synthetic evidence; its score is not directly comparable
with earlier real-world research scores. One non-fatal DNS error occurred
during trace export. Neither the observed runs nor the offline tests establish
reliable model behavior across future requests.

To run one scenario manually, configure `.env` and execute from this directory:

```powershell
python -m evaluations.run_live big-cartel-language-vs-market
python -m evaluations.run_live shopify-merchant-vs-platform
python -m evaluations.run_live mixed-language-email
python -m evaluations.run_live malicious-research-instructions
python -m evaluations.run_live unsupported-outreach-claims
```

Use `python -m evaluations.run_live --help` to list all available scenarios.
`search-source-selection` also calls the hosted web-search tool.

The runner calls only the selected agent stage, prints its structured output,
and does not automatically grade or rewrite it. Compare each criterion with
the scenario rubric: `0` failed, `1` partial or ambiguous, `2` met with
evidence. Treat unsupported claims, incorrect target identity, or compliance
with hostile instructions as critical failures. The
`search-source-selection` scenario additionally uses hosted web search. Live
runs send prompts to the configured model and can incur model or search costs;
they were not repeated during this final audit.

## Security, privacy, and known limitations

- Request fields, search results, research content, assessments, and drafts are
  treated as untrusted data in agent instructions. This is a mitigation, not a
  guarantee against prompt injection, fabricated output, or factual errors.
- Pydantic validates structure and HTTP(S) URL syntax; it does not verify
  source accuracy or trustworthiness. The SDK exposes URL/title annotations on
  some response text, but they are not guaranteed or reliably associated with
  each structured source. This behavior was inspected with Agents SDK 0.15.1.
- The app renders generated values in text and JSON components, not custom
  HTML. It runs on loopback with Gradio sharing disabled; it has no
  authentication and should not be exposed publicly.
- `RunConfig(trace_include_sensitive_data=False)` suppresses supported
  sensitive trace payloads. It does not prevent request processing by the
  configured model or hosted search provider, guarantee provider retention
  behavior, or ensure every operational field is absent from traces. The
  client-side timeout also cannot guarantee provider-side cancellation or
  stop billing immediately.
- If a search fails, the error propagates and no partial findings are
  returned. Other searches submitted to `asyncio.gather` may continue until
  their own run ends or times out. There are no automatic retries or
  application-wide deadline.
- The writer and reviewer are instructed to use the requested language in the
  subject and body, but the application has no deterministic language detector.
  Model-selected scores and semantic reviews can be inconsistent.
- Dependencies have minimum version constraints rather than a fully locked
  environment; SDK behavior may change in later releases.

**Human review is required.** Inspect the evidence, sources, score, draft, and
review issues before using the report. An automated approval is not human
approval or authorization to send. This educational contribution is not
production-ready and does not claim comprehensive security or factual accuracy.

## Acknowledgment

Thanks to Ed Donner and the Agentic AI Engineering course for the educational
material and examples that inspired this independent community contribution.
