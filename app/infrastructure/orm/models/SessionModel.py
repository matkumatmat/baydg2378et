from sqlalchemy import String, DateTime, Uuid, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.infrastructure.orm.Base import Base
from datetime import datetime
from uuid import UUID


class SessionModel(Base):
    __tablename__ = "sessions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    identifier: Mapped[str | None] = mapped_column(String, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    session_type: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    user_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    last_activity_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    device_fingerprint: Mapped[str | None] = mapped_column(String(255), nullable=True)
    location_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    _deleted_at: Mapped[datetime | None] = mapped_column("deleted_at", DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_sessions_user_status", "user_id", "status", "deleted_at"),
        Index("ix_sessions_user_activity", "user_id", "last_activity_at"),
    )
