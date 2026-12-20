import logging
import os
import requests

from app.core import config

logger = logging.getLogger(__name__)

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"
REQUEST_TIMEOUT_SECONDS = 15


def send_email(to_email: str, subject: str, body: str) -> dict:
    """Send a transactional email via the Brevo REST API."""
    api_key = os.getenv("BREVO_API_KEY") or config.BREVO_API_KEY
    sender_email = os.getenv("BREVO_SENDER_EMAIL") or config.BREVO_SENDER_EMAIL
    sender_name = os.getenv("BREVO_SENDER_NAME") or config.BREVO_SENDER_NAME

    if not api_key:
        raise RuntimeError("BREVO_API_KEY is not configured")
    if not sender_email:
        raise RuntimeError("BREVO_SENDER_EMAIL is not configured")

    sender = {"email": sender_email}
    if sender_name:
        sender["name"] = sender_name

    headers = {
        "accept": "application/json",
        "api-key": api_key,
        "content-type": "application/json",
    }
    payload = {
        "sender": sender,
        "to": [{"email": to_email}],
        "subject": subject,
        "htmlContent": body.replace("\n", "<br>"),
        "textContent": body,
    }

    try:
        response = requests.post(
            BREVO_API_URL,
            headers=headers,
            json=payload,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        logger.error("Brevo network error: %s", type(exc).__name__)
        raise RuntimeError(f"Email delivery request failed: {type(exc).__name__}") from exc

    if response.status_code not in (200, 201):
        logger.error("Brevo API delivery failed (status=%d)", response.status_code)
        raise RuntimeError(f"Email delivery failed (HTTP {response.status_code})")

    try:
        data = response.json()
    except ValueError:
        data = {}

    logger.info("Transactional email delivered via Brevo to %s (status=%d)", to_email, response.status_code)
    return {"success": True, "message_id": data.get("messageId")}
