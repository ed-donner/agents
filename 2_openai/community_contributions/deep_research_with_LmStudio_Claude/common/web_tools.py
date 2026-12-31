"""Herramientas web independientes del SDK de agentes."""
import os
from threading import Lock
from typing import Dict

import resend


def email_enabled() -> bool:
    return os.getenv("ENABLE_EMAIL", "false").strip().lower() in {"1", "true", "yes"}


def send_html_email(subject: str, html_body: str) -> Dict[str, str]:
    """Envía un correo HTML mediante Resend al destinatario preconfigurado."""
    print("[DEBUG] Ejecutando herramienta Resend")
    if not email_enabled():
        print("[DEBUG] Envío desactivado: ENABLE_EMAIL=false.")
        raise RuntimeError("Envío desactivado: ENABLE_EMAIL=false.")

    api_key = os.getenv("RESEND_API_KEY")
    sender = os.getenv("EMAIL_FROM", "ComplAI <onboarding@resend.dev>").strip()
    recipient = os.getenv("EMAIL_TO", "").strip()
    if not all((api_key, sender, recipient)):
        raise RuntimeError("Configura RESEND_API_KEY, EMAIL_FROM y EMAIL_TO.")
    if not subject.strip() or not html_body.strip():
        raise ValueError("El asunto y el cuerpo HTML no pueden estar vacíos.")

    resend.api_key = api_key
    response = resend.Emails.send({
        "from": sender,
        "to": [recipient],
        "subject": subject,
        "html": html_body,
    })

    email_id = response.get("id")
    if not email_id:
        raise RuntimeError("Resend no devolvió un identificador de correo.")
    return {"status": "success", "email_id": str(email_id)}


class EmailSendOnce:
    """Estado de un informe: máximo un intento de envío, aun con tool calls repetidas."""

    def __init__(self):
        self._lock = Lock()
        self._attempted = False
        self.receipt: Dict[str, str] | None = None

    def send(self, subject: str, html_body: str) -> Dict[str, str]:
        with self._lock:
            if self.receipt is not None:
                # Devuelve el recibo original sin reenviar.
                return self.receipt
            if self._attempted:
                raise RuntimeError("Ya se intentó el envío. No repetir.")
            self._attempted = True
            self.receipt = send_html_email(subject, html_body)
            return self.receipt
