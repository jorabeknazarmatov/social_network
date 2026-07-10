from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_admin_key
from app.db.session import get_db
from app.schemas.common import Message
from app.services.cleanup import delete_stale_unverified_users
from app.worker.tasks import cleanup_unverified_users

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin_key)])


@router.post("/cleanup-unverified", response_model=Message)
def trigger_cleanup_sync(db: Session = Depends(get_db)) -> Message:
    """Run the unverified-user cleanup synchronously (technical handle)."""
    removed = delete_stale_unverified_users(db)
    return Message(detail=f"Removed {removed} stale unverified user(s)")


@router.post("/cleanup-unverified/async", response_model=Message)
def trigger_cleanup_async() -> Message:
    """Enqueue the cleanup as a background Celery task."""
    task = cleanup_unverified_users.delay()
    return Message(detail=f"Cleanup task enqueued: {task.id}")
