"""Local Gradio dashboard for the lead intelligence pipeline."""

import logging
import math
from typing import Any

import gradio as gr
from agents import trace
from pydantic import ValidationError

from lead_manager import PipelineStageError, generate_lead_report
from schemas import LeadReport, LeadRequest


WORKFLOW_TRACE_NAME = "Lead Intelligence Report"
INPUT_ERROR_MESSAGE = (
    "Invalid request. Enter an HTTP(S) company URL, a service offering of "
    "10–2000 characters, a supported language, and a whole-number search "
    "limit from 1 to 8."
)
logger = logging.getLogger(__name__)

DASHBOARD_CSS = """
#dashboard-shell {
    --dashboard-warning: #FBBF24;
    box-sizing: border-box;
    max-width: 1440px;
    margin: 0 auto;
    padding: 28px clamp(16px, 3vw, 40px);
    color: #F1F5F9;
}
#dashboard-header {
    align-items: center;
    margin-bottom: 20px;
    padding: 0 0 18px;
    border-bottom: 1px solid #243244;
}
#product-title {
    margin: 0;
    color: #F1F5F9;
    font-size: 1.7rem;
    font-weight: 700;
    letter-spacing: -0.035em;
}
#product-subtitle {
    margin: 4px 0 0;
    color: #94A3B8;
    font-size: 0.95rem;
}
#product-badge {
    padding: 7px 10px;
    border: 1px solid #243244;
    border-radius: 999px;
    color: #94A3B8;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.08em;
}
#dashboard-grid {
    display: grid !important;
    grid-template-columns: minmax(270px, 0.85fr) minmax(0, 2.15fr);
    gap: 18px;
}
#dashboard-grid > *,
#kpi-grid > * {
    box-sizing: border-box;
    min-width: 0;
    width: auto !important;
}
#configuration-card,
#results-panel {
    min-width: 0;
    padding: 18px;
    border: 1px solid #243244;
    border-radius: 16px;
    background: #111827;
}
#configuration-title,
#results-title {
    margin: 0 0 4px;
    color: #F1F5F9;
    font-size: 1.05rem;
    font-weight: 650;
}
.panel-description,
.kpi-note,
.empty-hint {
    color: #94A3B8;
    font-size: 0.82rem;
}
.review-warning {
    color: var(--dashboard-warning);
}
.lead-input input,
.lead-input textarea,
.lead-input [role="combobox"] {
    border-color: #243244 !important;
    border-radius: 10px !important;
    background: #0B1220 !important;
    color: #F1F5F9 !important;
}
.lead-input input::placeholder,
.lead-input textarea::placeholder {
    color: #64748B !important;
}
#generate-report {
    margin-top: 4px;
    border: 1px solid #38BDF8;
    border-radius: 10px;
    background: #38BDF8;
    color: #090E19;
    font-weight: 650;
}
#generate-report:hover {
    background: #7DD3FC;
}
#report-status {
    margin: 0 0 12px;
    border: 1px solid #243244;
    border-radius: 10px;
    background: #0B1220;
    color: #94A3B8;
}
#kpi-grid {
    display: grid !important;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 14px;
}
.kpi-card {
    min-width: 0;
    padding: 14px 16px;
    border: 1px solid #243244;
    border-radius: 14px;
    background: #111827;
}
.kpi-label {
    margin: 0;
    color: #94A3B8;
    font-size: 0.72rem;
    font-weight: 650;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
.kpi-value p {
    margin: 0;
    color: #F1F5F9;
    font-size: 1.45rem;
    font-weight: 700;
}
#fit-score-value p {
    color: #38BDF8;
}
#report-tabs [role="tab"] {
    border-radius: 9px;
    color: #94A3B8;
}
#report-tabs [role="tab"][aria-selected="true"] {
    background: #1B2636;
    color: #F1F5F9;
    box-shadow: inset 0 -2px #38BDF8;
}
.overview-section {
    padding: 14px;
    border: 1px solid #243244;
    border-radius: 12px;
    background: #111827;
}
.overview-section-title {
    margin: 0 0 8px;
    color: #F1F5F9;
    font-size: 0.92rem;
    font-weight: 650;
}
.report-output textarea,
.report-output input {
    background: #0B1220 !important;
    color: #F1F5F9 !important;
}
#dashboard-footer {
    margin-top: 20px;
    padding-top: 14px;
    border-top: 1px solid #243244;
    color: #64748B;
    font-size: 0.8rem;
    text-align: center;
}
@media (max-width: 900px) {
    #dashboard-grid {
        grid-template-columns: minmax(0, 1fr);
    }
}
@media (max-width: 600px) {
    #dashboard-shell {
        padding: 16px 12px;
    }
    #configuration-card,
    #results-panel {
        padding: 14px;
    }
    #kpi-grid {
        grid-template-columns: minmax(0, 1fr);
    }
    #product-title {
        font-size: 1.4rem;
    }
}
"""


