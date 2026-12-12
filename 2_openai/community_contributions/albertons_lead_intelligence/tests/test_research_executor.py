import asyncio

import pytest

from research_executor import MAX_CONCURRENT_SEARCHES, research_all
from schemas import ResearchFinding, SearchPlan, SearchTask


def make_plan(count: int) -> SearchPlan:
    return SearchPlan(
        tasks=[
            SearchTask(
                query=f"Research query {index}",
                purpose=f"Find evidence for topic {index}",
            )
            for index in range(count)
        ]
    )


def make_finding(query: str) -> ResearchFinding:
    return ResearchFinding(
        query=query,
        summary="Verified evidence: synthetic test result.",
        sources=[],
    )


def test_research_all_runs_concurrently_with_a_limit_and_preserves_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plan = make_plan(8)
    active_runs = 0
    maximum_active_runs = 0

    async def fake_search_task(task: SearchTask) -> ResearchFinding:
        nonlocal active_runs, maximum_active_runs
        active_runs += 1
        maximum_active_runs = max(maximum_active_runs, active_runs)
        await asyncio.sleep((8 - int(task.query.rsplit(" ", 1)[1])) * 0.001)
        active_runs -= 1
        return make_finding(task.query)

    monkeypatch.setattr("research_executor.search_task", fake_search_task)

    findings = asyncio.run(research_all(plan))

    assert maximum_active_runs == MAX_CONCURRENT_SEARCHES
    assert [finding.query for finding in findings] == [
        task.query for task in plan.tasks
    ]


def test_research_all_propagates_search_failures_without_replacements(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plan = make_plan(3)

    async def fake_search_task(task: SearchTask) -> ResearchFinding:
        if task.query == "Research query 1":
            raise RuntimeError("simulated research failure")
        return make_finding(task.query)

    monkeypatch.setattr("research_executor.search_task", fake_search_task)

    with pytest.raises(RuntimeError, match="simulated research failure"):
        asyncio.run(research_all(plan))
