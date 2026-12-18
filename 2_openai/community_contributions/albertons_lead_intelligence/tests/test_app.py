import asyncio
from contextlib import contextmanager
from typing import Generator

import gradio as gr
import pytest

import app
from lead_manager import PipelineStageError
from schemas import (
    LeadAssessment,
    LeadReport,
    LeadRequest,
    OutreachDraft,
    ResearchFinding,
    ResearchSource,
    ReviewResult,
)


def make_report(approved: bool = True) -> LeadReport:
    request = LeadRequest(
        company_url="https://example.com",
        service_offering="Inventory analytics for growing retailers",
        language="English",
    )
    return LeadReport(
        request=request,
        findings=[
            ResearchFinding(
                query="Example Company inventory products",
                summary="The company lists inventory products.",
                sources=[
                    ResearchSource(
                        title="Product page",
                        url="https://example.com/products",
                        snippet="Inventory products are listed.",
                    )
                ],
            )
        ],
        assessment=LeadAssessment(
            company_name="Example Company",
            industry="Retail technology",
            summary="The service may be relevant; current need is unverified.",
            fit_score=55,
            opportunities=["A possible inventory analytics use case"],
            risks=["Purchase intent is not established"],
        ),
        outreach=OutreachDraft(
            subject="A possible inventory analytics fit",
            body="Would a brief conversation be useful?",
            language="English",
        ),
        review=ReviewResult(
            approved=approved,
            issues=[] if approved else ["A claim needs further evidence"],
        ),
    )


def test_build_app_constructs_dashboard_without_launching_server() -> None:
    dashboard = app.build_app()

    assert isinstance(dashboard, gr.Blocks)
    assert dashboard.fns
    assert dashboard.config["dependencies"][0]["trigger_mode"] == "once"
    components = dashboard.config["components"]
    element_ids = {
        component["props"].get("elem_id")
        for component in components
        if component["props"].get("elem_id")
    }
    assert {
        "dashboard-shell",
        "dashboard-grid",
        "kpi-grid",
        "report-tabs",
        "research-results",
        "review-status-detail",
    }.issubset(element_ids)
    tab_names = [
        component["props"].get("label")
        for component in components
        if component["type"] == "tabitem"
    ]
    assert tab_names == ["Overview", "Research", "Outreach", "Review"]
    props_by_id = {
        component["props"].get("elem_id"): component["props"]
        for component in components
        if component["props"].get("elem_id")
    }
    assert props_by_id["report-status"]["value"] == "No report generated yet."
    assert props_by_id["fit-score-value"]["value"] == "—"
    assert props_by_id["source-count-value"]["value"] == "—"
    assert props_by_id["review-status-value"]["value"] == "—"
    assert props_by_id["research-results"]["value"]["status"] == "No research yet"


def test_dashboard_theme_uses_requested_high_contrast_tokens() -> None:
    theme = app.create_dashboard_theme()

    assert theme.body_background_fill == "#090E19"
    assert theme.block_background_fill == "#111827"
    assert theme.input_background_fill == "#0B1220"
    assert theme.body_text_color == "#F1F5F9"
    assert theme.body_text_color_subdued == "#94A3B8"
    assert theme.border_color_primary == "#243244"
    assert theme.color_accent == "#38BDF8"
    assert theme.block_label_background_fill == "#111827"


def test_build_lead_request_converts_valid_dashboard_values() -> None:
    request = app.build_lead_request(
        "https://example.com",
        "Inventory analytics for growing retailers",
        "German",
        3.0,
    )

    assert str(request.company_url) == "https://example.com/"
    assert request.language == "German"
    assert request.max_searches == 3


@pytest.mark.parametrize("max_searches", [2.5, float("nan"), float("inf"), None])
def test_build_lead_request_rejects_non_integer_search_limit(
    max_searches: float | None,
) -> None:
    with pytest.raises(ValueError, match="whole number"):
        app.build_lead_request(
            "https://example.com",
            "Inventory analytics for growing retailers",
            "English",
            max_searches,
        )


def test_build_lead_request_uses_schema_validation() -> None:
    with pytest.raises(ValueError):
        app.build_lead_request(
            "ftp://example.com",
            "short",
            "English",
            3,
        )


