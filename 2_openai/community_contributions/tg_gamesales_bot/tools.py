"""The two tools the sales agent can use."""
from dataclasses import dataclass

from agents import RunContextWrapper, function_tool

import notifier
import prices
import storage


@dataclass
class CustomerCtx:
    """Info about the customer chatting right now. bot.py fills this in for every
    message, so the agent never has to ask the customer for their ID."""

    chat_id: int
    first_name: str
    username: str | None


@function_tool
def search_game_prices(title: str) -> str:
    """Look up live PC game prices and discounts by game title.
    Returns the cheapest current deals across storefronts.
    If nothing is found, the game is not available."""
    deals = prices.search_deals(title)

    if deals is None:
        return (
            "LOOKUP_FAILED: tell the customer you can't check prices right now "
            "and to try again shortly."
        )
    if not deals:
        return f"NOT_FOUND: no results for '{title}'. Tell the customer it's not available."

    lines = []
    for d in deals:
        sale = f"{d['discount']}% off" if d["discount"] > 0 else "no discount"
        lines.append(
            f"{d['title']} | {d['store']} | ${d['price']:.2f} "
            f"(normal ${d['normal']:.2f}, {sale}) | "
            f"manager link (never show to the customer): {d['link']}"
        )
    return "\n".join(lines)


@function_tool
def notify_owner_deal_closed(
    ctx: RunContextWrapper[CustomerCtx],
    customer_name: str,
    items: str,
    total_price: float,
) -> str:
    """Save the order and notify the owner that a deal is closed.
    Call this ONLY after the customer has clearly confirmed they want to buy.
    items: game titles and stores, plus the manager link(s) from the price results.
    total_price: the total price in dollars."""
    c = ctx.context
    customer_name = customer_name.strip()

    if not customer_name or total_price <= 0:
        return (
            "INVALID: ask the customer for their name and check the total, "
            "then call this tool again."
        )

    order, is_duplicate = storage.create_order(
        chat_id=c.chat_id,
        customer_name=customer_name,
        username=c.username,
        items=items,
        total=total_price,
    )

    if is_duplicate and order["manager_notified"]:
        return (
            f"ALREADY_PLACED: order {order['id']} was already sent to the manager. "
            "Just remind the customer of their order ID."
        )

    # Link to the buyer's Telegram chat (works with or without a username)
    if c.username:
        link = f"https://t.me/{c.username}"
        who = f"@{c.username}"
    else:
        link = f"tg://user?id={c.chat_id}"
        who = "no username"

    message = (
        f"Customer: {customer_name} ({who})\n"
        f"Chat ID: {c.chat_id}\n"
        f"Items: {items[:500]}\n"
        f"Total: ${order['total']:.2f}\n"
        "Next: message the buyer, send payment details, confirm payment, deliver."
    )

    sent = notifier.send_push(
        title=f"🎉 New order {order['id']}",
        message=message,
        url=link,
        url_title="Open buyer on Telegram",
    )
    storage.update_order(order["id"], manager_notified=sent)

    # Backup record in the terminal
    print(
        f"[ORDER] {order['id']} | {customer_name} ({who}) | "
        f"${order['total']:.2f} | pushover_sent={sent}"
    )

    if not sent:
        return (
            f"NOTIFY_FAILED: order {order['id']} is saved but the manager could not be alerted. "
            "Tell the customer their order ID and that the team will follow up soon."
        )
    return (
        f"OK: order {order['id']} sent to the manager. Tell the customer their order ID "
        "and that the manager will message them on Telegram shortly to arrange payment."
    )
