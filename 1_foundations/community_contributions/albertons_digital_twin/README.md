---
title: Albertons Digital Twin
sdk: gradio
app_file: app.py
---

# Albert's Digital Twin

A small, educational Gradio chatbot based on the Digital Twin work in Ed
Donner's Agentic AI Engineering course. It answers professional-profile
questions using `data/summary.txt` and an OpenAI-compatible chat-completions API.
The checked-in summary is the approved public profile.

## Features

- Profile-grounded responses in English, German, Hungarian, or Serbian.
- Optional PDF text extraction for learning; disabled by default.
- Optional contact-request and unanswered-question tools; both disabled by
  default and independently configurable.
- Local JSON record files for explicitly enabled educational demonstrations.
- Offline unit tests using synthetic data and mocked API responses.

## Architecture and data flow

```mermaid
flowchart LR
    Visitor --> UI[Gradio ChatInterface]
    UI --> App[app.py]
    Summary[data/summary.txt] --> Context[context.py]
    PDF[Optional profile.pdf<br/>explicitly enabled] --> Context
    Context --> Prompt[System prompt]
    App --> Prompt
    Prompt --> API[Configured OpenAI-compatible LLM]
    API --> App
    App -->|enabled tool call| Tools[tools.py allowlist and validation]
    Tools -->|contact capture enabled and visitor consent| Contact[data/contact_requests.json]
    Tools -->|question logging enabled| Questions[data/unknown_questions.json]
    Tools --> API
    API -->|final answer| UI
```

By default the app loads only the approved summary and exposes no recording
tools. Chat messages and profile context are sent to the configured LLM provider.
If contact capture is enabled, the UI discloses that contact details are sent to
that provider and saved locally only after the visitor checks the consent box.

## Requirements and local setup

- Python 3.12 or newer
- Packages listed in `requirements.txt`
- An API key for the configured OpenAI-compatible provider

From this directory, create a virtual environment and install dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`. Set `OPENAI_API_KEY` to your own key and, if
needed, change `OPENAI_MODEL`. Never commit `.env` or paste a real key into code
or a notebook.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | Required | Secret key for the configured provider |
| `OPENAI_MODEL` | `gpt-4o-mini` | Chat-completions model |
| `ENABLE_PROFILE_PDF` | `false` | Load `data/profile.pdf` into model context when set to `true` |
| `ENABLE_CONTACT_CAPTURE` | `false` | Expose the consent-gated local contact tool |
| `ENABLE_UNKNOWN_QUESTION_LOGGING` | `false` | Expose local unanswered-question recording |

Keep all switches at `false` for the public demo unless you have reviewed the
privacy implications and intentionally enabled the feature. Never include a
personal resume or private PDF in a public deployment. The PDF loader remains
available for local learning with an approved, non-sensitive test profile.

## Start the application

```powershell
python app.py
```

## Run offline tests

```powershell
python -m unittest discover -s tests -v
```

Tests use temporary files and synthetic profile/contact data. They do not make
LLM API calls.

## Hugging Face Spaces deployment

1. Create a new Space and select **Gradio** as its SDK.
2. Publish only the source files listed in this project, the approved summary,
   tests, and dependency/configuration files. Do not upload `.env`, private
   profile PDFs, visitor JSON files, practice notebooks, or Python caches.
3. In the Space settings, add `OPENAI_API_KEY` as a secret. Add `OPENAI_MODEL`
   as a variable if you need a different model.
4. Leave `ENABLE_PROFILE_PDF`, `ENABLE_CONTACT_CAPTURE`, and
   `ENABLE_UNKNOWN_QUESTION_LOGGING` unset or set to `false` for the public
   demo.
5. Build and verify the Space before sharing its public URL.

The front matter above identifies this repository as a Gradio Space with
`app.py` as its entry point. Do not rely on local JSON files persisting on
Hugging Face Spaces: hosted storage may be ephemeral or replaced during a
restart/rebuild.

## Privacy and known limitations

- Every chat message and the profile context are sent to the configured LLM
  provider. Do not submit sensitive information.
- Contact capture is disabled by default. When enabled, the visitor must check
  the consent box; contact details are sent to the LLM provider and stored in
  `data/contact_requests.json`. This app does not promise or automate follow-up.
- Unknown-question logging is disabled by default. When enabled, a short
  model-generated description is stored in `data/unknown_questions.json`.
  Basic validation cannot identify every sensitive detail.
- Local JSON storage is for educational demonstrations, not lead management or
  reliable persistence on hosted environments. There is no authentication,
  retention/deletion workflow, or multi-instance coordination.
- The optional PDF loader handles text-based PDFs only. Scanned PDFs need OCR,
  which this project does not provide.
- Prompt instructions cannot guarantee that an LLM will never make an error.

## Course credit

This educational contribution is based on the Foundations Digital Twin work
from Ed Donner's [Agentic AI Engineering course repository](https://github.com/ed-donner/agents).
