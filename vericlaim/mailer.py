"""Plain-text email over SMTP. Never raises: a mail problem must not break a claim."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from vericlaim import config

log = logging.getLogger(__name__)


def send(to: str, subject: str, body: str) -> bool:
    if not config.SMTP_HOST or not to:
        return False
    try:
        message = EmailMessage()
        message["From"], message["To"], message["Subject"] = config.MAIL_FROM, to, subject
        message.set_content(body)
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as smtp:
            if config.SMTP_STARTTLS:
                smtp.starttls()
            if config.SMTP_USER:
                smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
            smtp.send_message(message)
        return True
    except Exception:  # unreachable server, refused address, bad header
        log.exception("email not sent")
        return False
