"""Email-only guardian confirmation, never sent to the child or exposed in API JSON.

This confirms possession of the guardian email address, not legal COPPA VPC.

A compliance review and stronger verification may be required before publication.
"""

import hashlib
import secrets
from datetime import timedelta
from urllib.parse import quote

import resend

from . import config, models


def new_token(consent: models.UserConsent) -> str:
    token = secrets.token_urlsafe(36)
    consent.guardian_token_hash = hashlib.sha256(token.encode()).hexdigest()
    consent.guardian_token_expires_at = models.utcnow() + timedelta(hours=72)
    return token


def can_send() -> bool:
    return bool(
        config.FINNVEST_RESEND_API_KEY
        and config.FINNVEST_EMAIL_FROM
        and config.FINNVEST_PUBLIC_URL
        and (
            config.ENV != "prod"
            or config.FINNVEST_PUBLIC_URL.startswith("https://")
        )
    )


def send_request(consent: models.UserConsent, username: str) -> bool:
    """Return True only when Resend accepts the message."""

    if not can_send() or not consent.guardian_email:
        return False

    token = new_token(consent)
    url = (
        config.FINNVEST_PUBLIC_URL
        + "/auth/guardian/confirm?token="
        + quote(token)
    )

    message = (
        f"A Finnvest learning account with username {username} requested approval.\n\n"
        "Only approve if you are the parent or legal guardian and consent to this account:\n"
        f"{url}\n\n"
        "Finnvest is an educational simulated-money app. The local AI coach can make mistakes. "
        f"Review the Terms and Privacy Policy: {config.FINNVEST_TERMS_URL}\n\n"
        "This one-time link expires in 72 hours. Ignore this email if you did not request it. "
        "Do not forward this link to the child.\n\n"
        f"Questions? Email {config.FINNVEST_SUPPORT_EMAIL}."
    )

    try:
        resend.api_key = config.FINNVEST_RESEND_API_KEY

        resend.Emails.send({
            "from": config.FINNVEST_EMAIL_FROM,
            "to": consent.guardian_email,
            "subject": "Finnvest: approval requested for a learning account",
            "reply_to": config.FINNVEST_SUPPORT_EMAIL,
            "text": message,
        })

    except Exception:
        # Fail closed: never leave a usable token after delivery failure.
        consent.guardian_token_hash = None
        consent.guardian_token_expires_at = None
        return False

    consent.guardian_email_sent_at = models.utcnow()
    return True
