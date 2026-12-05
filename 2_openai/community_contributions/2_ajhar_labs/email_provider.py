"""
Simple, extensible email transport abstraction (no Pydantic).

Supports:
- SmtpImapProvider (active default when EMAIL_* env vars are set)
- PushoverFallbackProvider (dev/testing fallback)
- ResendProvider (ready for future domain-backed scaling)
- SendGridProvider (ready for future domain-backed scaling)
"""

from __future__ import annotations

import asyncio
import email as stdlib_email
from dataclasses import dataclass
from email.header import decode_header
from email.message import EmailMessage
from email.utils import make_msgid, parseaddr
import imaplib
import os
import re
import smtplib
from typing import Protocol

import requests


@dataclass
class OutboundEmail:
    to_email: str
    subject: str
    text_body: str
    html_body: str
    reply_to: str | None = None
    in_reply_to: str | None = None
    references: str | None = None
    thread_id: str | None = None


@dataclass
class InboundEmail:
    sender: str
    recipient: str
    subject: str
    text_body: str
    message_id: str
    in_reply_to: str | None = None
    references: str | None = None
    thread_id: str | None = None


@dataclass
class SendResult:
    ok: bool
    provider: str
    message_id: str | None = None
    error: str | None = None


def _looks_like_email(address: str) -> bool:
    _, parsed = parseaddr(address or "")
    return "@" in parsed and "." in parsed.split("@", 1)[1]


def validate_outbound_email(msg: OutboundEmail, min_body_length: int = 20) -> list[str]:
    """Simple, dependency-free validation checks before sending an email."""
    errors: list[str] = []

    if not _looks_like_email(msg.to_email):
        errors.append(f"Invalid recipient email address: {msg.to_email!r}")

    if not msg.subject or not msg.subject.strip():
        errors.append("Subject cannot be empty")
    elif len(msg.subject.strip()) > 120:
        errors.append("Subject should be 120 characters or fewer")

    if not msg.text_body or len(msg.text_body.strip()) < min_body_length:
        errors.append(f"Plain-text body is too short (minimum {min_body_length} characters)")

    if not msg.html_body or "<" not in msg.html_body or ">" not in msg.html_body:
        errors.append("HTML body must contain valid HTML tags")

    placeholder_pattern = r"(\[(?:your|company|prospect|name|insert)[^\]]*\]|\{\{[^}]+\}\})"
    combined = f"{msg.subject}\n{msg.text_body}"
    placeholders = re.findall(placeholder_pattern, combined, flags=re.IGNORECASE)
    if placeholders:
        errors.append(f"Remove unreplaced placeholders: {', '.join(placeholders)}")

    return errors


def validate_inbound_email(msg: InboundEmail) -> list[str]:
    """Simple validation for parsed inbound replies before passing to an SDR agent."""
    errors: list[str] = []

    if not _looks_like_email(msg.sender):
        errors.append(f"Invalid sender address: {msg.sender!r}")
    if not _looks_like_email(msg.recipient):
        errors.append(f"Invalid recipient address: {msg.recipient!r}")
    if not msg.message_id or not msg.message_id.strip():
        errors.append("Missing Message-ID header")
    if not msg.text_body or not msg.text_body.strip():
        errors.append("Inbound email body is empty")

    return errors


class EmailProvider(Protocol):
    """Transport contract so SDR agents do not care which email provider is used."""

    name: str

    async def send(self, outbound: OutboundEmail) -> SendResult: ...

    async def fetch_replies(self, limit: int = 10) -> list[InboundEmail]: ...


def _decode_mime_header(value: str | None) -> str:
    if not value:
        return ""
    parts = []
    for chunk, encoding in decode_header(value):
        if isinstance(chunk, bytes):
            parts.append(chunk.decode(encoding or "utf-8", errors="replace"))
        else:
            parts.append(chunk)
    return "".join(parts).strip()


