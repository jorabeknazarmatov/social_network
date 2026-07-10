from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.base import utcnow
from app.models import User


def delete_stale_unverified_users(db: Session) -> int:
    """Delete unverified users created before the configured TTL.

    Returns the number of users removed. Related tokens/posts are removed via
    ON DELETE CASCADE / ORM cascade.
    """
    threshold = utcnow() - timedelta(hours=settings.unverified_user_ttl_hours)
    stale_users = db.scalars(
        select(User).where(User.is_verified.is_(False), User.created_at < threshold)
    ).all()

    for user in stale_users:
        db.delete(user)
    db.commit()
    return len(stale_users)
