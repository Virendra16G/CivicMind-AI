"""Configurable email delivery architecture (console in dev, SMTP in production)."""

import asyncio
import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

from app.core.config import Settings

logger = logging.getLogger("civicmind.email")


class EmailDeliveryProvider(Protocol):
    """Protocol for email delivery adapters."""

    async def send_verification_email(
        self, *, to_email: str, full_name: str, token: str, settings: Settings
    ) -> None: ...

    async def send_password_reset_email(
        self, *, to_email: str, full_name: str, token: str, settings: Settings
    ) -> None: ...


class ConsoleEmailService:
    """Development email adapter logging verification/reset URLs without paid SMTP."""

    async def send_verification_email(
        self, *, to_email: str, full_name: str, token: str, settings: Settings
    ) -> None:
        verify_url = f"{settings.frontend_base_url.rstrip('/')}/verify-email?token={token}"
        logger.info(
            "[DEV EMAIL] Verification link for %s (%s): %s",
            full_name,
            to_email,
            verify_url,
        )

    async def send_password_reset_email(
        self, *, to_email: str, full_name: str, token: str, settings: Settings
    ) -> None:
        reset_url = f"{settings.frontend_base_url.rstrip('/')}/forgot-password?token={token}"
        logger.info(
            "[DEV EMAIL] Password reset link for %s (%s): %s",
            full_name,
            to_email,
            reset_url,
        )


class SMTPEmailService:
    """Production SMTP email adapter configured strictly via environment variables."""

    def _send_sync(self, *, to_email: str, subject: str, body: str, settings: Settings) -> None:
        if not settings.smtp_host:
            raise RuntimeError("SMTP_HOST must be configured when EMAIL_PROVIDER=smtp.")

        msg = EmailMessage()
        msg["From"] = settings.email_from
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(msg)

    async def send_verification_email(
        self, *, to_email: str, full_name: str, token: str, settings: Settings
    ) -> None:
        verify_url = f"{settings.frontend_base_url.rstrip('/')}/verify-email?token={token}"
        body = (
            f"Hello {full_name},\n\n"
            f"Please verify your CivicMind AI email address by opening the link below:\n"
            f"{verify_url}\n\n"
            f"This link expires in {settings.email_verify_expire_hours} hours."
        )
        await asyncio.to_thread(
            self._send_sync,
            to_email=to_email,
            subject="Verify your CivicMind AI email address",
            body=body,
            settings=settings,
        )

    async def send_password_reset_email(
        self, *, to_email: str, full_name: str, token: str, settings: Settings
    ) -> None:
        reset_url = f"{settings.frontend_base_url.rstrip('/')}/forgot-password?token={token}"
        body = (
            f"Hello {full_name},\n\n"
            f"A password reset was requested for your CivicMind AI account.\n"
            f"Reset your password here:\n{reset_url}\n\n"
            f"This link expires in {settings.password_reset_expire_minutes} minutes. "
            "If you did not request this, you can safely ignore this email."
        )
        await asyncio.to_thread(
            self._send_sync,
            to_email=to_email,
            subject="Reset your CivicMind AI password",
            body=body,
            settings=settings,
        )


def get_email_service(settings: Settings) -> EmailDeliveryProvider:
    """Return the configured email delivery adapter (console in dev, smtp in prod)."""
    if settings.email_provider == "smtp":
        return SMTPEmailService()
    return ConsoleEmailService()
