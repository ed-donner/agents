from agents import Agent, ModelSettings
from configurations import groq_model
from prompt import email_instructions
from tools import send_email_tool



email_agent = Agent(
    name = "Email Agent",
    instructions=email_instructions,
    model = groq_model,
    tools=[send_email_tool],
    model_settings=ModelSettings(tool_choice="required")
)