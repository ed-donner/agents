# Deep Research with clarifying questions

Week 2 deep research app, extended so the agent asks 3 clarifying questions before it plans any searches.

## Flow

1. The user types a query and clicks **Investigate**.
2. A new **Clarifier Agent** (`clarifier_agent.py`) returns 3 short questions about scope, audience, time frame and so on.
3. The questions appear with an answer box each. Answers are optional: a blank answer is sent as "No preference".
4. **Start research** sends the query plus the Q&A pairs to the planner, and on to the writer, so both the searches and the report follow what the user meant.
5. Search, write and email run as in the original app.

## How the pause works

`ResearchManager` has two entry points, `clarify(query)` and `run(query, clarifications)`, wired to two buttons. Between them, the query and questions live in `gr.State`, which is per browser session, so two tabs don't share a conversation. The query is saved when the questions are asked, so editing the textbox afterwards doesn't change what gets researched.

## Run

From the repo root:

```
uv run 2_openai/community_contributions/deep_research_clarifier_itays/app.py
```

Same `.env` as the course: `OPENAI_API_KEY`, plus the email or Pushover settings used by `email_agent.py`. Set `USE_EMAIL=false` to send a push notification instead of an email.
