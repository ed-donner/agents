from openai import AsyncOpenAI
from agents import Agent,OpenAIChatCompletionsModel,ModelSettings

from config import GROQ_API_KEY,MODEL
from models import TravelResponse,input_review
from prompts import planning_instructions,input_checker_instructions
from guardrails import travel_input_guardrail,travel_output_guardrail
from config import groq_model


testing_agent1 = Agent(
    name = "Testing agent1",
    instructions="""
    You are a assistant 
    """,
    model = groq_model
)

travel_planning_agent = Agent(
    name = "Travel_planning_agent",
    instructions = planning_instructions,
    model = groq_model,
    output_type = TravelResponse,
    input_guardrails=[travel_input_guardrail],
    output_guardrails=[travel_output_guardrail],
    model_settings=ModelSettings(max_tokens=900)
)
