# AI Lead Intelligence & Outreach

**Author:** Albertons03

## Overview

AI Lead Intelligence & Outreach is an educational multi-agent application
that researches prospective companies, assesses their fit for a service, and
prepares personalized B2B outreach drafts for human review.

## Business Problem

Teams often spend significant time researching prospects and writing
individual outreach messages. This project organizes that work into a
repeatable workflow, helping users bring relevant company evidence,
qualification, and a reviewed draft together in one report.

The fit score is an estimate of service compatibility, not a prediction of
purchase likelihood. The application drafts messages but does not send email.

## Multi-Agent Workflow

The report pipeline proceeds through these stages:

1. Validate the company URL and service description.
2. Plan focused web searches for relevant company information.
3. Run searches concurrently and collect structured findings.
4. Assess the company's service fit using the available evidence.
5. Draft outreach in the requested language.
6. Review the draft for evidence, accuracy, language, tone, and unsupported
   claims.
7. Return a validated lead report for human review.

The pipeline stops when a stage fails; a rejected outreach review is reported
as a review outcome rather than treated as a pipeline failure.

## Main Agents

- **Research Planner:** Creates a structured plan of relevant search queries.
- **Web Search:** Retrieves information for an individual query and returns a
  structured finding.
- **Qualification:** Assesses fit through defined score components; application
  logic calculates their total.
- **Outreach Writer:** Produces a concise draft in the requested language.
- **Reviewer:** Checks the draft against the evidence and flags concerns.

## Guardrails and Structured Outputs

Pydantic models define the inputs, research plan, findings, assessment,
outreach draft, review, and final report. Application-level validation checks
requests and report data, while deterministic logic calculates the fit score.
External research and generated content are treated as untrusted.

The workflow is bounded and returns stage-specific failures rather than
silently continuing with incomplete results. Guardrails and reviewer checks
are mitigations, not guarantees against inaccurate output or prompt injection.
Human review of evidence and drafts is required before use.

## Evaluation and Testing

The project includes offline tests that mock agent execution, validating
application behavior without live API calls. Its semantic evaluation
scenarios cover cases such as conflicting or insufficient evidence, language
consistency, hostile instructions in research, and unsupported outreach
claims. Selected scenarios have also been run manually; these observations
are not statistical performance guarantees.

## Technology Stack

- Python 3.12+
- OpenAI Agents SDK and hosted web search
- Pydantic for structured data validation
- `asyncio` for bounded concurrent research
- Gradio for the local user interface
- `pytest` for offline tests

## Project Repository

**Complete project:** [AI Lead Intelligence & Outreach](https://github.com/Albertons03/ai-lead-intelligence-outreach)

The full source code and setup instructions are maintained in the linked
repository.
