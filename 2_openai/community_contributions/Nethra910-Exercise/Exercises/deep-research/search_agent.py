from agents import Agent, ModelSettings
from configurations import groq_model 
from prompt import search_instructions
from tools import web_search_tool

search_agent = Agent(
    name = "Search Agent",
    instructions=search_instructions,
    model = groq_model,
    tools = [web_search_tool],
    model_settings = ModelSettings(
        tool_choice="required"
    )
)
