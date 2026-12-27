"""
Simple, stateful multi-turn SDR conversation manager (with Pydantic SDRReply + guardrails).

Works with any EmailProvider (SmtpImapProvider by default, or Resend/SendGrid later).
Persists thread history in a plain JSON file so it's easy to inspect and later
swap to SQLite/Postgres without changing the SDR agent logic.
"""

from __future__ import annotations

import asyncio
from email.utils import parseaddr
import html
import json
from pathlib import Path
import re
from typing import Any, Awaitable, Callable, Literal
import uuid

from pydantic import BaseModel, Field
from agents import (
    Agent,
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
    Runner,
    trace,
)

try:
    from .email_provider import EmailProvider, InboundEmail, OutboundEmail, SendResult
except ImportError:
    from email_provider import EmailProvider, InboundEmail, OutboundEmail, SendResult  # type: ignore[import-not-found]


OPT_OUT_PHRASES = (
    "unsubscribe",
    "stop emailing",
    "remove me",
    "not interested",
    "no thanks",
    "take me off",
    "do not contact",
)

AUTO_REPLY_HINTS = (
    "out of office",
    "automatic reply",
    "auto-reply",
    "autoreply",
    "mailer-daemon",
    "noreply",
    "no-reply",
)


class SDRReply(BaseModel):
    prospect_intent: Literal["interested", "question", "objection", "opt_out", "unclear"] = Field(
        description="Detected intent of the prospect's latest reply"
    )
    needs_human_handoff: bool = Field(
        description="True if the prospect asks for custom pricing, legal/security docs, or explicitly wants a human"
    )
    reply_body: str = Field(
        description="Plain-text reply body from Alex, SDR at ComplAI (no Subject line, no placeholder brackets)"
    )


def create_sdr_reply_agent(
    model_name: Any = "gpt-5.4-mini",
    input_guardrails: list | None = None,
    output_guardrails: list | None = None,
) -> Agent:
    """Create the conversational SDR agent with structured SDRReply output and optional guardrails."""
    instructions = """
You are Alex, an SDR at ComplAI (AI-powered SOC2 compliance and audit prep SaaS).
You are replying inside an ongoing email thread with a prospect.

Guidelines:
- Read the conversation history and directly answer the prospect's latest message.
- Classify prospect_intent accurately (interested, question, objection, opt_out, or unclear).
- Set needs_human_handoff=True if the prospect asks for custom pricing, legal/security docs, or a human AE.
- Keep reply_body concise (60 to 130 words), friendly, and natural—like a real human SDR.
- Never invent fake pricing tiers, discounts, or customer names. If asked for detailed pricing
  or security docs, offer to share an overview on a quick 15-minute call.
- End with one clear, low-friction next step (e.g., suggesting two time windows for a quick chat).
- Sign off as:
  Alex
  SDR at ComplAI
- Put ONLY the plain-text reply body in reply_body (no 'Subject:' line and no placeholder brackets like [Time]).
""".strip()
    return Agent(
        name="Conversation SDR Agent",
        instructions=instructions,
        model=model_name,
        output_type=SDRReply,
        input_guardrails=input_guardrails or [],
        output_guardrails=output_guardrails or [],
    )


def clean_reply_text(raw_text: str) -> str:
    """Strip quoted previous messages ('On ... wrote:', '>' lines) from an email reply."""
    lines: list[str] = []
    for line in (raw_text or "").splitlines():
        stripped = line.strip()
        if stripped.startswith(">"):
            continue
        if re.match(r"^On .+ wrote:\s*$", stripped, flags=re.IGNORECASE):
            break
        if stripped.startswith("-----Original Message-----"):
            break
        lines.append(line)
    cleaned = "\n".join(lines).strip()
    return cleaned or (raw_text or "").strip()


def text_to_simple_html(text: str) -> str:
    paragraphs = [p.strip() for p in text.strip().split("\n\n") if p.strip()]
    html_parts = [f"<p>{html.escape(p).replace(chr(10), '<br>')}</p>" for p in paragraphs]
    return f"<html><body>{''.join(html_parts)}</body></html>"


def normalize_subject(subject: str) -> str:
    return re.sub(r"^(re|fwd?)\s*:\s*", "", (subject or "").strip(), flags=re.IGNORECASE).strip().lower()


def extract_email_addr(raw: str) -> str:
    _, addr = parseaddr(raw or "")
    return addr.strip().lower()


def is_auto_reply(inbound: InboundEmail) -> bool:
    haystack = f"{inbound.sender} {inbound.subject}".lower()
    return any(hint in haystack for hint in AUTO_REPLY_HINTS)


def is_opt_out(text: str) -> bool:
    lowered = (text or "").lower()
    return any(phrase in lowered for phrase in OPT_OUT_PHRASES)


