"""SQLAlchemy models: the single source of truth for the schema (Tech Spec §6).
Types are portable (Uuid, LargeBinary, JSON) so tests run on SQLite and production on Postgres."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base

ROLES = ("patient", "doctor", "lab", "admin")


class User(Base):
    __tablename__ = "users"

    # The Supabase Auth user id (`sub` claim): one identity, no second id to keep in sync.
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    role: Mapped[str] = mapped_column(String(16), default="patient")
    email: Mapped[str | None] = mapped_column(String(320))
    full_name: Mapped[str | None] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
