/**
 * Step 5, model swap: the same worker on a different OpenAI-compatible endpoint (SWAP_AI.md).
 *
 * Identical to step5.ts except for the provider and the one model line. Run it with:
 * npm run step5:swap
 *
 * Why provider.chat(...) and not provider(...) as SWAP_AI.md shows: in @ai-sdk/openai v3,
 * calling provider("model") uses OpenAI's Responses API. OpenRouter supports that too, but
 * Chat Completions is its main, best-supported API, and the only one DeepSeek, Groq and
 * Ollama offer directly, so we ask for the Chat Completions model explicitly.
 *
 * Original header:
 * Step 5: Put it in a loop with a goal.
 *
 * Now the payoff. Give one agent all three board tools and the filesystem server,
 * hand it the goal, and let it run. It plans its own steps on the board, works them
 * with its file tools, ticks each one off, and closes the goal when the work is
 * done. That is the agent loop running on its own: read, plan, act, check off,
 * repeat. Run it with: npm run step5
 *
 * The terminal worker that Day 5 launches is worker.ts next to this file: the same
 * agent, plus the bits the project needs (claim one task on a shared board, switch
 * model via WORKER_MODEL, print each tool call).
 */

import "./env.ts";
import { join } from "node:path";
import { mkdirSync, rmSync, existsSync, readFileSync } from "node:fs";
import { Agent } from "@mastra/core/agent";
import { createOpenAI } from "@ai-sdk/openai";
import { boardTools, makeFilesystem, WORKSPACE } from "./tools.ts";
import { resetBoard, addGoal, claimTodo, showBoard } from "./board.ts";

// Exercise: a different goal. The course original was:
// const GOAL = "Read notes.txt, translate its contents into natural Spanish, and write the Spanish to spanish.txt.";
const GOAL = "Write a short haiku about Madrid into madrid.txt.";
const OUTPUT = "madrid.txt";

const INSTRUCTIONS = `
You are a careful worker with a shared todo board and a set of file tools.

Take the pending goal and see it through. Begin by laying out a short plan: the handful of concrete steps the work itself breaks down into, added to the board under the goal. Then carry them out with your file tools, marking each step done as you finish it. Once the steps are all done, close the goal. Your files live in the single folder your tools are allowed to use.
`;

// The swap: an OpenAI-compatible provider pointed at OpenRouter instead of OpenAI,
// serving a DeepSeek model. (Earlier version, straight to DeepSeek:
// baseURL "https://api.deepseek.com/v1", key DEEPSEEK_API_KEY, model "deepseek-flash".)
const openrouter = createOpenAI({
  baseURL: "https://openrouter.ai/api/v1",
  apiKey: process.env.OPENROUTER_API_KEY,
});
const MODEL = "deepseek/deepseek-v4.1-flash";

// Seed the board with the one goal and clear any old output.
mkdirSync(WORKSPACE, { recursive: true });
rmSync(join(WORKSPACE, OUTPUT), { force: true });
resetBoard();
const goalId = addGoal(GOAL);
claimTodo(goalId); // the worker picks up the goal: pending -> in_progress
console.log(`Seeded goal ${goalId}: ${GOAL}\nModel: ${MODEL} via OpenRouter\n`);


const filesystem = makeFilesystem();
const worker = new Agent({
  id: "worker",
  name: "Worker",
  instructions: INSTRUCTIONS,
  model: openrouter.chat(MODEL), // the one line that changed (was "openai/gpt-5.4-mini")
  tools: { ...boardTools, ...(await filesystem.listTools()) },
});

await worker.generate("Please work the pending goal on the board.", { maxSteps: 25 });
await filesystem.disconnect();

console.log("\nBoard after the run:");
showBoard();
const output = join(WORKSPACE, OUTPUT);
if (existsSync(output)) {
  console.log(`\n${OUTPUT}:\n` + readFileSync(output, "utf-8"));
}

process.exit(0); // Mastra keeps its model connection pool open, so exit once the work is done
