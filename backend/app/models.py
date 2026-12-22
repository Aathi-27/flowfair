import datetime as dt

from sqlalchemy import (
    BigInteger,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

ACTIVE_STATUSES = ("pending", "running", "stopping")


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    role: Mapped[str] = mapped_column(String(16), index=True)
    phone: Mapped[str] = mapped_column(String(24), default="")
    village: Mapped[str] = mapped_column(String(80), default="")
    wallet_paise: Mapped[int] = mapped_column(BigInteger, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Pump(Base):
    __tablename__ = "pumps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    village: Mapped[str] = mapped_column(String(80), default="")
    rate_paise_per_litre: Mapped[int] = mapped_column(Integer)
    flow_lpm: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(16), default="idle")
    fault_plan: Mapped[str] = mapped_column(Text, default="{}")
    last_seen_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    owner: Mapped[User] = relationship()


class Session(Base):
    __tablename__ = "sessions"
    __table_args__ = (
        Index(
            "uq_active_session_per_pump",
            "pump_id",
            unique=True,
            postgresql_where=text("status IN ('pending','running','stopping')"),
            sqlite_where=text("status IN ('pending','running','stopping')"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pump_id: Mapped[int] = mapped_column(ForeignKey("pumps.id"), index=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    requested_litres: Mapped[int] = mapped_column(Integer)
    hold_paise: Mapped[int] = mapped_column(BigInteger)
    delivered_ml: Mapped[int] = mapped_column(BigInteger, default=0)
    charged_paise: Mapped[int] = mapped_column(BigInteger, default=0)
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    end_reason: Mapped[str | None] = mapped_column(String(24), nullable=True)
    fault_code: Mapped[str | None] = mapped_column(String(24), nullable=True)

    token_hash: Mapped[str] = mapped_column(String(64))
    token_hint: Mapped[str] = mapped_column(String(8), default="")
    token_expires_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True))
    token_used_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    tick_index: Mapped[int] = mapped_column(Integer, default=0)
    last_tick_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    started_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    pump: Mapped[Pump] = relationship()
    farmer: Mapped[User] = relationship()


class TelemetryEvent(Base):
    __tablename__ = "telemetry_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id"), index=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True)
    litres_ml: Mapped[int] = mapped_column(BigInteger)
    flow_lpm: Mapped[float] = mapped_column(Float, default=0.0)
    source: Mapped[str] = mapped_column(String(24), default="simulator")
    at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    committed_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    session_id: Mapped[int | None] = mapped_column(ForeignKey("sessions.id"), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(16))
    amount_paise: Mapped[int] = mapped_column(BigInteger)
    balance_after: Mapped[int] = mapped_column(BigInteger)
    note: Mapped[str] = mapped_column(String(160), default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Receipt(Base):
    __tablename__ = "receipts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id"), unique=True)
    pump_id: Mapped[int] = mapped_column(ForeignKey("pumps.id"))
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    requested_litres: Mapped[int] = mapped_column(Integer)
    delivered_ml: Mapped[int] = mapped_column(BigInteger)
    rate_paise_per_litre: Mapped[int] = mapped_column(Integer)
    hold_paise: Mapped[int] = mapped_column(BigInteger)
    charged_paise: Mapped[int] = mapped_column(BigInteger)
    refunded_paise: Mapped[int] = mapped_column(BigInteger)
    end_reason: Mapped[str] = mapped_column(String(24))
    fault_code: Mapped[str | None] = mapped_column(String(24), nullable=True)
    started_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