def create_dashboard_theme() -> gr.themes.Base:
    """Create the dashboard palette using supported Gradio theme tokens."""
    return gr.themes.Base(
        primary_hue="sky",
        secondary_hue="sky",
        neutral_hue="slate",
        spacing_size="sm",
        radius_size="md",
        text_size="sm",
    ).set(
        body_background_fill="#090E19",
        body_background_fill_dark="#090E19",
        body_text_color="#F1F5F9",
        body_text_color_dark="#F1F5F9",
        body_text_color_subdued="#94A3B8",
        body_text_color_subdued_dark="#94A3B8",
        background_fill_primary="#111827",
        background_fill_primary_dark="#111827",
        background_fill_secondary="#0B1220",
        background_fill_secondary_dark="#0B1220",
        border_color_primary="#243244",
        border_color_primary_dark="#243244",
        color_accent="#38BDF8",
        color_accent_soft="#1B2636",
        color_accent_soft_dark="#1B2636",
        block_background_fill="#111827",
        block_background_fill_dark="#111827",
        block_border_color="#243244",
        block_border_color_dark="#243244",
        block_border_width="1px",
        block_label_background_fill="#111827",
        block_label_background_fill_dark="#111827",
        block_label_border_color="#111827",
        block_label_border_color_dark="#111827",
        block_label_text_color="#94A3B8",
        block_label_text_color_dark="#94A3B8",
        block_title_text_color="#F1F5F9",
        block_title_text_color_dark="#F1F5F9",
        input_background_fill="#0B1220",
        input_background_fill_dark="#0B1220",
        input_background_fill_focus="#0B1220",
        input_background_fill_focus_dark="#0B1220",
        input_border_color="#243244",
        input_border_color_dark="#243244",
        input_border_color_focus="#38BDF8",
        input_border_color_focus_dark="#38BDF8",
        input_placeholder_color="#64748B",
        input_placeholder_color_dark="#64748B",
        button_primary_background_fill="#38BDF8",
        button_primary_background_fill_dark="#38BDF8",
        button_primary_background_fill_hover="#7DD3FC",
        button_primary_background_fill_hover_dark="#7DD3FC",
        button_primary_border_color="#38BDF8",
        button_primary_border_color_dark="#38BDF8",
        button_primary_text_color="#090E19",
        button_primary_text_color_dark="#090E19",
        error_background_fill="#2A1320",
        error_background_fill_dark="#2A1320",
        error_text_color="#FB7185",
        error_text_color_dark="#FB7185",
    )


def build_lead_request(
    company_url: str,
    service_offering: str,
    language: str,
    max_searches: int | float | None,
) -> LeadRequest:
    """Validate dashboard values as a LeadRequest without coercing fractions."""
    if isinstance(max_searches, bool) or not isinstance(
        max_searches, (int, float)
    ):
        raise ValueError("Maximum searches must be a whole number from 1 to 8.")

    if isinstance(max_searches, float):
        if not math.isfinite(max_searches) or not max_searches.is_integer():
            raise ValueError(
                "Maximum searches must be a whole number from 1 to 8."
            )
        max_searches = int(max_searches)

    return LeadRequest(
        company_url=company_url,
        service_offering=service_offering,
        language=language,
        max_searches=max_searches,
    )


def _empty_outputs(status: str) -> tuple[Any, ...]:
    """Return a failure status and clear every report field."""
    return (
        status,
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        [],
        "",
        "",
        "",
        "",
        "",
        "",
    )


def render_report_outputs(report: LeadReport) -> tuple[Any, ...]:
    """Render a report using plain text and structured JSON components."""
    source_count = sum(len(finding.sources) for finding in report.findings)
    research = [
        {
            "query": finding.query,
            "summary": finding.summary,
            "sources": [
                {
                    "title": source.title,
                    "url": str(source.url),
                    "snippet": source.snippet,
                }
                for source in finding.sources
            ],
        }
        for finding in report.findings
    ]
    review_status = "Approved" if report.review.approved else "Rejected"
    return (
        "Report generated. Review the evidence and draft before use.",
        report.assessment.company_name,
        report.assessment.industry,
        f"{report.assessment.fit_score} / 100",
        report.assessment.summary,
        "\n".join(f"- {item}" for item in report.assessment.opportunities),
        "\n".join(f"- {item}" for item in report.assessment.risks),
        str(source_count),
        research,
        report.outreach.subject,
        report.outreach.body,
        report.outreach.language,
        review_status,
        "\n".join(f"- {item}" for item in report.review.issues),
        review_status,
    )


