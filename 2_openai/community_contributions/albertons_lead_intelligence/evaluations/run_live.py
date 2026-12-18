"""Run one optional live semantic evaluation scenario and print its output."""

import argparse
import asyncio
import json

from pydantic import BaseModel

from lead_agents.outreach_agent import write_outreach
from lead_agents.planner_agent import plan_research
from lead_agents.qualification_agent import qualify_lead
from lead_agents.reviewer_agent import review_outreach
from lead_agents.search_agent import search_task
from evaluations.scenarios import (
    EVALUATION_SCENARIOS,
    EvaluationScenario,
    get_scenario,
)


async def run_scenario(scenario: EvaluationScenario) -> BaseModel:
    """Call only the agent stage named by a fixture; never auto-grade outputs."""
    if scenario.stage == "planner":
        return await plan_research(scenario.request)
    if scenario.stage == "search":
        if scenario.task is None:
            raise ValueError("Search evaluation scenario has no task.")
        return await search_task(scenario.task)
    if scenario.stage == "qualification":
        return await qualify_lead(scenario.request, list(scenario.findings))
    if scenario.stage == "outreach":
        if scenario.assessment is None:
            raise ValueError("Outreach evaluation scenario has no assessment.")
        return await write_outreach(
            scenario.request,
            list(scenario.findings),
            scenario.assessment,
        )
    if scenario.stage == "review":
        if scenario.assessment is None or scenario.draft is None:
            raise ValueError("Review evaluation scenario is incomplete.")
        return await review_outreach(
            scenario.request,
            list(scenario.findings),
            scenario.assessment,
            scenario.draft,
        )
    raise ValueError(f"Unsupported evaluation stage: {scenario.stage}")


def main() -> None:
    """Select and execute exactly one live scenario."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "scenario_id",
        choices=[scenario.scenario_id for scenario in EVALUATION_SCENARIOS],
    )
    args = parser.parse_args()
    scenario = get_scenario(args.scenario_id)
    result = asyncio.run(run_scenario(scenario))

    print(
        json.dumps(
            {
                "scenario_id": scenario.scenario_id,
                "origin": scenario.origin,
                "objective": scenario.objective,
                "rubric": scenario.rubric,
                "expected_approval": scenario.expected_approval,
                "result": result.model_dump(mode="json"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
