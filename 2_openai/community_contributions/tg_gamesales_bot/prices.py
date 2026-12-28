"""Looks up live PC game prices using the free CheapShark API."""
import requests

import config

API = "https://www.cheapshark.com/api/1.0"

# CheapShark rejects requests without a descriptive User-Agent that identifies you.
HEADERS = {
    "User-Agent": f"{config.STORE_NAME.replace(' ', '')}SalesBot/1.0 ({config.CONTACT_EMAIL})"
}

# CheapShark gives stores as numbers ("1"); this turns them into names ("Steam").
STORES: dict[str, str] = {}


def load_stores() -> None:
    try:
        r = requests.get(f"{API}/stores", headers=HEADERS, timeout=10)
        data = r.json()
        if not isinstance(data, list):
            print("Unexpected stores response:", r.status_code, str(data)[:300])
            return
        for s in data:
            STORES[s["storeID"]] = s["storeName"]
        print(f"Loaded {len(STORES)} stores")
    except (requests.RequestException, ValueError, KeyError) as e:
        print("Could not load store names:", e)


def with_markup(price: float) -> float:
    """Apply your margin (MARKUP_PERCENT) to a price. 0% means prices are unchanged."""
    return round(price * (1 + config.MARKUP_PERCENT / 100), 2)


def search_deals(title: str):
    """Return a list of deals (cheapest first), or None if the lookup failed."""
    try:
        r = requests.get(
            f"{API}/deals",
            params={"title": title, "pageSize": 10, "sortBy": "Price"},
            headers=HEADERS,
            timeout=10,
        )
        r.raise_for_status()
        raw = r.json()
        if not isinstance(raw, list):
            raise ValueError("unexpected response")
    except (requests.RequestException, ValueError):
        return None

    deals = []
    for d in raw[:6]:
        try:
            deals.append(
                {
                    "title": d["title"],
                    "store": STORES.get(d["storeID"], "Unknown store"),
                    "price": with_markup(float(d["salePrice"])),
                    "normal": with_markup(float(d["normalPrice"])),
                    "discount": round(float(d["savings"])),
                    "link": f"https://www.cheapshark.com/redirect?dealID={d['dealID']}",
                }
            )
        except (KeyError, ValueError):
            continue  # skip a broken entry instead of failing the whole search
    return deals
