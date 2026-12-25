"""Monkey-patches for two CrewAI 1.14.4 bugs. Re-verify on crewai upgrade.

1. HTTPS MCP tool names are sanitized on discovery, but the sanitized name is then
   sent back to the server, so any server tool whose name contains hyphens
   (e.g. Context7's `resolve-library-id`) becomes unreachable.
2. With OpenAI's Responses API, tool calls come back as {"id", "name", "arguments"},
   a shape the agent loop does not recognize, so the agent's first tool call is
   taken as its final answer. Adding the OpenAI-style "function" key fixes that,
   and the chat-style tool call and tool result messages the loop then sends back
   are converted to the Responses API's function_call and function_call_output items.

Importing this module applies the patch as a side effect.
"""
import asyncio
import json
from typing import Any, cast

from crewai.llms.providers.openai.completion import OpenAICompletion
from crewai.mcp.tool_resolver import MCPToolResolver
from crewai.tools.base_tool import BaseTool
from crewai.tools.mcp_tool_wrapper import MCPToolWrapper
from crewai.utilities.string_utils import sanitize_tool_name


def _resolve_external(self, mcp_ref: str) -> list[BaseTool]:
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    if "#" in mcp_ref:
        server_url, specific_tool = mcp_ref.split("#", 1)
    else:
        server_url, specific_tool = mcp_ref, None

    server_params = {"url": server_url}
    server_name = self._extract_server_name(server_url)
    sanitized_specific = sanitize_tool_name(specific_tool) if specific_tool else None

    async def _list_mcp_tools() -> list[Any]:
        async with streamablehttp_client(server_url) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return list((await session.list_tools()).tools)

    try:
        mcp_tools = asyncio.run(_list_mcp_tools())
    except Exception as e:
        self._logger.log("warning", f"Failed to connect to MCP server {server_url}: {e}")
        return []

    tools: list[BaseTool] = []
    for mcp_tool in mcp_tools:
        sanitized = sanitize_tool_name(mcp_tool.name)
        if sanitized_specific and sanitized != sanitized_specific:
            continue
        args_schema = None
        if getattr(mcp_tool, "inputSchema", None):
            args_schema = self._json_schema_to_pydantic(sanitized, mcp_tool.inputSchema)
        schema = {
            "description": getattr(mcp_tool, "description", ""),
            "args_schema": args_schema,
        }
        try:
            wrapper = MCPToolWrapper(
                mcp_server_params=server_params,
                tool_name=sanitized,
                tool_schema=schema,
                server_name=server_name,
            )
            # Preserve the unsanitized server-side name so call_tool reaches the real tool.
            wrapper._original_tool_name = mcp_tool.name
            tools.append(wrapper)
        except Exception as e:
            self._logger.log("warning", f"Failed to create MCP tool wrapper for {sanitized}: {e}")

    return cast(list[BaseTool], tools)


MCPToolResolver._resolve_external = _resolve_external


_extract_function_calls = OpenAICompletion._extract_function_calls_from_response


def _extract_function_calls_with_function_key(self, response) -> list[dict[str, Any]]:
    calls = _extract_function_calls(self, response)
    for call in calls:
        call.setdefault("type", "function")
        call.setdefault("function", {"name": call["name"], "arguments": call["arguments"]})
    return calls


OpenAICompletion._extract_function_calls_from_response = _extract_function_calls_with_function_key


def _to_responses_items(message: dict[str, Any]) -> list[dict[str, Any]]:
    role = message.get("role")
    if role == "tool":
        content = message.get("content")
        return [{"type": "function_call_output", "call_id": message.get("tool_call_id"),
                 "output": content if isinstance(content, str) else str(content)}]
    if role == "assistant" and message.get("tool_calls"):
        items: list[dict[str, Any]] = []
        if message.get("content"):
            items.append({"role": "assistant", "content": message["content"]})
        for call in message["tool_calls"]:
            fn = call["function"] if isinstance(call, dict) else call.function
            name = fn["name"] if isinstance(fn, dict) else fn.name
            arguments = fn["arguments"] if isinstance(fn, dict) else fn.arguments
            call_id = call["id"] if isinstance(call, dict) else call.id
            items.append({"type": "function_call", "call_id": call_id, "name": name,
                          "arguments": arguments if isinstance(arguments, str) else json.dumps(arguments)})
        return items
    return [message]


_prepare_responses_params = OpenAICompletion._prepare_responses_params


def _prepare_responses_params_with_tool_items(self, *args, **kwargs) -> dict[str, Any]:
    params = _prepare_responses_params(self, *args, **kwargs)
    params["input"] = [item for message in params["input"]
                       for item in (_to_responses_items(message) if isinstance(message, dict) else [message])]
    return params


OpenAICompletion._prepare_responses_params = _prepare_responses_params_with_tool_items
