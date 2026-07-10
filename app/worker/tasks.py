from app.db.session import SessionLocal
from app.services.cleanup import delete_stale_unverified_users
from app.worker.celery_app import celery_app


@celery_app.task(name="app.worker.tasks.cleanup_unverified_users")
def cleanup_unverified_users() -> int:
    """Background task: remove stale unverified users. Returns count removed."""
    db = SessionLocal()
    try:
        return delete_stale_unverified_users(db)
    finally:
        db.close()
