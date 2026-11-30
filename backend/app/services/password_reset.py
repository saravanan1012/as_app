"""Create and consume password-reset tokens; email the reset link."""

from __future__ import annotations

import hashlib
import logging
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.security import hash_password
from app.models import User
from app.services.email import send_email

logger = logging.getLogger(__name__)

RESET_TOKEN_HOURS = 1


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def issue_reset_token(db: Session, user: User) -> str:
    """Store a hashed token on the user and return the raw token for the email link."""
    raw = secrets.token_urlsafe(32)
    user.password_reset_token = _hash_token(raw)
    user.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(hours=RESET_TOKEN_HOURS)
    db.flush()
    return raw


def clear_reset_token(user: User) -> None:
    user.password_reset_token = None
    user.password_reset_expires_at = None


def find_user_by_reset_token(db: Session, raw_token: str) -> User | None:
    if not raw_token or not raw_token.strip():
        return None
    hashed = _hash_token(raw_token.strip())
    from sqlalchemy import select

    user = db.scalar(select(User).where(User.password_reset_token == hashed))
    if not user or not user.password_reset_expires_at:
        return None
    expires = user.password_reset_expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        return None
    return user


def apply_reset_password(db: Session, *, raw_token: str, new_password: str) -> User:
    user = find_user_by_reset_token(db, raw_token)
    if not user:
        raise ValueError("Invalid or expired reset link")
    if user.status != "ACTIVE":
        raise ValueError("Account is inactive")
    user.password = hash_password(new_password)
    clear_reset_token(user)
    db.flush()
    return user


def reset_link(raw_token: str) -> str:
    base = get_settings().app_url.rstrip("/")
    return f"{base}/reset-password?token={raw_token}"


def send_reset_email(user: User, raw_token: str) -> bool:
    link = reset_link(raw_token)
    hours = RESET_TOKEN_HOURS
    name = user.name or "there"
    subject = "Reset your password"
    text_body = f"""Hi {name},

Use this link to set a new password (valid for {hours} hour{'s' if hours != 1 else ''}):

{link}

If you did not request this, you can ignore this email.
"""
    html_body = f"""<html><body>
<p>Hi {_escape(name)},</p>
<p>Use this link to set a new password (valid for {hours} hour{'s' if hours != 1 else ''}):</p>
<p><a href="{_escape(link)}">{_escape(link)}</a></p>
<p>If you did not request this, you can ignore this email.</p>
</body></html>"""
    return send_email(
        to=[user.email],
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )


def _escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