@pytest.mark.parametrize(
    ("approved", "expected_status"),
    [(True, "Approved"), (False, "Rejected")],
)
def test_render_report_preserves_approval_and_presents_report(
    approved: bool,
    expected_status: str,
) -> None:
    rendered = app.render_report_outputs(make_report(approved))

    assert rendered[1] == "Example Company"
    assert rendered[3] == "55 / 100"
    assert rendered[7] == "1"
    assert rendered[8][0]["sources"][0]["url"] == "https://example.com/products"
    assert rendered[12] == expected_status
    assert rendered[13] == (
        "" if approved else "- A claim needs further evidence"
    )
    assert rendered[14] == expected_status


def test_untrusted_report_content_uses_plain_text_and_json_components() -> None:
    untrusted_text = '<script>alert("not executed")</script>'
    report_data = make_report().model_dump(mode="json")
    report_data["findings"][0]["summary"] = untrusted_text
    report_data["assessment"]["summary"] = untrusted_text
    report_data["outreach"]["body"] = untrusted_text

    rendered = app.render_report_outputs(LeadReport.model_validate(report_data))
    dashboard = app.build_app()

    assert rendered[4] == untrusted_text
    assert rendered[8][0]["summary"] == untrusted_text
    assert rendered[10] == untrusted_text
    assert all(
        component["type"] != "html"
        for component in dashboard.config["components"]
    )


def test_generate_report_runs_pipeline_once_under_named_workflow_trace(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    trace_names: list[str] = []
    requests: list[LeadRequest] = []

    @contextmanager
    def fake_trace(name: str) -> Generator[None, None, None]:
        trace_names.append(name)
        yield

    async def fake_generate(request: LeadRequest) -> LeadReport:
        requests.append(request)
        return make_report()

    monkeypatch.setattr(app, "trace", fake_trace)
    monkeypatch.setattr(app, "generate_lead_report", fake_generate)

    result = asyncio.run(
        app.generate_report(
            "https://example.com",
            "Inventory analytics for growing retailers",
            "English",
            3,
        )
    )

    assert trace_names == [app.WORKFLOW_TRACE_NAME]
    assert requests[0].max_searches == 3
    assert result[0].startswith("Report generated")
    assert result[12] == "Approved"


def test_invalid_input_is_rejected_before_pipeline_execution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called = False

    async def unexpected_generate(_: LeadRequest) -> LeadReport:
        nonlocal called
        called = True
        return make_report()

    monkeypatch.setattr(app, "generate_lead_report", unexpected_generate)

    result = asyncio.run(
        app.generate_report(
            "https://example.com",
            "Inventory analytics for growing retailers",
            "English",
            2.5,
        )
    )

    assert called is False
    assert "Invalid request" in result[0]
    assert result[1:8] == ("",) * 7
    assert result[8] == []
    assert result[9:] == ("",) * 6


def test_pipeline_stage_failure_clears_previous_outputs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def failed_generate(_: LeadRequest) -> LeadReport:
        raise PipelineStageError("web research")

    monkeypatch.setattr(app, "generate_lead_report", failed_generate)

    result = asyncio.run(
        app.generate_report(
            "https://example.com",
            "Inventory analytics for growing retailers",
            "English",
            3,
        )
    )

    assert result[0] == "Report generation failed during web research."
    assert result[1:8] == ("",) * 7
    assert result[8] == []
    assert result[9:] == ("",) * 6


def test_unexpected_error_is_safely_reported_without_exposing_details(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def failed_generate(_: LeadRequest) -> LeadReport:
        raise RuntimeError("api-key=private-value")

    monkeypatch.setattr(app, "generate_lead_report", failed_generate)

    result = asyncio.run(
        app.generate_report(
            "https://example.com",
            "Inventory analytics for growing retailers",
            "English",
            3,
        )
    )

    assert result[0] == "Report generation failed. No report was produced."
    assert "private-value" not in str(result)
    assert result[1:8] == ("",) * 7
    assert result[8] == []
    assert result[9:] == ("",) * 6
