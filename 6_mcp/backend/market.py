"""Share prices from the Massive market data API, or a simulator when no key is set.

Set MASSIVE_API_KEY to use live data. Without it, prices come from market_simulator
so the whole trading floor still runs out of the box.

Massive's free plan allows 5 calls a minute, so we save each real price in the database and reuse it.
"""

import os
import time
from dotenv import load_dotenv
from massive import RESTClient
from massive.exceptions import BadResponse
from .database import read_price, write_price
from .market_simulator import simulated_price

load_dotenv(override=True)

massive_api_key = os.getenv("MASSIVE_API_KEY")


def _last_trade(client: RESTClient, symbol: str) -> float:
    return float(client.get_last_trade(symbol).price)


def _snapshot(client: RESTClient, symbol: str) -> float:
    snapshot = client.get_snapshot_ticker("stocks", symbol)
    return float(snapshot.min.close or snapshot.prev_day.close)


def _previous_close(client: RESTClient, symbol: str) -> float:
    closes = client.get_previous_close_agg(symbol)
    return float(closes[0].close) if closes else 0.0  # Massive has no prices for this symbol


# Best price first, prior close last. Lower tier plans reject the earlier calls,
# so we remember the first tier that works and start there next time.
price_methods = [_last_trade, _snapshot, _previous_close]
plan_tier = 0

# How long to reuse a saved price, in seconds: a live price for a minute, a closing price for an hour
LIVE_PRICE_SECONDS = 60
CLOSING_PRICE_SECONDS = 60 * 60


def get_share_price(symbol: str) -> float:
    """Return the current price for a symbol, from Massive or the simulator. 0 means Massive doesn't know the symbol."""
    if not massive_api_key:
        return simulated_price(symbol)

    saved = read_price(symbol)
    if saved and time.time() < saved[1]:
        return saved[0]
    try:
        price = get_share_price_massive(symbol)
    except Exception as e:
        if saved:
            print(f"Massive API unavailable ({e}); using the last real price")
            return saved[0]
        print(f"Massive API unavailable ({e}); using a simulated price")
        return simulated_price(symbol)
    if price == 0:
        return 0.0
    is_closing_price = price_methods[plan_tier] is _previous_close
    seconds = CLOSING_PRICE_SECONDS if is_closing_price else LIVE_PRICE_SECONDS
    write_price(symbol, price, time.time() + seconds)
    return price


def get_share_price_massive(symbol: str) -> float:
    """Best price the plan allows, remembering the working tier to avoid repeat failures."""
    global plan_tier
    client = RESTClient(massive_api_key)
    price = None
    temporary_failure = False
    for tier in range(plan_tier, len(price_methods)):
        try:
            price = price_methods[tier](client, symbol)
        except BadResponse:
            continue  # Massive refused the call, usually because the plan doesn't include it
        except Exception:
            temporary_failure = True  # such as a rate limit or a network error. We try this tier again next time
            continue
        if price:
            if not temporary_failure:
                plan_tier = tier
            return price
    if price == 0 and not temporary_failure:
        return 0.0
    raise RuntimeError(f"No Massive price available for {symbol}")


def is_market_open() -> bool:
    """Whether the US market is open; True on simulated data or if Massive is unreachable."""
    if not massive_api_key:
        return True
    try:
        client = RESTClient(massive_api_key)
        return client.get_market_status().market == "open"
    except Exception:
        return True
