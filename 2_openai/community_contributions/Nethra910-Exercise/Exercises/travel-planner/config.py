import os 
from dotenv import load_dotenv
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL = os.getenv("MODEL")
from openai import AsyncOpenAI
from agents import OpenAIChatCompletionsModel

groq_client = AsyncOpenAI(
    base_url = "https://api.groq.com/openai/v1",
    api_key = GROQ_API_KEY
)

groq_model = OpenAIChatCompletionsModel(
    model = MODEL,
    openai_client = groq_client
)
