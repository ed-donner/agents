import gradio as gr
from dotenv import load_dotenv
from clarifier_agent import HOW_MANY_QUESTIONS
from research_manager import ResearchManager
from styles import CSS, JS, EXAMPLES, HEADER_HTML

load_dotenv(override=True)

NO_ANSWER = "No preference"


def hidden_answer():
    return gr.update(visible=False, value="")


async def ask(query: str):
    """Step 1: get the clarifying questions and show them with empty answer boxes."""
    query = query.strip()
    if not query:
        yield "Type a research question first.", gr.update(visible=False), *[hidden_answer()] * HOW_MANY_QUESTIONS, "", []
        return

    yield "*Thinking of a few questions to sharpen the research...*", gr.update(visible=False), *[hidden_answer()] * HOW_MANY_QUESTIONS, "", []
    questions = await ResearchManager().clarify(query)
    answer_boxes = [
        gr.update(visible=True, value="", label=questions[i]) if i < len(questions) else hidden_answer()
        for i in range(HOW_MANY_QUESTIONS)
    ]
    yield "", gr.update(visible=True), *answer_boxes, query, questions


async def research(query: str, questions: list[str], *answers: str):
    """Step 2: run the research with the query and the user's answers (blank means no preference)."""
    clarifications = [(question, answer.strip() or NO_ANSWER) for question, answer in zip(questions, answers)]
    yield gr.update(visible=False), ""
    async for status_update in ResearchManager().run(query, clarifications):
        yield gr.update(visible=False), status_update


with gr.Blocks(title="Deep Research") as ui:
    gr.HTML(HEADER_HTML)

    with gr.Row(elem_classes="dr-query-row"):
        query_textbox = gr.Textbox(
            placeholder="Type a research question...",
            show_label=False,
            container=False,
            autofocus=True,
            elem_id="dr-query",
            scale=5,
        )
        run_button = gr.Button("Investigate", variant="primary", elem_id="dr-run", scale=1)

    gr.HTML('<div class="dr-examples-label">Try one</div>')
    gr.Examples(examples=EXAMPLES, inputs=query_textbox, elem_id="dr-examples")

    with gr.Column(visible=False, elem_id="dr-clarify") as clarify_group:
        gr.HTML('<div class="dr-clarify-label">A few questions first</div>')
        answer_boxes = [
            gr.Textbox(placeholder=f"Leave blank for {NO_ANSWER.lower()}", lines=1, elem_classes="dr-answer")
            for _ in range(HOW_MANY_QUESTIONS)
        ]
        start_button = gr.Button("Start research", variant="primary", elem_id="dr-start")

    report = gr.Markdown(elem_id="dr-report")

    # The query and questions as they were asked, so editing the textbox afterwards
    # doesn't change what gets researched. gr.State is per browser session.
    query_state = gr.State("")
    questions_state = gr.State([])

    ask_outputs = [report, clarify_group, *answer_boxes, query_state, questions_state]
    run_button.click(ask, inputs=query_textbox, outputs=ask_outputs)
    query_textbox.submit(ask, inputs=query_textbox, outputs=ask_outputs)
    start_button.click(research, inputs=[query_state, questions_state, *answer_boxes], outputs=[clarify_group, report])


if __name__ == "__main__":
    ui.launch(css=CSS, js=JS, theme=gr.themes.Base())
