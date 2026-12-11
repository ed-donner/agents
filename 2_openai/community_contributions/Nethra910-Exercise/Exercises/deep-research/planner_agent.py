from agents import Agent
from configurations import groq_model
from prompt import planning_instructions
from model import WebSearchPlan


planner_agent = Agent(
    name = "planner agent",
    instructions=planning_instructions,
    model = groq_model,
    output_type=WebSearchPlan
)

