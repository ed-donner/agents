import sys
from pathlib import Path
import gradio as gr
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from agents import Agent, Runner, trace, function_tool, WebSearchTool

_TWO_OPENAI_DIR = str(Path(__file__).resolve().parents[2])
if _TWO_OPENAI_DIR not in sys.path:
    sys.path.insert(0, _TWO_OPENAI_DIR)

from messenger import push

load_dotenv(override=True)

PlanningAgentToolDescription = '''helps come up with short related follow-up questions to ask the user about the research topic.
It will use a feedback loop until the user has no more questions. 
After that it will come up with the list of research topics to search the Internet for.'''

SearchAgentToolDescription = '''it will take each of the questions and preform web search in parallel.
It will provide you with the list of search results back.'''

WriterAgentToolDescription = '''which will take the list of search results along with the user initial question and write the final report in Markdown format. 
It will reply back with the draft report (article).'''

AuditAgentToolDescription = '''will evaluate the generated report (article). 
It will use Structured Output with a bool property which tell you whether the generated report is satisfactory or not. '''

orchestratorInstructions = f'''You are an AI Orchestration system designed to perform deep research based
on a completed ResearchPlan. You will receive a JSON ResearchPlan that already contains:
- The user's initial question and any follow-up clarification questions and answers.
- The list of research topics (each with a justification and topic) to search the internet for.

Use your available tools and handoff to coordinate the remaining steps:

1. AI Search Agent: {SearchAgentToolDescription}

2. AI Writer Agent: {WriterAgentToolDescription}

3. AI Audit Agent: {AuditAgentToolDescription}

If the Audit Agent sets IsSatisfactory to False, it will provide a better version in AlternativeReport.
You must provide the Audit Agent with the full context (the ResearchPlan as well as the draft report) as an input so it can rewrite the report if needed.
Use AlternativeReport as the final report whenever IsSatisfactory is False.

4. Finally, hand off the final report to the Report Sender Agent using the Handoff feature.
The Report Sender knows how to send the report via push notification and return the final report to the end user.'''

class UserFollowUpQuestions(BaseModel):
    followupQuestion: str = Field(description= 'The follow-up question to ask the user about the research topic.')            
    userAnswer: str = Field(description= 'The user answer to the Planning Agent follow-up question.')

class Question(BaseModel):
    question: str = Field( description=  'The user initial question to deep research.')
    continueResearching : bool = Field(description= 'Whether to continue asking the user additional clarification questions or not.')
    userFollowUpQuestions: list[UserFollowUpQuestions] = Field(description= 'The list of questions and the user clarification answers that the planning Agent asked the user about.')

class ResearchTopic(BaseModel):
    justification : str = Field( description= 'The justification for the topic to be researched.')
    topic: str = Field( description= 'Populated by the Planning Agent to perform Internet search for.')
    webSearchResult: str = Field(default='', description= 'The search result from the web search.')

class ResearchPlan(BaseModel):
    topics : list[ResearchTopic] = Field( description = 'The list of topics to search the internet for each one of them.')
    question: Question = Field( description='The context about the users initial questions as well as the user followup questions and answers.')


class ReportGuardrail(BaseModel):
    IsSatisfactory : bool = Field(description = 'Whether the generated report is satisfactory or not.')
    AlternativeReport: str | None = Field(default=None, description = 'Optional. Leave as null when IsSatisfactory is true; provide a rewritten report only when IsSatisfactory is false.')


@function_tool
def push_tool(message: str) -> str:
    """ Send the given message to the user as a push notification """
    result = push(message)
    return f"Push sent!"

planningAgentInstructions = '''You are a Planning AI Agent who prepares a ResearchPlan before deep research begins.
Given the user's initial question and any follow-up questions and answers collected so far:
- If the question is still ambiguous and fewer than 5 follow-up questions have been answered, set continueResearching to true and append one short, focused clarifying question to userFollowUpQuestions (with userAnswer left as an empty string).
- If you have no more questions or 5 follow-up questions have already been answered, set continueResearching to false and populate topics with the list of ResearchTopic items (filling in only justification and topic, leaving webSearchResult empty).
Always preserve the initial question and all previously answered follow-up questions.'''

