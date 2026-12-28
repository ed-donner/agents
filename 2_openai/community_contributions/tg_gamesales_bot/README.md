# GameZone Sales Bot 🎮

A Telegram bot with an AI sales agent. Customers chat with it to find **live PC game prices** (Steam, Epic, GOG and more). When a customer confirms a purchase, the bot **saves the order** and sends **a push notification to your phone** with a link to the buyer's Telegram chat. You then take it from there: send payment details, confirm payment, deliver the game.

> **Important:** the bot does **not** take payments and does **not** deliver anything. It finds games, closes the deal in chat, and alerts a human. See [Limitations](#limitations).

---

## How it works

```
Customer ──► Telegram bot ──► AI agent ──► looks up prices (CheapShark)
                                  │
                       customer says "I'll buy it"
                                  │
                                  ▼
                   order saved in data/orders.json
                                  │
                                  ▼
          Pushover alert on the manager's phone
          (with a link to open the buyer's chat)
```

---

## What you need

| Thing | Cost | Why |
|---|---|---|
| A computer that stays on while the bot runs | - | The bot only replies while the script is running |
| **Python 3.10+** (or [uv](https://docs.astral.sh/uv/)) | Free | Runs the code |
| A **Telegram** account | Free | Customers chat with the bot there |
| An **OpenAI API key** with billing enabled | Pay per use | Powers the AI agent |
| A **Pushover** account + phone app | Free trial, then a small one-time fee (check their site) | Sends the alert to your phone |

You do **not** need an account for the price lookup. It uses [CheapShark](https://www.cheapshark.com/api), which is free.

---

## Setup

### 1. Get the code

```bash
git clone <this-repo-url>
cd gamezone-sales-bot
```

(No git? Download the folder as a ZIP, unzip it, and open a terminal inside it.)

### 2. Create your Telegram bot

1. In Telegram, open **@BotFather**.
2. Send `/newbot` and follow the questions.
3. Copy the **bot token** it gives you (looks like `123456789:AAF...`).

### 3. Get an OpenAI API key

1. Go to [platform.openai.com](https://platform.openai.com), create an API key, and make sure billing is set up.
2. Copy the key (starts with `sk-`).

### 4. Set up Pushover

1. Create an account at [pushover.net](https://pushover.net) and install the **Pushover app** on your phone. Log in there.
2. On the Pushover website, copy your **User Key** (shown at the top of your dashboard).
3. Go to [pushover.net/apps/build](https://pushover.net/apps/build), name the app (for example `Sales Bot`), and create it.
4. Copy the **API Token** it shows you.

You now have **two different codes**. Don't mix them up:

| Code | What it is |
|---|---|
| **User Key** | You (who receives the alert) |
| **API Token** | Your bot app (who sends the alert) |

### 5. Fill in your settings

Copy the example settings file:

```bash
# Mac / Linux
cp _.env.example .env

# Windows (Command Prompt)
copy _.env.example .env
```

Open the new **`.env`** file and fill in every empty value:

```
TELEGRAM_BOT_TOKEN=123456789:AAF...
OPENAI_API_KEY=sk-...
PUSHOVER_USER_KEY=...
PUSHOVER_APP_TOKEN=...
CONTACT_EMAIL=you@example.com
```

Rules: no quotes, no spaces around `=`, and the file must be named exactly `.env` (not `.env.txt`).

> 🔒 **Never share or upload your `.env` file.** Anyone with these keys can use your bot and your OpenAI account. If a key leaks, replace it right away (Telegram: `/revoke` in @BotFather. OpenAI and Pushover: create a new key on their websites).

### 6. Install

**With uv (recommended):**

```bash
uv sync
```

**With plain pip:**

```bash
python -m venv .venv

# Mac / Linux
source .venv/bin/activate
# Windows
.venv\Scripts\activate

pip install -r requirements.txt
```

### 7. Run the bot

```bash
uv run bot.py
```

(or `python bot.py` if you used pip)

You should see something like:

```
Loaded 30 stores
GameZone sales bot is running... (press Ctrl+C to stop)
```

Keep this window open. The bot only works while it's running. Press **Ctrl+C** to stop.

> Run **only one copy** at a time. Two copies using the same bot token will conflict.

### 8. Test it

You can test with **one Telegram account**. The alert goes to your Pushover app, so you can be both the customer and the manager.

1. Open your bot in Telegram and tap **Start**. You should see the welcome message.
2. Ask: `How much is Hades?` You should get a list of prices with store names.
3. Ask for a made-up game, like `Zorbo Quest 99`. The bot should say it isn't available.
4. Say you want to buy a game, give a name, and confirm.
5. Your phone should buzz with **"New order ORD-1001"**. Tap **Open buyer on Telegram** to jump to the chat.

---

## Managing orders

Every confirmed order is saved in `data/orders.json`. Use the built-in viewer to see them and update their status:

```bash
uv run orders_cli.py list              # all orders
uv run orders_cli.py list pending      # only pending ones
uv run orders_cli.py paid ORD-1001     # mark as paid
uv run orders_cli.py delivered ORD-1001
uv run orders_cli.py cancelled ORD-1001
```

(Use `python orders_cli.py ...` if you installed with pip.)

If an order shows **"The manager was NOT alerted"**, the push notification failed for that order. Contact the buyer yourself. The chat ID is shown so you can find them.

**Typical flow for each order:**

1. Alert arrives on your phone.
2. **Check the price is still correct** (open the link in the order's items). Store prices change.
3. Message the buyer on Telegram and send your payment details.
4. When payment arrives, run `paid ORD-xxxx`.
5. Deliver the game, then run `delivered ORD-xxxx`.

---

## Settings

All settings go in `.env`.

| Setting | Required? | What it does |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Yes | Your bot's token from @BotFather |
| `OPENAI_API_KEY` | Yes | Your OpenAI key |
| `PUSHOVER_USER_KEY` | Yes | Your Pushover user key |
| `PUSHOVER_APP_TOKEN` | Yes | Your Pushover app token |
| `CONTACT_EMAIL` | Yes | Sent to the price API so they know who is calling (it rejects anonymous requests) |
| `OPENAI_MODEL` | No | Which AI model to use. Default `gpt-4o-mini`. Use any chat model your account can access that supports tools |
| `STORE_NAME` | No | Your store name, shown to customers. Default `GameZone` |
| `MARKUP_PERCENT` | No | Margin added on top of store prices. `0` = none, `10` = +10%. Default `0` |
| `MAX_MESSAGES_PER_MINUTE` | No | Limit per customer, to protect your OpenAI bill. Default `10` |

After changing `.env`, **stop and restart the bot**.

---

## Project files

| File | What it does |
|---|---|
| `bot.py` | Starts the bot, handles Telegram messages, sets up the AI agent and its instructions |
| `tools.py` | The two things the agent can do: look up prices, and close a deal |
| `prices.py` | Talks to the CheapShark price API |
| `notifier.py` | Sends the Pushover alert |
| `storage.py` | Saves and loads orders in `data/orders.json` |
| `orders_cli.py` | The manager's order viewer |
| `config.py` | Reads `.env` and checks that nothing is missing |
| `.env.example` | Template for your settings |

Want to change **how the agent talks or behaves**? Edit `INSTRUCTIONS` in `bot.py`.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Missing setting: ...` when starting | That value is empty or missing in `.env`. Check the file name and spelling |
| `telegram.ext could not be resolved` | You installed the wrong package. Remove `telegram` and install `python-telegram-bot` |
| Prices show "Unknown store" and you see `Missing or generic User-Agent` | Set `CONTACT_EMAIL` in `.env` to a real email |
| `Conflict: terminated by other getUpdates request` | Another copy of the bot is running. Stop it (check other terminals) |
| Bot doesn't reply at all | Is the script still running? Did you tap **Start** in the right bot? |
| No phone alert, and the terminal says `Pushover failed: 400` | Your User Key and API Token are probably swapped or mistyped |
| Alert arrives but the link doesn't open the chat | See the note below |
| `RuntimeError: This event loop is already running` | You're running it in a Jupyter notebook. Run it as a normal file instead |

**About the "Open buyer on Telegram" link:** if the customer has a Telegram username, the link always works. If they don't, the link uses their numeric ID, which Telegram sometimes refuses to open depending on your device and their privacy settings. When that happens, the alert still shows their name and chat ID, but you may need another way to reach them.

---

## Limitations

Please read these before using this with real customers.

- **No payments.** Payment and delivery are manual.
- **The agent can make mistakes.** AI models sometimes do, including with arithmetic on totals. The manager should always check the order and the current price before asking for payment.
- **Prices come from a third party** ([CheapShark](https://www.cheapshark.com/api)) in US dollars. They can change at any time and may not match local or regional prices. Check their API documentation and terms, and don't hammer their servers.
- **PC games only.** Nothing for PlayStation, Xbox or Nintendo stores.
- **One manager, one phone.** There's no multi-user setup.
- **Conversations are kept in memory.** If you restart the bot, customers' chat history resets (saved orders are kept).
- **Orders are a JSON file.** Fine for a small shop. The bot and `orders_cli.py` save immediately, but it isn't a real database.
- **Be honest with your customers.** The bot is an AI, and your store is a reseller or middleman. Make sure that's clear to buyers, and follow the rules of the stores and any laws that apply to you.

---

## Security and privacy

- `.env` holds your secrets. It is listed in `.gitignore`, so git won't upload it. Don't remove that line.
- `data/orders.json` contains **customer names and Telegram IDs**. It is also in `.gitignore`. Don't upload it, and keep it private.
- Never paste your keys into chats, screenshots, or issues.
- The bot asks the AI never to request card details. Don't collect them in the chat yourself either. Use a proper payment provider or a method you trust.

---

## Contributing

Contributions are welcome. Good ways to start:

1. Fork the repo and make a branch.
2. Make one focused change.
3. Test it by running the bot with your own keys.
4. Open a pull request that explains what you changed and why.

**Ideas for contributors:**

- [ ] Tests (for example with `pytest`) for `storage.py` and `prices.py`
- [ ] Manager commands inside Telegram (`/orders`, `/paid`, `/delivered`) so no terminal is needed
- [ ] Relay messages between buyer and manager through the bot, for buyers without a username
- [ ] Save conversation history so it survives restarts, and trim long histories
- [ ] Payment links (for example Paystack or Flutterwave) with automatic payment confirmation
- [ ] Other notification options (email, Telegram message to the manager, Discord)
- [ ] Support for more than one manager
- [ ] Regional pricing and currency conversion
- [ ] Docker file and deployment guide (VPS, Railway, etc.)
- [ ] Translate the welcome message and agent instructions

---

## Credits

- Price data: [CheapShark](https://www.cheapshark.com/api)
- AI: [OpenAI Agents SDK](https://github.com/openai/openai-agents-python)
- Telegram: [python-telegram-bot](https://python-telegram-bot.org)
- Alerts: [Pushover](https://pushover.net)

This project is not affiliated with or endorsed by any of the above, or by Steam, Epic Games, or GOG.


Tested with Python 3.12, `openai-agents` 0.30, `python-telegram-bot` 22.8.
