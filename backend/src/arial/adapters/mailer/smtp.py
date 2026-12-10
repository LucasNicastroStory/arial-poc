"""SMTP mailer for the local mail catcher. Used from F3 (outreach)."""

from __future__ import annotations

import smtplib
from email.message import EmailMessage

from arial.application.ports import OutboundEmail, SentReceipt
from arial.config import LOCAL_MAIL_HOSTS, Settings


class SmtpMailer:
    def __init__(self, settings: Settings) -> None:
        if settings.arial_env != "prod" and settings.smtp_host not in LOCAL_MAIL_HOSTS:
            raise ValueError("Refusing a non-local SMTP host outside production.")
        self._host, self._port = settings.smtp_host, settings.smtp_port

    def send(self, message: OutboundEmail, idempotency_key: str) -> SentReceipt:
        msg = EmailMessage()
        msg["From"] = f"{message.from_name} <{message.from_address}>"
        msg["To"] = f"{message.to_name} <{message.to_address}>"
        msg["Subject"] = message.subject
        msg["Message-ID"] = f"<{idempotency_key}@arial.demo>"
        msg.set_content(message.body)
        with smtplib.SMTP(self._host, self._port, timeout=10) as smtp:
            smtp.send_message(msg)
        return SentReceipt(message_id=msg["Message-ID"])
