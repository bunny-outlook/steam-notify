import smtplib
from typing import Any

from config import (
    EMAIL_PASSWORD,
    EMAIL_TO,
    EMAIL_USERNAME,
    REQUEST_TIMEOUT,
    SMTP_HOST,
    SMTP_PORT,
)
from notifier.templates import build_email


def validate_email_config() -> None:
    if not EMAIL_USERNAME:
        raise RuntimeError("EMAIL_USERNAME is missing")

    if not EMAIL_PASSWORD:
        raise RuntimeError("EMAIL_PASSWORD is missing")

    if not EMAIL_TO:
        raise RuntimeError("EMAIL_TO is missing")


def send_email(alerts: list[dict[str, Any]]) -> None:
    if not alerts:
        return

    validate_email_config()

    message = build_email(
        alerts=alerts,
        sender=EMAIL_USERNAME,
        recipient=EMAIL_TO,
    )

    with smtplib.SMTP_SSL(
        SMTP_HOST,
        SMTP_PORT,
        timeout=REQUEST_TIMEOUT,
    ) as smtp:
        smtp.login(EMAIL_USERNAME, EMAIL_PASSWORD)
        smtp.send_message(message)

    print("Email sent successfully.")
