"""Email-only guardian confirmation, never sent to the child or exposed in API JSON.

This confirms possession of the guardian email address, not legal COPPA VPC.
A compliance review and stronger verification may be required before publication.
"""
import hashlib
import secrets
import smtplib
from datetime import timedelta
from email.message import EmailMessage
from urllib.parse import quote
from . import config, models


def new_token(consent: models.UserConsent) -> str:
    token = secrets.token_urlsafe(36)
    consent.guardian_token_hash = hashlib.sha256(token.encode()).hexdigest()
    consent.guardian_token_expires_at = models.utcnow() + timedelta(hours=72)
    return token


def can_send() -> bool:
    return bool(config.FINNVEST_SMTP_HOST and config.FINNVEST_SMTP_FROM and
                config.FINNVEST_SMTP_USER and config.FINNVEST_SMTP_PASSWORD and
                config.FINNVEST_PUBLIC_URL and
                (config.ENV != 'prod' or config.FINNVEST_PUBLIC_URL.startswith('https://')))


def send_request(consent: models.UserConsent, username: str) -> bool:
    """Only return True when SMTP accepted the message; keep pending otherwise."""
    if not can_send() or not consent.guardian_email:
        return False
    token = new_token(consent)
    url = config.FINNVEST_PUBLIC_URL + '/auth/guardian/confirm?token=' + quote(token)
    email = EmailMessage()
    email['Subject'] = 'Finnvest: approval requested for a learning account'
    email['From'] = config.FINNVEST_SMTP_FROM
    email['To'] = consent.guardian_email
    email['Reply-To'] = config.FINNVEST_SUPPORT_EMAIL
    email.set_content(
        f'A Finnvest learning account with username {username} requested approval.\n\n'
        f'Only approve if you are the parent or legal guardian and consent to this account:\n{url}\n\n'
        'Finnvest is an educational simulated-money app. The local AI coach can make mistakes. '
        f'Review the Terms and Privacy Policy: {config.FINNVEST_TERMS_URL}\n\n'
        'This one-time link expires in 72 hours. Ignore this email if you did not request it. '
        'Do not forward this link to the child.\n\n'
        f'Questions? Email {config.FINNVEST_SUPPORT_EMAIL}.')
    try:
        with smtplib.SMTP(config.FINNVEST_SMTP_HOST, config.FINNVEST_SMTP_PORT, timeout=12) as smtp:
            smtp.ehlo()
            if config.FINNVEST_SMTP_TLS:
                smtp.starttls()
                smtp.ehlo()
            if config.FINNVEST_SMTP_USER:
                smtp.login(config.FINNVEST_SMTP_USER, config.FINNVEST_SMTP_PASSWORD)
            smtp.send_message(email)
    except (OSError, smtplib.SMTPException):
        # No false success, no approval token is returned to the applicant.
        consent.guardian_token_hash = None
        consent.guardian_token_expires_at = None
        return False
    consent.guardian_email_sent_at = models.utcnow()
    return True
