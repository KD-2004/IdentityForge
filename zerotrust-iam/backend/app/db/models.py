"""ZeroTrust IAM database models (sessions, TOTP/WebAuthn factors, SCIM users, auth logs)."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from datetime import UTC, datetime

from app.core.config import get_settings
from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text, Uuid, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.now(UTC)


class ZtUserModel(Base):
    __tablename__ = "zt_users"

    user_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    employee_id: Mapped[str | None] = mapped_column(String(32), index=True)
    username: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    department: Mapped[str] = mapped_column(String(64), default="IT")
    employment_type: Mapped[str] = mapped_column(String(32), default="Full-Time")
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    roles: Mapped[list[str]] = mapped_column(JSON, default=list)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    totp_secret: Mapped[str | None] = mapped_column(String(64))
    mfa_enrolled: Mapped[bool] = mapped_column(Boolean, default=False)
    webauthn_credential_id: Mapped[str | None] = mapped_column(String(255))
    webauthn_public_key: Mapped[str | None] = mapped_column(Text)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ZtSessionModel(Base):
    __tablename__ = "zt_sessions"

    session_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    username: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    jti: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    client_id: Mapped[str] = mapped_column(String(128), nullable=False)
    mfa_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    auth_method: Mapped[str] = mapped_column(String(32), default="password+totp")
    status: Mapped[str] = mapped_column(String(32), default="active")
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ZtAuthEventModel(Base):
    __tablename__ = "zt_auth_events"

    event_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    username: Mapped[str] = mapped_column(String(128), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    client_id: Mapped[str] = mapped_column(String(128), default="nexora-portal")
    protocol: Mapped[str] = mapped_column(String(32), default="OIDC")
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    detail: Mapped[str] = mapped_column(Text, default="")
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ZtPkceCodeModel(Base):
    __tablename__ = "zt_pkce_codes"

    code: Mapped[str] = mapped_column(String(128), primary_key=True)
    username: Mapped[str] = mapped_column(String(128), nullable=False)
    client_id: Mapped[str] = mapped_column(String(128), nullable=False)
    code_challenge: Mapped[str] = mapped_column(String(255), nullable=False)
    mfa_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed: Mapped[bool] = mapped_column(Boolean, default=False)


_engine_cache: dict[str, tuple] = {}


def get_engine_and_sessionmaker(database_url: str | None = None):
    url = database_url or get_settings().resolved_database_url
    if url not in _engine_cache:
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        engine = create_engine(url, pool_pre_ping=True, connect_args=connect_args)
        factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        _engine_cache[url] = (engine, factory)
    return _engine_cache[url]


def init_db(database_url: str | None = None) -> None:
    engine, _ = get_engine_and_sessionmaker(database_url)
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    _, factory = get_engine_and_sessionmaker()
    db = factory()
    try:
        yield db
    finally:
        db.close()