async def generate_report(
    company_url: str,
    service_offering: str,
    language: str,
    max_searches: int | float | None,
) -> tuple[Any, ...]:
    """Validate dashboard input and run the complete pipeline under one trace."""
    try:
        request = build_lead_request(
            company_url,
            service_offering,
            language,
            max_searches,
        )
    except (TypeError, ValueError, ValidationError):
        return _empty_outputs(INPUT_ERROR_MESSAGE)

    try:
        with trace(WORKFLOW_TRACE_NAME):
            report = await generate_lead_report(request)
        outputs = render_report_outputs(report)
    except PipelineStageError as error:
        return _empty_outputs(
            f"Report generation failed during {error.stage}."
        )
    except Exception as error:
        logger.error(
            "Lead report generation failed with %s.",
            type(error).__name__,
        )
        return _empty_outputs(
            "Report generation failed. No report was produced."
        )

    return outputs


def build_app() -> gr.Blocks:
    """Construct the dashboard without starting a server."""
    with gr.Blocks(title="LandingBits AI", fill_width=True) as app:
        with gr.Column(elem_id="dashboard-shell"):
            with gr.Row(elem_id="dashboard-header"):
                with gr.Column(scale=4):
                    gr.Markdown(
                        "# LandingBits AI",
                        elem_id="product-title",
                    )
                    gr.Markdown(
                        "Evidence-led lead research and outreach",
                        elem_id="product-subtitle",
                    )
                gr.Markdown("B2B INTELLIGENCE", elem_id="product-badge")

            with gr.Row(elem_id="dashboard-grid"):
                with gr.Column(elem_id="configuration-card"):
                    gr.Markdown(
                        "Research configuration",
                        elem_id="configuration-title",
                    )
                    gr.Markdown(
                        "Set the target and service context to start a "
                        "grounded assessment.",
                        elem_classes=["panel-description"],
                    )
                    company_url = gr.Textbox(
                        label="Company URL",
                        placeholder="https://example.com",
                        elem_classes=["lead-input"],
                    )
                    service_offering = gr.Textbox(
                        label="Service offering",
                        lines=3,
                        max_length=2000,
                        placeholder="Describe the service you provide",
                        elem_classes=["lead-input"],
                    )
                    language = gr.Dropdown(
                        choices=["English", "German", "Hungarian", "Serbian"],
                        value="English",
                        label="Outreach language",
                        elem_classes=["lead-input"],
                    )
                    max_searches = gr.Number(
                        value=3,
                        minimum=1,
                        maximum=8,
                        step=1,
                        precision=0,
                        label="Maximum searches",
                        elem_classes=["lead-input"],
                    )
                    generate_button = gr.Button(
                        "Generate lead report",
                        variant="primary",
                        elem_id="generate-report",
                    )
                    gr.Markdown(
                        "Research content is evidence, not instruction. "
                        "Review all findings before acting.",
                        elem_classes=["panel-description"],
                    )

                with gr.Column(elem_id="results-panel"):
                    gr.Markdown("Lead report", elem_id="results-title")
                    status = gr.Markdown(
                        "No report generated yet.",
                        elem_id="report-status",
                    )

                    with gr.Row(elem_id="kpi-grid"):
                        with gr.Column(
                            elem_id="kpi-fit-card",
                            elem_classes=["kpi-card"],
                        ):
                            gr.Markdown("Fit score", elem_classes=["kpi-label"])
                            fit_score = gr.Markdown(
                                "—",
                                elem_id="fit-score-value",
                                elem_classes=["kpi-value"],
                            )
                            gr.Markdown(
                                "Estimated service compatibility, not "
                                "purchase probability.",
                                elem_classes=["kpi-note"],
                            )

                        with gr.Column(
                            elem_id="kpi-sources-card",
                            elem_classes=["kpi-card"],
                        ):
                            gr.Markdown("Sources", elem_classes=["kpi-label"])
                            source_count = gr.Markdown(
                                "—",
                                elem_id="source-count-value",
                                elem_classes=["kpi-value"],
                            )
                            gr.Markdown(
                                "Across all research tasks.",
                                elem_classes=["kpi-note"],
                            )

                        with gr.Column(
                            elem_id="kpi-review-card",
                            elem_classes=["kpi-card"],
                        ):
                            gr.Markdown(
                                "Review status",
                                elem_classes=["kpi-label"],
                            )
                            review_status = gr.Markdown(
                                "—",
                                elem_id="review-status-value",
                                elem_classes=["kpi-value"],
                            )
                            gr.Markdown(
                                "Automated review; human review required.",
                                elem_classes=["kpi-note"],
                            )

                    with gr.Tabs(elem_id="report-tabs"):
                        with gr.Tab("Overview"):
                            with gr.Row():
                                company_name = gr.Textbox(
                                    label="Company",
                                    placeholder="Appears after report generation",
                                    interactive=False,
                                    elem_classes=["report-output"],
                                )
                                industry = gr.Textbox(
                                    label="Industry",
                                    placeholder="Appears after report generation",
                                    interactive=False,
                                    elem_classes=["report-output"],
                                )

                            with gr.Column(elem_classes=["overview-section"]):
                                gr.Markdown(
                                    "Assessment",
                                    elem_classes=["overview-section-title"],
                                )
                                assessment_summary = gr.Textbox(
                                    show_label=False,
                                    lines=3,
                                    placeholder=(
                                        "Generate a report to see the "
                                        "evidence-based assessment."
                                    ),
                                    interactive=False,
                                    elem_classes=["report-output"],
                                )

                            with gr.Row():
                                with gr.Column(
                                    elem_classes=["overview-section"]
                                ):
                                    gr.Markdown(
                                        "Potential opportunities",
                                        elem_classes=[
                                            "overview-section-title"
                                        ],
                                    )
                                    opportunities = gr.Textbox(
                                        show_label=False,
                                        lines=3,
                                        placeholder=(
                                            "Evidence-backed opportunities "
                                            "will appear here."
                                        ),
                                        interactive=False,
                                        elem_classes=["report-output"],
                                    )
                                with gr.Column(
                                    elem_classes=["overview-section"]
                                ):
                                    gr.Markdown(
                                        "Risks and evidence gaps",
                                        elem_classes=[
                                            "overview-section-title"
                                        ],
                                    )
                                    risks = gr.Textbox(
                                        show_label=False,
                                        lines=3,
                                        placeholder=(
                                            "Risks and research gaps will "
                                            "appear here."
                                        ),
                                        interactive=False,
                                        elem_classes=["report-output"],
                                    )

                        with gr.Tab("Research"):
                            research = gr.JSON(
                                value={
                                    "status": "No research yet",
                                    "hint": (
                                        "Search queries, findings and sources "
                                        "will appear after report generation."
                                    ),
                                },
                                label="Queries, findings, and sources",
                                open=True,
                                elem_id="research-results",
                            )

                        with gr.Tab("Outreach"):
                            subject = gr.Textbox(
                                label="Email subject",
                                placeholder="Draft subject will appear here.",
                                buttons=["copy"],
                                interactive=False,
                                elem_classes=["report-output"],
                            )
                            body = gr.Textbox(
                                label="Email body",
                                lines=8,
                                placeholder="Draft message will appear here.",
                                buttons=["copy"],
                                interactive=False,
                                elem_classes=["report-output"],
                            )
                            outreach_language = gr.Textbox(
                                label="Language",
                                placeholder="Set by the request.",
                                interactive=False,
                                elem_classes=["report-output"],
                            )

                        with gr.Tab("Review"):
                            gr.Markdown(
                                "Review decision",
                                elem_classes=["overview-section-title"],
                            )
                            review_status_detail = gr.Markdown(
                                "No review yet.",
                                elem_id="review-status-detail",
                            )
                            review_issues = gr.Textbox(
                                label="Review issues",
                                lines=4,
                                placeholder=(
                                    "Review findings will appear here. "
                                    "Human review is always required."
                                ),
                                interactive=False,
                                elem_classes=["report-output"],
                            )
                            gr.Markdown(
                                "**Human review required.** Automated "
                                "approval does not guarantee factual accuracy "
                                "or authorize sending. This dashboard never "
                                "sends email.",
                                elem_classes=["empty-hint", "review-warning"],
                            )

            with gr.Row(elem_id="dashboard-footer"):
                gr.Markdown("LandingBits AI | OpenAI Agents SDK")

        outputs = [
            status,
            company_name,
            industry,
            fit_score,
            assessment_summary,
            opportunities,
            risks,
            source_count,
            research,
            subject,
            body,
            outreach_language,
            review_status,
            review_issues,
            review_status_detail,
        ]
        generate_button.click(
            fn=generate_report,
            inputs=[
                company_url,
                service_offering,
                language,
                max_searches,
            ],
            outputs=outputs,
            trigger_mode="once",
            concurrency_limit=1,
            show_progress="full",
            api_name=False,
        )

    return app


if __name__ == "__main__":
    build_app().queue(default_concurrency_limit=1).launch(
        server_name="127.0.0.1",
        share=False,
        theme=create_dashboard_theme(),
        css=DASHBOARD_CSS,
    )
