"""Session lifecycle, credit ledger and settlement.

Every state change that touches money goes through this module so the rules
live in one place and can be exercised by the test suite.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import secrets

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as OrmSession

from .models import LedgerEntry, Pump, Receipt, Session, TelemetryEvent, User, utcnow
from .settlement import hold_for_litres, settle_amounts

MIN_LITRES = 20
MAX_LITRES = 5000
TOKEN_TTL = dt.timedelta(minutes=10)


class FlowFairError(Exception):
    """A business-rule failure the API turns into a 4xx."""

    def __init__(self, message: str, status_code: int = 400, code: str = "invalid"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _ledger(db: OrmSession, user: User, kind: str, amount: int, session_id: int | None, note: str) -> None:
    user.wallet_paise += amount
    db.add(
        LedgerEntry(
            user_id=user.id,
            session_id=session_id,
            kind=kind,
            amount_paise=amount,
            balance_after=user.wallet_paise,
            note=note,
        )
    )


def create_session(db: OrmSession, farmer: User, pump: Pump, litres: int) -> tuple[Session, str]:
    """Reserve the pump, hold the farmer's credit and issue a one-time pump token."""
    if litres < MIN_LITRES or litres > MAX_LITRES:
        raise FlowFairError(f"Choose between {MIN_LITRES} and {MAX_LITRES} litres", 400, "litres_out_of_range")
    if pump.status != "idle":
        raise FlowFairError("That pump already has a session in progress", 409, "pump_busy")

    hold = hold_for_litres(litres, pump.rate_paise_per_litre)
    if farmer.wallet_paise < hold:
        raise FlowFairError(
            f"Not enough test credit. This booking holds Rs {hold / 100:.2f}, your balance is Rs {farmer.wallet_paise / 100:.2f}",
            402,
            "insufficient_credit",
        )

    token = f"{secrets.randbelow(900000) + 100000}"
    session = Session(
        pump_id=pump.id,
        farmer_id=farmer.id,
        requested_litres=litres,
        hold_paise=hold,
        status="pending",
        token_hash=_hash_token(token),
        token_hint=token[-2:],
        token_expires_at=utcnow() + TOKEN_TTL,
    )
    db.add(session)
    db.flush()

    _ledger(db, farmer, "hold", -hold, session.id, f"Credit held for {litres} L at {pump.name}")
    pump.status = "locked"
    db.commit()
    db.refresh(session)
    return session, token


def unlock_session(db: OrmSession, session: Session, token: str) -> Session:
    """Authenticate the one-time pump token and start metering."""
    if session.status == "settled":
        raise FlowFairError("This session is already settled", 409, "already_settled")
    if session.status != "pending":
        raise FlowFairError("This session has already been unlocked", 409, "already_unlocked")
    if utcnow() > _aware(session.token_expires_at):
        cancel_session(db, session, "token_expired")
        raise FlowFairError("That pump token expired. Credit released, book again.", 410, "token_expired")
    if not hmac.compare_digest(session.token_hash, _hash_token(token.strip())):
        raise FlowFairError("Wrong token for this pump", 403, "bad_token")

    session.token_used_at = utcnow()
    session.status = "running"
    session.started_at = utcnow()
    session.last_tick_at = utcnow()
    pump = db.get(Pump, session.pump_id)
    pump.status = "running"
    pump.last_seen_at = utcnow()
    db.commit()
    db.refresh(session)
    return session


def request_stop(db: OrmSession, session: Session) -> Session:
    if session.status != "running":
        raise FlowFairError("This session is not running", 409, "not_running")
    session.status = "stopping"
    db.commit()
    db.refresh(session)
    return session


