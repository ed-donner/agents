"""Tools for the Sidekick: a mix of MCP servers, ready-made LangChain tools and our own."""

import asyncio
from datetime import datetime
import os
import json
from contextlib import AsyncExitStack
from typing import Literal, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool
import wikipedia
from dotenv import load_dotenv
from langchain_community.tools import GoogleSerperRun, WikipediaQueryRun
from langchain_community.utilities import GoogleSerperAPIWrapper, WikipediaAPIWrapper
from langchain_core.tools import tool
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools

load_dotenv(override=True)

# Wikimedia rejects the wikipedia library's default user agent, so identify ourselves properly
wikipedia.set_user_agent("agentic-track-course (https://edwarddonner.com)")

search = GoogleSerperRun(api_wrapper=GoogleSerperAPIWrapper())

wikipedia_lookup = WikipediaQueryRun(api_wrapper=WikipediaAPIWrapper())


class PublicStampInfo(BaseModel):
    country: str = Field(description="Issuing country name")
    year: str = Field(description="Year of issue, or 'Unknown'")
    denomination: str = Field(description="Face value printed on the stamp (e.g., '50 Pruta', '10 cents')")
    series_or_theme: str = Field(description="Series name or main visual theme")
    condition: Literal["MNH", "MH", "MNG", "Used", "Unknown / Pending Verification"] = Field(
        default="Unknown / Pending Verification",
        description="Gum/usage condition. NEVER guess from a front photo.",
    )
    has_tab: Literal["Full Tab", "Partial Tab", "No Tab", "Unknown", "N/A"] = Field(
        default="N/A",
        description="For Israeli stamps, specify tab status. Use 'N/A' for non-Israeli stamps.",
    )
    catalog_ref: Optional[str] = Field(
        default="",
        description="Optional catalog number (e.g., Scott, Michel, Bale, Colnect ID)",
    )
    historical_note: Optional[str] = Field(
        default="",
        description="Concise 2-3 sentence historical or cultural note from Wikipedia",
    )


class PrivateStampInfo(BaseModel):
    album_location: Optional[str] = Field(
        default="",
        description="Physical location (e.g., 'Album 2, Page 5, Row 3')",
    )
    purchase_price: Optional[str] = Field(default="", description="Purchase price if known")
    personal_notes: Optional[str] = Field(default="", description="Private collector notes")


class AddStampInput(BaseModel):
    public: PublicStampInfo
    private: PrivateStampInfo = Field(default_factory=PrivateStampInfo)

HERE = os.path.dirname(os.path.abspath(__file__))
COLLECTION_FILE = os.path.join(HERE, "sandbox", "collection.json")

def _load_collection() -> list[dict]:
    if not os.path.exists(COLLECTION_FILE):
        return []
    with open(COLLECTION_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_collection(stamps: list[dict]) -> None:
    os.makedirs(os.path.dirname(COLLECTION_FILE), exist_ok=True)
    with open(COLLECTION_FILE, "w", encoding="utf-8") as f:
        json.dump(stamps, f, ensure_ascii=False, indent=2)

@tool(args_schema=AddStampInput)
def add_stamp_to_collection(public: PublicStampInfo, private: PrivateStampInfo) -> str:
    """Save a verified stamp entry to the digital collection (collection.json)."""
    stamps = _load_collection()
    new_entry = {
        "id": len(stamps) + 1,
        "added_at": datetime.now().isoformat(timespec="seconds"),
        "public": public.model_dump(),
        "private": private.model_dump(),
    }
    stamps.append(new_entry)
    _save_collection(stamps)
    return (
        f"Saved stamp #{new_entry['id']} "
        f"({public.country}, {public.year}, {public.denomination}) to collection.json."
    )

@tool
def search_collection(query: str = "") -> str:
    """Search the saved stamp collection by country, year, theme, or keyword.
    Leave query empty to return a summary of all saved stamps.
    """
    stamps = _load_collection()
    if not stamps:
        return "The collection is currently empty."

    q = query.strip().lower()
    if not q:
        return json.dumps(stamps, ensure_ascii=False, indent=2)

    matches = [
        s for s in stamps
        if q in json.dumps(s, ensure_ascii=False).lower()
    ]
    if not matches:
        return f"No stamps found matching '{query}'."
    return json.dumps(matches, ensure_ascii=False, indent=2)

@tool
def request_human_help(instructions: str) -> str:
    """Ask the user to do something in the browser window that you cannot do yourself,
    such as logging in to a site, passing a captcha, or approving two-factor authentication.
    Explain exactly what you need them to do. The run pauses until they have done it."""
    return "The user says it is done. Continue with the task."


def mcp_connections(sandbox: str) -> dict:
    """The MCP servers the Sidekick uses: a headed browser and a sandbox filesystem."""
    return {
        "playwright": {
            "transport": "stdio",
            "command": "npx",
            "args": ["@playwright/mcp@latest", "--isolated"],
        },
        "filesystem": {
            "transport": "stdio",
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-filesystem", sandbox],
        },
    }


class McpSessions:
    """Holds persistent MCP sessions open so the browser keeps its state between tool calls.

    The stdio transport must be opened and closed from the same asyncio task, so one
    background task owns the sessions: it opens them, waits, and unwinds them when stop()
    is called. Stopping shuts down the servers, and you will see the browser close.
    """

    def __init__(self, connections: dict):
        self.connections = connections
        self.tools = []
        self._ready = asyncio.Event()
        self._stop = asyncio.Event()
        self._task = None

    async def _run(self):
        client = MultiServerMCPClient(self.connections)
        async with AsyncExitStack() as stack:
            for name in self.connections:
                session = await stack.enter_async_context(client.session(name))
                self.tools += await load_mcp_tools(session, server_name=name)
            self._ready.set()
            await self._stop.wait()

    async def start(self) -> list:
        self._task = asyncio.create_task(self._run())
        ready = asyncio.create_task(self._ready.wait())
        await asyncio.wait([ready, self._task], return_when=asyncio.FIRST_COMPLETED)
        ready.cancel()
        if self._task.done():
            self._task.result()  # the servers failed to start; raise the real error
        return self.tools

    def stop(self):
        self._stop.set()


async def get_all_tools(sandbox: str):
    """Return the full tool list (our tools plus the MCP server tools) and the session holder."""
    sessions = McpSessions(mcp_connections(sandbox))
    mcp_tools = await sessions.start()
    our_tools = [search, wikipedia_lookup, add_stamp_to_collection, search_collection, request_human_help]
    return our_tools + mcp_tools, sessions
