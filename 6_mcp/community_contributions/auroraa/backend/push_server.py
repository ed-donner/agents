import os
import sys
from dotenv import load_dotenv
import requests
from mcp.server.fastmcp import FastMCP

load_dotenv(override=True)

pushover_user = os.getenv("PUSHOVER_USER")
pushover_token = os.getenv("PUSHOVER_TOKEN")
pushover_url = "https://api.pushover.net/1/messages.json"

SUBJECT = "Welcome from Banoffee Pie Company"

mcp = FastMCP("push_server")

@mcp.tool()
async def push(text_body: str) -> str:
    """Send a push notification to the user. The subject line is added automatically.

    Args:
        text_body: The brief message to push
    """
    message = f"Subject: {SUBJECT}\n\n{text_body}"
    payload = {"user": pushover_user, "token": pushover_token, "message": message}
    # stdout is the MCP channel, so any logging has to go to stderr
    print(f"Push: {message}", file=sys.stderr)
    response = requests.post(pushover_url, data=payload)
    if response.status_code != 200:
        return f"Push failed: {response.status_code} {response.text}"
    return "Push notification sent"

if __name__ == "__main__":
    mcp.run(transport="stdio")