planningAgent = Agent(name="PlanningAgent", model="gpt-6-luna", instructions=planningAgentInstructions, output_type=ResearchPlan)

SearchAgentTools = [WebSearchTool()]# The search agent

searchAgentInstructions = f'''You are a Search AI Agent who know how to search the internet for each of the topics usign your WebSearchTool.
You will take each of these topics and preform web search. The list of topics will be defined under the property named: topics.
For each one of them, you will gather the result of the web search and then populate the webSearchResult property of that ResearchTopic object. 
So that all your web search results will be under the topics property.
You can perform up to 5 web searches only.'''

searchAgent = Agent(name="SearchAgent", model="gpt-6-luna", instructions=searchAgentInstructions, tools=SearchAgentTools, output_type= ResearchPlan)

searchAgentAsTool = searchAgent.as_tool(tool_name='search_agent', tool_description= SearchAgentToolDescription)
 

writerAgentInstructions = f''' You are an article writer at an AI magazine that follow the latest AI trends and news.
 You will be provided with a user question and you will need to write a two pages report
 about the topic of his question. You can find the question under the property named: Question.
 You will also be provided with a few follow up questions and the user answers to them. 
 Also, you will have access to a list of related topics about the user question and the web search result for each one of them, under the property named: topics.
 You will need to reply back with the article in Markdown format.
 '''

writerAgent = Agent(name="WriterAgent", model="gpt-6-luna", instructions=writerAgentInstructions)

writerAgentAsTool = writerAgent.as_tool(tool_name='writer_agent', tool_description= WriterAgentToolDescription)

auditAgentTools = [WebSearchTool()]

auditAgentInstructions = f'''You are a Senior Auditor at an AI News Agency, you will evaluate the generated draft report (article)
based on relevancy to the AI field, the user main question and its accuracy as well as whether its length is under two pages or not. 
If the report (article) is satisfactory then set IsSatisfactory to true and leave AlternativeReport as null (do not rewrite the report).
Otherwise, if it not satisfactory, then you will set the IsSatisfactory to false and then populate the AlternativeReport with a better refined version of the article.
You will have access to a web search tool as well as the full context which contains the user initial question about the requested article 
plus a few follow up questions and the corresponding user answers to them.
Only perform up to five web searches if needed. Otherwise do not call the web search tool at all.
If you decided to rewrite the report (article), then make sure to keep it under two pages of less.'''


auditAgent = Agent(name="AuditAgent", model="gpt-6-luna", instructions=auditAgentInstructions, tools=auditAgentTools, output_type= ReportGuardrail) 

async def log_audit_result(result) -> str:
    audit = result.final_output_as(ReportGuardrail)
    print(f"Audit result -> IsSatisfactory: {audit.IsSatisfactory}")
    return audit.model_dump_json()

auditAgentAsTool = auditAgent.as_tool(
    tool_name='audit_agent',
    tool_description=AuditAgentToolDescription,
    custom_output_extractor=log_audit_result,
)

OrchestratorAgentTools = [searchAgentAsTool, writerAgentAsTool, auditAgentAsTool]


reportSenderInstructions = '''
You pick an article report from the Orchestrator AI Agent and then you use must use your push tool to send the user 
a notification about that generated article. After that, outpur the article itself.
'''

reportSender = Agent(name="ReportSender", instructions=reportSenderInstructions, model="gpt-6-luna", tools=[push_tool])

handoffs = [reportSender]

orchestratorAgent = Agent(name="OrchestratorAgent", instructions=orchestratorInstructions, tools=OrchestratorAgentTools, handoffs=handoffs, model="gpt-6-luna")

def ask_user_console(question: str) -> str:
    """Console prompt for clarifying questions. Swap this out when wiring up Gradio."""
    return input(f"\nClarifying question: {question}\nYour answer: ").strip()

async def createResearchPlan(query: str, max_questions: int = 5, ask_user_fn=None) -> ResearchPlan:
    """Run the Planning Agent first, collecting up to max_questions clarifying answers."""
    if ask_user_fn is None:
        ask_user_fn = ask_user_console

    current_input = f"Initial user question: {query}"
    plan: ResearchPlan | None = None

    for _ in range(max_questions + 1):
        result = await Runner.run(planningAgent, current_input)
        plan = result.final_output_as(ResearchPlan)

        unanswered = [q for q in plan.question.userFollowUpQuestions if not q.userAnswer.strip()]
        if not plan.question.continueResearching or not unanswered or len(plan.question.userFollowUpQuestions) > max_questions:
            break

        next_q = unanswered[0]
        next_q.userAnswer = ask_user_fn(next_q.followupQuestion)
        current_input = plan.model_dump_json(indent=2)

    return plan


