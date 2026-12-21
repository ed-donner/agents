### Digital Twin

The folder contains digital twin code for Next.js framework and Apps Script code to send message or unanswered question to google sheet.

`app/api/chat/route.ts` is an api for posting message to OpenAI model.

`app/components/digitalTwin.tsx` is components that calls the POST api and receives messages from the model.
git l
`data/` contains your Linkedin profile and summary of yourself that you use to seed your digital twin model.

`lib/` contains your chat tools, your system prompt with your professional data, and google sheet webhook. If you want to store the message left by user or unanswered question, there is also tool for it.

`scripts/` contains to extract your pdf resume to plain text.

If you are using framework like Next.js, the `data/`, `/lib`, `scripts` will be on the same level as `app`, like in this folder.
