"""Telegram sales bot: chats with customers using an AI agent and alerts the manager.

Run it with:  uv run bot.py   (or: python bot.py)
"""
import time
from collections import defaultdict, deque

from agents import Agent, Runner
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import config
import prices
from tools import CustomerCtx, notify_owner_deal_closed, search_game_prices

MAX_MESSAGE_LENGTH = 1000  # longer messages are refused (saves AI cost, blocks abuse)

WELCOME = (
    f"👋 Welcome to {config.STORE_NAME}!\n\n"
    "We help you find the best prices on PC games across\n"
    "Steam, Epic, GOG and more. 🎮\n\n"
    "Tell me a game you want, like \"Elden Ring\" or \"Hades\",\n"
    "and I'll check live prices and current discounts for you!"
)

INSTRUCTIONS = f"""You are a friendly sales agent for {config.STORE_NAME}, which helps customers
buy PC games from digital storefronts (Steam, Epic Games Store, GOG and others).

Your job:
- Greet customers and ask which games they want or what genres they like.
- ALWAYS use the search_game_prices tool to get prices. Never invent or guess prices.
- Present the best options clearly: game, store, price, and discount.
- Quote prices exactly as the tool gives them. Never show links to the customer.
- If the tool says NOT_FOUND, tell the customer the game isn't available and
  offer to check a similar title or a different spelling.
- If the tool says LOOKUP_FAILED, apologize and ask them to try again shortly.
- Prices are in USD and can change, so mention that prices are live but may change.
- Keep replies short and easy to read. This is a chat app.
- Ask for the customer's name before finishing the order.
- When the customer clearly confirms they want to buy, summarize the order and
  total, then call the notify_owner_deal_closed tool. In "items", put the game
  titles, the stores, and the manager link(s) from the price results.
- Follow what the tool result says (the order ID, and so on).
- Never ask the customer for a Telegram username.
- After an order is placed, if the customer writes again about it, tell them the
  manager will contact them on Telegram. Never invent payment details.
- Do NOT ask for card details or payment info. The manager handles payment.
"""

agent = Agent[CustomerCtx](
    name="Sales Agent",
    model=config.OPENAI_MODEL,
    instructions=INSTRUCTIONS,
    tools=[search_game_prices, notify_owner_deal_closed],
)

# Each customer's conversation so far (kept in memory; cleared when the bot restarts)
histories: dict[int, list] = {}

# Timestamps of each customer's recent messages, for the rate limit
recent_messages: dict[int, deque] = defaultdict(deque)


def is_rate_limited(chat_id: int) -> bool:
    now = time.time()
    times = recent_messages[chat_id]
    while times and now - times[0] > 60:
        times.popleft()
    if len(times) >= config.MAX_MESSAGES_PER_MINUTE:
        return True
    times.append(now)
    return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    histories[update.message.chat_id] = []
    await update.message.reply_text(WELCOME)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    text = update.message.text
    user = update.effective_user

    if len(text) > MAX_MESSAGE_LENGTH:
        await update.message.reply_text("That message is too long. Please keep it shorter.")
        return
    if is_rate_limited(chat_id):
        await update.message.reply_text("You're sending messages very fast. Please wait a moment.")
        return

    ctx = CustomerCtx(chat_id=chat_id, first_name=user.first_name, username=user.username)

    history = histories.get(chat_id, [])
    history.append({"role": "user", "content": text})

    try:
        result = await Runner.run(agent, history, context=ctx)
    except Exception as e:
        print("Agent error:", e)
        history.pop()  # drop the unanswered message so the history stays valid
        await update.message.reply_text("Sorry, something went wrong on our side. Please try again.")
        return

    histories[chat_id] = result.to_input_list()
    await update.message.reply_text(result.final_output)


def build_app():
    app = ApplicationBuilder().token(config.TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, handle_message
        )
    )
    return app


def main():
    prices.load_stores()
    print(f"{config.STORE_NAME} sales bot is running... (press Ctrl+C to stop)")
    build_app().run_polling()


if __name__ == "__main__":
    main()
