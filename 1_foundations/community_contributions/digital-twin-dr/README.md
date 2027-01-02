### Digital Twin

This folder contains the Digital Twin code for the Next.js framework, along with Apps Script code to send messages or unanswered questions to a Google Sheet.

`app/api/chat/route.ts` is an API route for posting messages to the OpenAI model.

`app/components/digitalTwin.tsx` is a component that calls the `POST` API and receives messages from the model.

`data/` contains your LinkedIn profile and a summary of yourself used to seed your Digital Twin model.

`lib/` contains your chat tools, your system prompt with your professional data, and the Google Sheet webhook. It also includes a tool for storing messages left by users or unanswered questions.

`scripts/` contains a script to extract your PDF resume into plain text.

If you are using a framework like Next.js, the `data/`, `lib/`, and `scripts/` directories will sit at the same level as `app/`, just as they do in this folder.
