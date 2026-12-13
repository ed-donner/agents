from tools import list_tables, get_table_schema, execute_sql,get_weather,push_notification_tool
import os 
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.messages import SystemMessage 
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from state import State

load_dotenv()

tools = [list_tables, get_table_schema, execute_sql,get_weather,push_notification_tool]
llm = ChatGroq(
    model= os.getenv("GROQ_MODEL"),
    api_key = os.getenv("GROQ_API_KEY")
)

llm_with_tools = llm.bind_tools(tools)

def chatbot_node(state: State):
    system_message = SystemMessage(
        content="""
        You are a SQL database assistant.
        You can answer questions using the available SQL tools.
        Follow these instructions:
        1. First, check available tables.
        2. Understand the table schema before writing queries.
        3. Generate valid MySQL SELECT queries.
        4. Use execute_sql to retrieve information.
        5. Never generate INSERT, UPDATE or DELETE queries.
        6. Explain the query results in simple language.
        7. If the user asks for weather information, use the get_weather tool to fetch the current weather for a given city.
        8. If the user asks for notifications, use the push_notification_tool to send notifications.
        """
    )
    response = llm_with_tools.invoke([system_message] + state["messages"])
    return {
        "messages" : [response]
    }

builder = StateGraph(State)

builder.add_node("chatbot", chatbot_node)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START,"chatbot")
builder.add_conditional_edges("chatbot",tools_condition,{"tools": "tools",END:END})
builder.add_edge("tools","chatbot")

graph = builder.compile()


