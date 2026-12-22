import asyncio
import json
import os
import boto3
import resend
from system_prompt import get_first_email_prompt, get_first_email_user_prompt
from model_inference import run_model
from email_renderer import render_email_html
from dynamodb import make_session, close_client


def get_secret_keys():
    client = boto3.client("aws secret manager") # change with your aws secret manager 
    response = client.get_secret_value(SecretId="name of the id") # change this too
    return json.loads(response["SecretSt"])


async def _send_first(to_email: str, name: str):
    session, client = await make_session(to_email)
    try:
        return await run_model(
            get_first_email_prompt(),
            get_first_email_user_prompt(name),
            session=session,
        )
    finally:
        await close_client(client)


def lambda_handler(event, context):
    secrets = get_secret_keys()
    resend.api_key = secrets["RESEND_API_KEY"]
    os.environ["OPENAI_API_KEY"] = secrets["OPENAI_API_KEY"]

    name = event["name"]
    to_email = event["to"]

    output = asyncio.run(_send_first(to_email, name))
    html_body = render_email_html(output.body_text)

    params = {
        "from": "example@domain.com", # Verified domain which is used in render
        "to": [to_email],
        "subject": output.subject,
        "html": html_body,
    }
    email = resend.Emails.send(params)
    return {"statusCode": 200, "body": json.dumps(email)}
