from agents import Agent
from configurations import groq_model
from prompt import writting_instructions
from model import ReportData


writer_agent = Agent(
    name="Writer Agent",
    instructions=writting_instructions,
    model=groq_model,
    output_type=ReportData,
)

