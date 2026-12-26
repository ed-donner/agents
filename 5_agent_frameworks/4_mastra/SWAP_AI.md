# Pointing this day at a different model

Mastra resolves models through the Vercel AI SDK, so the `model` field takes a `provider/model` routing string. We use `"openai/gpt-5.4-mini"`, which picks OpenAI and reads `OPENAI_API_KEY` from your `.env`. To run against any OpenAI-compatible endpoint instead (OpenRouter, a local server, a gateway), build a provider with a `baseURL` and pass the resulting model instance to the agent.

Install the provider in this folder (it is already a dependency, so this is usually a no-op):

```bash
npm i @ai-sdk/openai
```

Then build a provider and use it in place of the routing string:

```typescript
import { createOpenAI } from "@ai-sdk/openai";

const provider = createOpenAI({
  baseURL: "https://openrouter.ai/api/v1", // or http://localhost:11434/v1 for Ollama
  apiKey: process.env.OPENROUTER_API_KEY, // any non-empty string for a local server
});

const worker = new Agent({
  name: "Worker",
  instructions: INSTRUCTIONS,
  model: provider.chat("openai/gpt-5.4-mini"), // for Ollama, a model you have pulled
  tools: { ...boardTools, ...(await filesystem.listTools()) },
});
```

Use `provider.chat(...)` for this. `provider(...)` calls OpenAI's Responses API and relies on OpenAI to remember the conversation. OpenRouter and Ollama don't do that, and the agent fails after its first tool call.

The default base URL is `https://api.openai.com/v1`; setting `baseURL` redirects every call. For an endpoint that only mimics the chat-completions shape, `createOpenAICompatible({ baseURL, name, apiKey })` from `@ai-sdk/openai-compatible` is the leaner alternative, used the same way: `compat("model-name")`.

Everything else in the day stays exactly the same. The board tools, the filesystem MCP server, and the board are all model-agnostic, so only the one model line changes.
