from sqlalchemy import String, Integer, DateTime, Uuid, Text, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.infrastructure.orm.Base import Base
from datetime import datetime
from uuid import UUID


class ServiceAccessLogModel(Base):
    __tablename__ = "service_access_logs"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, index=True)
    user_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    service_id: Mapped[UUID] = mapped_column(Uuid, nullable=False, index=True)
    endpoint: Mapped[str] = mapped_column(String(500), nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    user_agent: Mapped[str] = mapped_column(String(500), nullable=False)
    quota_used: Mapped[int] = mapped_column(Integer, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    accessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    __table_args__ = (
        Index("ix_user_accessed", "user_id", "accessed_at"),
        Index("ix_service_accessed", "service_id", "accessed_at"),
        Index("ix_service_status", "service_id", "status_code"),
    )
