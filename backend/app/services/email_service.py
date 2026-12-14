"""Transactional email delivery via Resend (password reset only)."""
import logging
from typing import Optional

import httpx

from app import config

logger = logging.getLogger(__name__)

RESEND_ENDPOINT = "https://api.resend.com/emails"


class EmailService:
    def __init__(self, api_key: Optional[str] = None, sender: Optional[str] = None):
        self.api_key = api_key if api_key is not None else config.RESEND_API_KEY
        self.sender = sender or config.EMAIL_FROM

    async def send_password_reset(self, to_email: str, reset_url: str) -> bool:
        if not self.api_key:
            # Never log the token in production; in development the URL is useful.
            if config.APP_ENV != "production":
                logger.warning(
                    "RESEND_API_KEY not configured; password reset link for %s: %s",
                    to_email,
                    reset_url,
                )
            else:
                logger.error(
                    "RESEND_API_KEY is not configured; password reset email was not sent."
                )
            return False

        text = (
            "We received a request to reset your VoxDocs password.\n\n"
            f"Reset it here (expires in {config.PASSWORD_RESET_EXPIRE_MINUTES} minutes):\n"
            f"{reset_url}\n\n"
            "If you did not request this, you can safely ignore this email."
        )
        html = (
            "<p>We received a request to reset your VoxDocs password.</p>"
            f"<p><a href=\"{reset_url}\">Reset your password</a> "
            f"(expires in {config.PASSWORD_RESET_EXPIRE_MINUTES} minutes).</p>"
            "<p>If you did not request this, you can safely ignore this email.</p>"
        )

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(
                    RESEND_ENDPOINT,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "from": self.sender,
                        "to": [to_email],
                        "subject": "Reset your VoxDocs password",
                        "text": text,
                        "html": html,
                    },
                )
            if response.status_code >= 400:
                logger.error("Resend rejected password reset email: %s", response.status_code)
                return False
            return True
        except httpx.HTTPError as exc:
            logger.error("Failed to send password reset email: %s", exc)
            return False
