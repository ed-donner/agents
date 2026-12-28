"""Sends push notifications to the manager's phone using Pushover."""
import requests

import config

PUSHOVER_URL = "https://api.pushover.net/1/messages.json"


def send_push(title: str, message: str, url: str | None = None, url_title: str | None = None) -> bool:
    """Send a push notification. Returns True if Pushover accepted it."""
    payload = {
        "token": config.PUSHOVER_APP_TOKEN,
        "user": config.PUSHOVER_USER_KEY,
        "title": title[:250],
        "message": message[:1000],
        "priority": 1,
        "sound": "cashregister",
    }
    if url:
        payload["url"] = url
        payload["url_title"] = url_title or "Open"

    try:
        r = requests.post(PUSHOVER_URL, data=payload, timeout=10)

        # Some link types (like tg://user?id=...) may be refused. The alert matters
        # more than the link, so try once more without it.
        if not r.ok and url and r.status_code == 400 and "url" in r.text.lower():
            print("Pushover refused the link, sending without it:", r.text)
            payload.pop("url")
            payload.pop("url_title", None)
            r = requests.post(PUSHOVER_URL, data=payload, timeout=10)

        if not r.ok:
            print("Pushover failed:", r.status_code, r.text)
            return False
        return True
    except requests.RequestException as e:
        print("Pushover error:", e)
        return False
