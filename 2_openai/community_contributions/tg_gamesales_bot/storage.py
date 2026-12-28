"""Saves orders to a JSON file (data/orders.json). No database needed.

Every function reads the file fresh and saves it right away, so the bot and
orders_cli.py can both use it without stepping on each other.
"""
import json
import os
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ORDERS_FILE = BASE_DIR / "data" / "orders.json"

STATUSES = ("pending", "paid", "delivered", "cancelled")

# If the same customer closes a deal with the same total within this time,
# we treat it as an accidental double call and don't create a second order.
DUPLICATE_WINDOW = timedelta(minutes=5)

_lock = threading.Lock()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _empty() -> dict:
    return {"last_number": 1000, "orders": {}}


def _load() -> dict:
    if not ORDERS_FILE.exists():
        return _empty()
    try:
        with open(ORDERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        backup = ORDERS_FILE.with_name(f"orders.damaged-{_now():%Y%m%d-%H%M%S}.json")
        os.replace(ORDERS_FILE, backup)
        print(f"orders.json was damaged. Kept a copy as {backup.name} and started a new file.")
        return _empty()


def _save(data: dict) -> None:
    """Write to a temp file first, then swap it in, so a crash can't half-write the file."""
    ORDERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=ORDERS_FILE.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, ORDERS_FILE)


def create_order(chat_id, customer_name, username, items, total):
    """Save a new order. Returns (order, is_duplicate)."""
    total = round(float(total), 2)
    with _lock:
        data = _load()

        cutoff = _now() - DUPLICATE_WINDOW
        for order in data["orders"].values():
            created = datetime.fromisoformat(order["created_at"])
            if order["chat_id"] == chat_id and order["total"] == total and created > cutoff:
                return order, True

        data["last_number"] += 1
        order_id = f"ORD-{data['last_number']}"
        order = {
            "id": order_id,
            "status": "pending",
            "created_at": _now().isoformat(timespec="seconds"),
            "chat_id": chat_id,
            "customer_name": customer_name,
            "username": username,
            "items": items,
            "total": total,
            "manager_notified": False,
        }
        data["orders"][order_id] = order
        _save(data)
        return order, False


def update_order(order_id: str, **changes):
    """Change fields on an order. Returns the updated order, or None if not found."""
    with _lock:
        data = _load()
        order = data["orders"].get(order_id)
        if order is None:
            return None
        order.update(changes)
        _save(data)
        return order


def set_status(order_id: str, status: str):
    if status not in STATUSES:
        raise ValueError(f"Status must be one of: {', '.join(STATUSES)}")
    return update_order(order_id.upper(), status=status)


def list_orders(status: str | None = None) -> list:
    with _lock:
        orders = list(_load()["orders"].values())
    if status:
        orders = [o for o in orders if o["status"] == status]
    return orders
