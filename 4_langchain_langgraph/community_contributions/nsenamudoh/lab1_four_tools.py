"""Extends the LangChain lab 1 exercise (4_langchain_langgraph/1_lab1.ipynb): four
fictional tools instead of one, with the tool loop run BY HAND (no create_agent,
no LangGraph). Run from the repo root:
    uv run 4_langchain_langgraph/community_contributions/nsenamudoh/lab1_four_tools.py [--check]
The demo needs OPENAI_API_KEY in .env; --check is fully offline.
"""

import json
import sys

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

# The tools — fictional, hard-coded data. Bad input raises ValueError; the loop
# turns it into an "Error: ..." ToolMessage so the model can correct itself.


@tool
def get_share_price(symbol: str) -> float:
    """Look up the current share price of a stock, in USD. Valid symbols: AAPL, GOOG, AMZN."""
    prices = {"AAPL": 241.5, "GOOG": 168.2, "AMZN": 198.0}
    key = symbol.strip().upper()
    if key not in prices:
        raise ValueError(f"Unknown symbol {symbol!r}. Valid symbols: AAPL, GOOG, AMZN.")
    return prices[key]


@tool
def get_weather(city: str) -> str:
    """Get the current (fictional) weather for a city. Valid cities: London, Lagos, Tokyo, New York."""
    reports = {"london": "London: 12°C, overcast", "lagos": "Lagos: 31°C, sunny",
               "tokyo": "Tokyo: 18°C, light rain", "new york": "New York: 21°C, partly cloudy"}
    key = " ".join(city.strip().lower().split())
    if key not in reports:
        raise ValueError(f"Unknown city {city!r}. Valid cities: London, Lagos, Tokyo, New York.")
    return reports[key]


@tool
def convert_currency(amount: float, from_currency: str, to_currency: str) -> float:
    """Convert money between currencies at fixed rates per 1 USD. Valid: USD, GBP, EUR, JPY, NGN."""
    rates = {"USD": 1.0, "GBP": 0.79, "EUR": 0.92, "JPY": 150.0, "NGN": 1600.0}
    src = from_currency.strip().upper()
    dst = to_currency.strip().upper()
    for code in (src, dst):
        if code not in rates:
            raise ValueError(f"Unknown currency {code!r}. Valid currencies: {', '.join(rates)}.")
    if src == dst:
        return amount
    return round(amount / rates[src] * rates[dst], 2)


@tool
def query_database(table: str, name: str) -> str:
    """Query the fictional in-memory database. The only valid table is "portfolios",
    which maps a customer name to their stock holdings, returned as a JSON string."""
    tables = {"portfolios": {"alice": {"AAPL": 50, "AMZN": 10}, "bob": {"GOOG": 20}}}
    table_key = table.strip().lower()
    if table_key not in tables:
        raise ValueError(f"Unknown table {table!r}. The only valid table is 'portfolios'.")
    record = tables[table_key].get(name.strip().lower())
    if record is None:
        raise ValueError(f"Unknown customer {name!r} in '{table_key}'. Valid customers: alice, bob.")
    return json.dumps(record)


TOOLS = [get_share_price, get_weather, convert_currency, query_database]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}

# Demo question — needs all four tools: weather, portfolio lookup, two prices, a conversion.
DEMO_QUESTION = (
    "I'm travelling to Tokyo. What's the weather there? Look up Alice's portfolio "
    "in the database, get the share price of each stock she holds, and tell me her "
    "total holding value in Japanese yen."
)


def run(llm_with_tools, question, max_turns=8):
    """The tool loop by hand: invoke, run every requested tool, repeat."""
    conversation = [
        SystemMessage("You have tools for facts. Use them for factual data and never guess."),
        HumanMessage(question),
    ]
    for _ in range(max_turns):
        ai_message = llm_with_tools.invoke(conversation)
        conversation.append(ai_message)  # keep the raw AIMessage, tool_calls included
        if not ai_message.tool_calls:
            return ai_message.content
        for call in ai_message.tool_calls:  # may be several in one turn
            print(f"  tool call: {call['name']}({call['args']})")
            tool_fn = TOOLS_BY_NAME.get(call["name"])
            try:
                result_text = str(tool_fn.invoke(call["args"])) if tool_fn else f"Error: unknown tool '{call['name']}'"
            except Exception as exc:  # e.g. ValueError from bad input
                result_text = f"Error: {exc}"
            print(f"  -> {result_text}")
            conversation.append(ToolMessage(content=result_text, tool_call_id=call["id"]))
    return f"Stopped after {max_turns} turns without a final answer."


def expect_value_error(fn, args) -> None:
    try:
        fn.invoke(args)
    except ValueError:
        return
    raise AssertionError(f"expected ValueError for {args}")


def check() -> None:
    """Offline self-check of the tools — no API key, no network, no ChatOpenAI client."""
    # Known inputs, case/whitespace-insensitive; unknown inputs raise ValueError.
    assert get_share_price.invoke({"symbol": "AAPL"}) == 241.5
    assert get_share_price.invoke({"symbol": "  goog "}) == 168.2
    expect_value_error(get_share_price, {"symbol": "TSLA"})
    assert get_weather.invoke({"city": "tokyo"}) == "Tokyo: 18°C, light rain"
    assert "New York" in get_weather.invoke({"city": "  NEW YORK "})
    expect_value_error(get_weather, {"city": "Paris"})
    # Fixed rates; USD->JPY->USD round-trip within 0.01; same currency unchanged.
    jpy = convert_currency.invoke({"amount": 100.0, "from_currency": "usd", "to_currency": "JPY"})
    assert jpy == 15000.0
    back = convert_currency.invoke({"amount": jpy, "from_currency": "JPY", "to_currency": "USD"})
    assert abs(back - 100.0) <= 0.01
    assert convert_currency.invoke({"amount": 42.0, "from_currency": "GBP", "to_currency": "gbp"}) == 42.0
    expect_value_error(convert_currency, {"amount": 1.0, "from_currency": "USD", "to_currency": "XYZ"})
    # JSON record, case-insensitive; unknown table and unknown customer raise.
    record = json.loads(query_database.invoke({"table": "portfolios", "name": " ALICE "}))
    assert record == {"AAPL": 50, "AMZN": 10}
    expect_value_error(query_database, {"table": "users", "name": "alice"})
    expect_value_error(query_database, {"table": "portfolios", "name": "charlie"})
    # The demo's expected answer, straight from the tools:
    # 50*241.5 + 10*198.0 = 14,055 USD, and 14,055 * 150.0 = 2,108,250.00 JPY.
    usd = 50 * get_share_price.invoke({"symbol": "AAPL"}) + 10 * get_share_price.invoke({"symbol": "AMZN"})
    assert usd == 14055.0
    total = convert_currency.invoke({"amount": usd, "from_currency": "USD", "to_currency": "JPY"})
    assert total == 2108250.0
    print("All tool checks passed")


def main() -> None:
    """The demo path — the only place the ChatOpenAI client is created."""
    load_dotenv(override=True)
    llm_with_tools = ChatOpenAI(model="gpt-5.4-mini").bind_tools(TOOLS)
    print(run(llm_with_tools, DEMO_QUESTION))


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