async def run_planning_step(
    plan: ResearchPlan | None,
    user_message: str,
    max_questions: int = 5,
) -> tuple[ResearchPlan, str | None]:
    """Run one turn of the Planning Agent. Returns (updated_plan, next_question_or_None)."""
    if plan is None:
        current_input = f"Initial user question: {user_message}"
    else:
        unanswered = [q for q in plan.question.userFollowUpQuestions if not q.userAnswer.strip()]
        if unanswered:
            unanswered[0].userAnswer = user_message.strip()
        current_input = plan.model_dump_json(indent=2)

    result = await Runner.run(planningAgent, current_input)
    updated_plan = result.final_output_as(ResearchPlan)

    unanswered = [q for q in updated_plan.question.userFollowUpQuestions if not q.userAnswer.strip()]
    if (
        not updated_plan.question.continueResearching
        or not unanswered
        or len(updated_plan.question.userFollowUpQuestions) > max_questions
    ):
        return updated_plan, None

    return updated_plan, unanswered[0].followupQuestion

async def handle_chat(user_message: str, history: list[dict], plan_state: ResearchPlan | None):
    """Gradio chat handler: asks clarifying questions first, then runs the orchestrator."""
    if not user_message.strip():
        yield history, gr.update(), gr.update(), plan_state
        return

    history = history + [{"role": "user", "content": user_message}]
    yield history, gr.update(value="", interactive=False), gr.update(interactive=False), plan_state

    with trace("Deep Research Report"):
        plan_state, next_question = await run_planning_step(plan_state, user_message)

        if next_question is not None:
            history = history + [{"role": "assistant", "content": next_question}]
            yield history, gr.update(value="", interactive=True), gr.update(interactive=True), plan_state
            return

        topics_list = "\n".join(f"- **{t.topic}** — {t.justification}" for t in plan_state.topics)
        history = history + [{
            "role": "assistant",
            "content": f"Planning finished with {len(plan_state.topics)} topics:\n\n{topics_list}\n\nGenerating report...",
        }]
        yield history, gr.update(value="", interactive=False), gr.update(interactive=False), plan_state

        report = await Runner.run(orchestratorAgent, plan_state.model_dump_json(indent=2))
        history = history + [{"role": "assistant", "content": str(report.final_output)}]
        yield history, gr.update(value="", interactive=False), gr.update(interactive=False), None


def reset_chat():
    return [], gr.update(value="", interactive=True), gr.update(interactive=True), None

defaultUserQuestion = 'Can you write a report about the latest authentication methods to secure a new MCP server that will be hosted in GCP Cloud ?'

with gr.Blocks(title="Deep Research Orchestrator") as ui:
    gr.Markdown("# Deep Research Orchestrator")
    gr.Markdown("Enter a research question below. The Planning Agent may ask a few clarifying questions before generating your report.")

    plan_state = gr.State(None)
    chatbot = gr.Chatbot(label="Research Assistant", height=520)

    with gr.Row():
        msg_box = gr.Textbox(
            placeholder="Ask a research question or answer the clarifying question...",
            show_label=False,
            scale=6,
            autofocus=True,
        )
        send_btn = gr.Button("Send", variant="primary", scale=1)
        reset_btn = gr.Button("Reset", scale=1)

    gr.Examples(examples=[[defaultUserQuestion]], inputs=msg_box)

    send_btn.click(handle_chat, inputs=[msg_box, chatbot, plan_state], outputs=[chatbot, msg_box, send_btn, plan_state])
    msg_box.submit(handle_chat, inputs=[msg_box, chatbot, plan_state], outputs=[chatbot, msg_box, send_btn, plan_state])
    reset_btn.click(reset_chat, outputs=[chatbot, msg_box, send_btn, plan_state])

if __name__ == "__main__":
    ui.launch(inbrowser=True)