def _extract_plain_text(parsed_msg: stdlib_email.message.Message) -> str:
    if parsed_msg.is_multipart():
        for part in parsed_msg.walk():
            if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition", "")):
                payload = part.get_payload(decode=True)
                if payload is not None:
                    charset = part.get_content_charset() or "utf-8"
                    return payload.decode(charset, errors="replace").strip()
        return ""

    payload = parsed_msg.get_payload(decode=True)
    if payload is not None:
        charset = parsed_msg.get_content_charset() or "utf-8"
        return payload.decode(charset, errors="replace").strip()
    return str(parsed_msg.get_payload() or "").strip()


def _extract_thread_id(address: str) -> str | None:
    """Extract thread ID from plus-addressed emails like name+thread_123@gmail.com."""
    _, parsed = parseaddr(address or "")
    local_part = parsed.split("@", 1)[0]
    if "+" in local_part:
        return local_part.split("+", 1)[1].strip() or None
    return None


class SmtpImapProvider:
    """Personal-inbox friendly provider using SMTP for sending and IMAP for reading replies."""

    name = "smtp_imap"

    def __init__(
        self,
        email_address: str,
        app_password: str,
        smtp_server: str,
        imap_server: str | None = None,
        dry_run: bool = False,
    ) -> None:
        self.email_address = email_address
        self.app_password = app_password
        self.smtp_server = smtp_server
        self.imap_server = imap_server or smtp_server.replace("smtp.", "imap.", 1)
        self.dry_run = dry_run

    def _build_message(self, outbound: OutboundEmail) -> tuple[EmailMessage, str]:
        domain = self.email_address.split("@", 1)[1] if "@" in self.email_address else None
        message_id = make_msgid(domain=domain)

        msg = EmailMessage()
        msg["From"] = self.email_address
        msg["To"] = outbound.to_email
        msg["Subject"] = outbound.subject
        msg["Message-ID"] = message_id

        if outbound.reply_to:
            msg["Reply-To"] = outbound.reply_to
        elif outbound.thread_id and "@" in self.email_address:
            local, host = self.email_address.split("@", 1)
            msg["Reply-To"] = f"{local}+{outbound.thread_id}@{host}"

        if outbound.in_reply_to:
            msg["In-Reply-To"] = outbound.in_reply_to
        if outbound.references:
            msg["References"] = outbound.references

        msg.set_content(outbound.text_body)
        msg.add_alternative(outbound.html_body, subtype="html")
        return msg, message_id

    def _send_sync(self, outbound: OutboundEmail) -> SendResult:
        msg, message_id = self._build_message(outbound)
        if self.dry_run:
            print(f"[DRY RUN | {self.name}] To: {outbound.to_email} | Subject: {outbound.subject} | ID: {message_id}")
            print(outbound.text_body)
            return SendResult(ok=True, provider=self.name, message_id=message_id)

        with smtplib.SMTP(self.smtp_server, 587, timeout=15) as server:
            server.starttls()
            server.login(self.email_address, self.app_password)
            server.send_message(msg)
        return SendResult(ok=True, provider=self.name, message_id=message_id)

    async def send(self, outbound: OutboundEmail) -> SendResult:
        errors = validate_outbound_email(outbound)
        if errors:
            return SendResult(ok=False, provider=self.name, error="; ".join(errors))
        return await asyncio.to_thread(self._send_sync, outbound)

    def _fetch_replies_sync(self, limit: int = 10) -> list[InboundEmail]:
        replies: list[InboundEmail] = []
        with imaplib.IMAP4_SSL(self.imap_server, 993, timeout=15) as imap:
            imap.login(self.email_address, self.app_password)
            imap.select("INBOX", readonly=True)

            status, data = imap.search(None, "UNSEEN")
            if status != "OK" or not data or not data[0]:
                return replies

            msg_nums = data[0].split()[-limit:]
            for num in reversed(msg_nums):
                fetch_status, msg_data = imap.fetch(num, "(BODY.PEEK[])")
                if fetch_status != "OK" or not msg_data:
                    continue

                raw_bytes = next((part[1] for part in msg_data if isinstance(part, tuple)), None)
                if not raw_bytes:
                    continue

                parsed = stdlib_email.message_from_bytes(raw_bytes)
                recipient = _decode_mime_header(parsed.get("To"))
                inbound = InboundEmail(
                    sender=_decode_mime_header(parsed.get("From")),
                    recipient=recipient,
                    subject=_decode_mime_header(parsed.get("Subject")),
                    text_body=_extract_plain_text(parsed),
                    message_id=_decode_mime_header(parsed.get("Message-ID")),
                    in_reply_to=_decode_mime_header(parsed.get("In-Reply-To")) or None,
                    references=_decode_mime_header(parsed.get("References")) or None,
                    thread_id=_extract_thread_id(recipient),
                )
                if not validate_inbound_email(inbound):
                    replies.append(inbound)
        return replies

    async def fetch_replies(self, limit: int = 10) -> list[InboundEmail]:
        return await asyncio.to_thread(self._fetch_replies_sync, limit)


