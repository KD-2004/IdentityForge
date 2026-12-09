"""Mailpit SMTP connector for lifecycle, approval, and certification notifications."""

from __future__ import annotations

import smtplib
from email.message import EmailMessage

from app.core.config import get_settings


class MailpitNotifier:
    def __init__(self) -> None:
        settings = get_settings()
        self.host = settings.smtp_host
        self.port = settings.smtp_port

    def send_email(self, *, to_email: str, subject: str, body: str) -> tuple[bool, str]:
        msg = EmailMessage()
        msg["From"] = "identity360@nexora.test"
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)
        try:
            with smtplib.SMTP(self.host, self.port, timeout=3) as smtp:
                smtp.send_message(msg)
            return True, "Delivered to Mailpit SMTP"
        except (smtplib.SMTPException, OSError) as exc:
            return False, f"SMTP unavailable: {exc}"
