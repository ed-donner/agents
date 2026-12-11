import os
from dotenv import load_dotenv
load_dotenv()

from agents import AsyncOpenAI, OpenAIChatCompletionsModel


TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
MODEL = os.getenv("MODEL")
RESEND_API_KEY = os.getenv("RESEND_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


groq_client = AsyncOpenAI(
    base_url = "https://api.groq.com/openai/v1",
    api_key = os.getenv("GROQ_API_KEY")
)

groq_model = OpenAIChatCompletionsModel(
    model=MODEL,
    openai_client = groq_client
)
