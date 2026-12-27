from mcp.server.fastmcp import FastMCP
from typing import Literal
from dotenv import load_dotenv
import httpx
import os


load_dotenv(override=True)

Sound = Literal[
    "pushover", "bike", "bugle", "cashregister", "classical", "cosmic",
    "falling", "gamelan", "incoming", "intermission", "magic", "mechanical",
    "pianobar", "siren", "spacealarm", "tugboat", "alien", "climb",
    "persistent", "echo", "updown", "vibrate", "none",
]

pushover_user = os.getenv("PUSHOVER_USER")
pushover_token = os.getenv("PUSHOVER_TOKEN")
pushover_url = "https://api.pushover.net/1/messages.json"

async def push(message: str, sound: Sound = "pushover") -> str:
    payload = {"user": pushover_user, "token": pushover_token, "message": message[:1024], "sound": sound}
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(pushover_url, data=payload)     
        if not response.is_success:
            return f"Unable to send notification due to Pushover error: {response.status_code} {response.text}"
        else:
            return "Notification sent successfully."


mcp = FastMCP("notification_server")

@mcp.tool(title="Send Push Notification")
async def send_push_notification(message: str, sound: Sound = "pushover") -> str:
    """Send a push notification to the user.

    Args:
        message: The content of the notification message.
        sound: Optional Pushover notification sound name (defaults to 'pushover').
    """
    return await push(message, sound)

if __name__ == "__main__":
    mcp.run(transport='stdio')