from datetime import datetime

from sqlalchemy import DateTime, Integer, JSON, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Document(Base):
    __tablename__ = "documents"

    document_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    object_key: Mapped[str] = mapped_column(String(512), unique=True)
    department_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    department_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    access_scope: Mapped[str] = mapped_column(String(20))
    document_metadata: Mapped[dict] = mapped_column(JSON, server_default=text("'{}'"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'processing'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