def commit_telemetry(
    db: OrmSession,
    session: Session,
    event_id: str,
    litres_ml: int,
    flow_lpm: float = 0.0,
    source: str = "simulator",
) -> tuple[bool, int]:
    """Commit one controller reading. Returns (committed, delivered_ml).

    The event id is unique in the database, so a duplicate or delayed delivery
    can never count the same water twice.
    """
    if session.status not in ("running", "stopping"):
        return False, session.delivered_ml
    event = TelemetryEvent(
        session_id=session.id,
        event_id=event_id,
        litres_ml=max(int(litres_ml), 0),
        flow_lpm=float(flow_lpm),
        source=source,
    )
    db.add(event)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        fresh = db.get(Session, session.id)
        return False, fresh.delivered_ml if fresh else session.delivered_ml
    if event.litres_ml > session.delivered_ml:
        session.delivered_ml = event.litres_ml
    db.commit()
    db.refresh(session)
    return True, session.delivered_ml


def settle_session(db: OrmSession, session: Session, end_reason: str, fault_code: str | None = None) -> Receipt:
    """Close the session and bill exactly the litres the meter counted."""
    existing = db.scalar(select(Receipt).where(Receipt.session_id == session.id))
    if existing is not None:
        return existing

    pump = db.get(Pump, session.pump_id)
    farmer = db.get(User, session.farmer_id)
    charged, refunded = settle_amounts(session.delivered_ml, pump.rate_paise_per_litre, session.hold_paise)

    if refunded:
        _ledger(db, farmer, "release", refunded, session.id, f"Unused credit returned, session #{session.id}")
    if charged:
        _ledger(db, farmer, "charge", 0, session.id, f"Billed Rs {charged / 100:.2f} for {session.delivered_ml / 1000:.2f} L")

    session.status = "settled"
    session.charged_paise = charged
    session.end_reason = end_reason
    session.fault_code = fault_code
    session.ended_at = utcnow()
    pump.status = "idle"
    pump.last_seen_at = utcnow()

    receipt = Receipt(
        session_id=session.id,
        pump_id=session.pump_id,
        farmer_id=session.farmer_id,
        requested_litres=session.requested_litres,
        delivered_ml=session.delivered_ml,
        rate_paise_per_litre=pump.rate_paise_per_litre,
        hold_paise=session.hold_paise,
        charged_paise=charged,
        refunded_paise=refunded,
        end_reason=end_reason,
        fault_code=fault_code,
        started_at=session.started_at,
        ended_at=session.ended_at,
    )
    db.add(receipt)
    db.commit()
    db.refresh(receipt)
    return receipt


def cancel_session(db: OrmSession, session: Session, reason: str) -> None:
    """Release a booking that never delivered water. Full refund, no receipt."""
    if session.status in ("settled", "cancelled"):
        return
    farmer = db.get(User, session.farmer_id)
    pump = db.get(Pump, session.pump_id)
    if session.hold_paise:
        _ledger(db, farmer, "release", session.hold_paise, session.id, f"Booking released ({reason})")
    session.status = "cancelled"
    session.end_reason = reason
    session.ended_at = utcnow()
    session.charged_paise = 0
    if pump.status in ("locked", "running"):
        pump.status = "idle"
    db.commit()


def schedule_fault(db: OrmSession, pump: Pump, kind: str, after_seconds: float = 6.0) -> dict:
    """Arm a simulated fault for the pump's current session."""
    if kind not in ("dry_run", "no_flow", "weak_flow"):
        raise FlowFairError("Unknown fault type", 400, "bad_fault")
    running = db.scalar(
        select(Session).where(Session.pump_id == pump.id, Session.status.in_(("running", "stopping")))
    )
    if running is None or running.started_at is None:
        raise FlowFairError("No session running on this pump right now", 409, "no_running_session")
    elapsed = (utcnow() - _aware(running.started_at)).total_seconds()
    plan: dict = {}
    if kind == "weak_flow":
        plan = {"flow_factor": 0.35}
    else:
        plan = {f"{kind}_at_s": round(elapsed + after_seconds, 1)}
    pump.fault_plan = json.dumps(plan)
    db.commit()
    return plan


def clear_fault(db: OrmSession, pump: Pump) -> None:
    pump.fault_plan = "{}"
    db.commit()


def _aware(value: dt.datetime) -> dt.datetime:
    """SQLite hands back naive datetimes; treat stored times as UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=dt.timezone.utc)
    return value
