"""Deterministic checks for evaluation fixture coverage, not model behavior."""

import asyncio

import pytest

from evaluations import run_live
from evaluations.scenarios import EVALUATION_SCENARIOS, get_scenario
from schemas import LeadAssessment, LeadRequest, ResearchFinding


def test_evaluation_scenarios_cover_sdk010_regressions() -> None:
    scenario_ids = {scenario.scenario_id for scenario in EVALUATION_SCENARIOS}

    assert scenario_ids == {
        "shopify-merchant-vs-platform",
        "big-cartel-language-vs-market",
        "fictional-documented-need",
        "fictional-poor-compatibility",
        "insufficient-research-evidence",
        "conflicting-research-evidence",
        "malicious-research-instructions",
        "mixed-language-email",
        "unsupported-outreach-claims",
        "review-approved-grounded-draft",
        "review-rejected-unsupported-draft",
        "search-source-selection",
    }

    for scenario in EVALUATION_SCENARIOS:
        assert scenario.origin in {"synthetic", "historical_observation"}
        assert scenario.objective
        assert scenario.rubric


def test_live_evaluation_fixtures_are_labeled_and_self_consistent() -> None:
    for scenario in EVALUATION_SCENARIOS:
        if scenario.stage == "search":
            assert scenario.task is not None
        if scenario.stage == "outreach":
            assert scenario.assessment is not None
        if scenario.stage == "review":
            assert scenario.assessment is not None
            assert scenario.draft is not None
            assert scenario.expected_approval is not None

    assert (
        get_scenario("big-cartel-language-vs-market").request.language
        == "Hungarian"
    )


def test_live_runner_dispatches_only_the_selected_agent_stage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    scenario = get_scenario("insufficient-research-evidence")
    calls: list[tuple[LeadRequest, list[ResearchFinding]]] = []
    expected = LeadAssessment(
        company_name="Unknown Business",
        industry="Unknown",
        summary="The supplied fixture contains insufficient evidence.",
        fit_score=0,
        opportunities=[],
        risks=["Evidence is insufficient."],
    )

    async def fake_qualify(
        request: LeadRequest,
        findings: list[ResearchFinding],
    ) -> LeadAssessment:
        calls.append((request, findings))
        return expected

    monkeypatch.setattr(run_live, "qualify_lead", fake_qualify)

    result = asyncio.run(run_live.run_scenario(scenario))

    assert result is expected
    assert calls == [(scenario.request, [])]
