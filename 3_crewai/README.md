# Welcome to CrewAI week!

## Installing Crew

__Windows users: be sure to have installed the MS Build Tools per initial setup instructions otherwise you’ll get a complex error involving chroma when you install crewai. Here are [instructions](https://chatgpt.com/share/67b0b762-327c-8012-b809-b4ec3b9e7be0). A student also mentioned that [these instructions](https://github.com/bycloudai/InstallVSBuildToolsWindows) might be helpful for people on Windows 11.__

To start, run this command in the project root (agents):

`uv tool list`

To see the tools you have installed in your environment. If you have the crewai tool, then uninstall it with:

`uv tool uninstall crewai`

Now install crewai, and if you use this then you will have EXACTLY the same version as me:

`uv tool install crewai==1.14.4 --python 3.13`

The `--python 3.13` part is there because CrewAI 1.14.4 doesn't work with Python 3.14. uv downloads Python 3.13 if you don't have it.

And then do `uv tool list` to confirm you have CrewAI 1.14.4!

I recommend staying on 1.14.4 for this week. Newer versions of CrewAI create projects with JSON files, and the videos and my projects use YAML. If you do use a newer version, this command creates a project with the YAML layout:

`crewai create crew [project_name] --classic`

If you installed CrewAI without `--python 3.13`, you might hit an error involving 'chroma_server_nofile' (thank you June C.). If this happens, please run this: `uv tool install crewai==1.14.4 --python 3.13 --reinstall`

### If you have an Intel Mac

CrewAI 1.14.4 needs a version of the `lancedb` package that isn't available for Intel Macs. These steps from a student use an older version of it.

1. Create a file called `overrides.txt` with this line in it: `lancedb==0.25.3`

2. In the same directory, run this command:  
`uv tool install crewai==1.14.4 --python 3.13 --overrides overrides.txt --no-build`

3. Add this to the end of `pyproject.toml` in each Crew project, then run `crewai install` in that project:

```toml
[tool.uv]
override-dependencies = ["lancedb==0.25.3"]
required-environments = ["sys_platform == 'darwin' and platform_machine == 'x86_64'"]
```

### Coding Agents

If you'd like to use Coding Agents to help with CrewAI, then here are instructions:  

1. Install node if you don't have it on your system:
https://nodejs.org/en/download

2. Run this command:  
`npx skills add crewaiinc/skills`

## How to work together

See CrewAI docs here: https://docs.crewai.com/en/introduction

My projects are all in this directory:

`agents/3_crewai/reference/`

You should create your versions in:

`agents/3_crewai/coursework`

And copy across prompts from the reference implementation to save time.

## Creating a CrewAI project

From the `3_crewai` directory:

`crewai create crew [project_name]`

Then add this line to every agent in `agents.yaml`:

`llm: openai/gpt-5.4-mini`

CrewAI 1.14.4 uses `gpt-4.1-mini` for any agent without an `llm` line, and OpenAI shuts that model down on January 14, 2027. The models listed in the setup questions are also old. You can pick any of them, because the `llm` line replaces your choice.

Each new project has an `AGENTS.md` from CrewAI with examples that use `gpt-4o` and `gpt-4o-mini`. These shut down on the same day. If you use a Coding Agent, tell it to use `openai/gpt-5.4-mini`.

If `crewai create` made a `.env` file in your new project, delete it. CrewAI only reads the nearest `.env` file. Your other keys are in the one in the project root (agents).

The financial researcher and the stock picker search the web with Serper. They need a free `SERPER_API_KEY` from https://serper.dev in your `.env` file.

## Community Contributions

It would be great to see your PRs in community_contributions! But please trim back the projects - make them concise.

## Docker for the coding crews

Two of the reference crews, `coder` and `engineering_team`, run the code their agents write inside a Docker container, so anything generated stays sandboxed away from your machine. To run those two projects you'll need Docker installed and running first (the other crews don't need it).

Install Docker Desktop here, then start it so the Docker engine is running before you `crewai run`:

https://www.docker.com/products/docker-desktop/

On Linux, use Docker Desktop for Linux from that page, or install Docker Engine directly: https://docs.docker.com/engine/install/

The first run downloads the container image, so give it a minute the first time.