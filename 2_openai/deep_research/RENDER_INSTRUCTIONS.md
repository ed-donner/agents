# Deploying Deep Research to Render

_If you're looking at this in Cursor, please right click on the file in the File Explorer and select "Open Preview" to see the formatted version_

In the video, I deploy this app to HuggingFace Spaces. That now needs a paid PRO subscription. [Render](https://render.com) is a free alternative.

Please follow [the complete instructions from Week 1](../../1_foundations/RENDER_INSTRUCTIONS.md), with these differences:

**Step 1:** Call the repository `deep-research`. Upload these 9 files from the `2_openai/deep_research` directory: `app.py`, `email_agent.py`, `messenger.py`, `planner_agent.py`, `research_manager.py`, `search_agent.py`, `styles.py`, `writer_agent.py` and `requirements.txt`.

**Step 3:** Select the `deep-research` repository.

**Step 4:** Add one more environment variable, `USE_EMAIL`, with the value `false`. Render's free plan blocks the port that this app uses to send email. The deployed app sends the start of the report to Pushover instead. The full report appears on the page.

**Step 5:** To test the app, ask it a research question.

## Watch your costs

Each report runs 5 web searches and several model calls on your OpenAI key. Anyone with the address can run one. Share the address with care, and check your usage at https://platform.openai.com/usage. To stop the app, suspend or delete the service in Render.
