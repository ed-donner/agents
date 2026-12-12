from langchain.tools import tool 
from sqlalchemy import inspect, text as text_sql
from db import engine
import re
import requests,os
from dotenv import load_dotenv
load_dotenv()

@tool 
def list_tables() -> list[str]:
    """ List the available tables in the database. """
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    return tables

@tool 
def get_table_schema(table_name: str) -> list[dict]:
    """ Get column names and data types for a given table."""
    inspector = inspect(engine)
    columns = inspector.get_columns(table_name)
    schema = [] 
    for column in columns:
        schema.append({
            "name": column["name"],
            "type": str(column["type"]),
            "nullable": column["nullable"]
        })
    return schema


@tool
def execute_sql(text: str) -> list[dict]:
    """Execute a read-only SQL SELECT query and return the results."""

    cleaned_query = text.strip()

    if not re.match(r"^(SELECT|WITH)\b", cleaned_query, re.IGNORECASE):
        return [{"error": "Only SELECT queries are allowed."}]

    if ";" in cleaned_query.rstrip(";"):
        return [{"error": "Multiple SQL statements are not allowed."}]

    try:
        with engine.connect() as connection:
            result = connection.execute(text_sql(cleaned_query))
            rows = result.mappings().fetchmany(100)

            return [dict(row) for row in rows]

    except Exception as e:
        return [{"error": str(e)}]

@tool
def get_weather(city: str) -> str:
    """Get the current weather information for a given city."""

    api_key = os.getenv("WEATHER_API_KEY")

    url = "https://api.weatherapi.com/v1/current.json"

    params = {
        "key": api_key,
        "q": city
    }

    response = requests.get(url, params=params)
    data = response.json()

    if response.status_code != 200:
        return f"Error: {data['error']['message']}"

    temperature = data["current"]["temp_c"]
    condition = data["current"]["condition"]["text"]
    humidity = data["current"]["humidity"]

    return (
        f"Weather in {city}: {condition}. "
        f"Temperature: {temperature}°C. "
        f"Humidity: {humidity}%."
    )

@tool
def push_notification_tool(text: str) -> str:
    """ send a push notification to the user with the given text."""
    TOKEN = os.getenv("PUSHOVER_TOKEN")
    USER = os.getenv("PUSHOVER_USER")

    url = "https://api.pushover.net/1/messages.json"
    params = {
        "token": TOKEN,
        "user": USER,
        "message": text
    }
    requests.post(url,data = params)
    return f"Notification sent: {text}"