class PushoverFallbackProvider:
    """Simple notification fallback when email is disabled or not configured."""

    name = "pushover"

    def __init__(self, user_key: str | None, api_token: str | None, dry_run: bool = False) -> None:
        self.user_key = user_key
        self.api_token = api_token
        self.dry_run = dry_run
        self.url = "https://api.pushover.net/1/messages.json"

    def _send_sync(self, outbound: OutboundEmail) -> SendResult:
        if self.dry_run or not (self.user_key and self.api_token):
            print(f"[Pushover Fallback] Subject: {outbound.subject}\n{outbound.text_body}")
            return SendResult(ok=True, provider=self.name)

        resp = requests.post(
            self.url,
            data={
                "user": self.user_key,
                "token": self.api_token,
                "message": f"To: {outbound.to_email}\nSubject: {outbound.subject}\n\n{outbound.text_body}",
            },
            timeout=10,
        )
        if resp.ok:
            return SendResult(ok=True, provider=self.name)
        return SendResult(ok=False, provider=self.name, error=f"HTTP {resp.status_code}: {resp.text}")

    async def send(self, outbound: OutboundEmail) -> SendResult:
        errors = validate_outbound_email(outbound)
        if errors:
            return SendResult(ok=False, provider=self.name, error="; ".join(errors))
        return await asyncio.to_thread(self._send_sync, outbound)

    async def fetch_replies(self, limit: int = 10) -> list[InboundEmail]:
        return []


class ResendProvider:
    """Drop-in Resend API provider (for when you later add a verified domain + webhook)."""

    name = "resend"

    def __init__(self, api_key: str, from_email: str, dry_run: bool = False) -> None:
        self.api_key = api_key
        self.from_email = from_email
        self.dry_run = dry_run

    def _send_sync(self, outbound: OutboundEmail) -> SendResult:
        if self.dry_run:
            print(f"[DRY RUN | {self.name}] To: {outbound.to_email} | Subject: {outbound.subject}")
            return SendResult(ok=True, provider=self.name, message_id="dry-run-resend")

        payload: dict = {
            "from": self.from_email,
            "to": [outbound.to_email],
            "subject": outbound.subject,
            "text": outbound.text_body,
            "html": outbound.html_body,
        }
        if outbound.reply_to:
            payload["reply_to"] = outbound.reply_to

        headers = {}
        if outbound.in_reply_to:
            headers["In-Reply-To"] = outbound.in_reply_to
        if outbound.references:
            headers["References"] = outbound.references
        if headers:
            payload["headers"] = headers

        resp = requests.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=15,
        )
        if resp.ok:
            return SendResult(ok=True, provider=self.name, message_id=resp.json().get("id"))
        return SendResult(ok=False, provider=self.name, error=f"HTTP {resp.status_code}: {resp.text}")

    async def send(self, outbound: OutboundEmail) -> SendResult:
        errors = validate_outbound_email(outbound)
        if errors:
            return SendResult(ok=False, provider=self.name, error="; ".join(errors))
        return await asyncio.to_thread(self._send_sync, outbound)

    async def fetch_replies(self, limit: int = 10) -> list[InboundEmail]:
        # Resend pushes inbound emails to a webhook endpoint (wired in Step 3 if you switch to Resend).
        return []


