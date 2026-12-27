"""In-app notification helper service."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.db.models import Notification, User


def create_notification(
    db: Session,
    *,
    user_id: UUID,
    audience_role: str,
    notification_type: str,
    title: str,
    message: str,
    related_entity_type: str | None = None,
    related_entity_id: str | None = None,
) -> Notification:
    n = Notification(
        user_id=user_id,
        audience_role=audience_role,
        notification_type=notification_type,
        title=title,
        message=message,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        is_read=False,
    )
    db.add(n)
    return n


def notify_all_merchants(
    db: Session,
    *,
    notification_type: str,
    title: str,
    message: str,
    related_entity_type: str | None = None,
    related_entity_id: str | None = None,
) -> None:
    merchants = list(
        db.scalars(select(User).where(User.role.in_(["merchant", "admin"]), User.is_active.is_(True))).all()
    )
    for m in merchants:
        create_notification(
            db,
            user_id=m.user_id,
            audience_role="merchant",
            notification_type=notification_type,
            title=title,
            message=message,
            related_entity_type=related_entity_type,
            related_entity_id=related_entity_id,
        )


def list_user_notifications(db: Session, user: User, limit: int = 30) -> list[Notification]:
    return list(
        db.scalars(
            select(Notification)
            .where(Notification.user_id == user.user_id)
            .order_by(Notification.created_at.desc())
            .limit(limit)
        ).all()
    )


def mark_notification_read(db: Session, user: User, notification_id: UUID) -> Notification:
    n = db.scalar(
        select(Notification).where(
            Notification.notification_id == notification_id,
            Notification.user_id == user.user_id,
        )
    )
    if n is None:
        raise NotFoundError("NOTIFICATION_NOT_FOUND", "Notification not found.")
    n.is_read = True
    db.commit()
    db.refresh(n)
    return n
