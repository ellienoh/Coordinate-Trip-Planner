"""Plain-text email delivery via SMTP with STARTTLS.

All credentials are read from environment variables at call time.
Required env vars:
    SMTP_HOST     — e.g. smtp.gmail.com
    SMTP_PORT     — defaults to 587
    SMTP_USER     — sender address / SMTP username
    SMTP_PASSWORD — app password or SMTP password (never logged)
"""

import logging
import os
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)


def send_email(to_address: str, subject: str, body: str) -> None:
    """Send a plain-text email. Raises on connection or auth failure."""
    host = os.environ["SMTP_HOST"]
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ["SMTP_USER"]
    password = os.environ["SMTP_PASSWORD"]

    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = to_address
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(host, port, timeout=10) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.login(user, password)
        smtp.send_message(msg)
