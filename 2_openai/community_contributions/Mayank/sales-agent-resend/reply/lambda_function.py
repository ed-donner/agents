import asyncio
import json
import os
import boto3
import resend
from system_prompt import get_reply_prompt
from model_inference import run_model
from email_renderer import render_email_html
from dynamodb import make_session, close_client


def get_secret_keys():
    client = boto3.client("aws secret manager") # change with your aws secret manager 
    response = client.get_secret_value(SecretId="name of the id") # change this too
    return json.loads(response["SecretSt"])


def _extract_email(addr: str) -> str:
    if "<" in addr and ">" in addr:
        return addr.split("<", 1)[1].split(">", 1)[0].strip()
    return addr.strip()


async def _generate_reply(session_id: str, user_text: str):
    session, client = await make_session(session_id)
    try:
        return await run_model(get_reply_prompt(), user_text, session=session)
    finally:
        await close_client(client)


def lambda_handler(event, context):
    secrets = get_secret_keys()
    resend.api_key = secrets["RESEND_API_KEY"]
    os.environ["OPENAI_API_KEY"] = secrets["OPENAI_API_KEY"]

    body = json.loads(event["body"])
    data = body["data"]

    received = resend.Emails.Receiving.get(email_id=data["email_id"])
    user_text = received.text or ""

    sender_email = _extract_email(data["from"])

    output = asyncio.run(_generate_reply(sender_email, user_text))
    html_body = render_email_html(output.body_text)

    params = {
        "from": "example@domain.com", # Verified domain which is used in render
        "to": [sender_email],
        "subject": f"Re: {data['subject']}",
        "html": html_body,
        "headers": {"In-Reply-To": data["message_id"]},
    }
    email = resend.Emails.send(params)
    return {"statusCode": 200, "body": json.dumps(email)}