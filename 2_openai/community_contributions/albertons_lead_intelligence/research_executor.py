"""Concurrent execution of a planner-generated search plan."""

import asyncio

from lead_agents.search_agent import search_task
from schemas import ResearchFinding, SearchPlan, SearchTask


MAX_CONCURRENT_SEARCHES = 3


async def research_all(plan: SearchPlan) -> list[ResearchFinding]:
    """Execute plan tasks concurrently, preserving plan order.

    If a search fails, its exception is propagated and no partial findings are
    returned. Other searches submitted to ``asyncio.gather`` are not cancelled
    and may continue running. Failed searches are not retried.
    """
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_SEARCHES)

    async def run_with_limit(task: SearchTask) -> ResearchFinding:
        async with semaphore:
            return await search_task(task)

    research_coroutines = [
        run_with_limit(task) for task in plan.tasks
    ]
    return await asyncio.gather(*research_coroutines)
