"""
Unverified user cleanup task.
Deletes users who have not completed verification within N days.
"""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select, func
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import User
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

# Sync database URL for Celery (replace asyncpg with psycopg2)
SYNC_DATABASE_URL = settings.DATABASE_URL.replace(
    "postgresql+asyncpg", "postgresql+psycopg2"
)


@celery_app.task(name="app.tasks.cleanup.cleanup_unverified_users")
def cleanup_unverified_users():
    """
    Delete users who have not completed email verification
    within UNVERIFIED_USER_CLEANUP_DAYS days.
    Triggered on schedule via Celery Beat.
    """
    engine = create_engine(SYNC_DATABASE_URL)

    cutoff = datetime.now(timezone.utc) - timedelta(
        days=settings.UNVERIFIED_USER_CLEANUP_DAYS
    )

    with Session(engine) as session:
        # Count for logging
        count_query = (
            select(func.count())
            .select_from(User)
            .where(User.is_verified == False)
            .where(User.created_at < cutoff)
        )
        count = session.execute(count_query).scalar()

        if count > 0:
            # Delete unverified users
            stmt = (
                delete(User)
                .where(User.is_verified == False)
                .where(User.created_at < cutoff)
            )
            session.execute(stmt)
            session.commit()
            logger.info(f"Cleaned up {count} unverified users (older than {cutoff})")
        else:
            logger.info("No unverified users to clean up")

    engine.dispose()
    return {"deleted": count}