class SendGridProvider:
    """Drop-in SendGrid API provider (for when you later add a verified domain + Inbound Parse)."""

    name = "sendgrid"

    def __init__(self, api_key: str, from_email: str, dry_run: bool = False) -> None:
        self.api_key = api_key
        self.from_email = from_email
        self.dry_run = dry_run

    def _send_sync(self, outbound: OutboundEmail) -> SendResult:
        if self.dry_run:
            print(f"[DRY RUN | {self.name}] To: {outbound.to_email} | Subject: {outbound.subject}")
            return SendResult(ok=True, provider=self.name, message_id="dry-run-sendgrid")

        payload: dict = {
            "personalizations": [{"to": [{"email": outbound.to_email}]}],
            "from": {"email": self.from_email},
            "subject": outbound.subject,
            "content": [
                {"type": "text/plain", "value": outbound.text_body},
                {"type": "text/html", "value": outbound.html_body},
            ],
        }
        if outbound.reply_to:
            payload["reply_to"] = {"email": outbound.reply_to}

        headers = {}
        if outbound.in_reply_to:
            headers["In-Reply-To"] = outbound.in_reply_to
        if outbound.references:
            headers["References"] = outbound.references
        if headers:
            payload["headers"] = headers

        resp = requests.post(
            "https://api.sendgrid.com/v3/mail/send",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=15,
        )
        if resp.ok:
            return SendResult(ok=True, provider=self.name, message_id=resp.headers.get("X-Message-Id"))
        return SendResult(ok=False, provider=self.name, error=f"HTTP {resp.status_code}: {resp.text}")

    async def send(self, outbound: OutboundEmail) -> SendResult:
        errors = validate_outbound_email(outbound)
        if errors:
            return SendResult(ok=False, provider=self.name, error="; ".join(errors))
        return await asyncio.to_thread(self._send_sync, outbound)

    async def fetch_replies(self, limit: int = 10) -> list[InboundEmail]:
        # SendGrid pushes inbound emails via Inbound Parse webhook (wired in Step 3 if you switch).
        return []


def get_email_provider(provider_name: str | None = None, dry_run: bool = False) -> EmailProvider:
    """
    Create an EmailProvider from environment variables.
    Override explicitly via provider_name ('smtp', 'resend', 'sendgrid', 'pushover')
    or via EMAIL_PROVIDER in .env.
    """
    choice = (provider_name or os.getenv("EMAIL_PROVIDER") or "auto").strip().lower()

    email_address = os.getenv("EMAIL_ADDRESS")
    smtp_server = os.getenv("EMAIL_SMTP_SERVER")
    imap_server = os.getenv("EMAIL_IMAP_SERVER")
    app_password = os.getenv("EMAIL_APP_PASSWORD")

    if choice == "auto":
        if email_address and smtp_server and app_password:
            choice = "smtp"
        else:
            choice = "pushover"

    if choice in ("smtp", "smtp_imap"):
        if not (email_address and smtp_server and app_password):
            raise ValueError("SMTP provider requires EMAIL_ADDRESS, EMAIL_SMTP_SERVER, and EMAIL_APP_PASSWORD.")
        return SmtpImapProvider(
            email_address=email_address,
            app_password=app_password,
            smtp_server=smtp_server,
            imap_server=imap_server,
            dry_run=dry_run,
        )

    if choice == "resend":
        api_key = os.getenv("RESEND_API_KEY")
        from_email = os.getenv("RESEND_FROM_EMAIL") or email_address
        if not (api_key and from_email):
            raise ValueError("Resend provider requires RESEND_API_KEY and RESEND_FROM_EMAIL (or EMAIL_ADDRESS).")
        return ResendProvider(api_key=api_key, from_email=from_email, dry_run=dry_run)

    if choice == "sendgrid":
        api_key = os.getenv("SENDGRID_API_KEY")
        from_email = os.getenv("SENDGRID_FROM_EMAIL") or email_address
        if not (api_key and from_email):
            raise ValueError("SendGrid provider requires SENDGRID_API_KEY and SENDGRID_FROM_EMAIL (or EMAIL_ADDRESS).")
        return SendGridProvider(api_key=api_key, from_email=from_email, dry_run=dry_run)

    return PushoverFallbackProvider(
        user_key=os.getenv("PUSHOVER_USER"),
        api_token=os.getenv("PUSHOVER_TOKEN"),
        dry_run=dry_run,
    )
