
from agents import Agent
from config import groq_model
from prompts import input_checker_instructions, output_checker_instructions
from models import input_review, output_review

input_checker_agent = Agent(
    name = "Input checker agent",
    instructions = input_checker_instructions,
    model = groq_model,
    output_type = input_review
)

output_checker_agent = Agent(
    name = "output checker agent",
    instructions= output_checker_instructions,
    model = groq_model,
    output_type = output_review
)
