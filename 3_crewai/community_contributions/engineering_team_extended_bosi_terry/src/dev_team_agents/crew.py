import os

from crewai import Agent, Crew, LLM, Process, Task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai.project import CrewBase, agent, crew, task

from .llm import make_llm, models_for_run
from .tools.sandbox_tools import edit_file, list_files, read_file, sandbox_tools, write_file

CONTEXT7 = ["https://mcp.context7.com/mcp"]
FILE_TOOLS = [list_files, read_file, write_file, edit_file]
READ_TOOLS = [list_files, read_file]


def approvals_on() -> bool:
    """The PRD and mockups pause for your approval unless APPROVALS=off (for unattended runs)."""
    return os.getenv("APPROVALS", "on").lower() not in {"off", "0", "false", "no"}


@CrewBase
class DevTeam:
    """Plans, designs, builds and tests an app from the user's requirements."""

    agents: list[BaseAgent]
    tasks: list[Task]

    def llm_for(self, agent_name: str) -> LLM:
        """The agent's model for this run: its agents.yaml default, unless MODEL or MODELS overrides it."""
        if not hasattr(self, "_models"):
            self._models = models_for_run()
        return make_llm(self._models[agent_name])

    def _agent(self, name: str, tools=None, mcps=None, max_iter: int = 25) -> Agent:
        return Agent(
            config=self.agents_config[name],
            llm=self.llm_for(name),
            tools=tools or [],
            mcps=mcps or [],
            max_iter=max_iter,
            verbose=True,
        )

    @agent
    def product_manager(self) -> Agent:
        return self._agent("product_manager")

    @agent
    def ui_ux_designer(self) -> Agent:
        return self._agent("ui_ux_designer", tools=FILE_TOOLS, max_iter=40)

    @agent
    def tech_lead(self) -> Agent:
        return self._agent("tech_lead", tools=READ_TOOLS, mcps=CONTEXT7, max_iter=30)

    @agent
    def backend_engineer(self) -> Agent:
        return self._agent("backend_engineer", tools=sandbox_tools, mcps=CONTEXT7, max_iter=80)

    @agent
    def frontend_engineer(self) -> Agent:
        return self._agent("frontend_engineer", tools=sandbox_tools, mcps=CONTEXT7, max_iter=80)

    @agent
    def test_engineer(self) -> Agent:
        return self._agent("test_engineer", tools=sandbox_tools, max_iter=60)

    @task
    def prd_task(self) -> Task:
        return Task(config=self.tasks_config["prd_task"], human_input=approvals_on())

    @task
    def mockup_task(self) -> Task:
        return Task(config=self.tasks_config["mockup_task"], human_input=approvals_on())

    @task
    def tech_design_task(self) -> Task:
        return Task(config=self.tasks_config["tech_design_task"])

    @task
    def backend_task(self) -> Task:
        return Task(config=self.tasks_config["backend_task"])

    @task
    def frontend_task(self) -> Task:
        return Task(config=self.tasks_config["frontend_task"])

    @task
    def test_task(self) -> Task:
        return Task(config=self.tasks_config["test_task"])

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
            tracing=True,
        )
