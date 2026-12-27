from dotenv import load_dotenv
import requests
import os
import smtplib
from email.message import EmailMessage
load_dotenv(override=True)


EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_SMTP_SERVER = os.getenv("EMAIL_SMTP_SERVER")
EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD")

# Use email if it is set up in .env, otherwise Pushover. To choose Pushover anyway, add USE_EMAIL=false to .env
email_is_set_up = bool(EMAIL_ADDRESS and EMAIL_SMTP_SERVER and EMAIL_APP_PASSWORD)
USE_EMAIL = email_is_set_up and os.getenv("USE_EMAIL", "true").lower() == "true"
print("Messages will go by email" if USE_EMAIL else "Messages will go to Pushover")

def send_email(subject, text_body, html_body):
    if not email_is_set_up:
        raise ValueError("Set EMAIL_ADDRESS, EMAIL_SMTP_SERVER and EMAIL_APP_PASSWORD in your .env file")
    msg = EmailMessage()
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = EMAIL_ADDRESS
    msg["Subject"] = subject
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(EMAIL_SMTP_SERVER, 587) as server:
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_APP_PASSWORD)
        server.send_message(msg)


pushover_user = os.getenv("PUSHOVER_USER")
pushover_token = os.getenv("PUSHOVER_TOKEN")
pushover_url = "https://api.pushover.net/1/messages.json"

def push(message):
    print(f"Push: {message}")
    payload = {"user": pushover_user, "token": pushover_token, "message": message[:1024]}  # Pushover's limit
    response = requests.post(pushover_url, data=payload)
    if not response.ok:
        raise RuntimeError(f"Pushover error: {response.status_code} {response.text}")