class JsonThreadStore:
    """Minimal JSON-backed store for SDR threads and processed message IDs."""

    def __init__(self, path: str | Path = "sdr_threads.json") -> None:
        self.path = Path(path)
        self.data = self._load()

    def _load(self) -> dict:
        if self.path.exists():
            return json.loads(self.path.read_text(encoding="utf-8"))
        return {"threads": {}, "processed_message_ids": []}

    def save(self) -> None:
        self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def mark_processed(self, message_id: str | None) -> None:
        if message_id and message_id not in self.data["processed_message_ids"]:
            self.data["processed_message_ids"].append(message_id)
            self.save()

    def is_processed(self, message_id: str | None) -> bool:
        return bool(message_id and message_id in self.data["processed_message_ids"])

    def create_thread(
        self,
        lead_email: str,
        subject: str,
        initial_body: str,
        outbound_message_id: str | None,
        thread_id: str | None = None,
    ) -> str:
        tid = thread_id or f"sdr_{uuid.uuid4().hex[:8]}"
        self.data["threads"][tid] = {
            "thread_id": tid,
            "lead_email": extract_email_addr(lead_email),
            "subject": subject.strip(),
            "status": "active",
            "turn_count": 1,
            "sent_message_ids": [outbound_message_id] if outbound_message_id else [],
            "history": [{"role": "sdr", "text": initial_body.strip()}],
        }
        if outbound_message_id:
            self.mark_processed(outbound_message_id)
        else:
            self.save()
        return tid

    def find_thread(self, inbound: InboundEmail) -> dict | None:
        threads = self.data["threads"]

        # 1. Direct +thread_id match from Reply-To
        if inbound.thread_id and inbound.thread_id in threads:
            return threads[inbound.thread_id]

        # 2. Email header match (In-Reply-To / References)
        ref_ids = set((inbound.references or "").split())
        if inbound.in_reply_to:
            ref_ids.add(inbound.in_reply_to)
        for thread in threads.values():
            if ref_ids.intersection(thread.get("sent_message_ids", [])):
                return thread

        # 3. Fallback: same sender + matching normalized subject
        sender_addr = extract_email_addr(inbound.sender)
        subj_norm = normalize_subject(inbound.subject)
        for thread in threads.values():
            if thread["lead_email"] == sender_addr and normalize_subject(thread["subject"]) == subj_norm:
                return thread

        return None


async def start_sdr_thread(
    provider: EmailProvider,
    store: JsonThreadStore,
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
    thread_id: str | None = None,
) -> tuple[str, SendResult]:
    """Send the initial outreach email and persist a new conversation thread."""
    tid = thread_id or f"sdr_{uuid.uuid4().hex[:8]}"
    outbound = OutboundEmail(
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body or text_to_simple_html(text_body),
        thread_id=tid,
    )
    result = await provider.send(outbound)
    if result.ok:
        store.create_thread(
            lead_email=to_email,
            subject=subject,
            initial_body=text_body,
            outbound_message_id=result.message_id,
            thread_id=tid,
        )
    return tid, result


