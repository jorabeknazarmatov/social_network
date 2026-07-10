import secrets
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.base import utcnow
from app.models import EmailVerificationToken, User


def create_verification_token(db: Session, user: User) -> EmailVerificationToken:
    """Generate and persist an email-verification token for a user."""
    token = EmailVerificationToken(
        user_id=user.id,
        token=secrets.token_urlsafe(32),
        created_at=utcnow(),
        expires_at=utcnow() + timedelta(hours=settings.email_verification_expire_hours),
    )
    db.add(token)
    db.flush()
    return token
