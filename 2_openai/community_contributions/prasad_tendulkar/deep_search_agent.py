# Single file application.
# Launches Gradio UI, asks user for the clarification if required
# Uses search tool (LangSearch, having free tier) to perform web search
# writes a summary and gives response on the Gradio UI.

import json
from urllib.request import Request, urlopen
from agents import (ModelSettings, Runner, Agent, OpenAIChatCompletionsModel, StopAtTools, function_tool, trace)
from openai import AsyncOpenAI
from openai.types.responses import ResponseTextDeltaEvent
import os
from dotenv import load_dotenv
import asyncio
import gradio as gr

from pydantic import BaseModel, Field

load_dotenv()

llm_model = "claude-haiku-4-5"

# Search Agent

@function_tool
def search_tool(query: str) -> json:
    """Searches the web and returns josn response"""
    request = Request(
        "https://api.langsearch.com/v1/web-search",
        data=json.dumps({
            "query": query,
            "count": 1, "contents": {"text": True}, "freshness": "noLimit"
        }).encode(),
        headers={
            "Authorization": f"Bearer {os.getenv("WEB_SEARCH_LANGSEARCH_KEY")}",
            "Content-Type": "application/json"
        }
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)


WEB_SEARCH_SYSTEM_PROMPT = """
    You are a web search agent. Search the user's query over the web and return the results.
    Do not make multiple search calls or further refine the search query.
"""
#search_agent = None
def search():
    settings = ModelSettings(tool_choice="auto")
    client = AsyncOpenAI(api_key=os.getenv("ANTH_KEY"), base_url=os.getenv("BASE_ANTH_URL"))
    chatModel = OpenAIChatCompletionsModel(model=llm_model, openai_client=client)
    
    #global search_agent
    search_agent = Agent("web_search_agent", 
                  instructions=WEB_SEARCH_SYSTEM_PROMPT, 
                  model_settings=settings, 
                  tools=[search_tool], 
                  model=chatModel)

    return search_agent
    # resp = await Runner.run(search_agent, query)

    # return resp.final_output

async def perform_search(agent, query):
    resp = await Runner.run(agent, query)
    return resp.final_output

# Clarification tool
@function_tool
def clarify_query(clarification_question: str) -> str:
    """
    This tool asks user for the clarification if required.
    """
    return "Need following clarification from you: " + clarification_question
    # print ("Need following clarification from you: ")
    # response = input(clarification_question)

    # return response


# Planner
planner_agent = None
class SearchQuery(BaseModel):
    reasoning: str = Field(description="Reasoning for the search term")
    query: str = Field(description="The search query")

class SearchQueryList(BaseModel):
    searches: list[SearchQuery] = Field(description="List of SearchQuery objects which hold different search terms")


PLANNER_SYSTEM_PROMPT = """
    You are a planning asisstant for the web searches.
    Given the user query come up with 5 different queries to perform
    to come up with the best results.

    Give the output as per the output type. 

    IMPORTANT:
    If the question is not clear ask user for clarification.
    Limit the clarification question to only one.
    If the user has already answered the question do not ask any more clarification questions.
    Use the user's clarification for further processing. If the clarification
    is needed emit the clarification question to the user instead of proceeding.
"""

def plan():
    client = AsyncOpenAI(api_key=os.getenv("ANTH_KEY"), base_url=os.getenv("BASE_ANTH_URL"))
    chat_model = OpenAIChatCompletionsModel(model=llm_model, openai_client=client)

    global planner_agent
    planner_agent = Agent("planner_agent", 
                          output_type=SearchQueryList, 
                          instructions=PLANNER_SYSTEM_PROMPT, 
                          model=chat_model,
                          tools=[clarify_query],
                          tool_use_behavior=StopAtTools(stop_at_tool_names=["clarify_query"]))

    #resp = await Runner.run(planner_agent, main_query)

    #return resp.final_output


# Writer
writer_agent = None

def writer():
    client = AsyncOpenAI(api_key=os.getenv("ANTH_KEY"), base_url=os.getenv("BASE_ANTH_URL"))
    chat_model = OpenAIChatCompletionsModel(model=llm_model, openai_client=client)

    global writer_agent
    writer_agent = Agent("Writer Agent", 
                         instructions="You are a writer who summarizes the various " \
                         "search results provided to you",
                         model=chat_model)

    # resp = await Runner.run(writer_agent, 
    #                  f"Follwoing are the different search results \
    #                  based on the user query. {searches}")
    # return resp.final_output

async def resource_manager(query):
    with trace("Search on internet"):
        yield "Planning.."
        plan()
        resp = await Runner.run(planner_agent, query)

        if (isinstance(resp.final_output, str)):
            yield resp.final_output
            return
        yield "Searching.."

        runs = []
        for next_search in resp.final_output.searches:
            runs.append(perform_search(search(), next_search.query))
            
        search()
        #resp = await Runner.run(search_agent, query)
        searches = await asyncio.gather(*runs)
        yield "Summarizing.."
        
        writer()
        resp = Runner.run_streamed(writer_agent, 
                             f"Follwoing are the different search results \
                             based on the user query. {searches}")

        output = ""
        async for ev in resp.stream_events():
            if ev.type == "raw_response_event" and isinstance(ev.data, ResponseTextDeltaEvent):
                output += ev.data.delta
                yield output
        

# Gradio callback
async def chat(message, history):
    query = [{"role": "user", "content": "".join(c["text"] for c in h["content"])} for h in history] + [{"role": "user", "content": message}]

    #resp = resource_manager(query)
    async for item in resource_manager(query):
        yield item


# Test locally
async def main2():
    query = "How does Agentic AI benefit the world?"

    async for item in resource_manager(query):
        # Each emit will repeat the whole text as we are appending for stream events
        print(item)

# Gradio app
async def main():
    gr.ChatInterface(chat).launch(inbrowser=True, inline=False)

if __name__ == "__main__":
    asyncio.run(main())