async def handle_inbound_reply(
    inbound: InboundEmail,
    provider: EmailProvider,
    store: JsonThreadStore,
    reply_agent: Agent,
    max_turns: int = 5,
    on_escalate: Callable[[dict, str], Awaitable[None]] | None = None,
) -> dict:
    """
    Process a single incoming email reply:
    - Idempotency & auto-reply checks
    - Match to existing SDR thread
    - Stop on opt-out or max_turns
    - Generate contextual SDR reply and send via EmailProvider
    """
    if store.is_processed(inbound.message_id):
        return {"action": "skipped", "reason": "already_processed"}

    if is_auto_reply(inbound):
        store.mark_processed(inbound.message_id)
        return {"action": "skipped", "reason": "auto_reply"}

    thread = store.find_thread(inbound)
    if not thread:
        return {"action": "ignored", "reason": "no_matching_thread"}

    store.mark_processed(inbound.message_id)

    if thread["status"] != "active":
        return {"action": "skipped", "reason": f"thread_status_{thread['status']}", "thread_id": thread["thread_id"]}

    clean_body = clean_reply_text(inbound.text_body)
    thread["history"].append({"role": "prospect", "text": clean_body})

    if is_opt_out(clean_body):
        thread["status"] = "closed_opt_out"
        store.save()
        return {"action": "closed", "reason": "opt_out", "thread_id": thread["thread_id"]}

    if thread["turn_count"] >= max_turns:
        thread["status"] = "needs_human"
        store.save()
        if on_escalate:
            await on_escalate(thread, clean_body)
        return {"action": "escalated", "reason": "max_turns_reached", "thread_id": thread["thread_id"]}

    transcript = "\n\n".join(
        f"{'Alex (SDR)' if item['role'] == 'sdr' else 'Prospect'}: {item['text']}"
        for item in thread["history"]
    )
    prompt = (
        f"Prospect email: {thread['lead_email']}\n"
        f"Subject: {thread['subject']}\n\n"
        f"Conversation so far:\n{transcript}\n\n"
        "Write Alex's next reply to keep the conversation moving forward."
    )

    try:
        with trace(f"SDR Reply ({thread['thread_id']})"):
            run_res = await Runner.run(reply_agent, prompt)
    except InputGuardrailTripwireTriggered as exc:
        # Remove the blocked message from history so it does not poison future turns
        thread["history"].pop()
        store.save()
        return {
            "action": "blocked_by_guardrail",
            "guardrail_type": "input",
            "reason": str(exc.guardrail_result.output.output_info),
            "thread_id": thread["thread_id"],
        }
    except OutputGuardrailTripwireTriggered as exc:
        store.save()
        return {
            "action": "blocked_by_guardrail",
            "guardrail_type": "output",
            "reason": str(exc.guardrail_result.output.output_info),
            "thread_id": thread["thread_id"],
        }

    raw_output = run_res.final_output
    if isinstance(raw_output, SDRReply):
        prospect_intent = raw_output.prospect_intent
        if prospect_intent == "opt_out":
            thread["status"] = "closed_opt_out"
            store.save()
            return {
                "action": "closed",
                "reason": "opt_out_detected_by_llm",
                "prospect_intent": prospect_intent,
                "thread_id": thread["thread_id"],
            }
        if raw_output.needs_human_handoff:
            thread["status"] = "needs_human"
            store.save()
            if on_escalate:
                await on_escalate(thread, clean_body)
            return {
                "action": "escalated",
                "reason": "needs_human_handoff",
                "prospect_intent": prospect_intent,
                "thread_id": thread["thread_id"],
            }
        reply_text = raw_output.reply_body.strip()
    else:
        prospect_intent = None
        reply_text = str(raw_output).strip()

    reply_subject = thread["subject"]
    if not reply_subject.lower().startswith("re:"):
        reply_subject = f"Re: {reply_subject}"

    references_chain = " ".join(thread.get("sent_message_ids", [])[-3:] + [inbound.message_id]).strip()
    outbound = OutboundEmail(
        to_email=thread["lead_email"],
        subject=reply_subject,
        text_body=reply_text,
        html_body=text_to_simple_html(reply_text),
        thread_id=thread["thread_id"],
        in_reply_to=inbound.message_id,
        references=references_chain or None,
    )
    send_res = await provider.send(outbound)
    if not send_res.ok:
        store.save()
        return {"action": "send_failed", "error": send_res.error, "thread_id": thread["thread_id"]}

    thread["history"].append({"role": "sdr", "text": reply_text})
    thread["turn_count"] += 1
    if send_res.message_id:
        thread["sent_message_ids"].append(send_res.message_id)
        store.mark_processed(send_res.message_id)
    else:
        store.save()

    return {
        "action": "replied",
        "thread_id": thread["thread_id"],
        "turn_count": thread["turn_count"],
        "prospect_intent": prospect_intent,
        "reply_text": reply_text,
        "message_id": send_res.message_id,
    }


async def poll_and_respond_once(
    provider: EmailProvider,
    store: JsonThreadStore,
    reply_agent: Agent,
    limit: int = 10,
    max_turns: int = 5,
    on_escalate: Callable[[dict, str], Awaitable[None]] | None = None,
) -> list[dict]:
    """Fetch unread replies once and respond to any matching active SDR threads."""
    replies = await provider.fetch_replies(limit=limit)
    outcomes: list[dict] = []
    for inbound in replies:
        outcome = await handle_inbound_reply(
            inbound=inbound,
            provider=provider,
            store=store,
            reply_agent=reply_agent,
            max_turns=max_turns,
            on_escalate=on_escalate,
        )
        outcomes.append(outcome)
    return outcomes


async def run_imap_sdr_loop(
    provider: EmailProvider,
    store: JsonThreadStore,
    reply_agent: Agent,
    poll_interval_sec: int = 15,
    max_polls: int = 12,
    max_turns: int = 5,
    on_escalate: Callable[[dict, str], Awaitable[None]] | None = None,
) -> None:
    """Poll IMAP on a simple async loop and reply automatically until max_polls or no active threads."""
    for poll_num in range(1, max_polls + 1):
        active_count = sum(1 for t in store.data["threads"].values() if t["status"] == "active")
        if active_count == 0:
            print("No active SDR threads left. Stopping loop.")
            return

        print(f"[Poll {poll_num}/{max_polls}] Checking replies for {active_count} active thread(s)...")
        outcomes = await poll_and_respond_once(
            provider=provider,
            store=store,
            reply_agent=reply_agent,
            max_turns=max_turns,
            on_escalate=on_escalate,
        )
        for o in outcomes:
            print("  ->", o)

        if poll_num < max_polls:
            await asyncio.sleep(poll_interval_sec)
