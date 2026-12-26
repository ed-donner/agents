from pydantic import BaseModel, Field
from agents import Agent
from dotenv import load_dotenv
import os

load_dotenv(override=True)
MODEL_NAME = os.getenv("DEFAULT_MODEL_NAME", "gpt-5.4-mini")
HOW_MANY_QUESTIONS = 3

INSTRUCTIONS = f"""
You help a research assistant understand what the user wants before any web searching starts.
Given a research query, write {HOW_MANY_QUESTIONS} short clarifying questions whose answers would most
change which searches to run. Cover different angles, such as scope, intended audience or use,
time frame, region, or the depth wanted. Ask one thing per question, keep each under 20 words,
and don't ask about anything the query already makes clear.
"""


class ClarifyingQuestions(BaseModel):
    questions: list[str] = Field(description=f"Exactly {HOW_MANY_QUESTIONS} clarifying questions about the query.")


clarifier_agent = Agent(name="Clarifier Agent", instructions=INSTRUCTIONS, model=MODEL_NAME, output_type=ClarifyingQuestions)
