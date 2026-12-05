EXERCISE WEEK 3: You'll find the repo at [https://github.com/auroraa-lola/engineering_team](https://github.com/auroraa-lola/engineering_team)

```diff
+ EXTEND 3_crewai engineering_team
1. shift to a hierarchical process with the engineering lead as LLM manager
2. add quality inspection and feedback roles for iterative improvement
3. integrate human feedback without wiping the sandbox look into something like a human feedback
4. add a Gradio interface for requirements and feedback
5. Consider Crew AI flows to orchestrate parallel crews 
- 5. Considered but not included: one option would run parallel crews across requirement sets, building two design versions side by side so QA can select the stronger one. This approach reflects a broader CrewAI Flows feature and involves higher costs. 
6. add usage tab for token and cost tracking
```

# Sample Model Cost: integrate human feedback

| Round | Crew   | Agent               | Model        | Prompt (cached)   | Completion | Requests | Cost    |
|-------|--------|:-------------------:|--------------|-------------------|------------|----------|---------|
|     9 | Build  | `Backend Engineer`  | gpt-5.4-mini | 92,228 (61,056)   |      4,005 |        9 | $0.1152 |
|     9 | Build  | `Frontend Engineer` | gpt-5.4-mini | 198,751 (164,224) |     17,650 |       16 | $0.3292 |
|     9 | Build  | `Test Engineer`     | gpt-5.4-mini | 27,906 (18,688)   |        481 |        4 | $0.0244 |
|     9 | Build  | `Engineering Lead`  | gpt-5.5      | 292,055 (209,792) |     19,609 |       14 | $3.9835 |
|     9 | QA     | `QA Engineer`       | gpt-5.4-mini | 76,502 (32,384)   |        507 |        5 | $0.0813 |

# Engineering Team (CrewAI)

A multi-agent engineering team built with [crewAI](https://crewai.com). It turns plain-language
requirements into a working Python backend, a Gradio app and unit tests. An engineering lead designs
and manages the work, engineers build it, QA inspects it, and you give the final feedback.

![Engineering Team control UI in dark mode](ui_dark.png)

## Features

**Agents and process**

- **Hierarchical build:** the engineering lead manages the build crew as a `manager_agent` and
delegates to the backend, frontend and test engineers.
- **One lead persona, two agents:** `engineering_lead` writes the design with the Context7 MCP (for
current Gradio 6 APIs). `engineering_manager` shares its role and backstory through YAML anchors
and runs the build with no tools, as CrewAI requires.
- **QA engineer:** `qa_engineer` reads and runs the code (but never edits it) and returns a structured
`QAReport` with issues rated blocker, major or minor.
- **Automatic fix loop:** a round fails if QA finds a blocker or major issue or the tests fail. Its
findings then go back to the build crew, up to a limit you set.
- **No-change guard:** a build round that changes no files fails and retries, so a manager that
answers without delegating can't slip through.

**Human feedback**

- **Feedback keeps the sandbox:** your feedback starts a new round on the same project. The code, the
design and the history are kept, and nothing is wiped.
- **Requests become requirements:** every change you ask for is added to the requirements for all
later rounds, so QA and the fix loop never undo it.
- **Optional redesign:** tick a box to let the engineering lead revise the design as well.

**Orchestration (CrewAI Flows)**

- `EngineeringFlow` runs design (skipped once a design exists), then build, then QA and the checks,
then a pass/fail router.
- **Parallel QA and checks:** the QA crew and the Docker test run (unit tests and `_validate.py`) run
at the same time and are joined with `and_`.
- **Saved state:** `@persist` keeps each project's state (design, rounds, feedback, usage) in SQLite,
so you can come back to a project later.
- **Isolated sandboxes:** each project gets its own sandbox at `sandbox/<name>/`, and generated code
runs in throwaway Docker containers. Several projects can run at once.

**Gradio control UI**

- Requirements input with an optional project name. Folder names are readable, for example
`sandbox/account_management/`.
- **Live round and step indicator:** Design → Build → QA & checks → Your review.
- **Progress log**, plus tabs for Changes (a coloured diff of each round), Design, QA report, Checks,
Usage and Files.
- **Launch / Stop** the generated app from the UI. It runs on the next free port from 7861.
- **Send feedback, Approve, and Cancel run.** Each run has its own process, so Cancel stops it straight
away.
- **Theme:** palette `#ecad0a` / `#209dd7` / `#753991`, in light and dark mode (switch with
Settings ⚙ or `?__theme=light|dark`).

**Cost visibility**

- Token usage for each crew, round and project, per agent and model, in the progress log and the
Usage tab.
- **Optional dollar estimates:** add prices (USD per 1M tokens) to `config/prices.yaml`.

## Requirements

- Python >=3.10 <3.14 and [uv](https://docs.astral.sh/uv/)
- Docker running (the generated code is tested in containers)
- An `OPENAI_API_KEY` in `.env` (loaded automatically)

## Usage

Run everything from the project root:

```bash
uv run ui                                         # Gradio control UI (http://127.0.0.1:7860)
crewai run                                        # new project from the sample requirements in main.py
uv run feedback <project_id> "<feedback>"         # another round on a project, sandbox kept
uv run feedback <project_id> "<feedback>" --redesign   # ...and let the lead revise the design
uv run rename_project <project_id> "<new name>"   # give a project's sandbox folder a readable name
```

Optional tracing to your CrewAI account: run `crewai login` once, then `crewai traces enable`.

## How a round works

1. **Design crew** (sequential): `engineering_lead` writes `design.md`. This runs only for a new

   project or when you ask for a redesign.
2. **Build crew** (hierarchical): `engineering_manager` delegates to `backend_engineer`,

   `frontend_engineer` (which also has Context7) and `test_engineer`. The flow records a diff of what
      changed.
3. **QA crew and checks, in parallel.**
4. **Router:** if there are no blocker or major issues, the tests pass and files changed, the project

   waits for your review. Otherwise the QA findings become the next round's feedback.

## Project layout

```
src/engineering_team/
  crew.py          DesignCrew, BuildCrew (hierarchical), QACrew and the QAReport model
  flow.py          EngineeringFlow, run_project (fix loop), rename_project
  ui.py            Gradio control UI
  usage.py         token and cost tracking
  changes.py       per-round snapshots and diffs
  patch.py         fix for CrewAI 1.14.4 MCP tool names with hyphens (Context7)
  main.py          command-line entry points
  tools/sandbox_tools.py   per-project sandbox, tools and Docker runner
  config/          agents.yaml, design_tasks.yaml, build_tasks.yaml, qa_tasks.yaml, prices.yaml
sandbox/account_management/   example output: a trading-account backend, Gradio app and tests
```

Models are set per agent with the `llm:` lines in `config/agents.yaml`. The design and the build
manager use gpt-5.5, and the engineers and QA use gpt-5.4-mini.
