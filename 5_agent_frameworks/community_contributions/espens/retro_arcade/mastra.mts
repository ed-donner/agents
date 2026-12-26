// Run from the course Mastra folder so its installed SDKs and board tools are reused.
import { createRequire } from "node:module";
import { dirname, resolve } from "node:path";

const fromCourse = createRequire(resolve("package.json"));
const { Agent } = fromCourse("@mastra/core/agent");
const { createOpenAI } = fromCourse("@ai-sdk/openai");
const { boardTools, makeFilesystem } = fromCourse("./tools.ts");
const { claimTodo } = fromCourse("./board.ts");
const { OPENAI_BASE_URL, OPENAI_API_KEY, WORKER_MODEL, BOARD_PATH } = process.env;
const task = Number(process.argv[2]);
if (!task || !BOARD_PATH || !OPENAI_API_KEY || !OPENAI_BASE_URL || !WORKER_MODEL)
  throw new Error("Launch this worker through the arcade orchestrator.");

claimTodo(task);
const filesystem = makeFilesystem(dirname(BOARD_PATH));
try {
  const worker = new Agent({
    id: "arcade-builder",
    name: "Arcade Builder",
    instructions: "Read the board, plan steps, build and verify the requested files. Complete each step and then the goal.",
    model: createOpenAI({ baseURL: OPENAI_BASE_URL, apiKey: OPENAI_API_KEY }).chat(WORKER_MODEL),
    tools: { ...boardTools, ...(await filesystem.listTools()) },
  });
  await worker.generate(`Work only on claimed task #${task} and its steps.`, { maxSteps: 25 });
} finally {
  await filesystem.disconnect();
}
process.exit(0);
