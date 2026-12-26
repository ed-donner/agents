from agents import Agent, Runner
from pydantic import BaseModel, Field


class EmailOutput(BaseModel):
    subject: str = Field(description="Email subject line, under 60 characters, no hype words")
    body_text: str = Field(
        description="Plain text email body. Do NOT include HTML tags. Separate paragraphs with blank lines."
    )


async def run_model(prompt: str, user_prompt: str, session=None) -> EmailOutput:
    agent = Agent(
        name="SalesAgent",
        instructions=prompt,
        output_type=EmailOutput,
        model="gpt-5.4-mini",
    )
    result = await Runner.run(agent, user_prompt, session=session)
    return result.final_output