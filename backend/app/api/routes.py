"""HTTP surface for the farmer app, the owner dashboard and the controller."""
from __future__ import annotations

import datetime as dt
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session as OrmSession

from ..auth import current_user, require_owner, sign
from ..config import settings
from ..db import get_db
from ..models import LedgerEntry, Pump, Receipt, Session as RunSession, TelemetryEvent, User, utcnow
from ..services import (
    FlowFairError,
    cancel_session,
    clear_fault,
    commit_telemetry,
    create_session,
    request_stop,
    schedule_fault,
    settle_session,
    unlock_session,
)
from ..settlement import charge_for_ml

router = APIRouter(prefix="/api")


# --------------------------------------------------------------------------- helpers
def _aware(value: dt.datetime | None) -> dt.datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=dt.timezone.utc)
    return value


def _iso(value: dt.datetime | None) -> str | None:
    aware = _aware(value)
    return aware.isoformat() if aware else None


def _elapsed(session: RunSession) -> float:
    if session.started_at is None:
        return 0.0
    end = _aware(session.ended_at) or utcnow()
    return max((end - _aware(session.started_at)).total_seconds(), 0.0)


def pump_json(pump: Pump, db: OrmSession) -> dict:
    active = db.scalar(
        select(RunSession).where(
            RunSession.pump_id == pump.id,
            RunSession.status.in_(("pending", "running", "stopping")),
        )
    )
    return {
        "id": pump.id,
        "name": pump.name,
        "village": pump.village,
        "owner": pump.owner.name if pump.owner else "",
        "rate_paise_per_litre": pump.rate_paise_per_litre,
        "flow_lpm": pump.flow_lpm,
        "status": pump.status,
        "active_session_id": active.id if active else None,
        "last_seen_at": _iso(pump.last_seen_at),
    }


def session_json(session: RunSession, db: OrmSession) -> dict:
    pump = db.get(Pump, session.pump_id)
    farmer = db.get(User, session.farmer_id)
    receipt = db.scalar(select(Receipt).where(Receipt.session_id == session.id))
    delivered_ml = session.delivered_ml
    rate = pump.rate_paise_per_litre
    charge_so_far = min(charge_for_ml(delivered_ml, rate), session.hold_paise)
    elapsed = _elapsed(session)
    return {
        "id": session.id,
        "status": session.status,
        "pump": {"id": pump.id, "name": pump.name, "village": pump.village, "flow_lpm": pump.flow_lpm},
        "farmer": {"id": farmer.id, "name": farmer.name},
        "requested_litres": session.requested_litres,
        "delivered_litres": round(delivered_ml / 1000, 2),
        "progress_pct": round(min(delivered_ml / max(session.requested_litres * 1000, 1), 1) * 100, 1),
        "rate_paise_per_litre": rate,
        "hold_paise": session.hold_paise,
        "charge_so_far_paise": charge_so_far,
        "charged_paise": session.charged_paise,
        "elapsed_s": round(elapsed, 1),
        "flow_lpm": pump.flow_lpm,
        "end_reason": session.end_reason,
        "fault_code": session.fault_code,
        "token_hint": session.token_hint,
        "token_expires_at": _iso(session.token_expires_at),
        "created_at": _iso(session.created_at),
        "started_at": _iso(session.started_at),
        "ended_at": _iso(session.ended_at),
        "receipt": receipt_json(receipt) if receipt else None,
    }


def receipt_json(receipt: Receipt) -> dict:
    return {
        "id": receipt.id,
        "session_id": receipt.session_id,
        "pump_id": receipt.pump_id,
        "requested_litres": receipt.requested_litres,
        "delivered_litres": round(receipt.delivered_ml / 1000, 2),
        "rate_paise_per_litre": receipt.rate_paise_per_litre,
        "hold_paise": receipt.hold_paise,
        "charged_paise": receipt.charged_paise,
        "refunded_paise": receipt.refunded_paise,
        "end_reason": receipt.end_reason,
        "fault_code": receipt.fault_code,
        "started_at": _iso(receipt.started_at),
        "ended_at": _iso(receipt.ended_at),
    }


def _fail(exc: FlowFairError):
    raise HTTPException(exc.status_code, detail={"code": exc.code, "message": exc.message})


# --------------------------------------------------------------------------- models
class DemoLogin(BaseModel):
    user_id: int


class NewSession(BaseModel):
    pump_id: int
    litres: int = Field(gt=0, le=5000)


class UnlockBody(BaseModel):
    token: str


class TelemetryBody(BaseModel):
    session_id: int
    event_id: str
    litres_ml: int
    flow_lpm: float = 0.0
    source: str = "controller"


class FaultBody(BaseModel):
    kind: str = "dry_run"
    after_seconds: float = 6.0


# --------------------------------------------------------------------------- public
@router.get("/health")
def health(db: OrmSession = Depends(get_db)):
    pumps = db.scalar(select(func.count(Pump.id))) or 0
    return {
        "ok": True,
        "app": settings.app_name,
        "version": settings.version,
        "pumps": pumps,
        "mqtt_enabled": settings.mqtt_enabled,
        "demo_mode": settings.demo_mode,
        "time": _iso(utcnow()),
    }


@router.get("/demo/users")
def demo_users(db: OrmSession = Depends(get_db)):
    users = db.scalars(select(User).order_by(User.role, User.id)).all()
    return [
        {
            "id": u.id,
            "name": u.name,
            "role": u.role,
            "village": u.village,
            "wallet_paise": u.wallet_paise,
        }
        for u in users
    ]


@router.post("/auth/demo")
def demo_login(body: DemoLogin, db: OrmSession = Depends(get_db)):
    user = db.get(User, body.user_id)
    if user is None:
        raise HTTPException(404, "No such demo user")
    return {
        "token": sign({"sub": str(user.id), "role": user.role}),
        "user": {"id": user.id, "name": user.name, "role": user.role, "wallet_paise": user.wallet_paise},
    }


@router.get("/me")
def me(user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    sessions = db.scalars(
        select(RunSession)
        .where(RunSession.farmer_id == user.id)
        .order_by(RunSession.id.desc())
        .limit(10)
    ).all()
    return {
        "id": user.id,
        "name": user.name,
        "role": user.role,
        "village": user.village,
        "wallet_paise": user.wallet_paise,
        "sessions": [session_json(s, db) for s in sessions],
    }


@router.get("/pumps")
def list_pumps(db: OrmSession = Depends(get_db)):
    pumps = db.scalars(select(Pump).order_by(Pump.id)).all()
    return [pump_json(p, db) for p in pumps]


# --------------------------------------------------------------------------- sessions
@router.post("/sessions", status_code=201)
def new_session(body: NewSession, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    if user.role != "farmer":
        raise HTTPException(403, "Only a farmer account can book water")
    pump = db.get(Pump, body.pump_id)
    if pump is None:
        raise HTTPException(404, "No such pump")
    try:
        session, token = create_session(db, user, pump, body.litres)
    except FlowFairError as exc:
        _fail(exc)
    payload = session_json(session, db)
    payload["token"] = token
    payload["wallet_paise"] = user.wallet_paise
    return payload


@router.get("/sessions/{session_id}")
def get_session(session_id: int, db: OrmSession = Depends(get_db)):
    session = db.get(RunSession, session_id)
    if session is None:
        raise HTTPException(404, "No such session")
    return session_json(session, db)


@router.post("/sessions/{session_id}/unlock")
def unlock(session_id: int, body: UnlockBody, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    session = db.get(RunSession, session_id)
    if session is None:
        raise HTTPException(404, "No such session")
    if session.farmer_id != user.id and user.role != "owner":
        raise HTTPException(403, "This session belongs to another farmer")
    try:
        session = unlock_session(db, session, body.token)
    except FlowFairError as exc:
        _fail(exc)
    return session_json(session, db)


@router.post("/sessions/{session_id}/stop")
def stop(session_id: int, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    session = db.get(RunSession, session_id)
    if session is None:
        raise HTTPException(404, "No such session")
    if session.farmer_id != user.id and user.role != "owner":
        raise HTTPException(403, "This session belongs to another farmer")
    try:
        session = request_stop(db, session)
    except FlowFairError as exc:
        _fail(exc)
    return session_json(session, db)


@router.post("/sessions/{session_id}/cancel")
def cancel(session_id: int, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    session = db.get(RunSession, session_id)
    if session is None:
        raise HTTPException(404, "No such session")
    if session.farmer_id != user.id and user.role != "owner":
        raise HTTPException(403, "This session belongs to another farmer")
    if session.status != "pending":
        raise HTTPException(409, "Only a booking that has not started can be cancelled here")
    cancel_session(db, session, "cancelled_by_farmer")
    return session_json(session, db)


@router.get("/sessions/{session_id}/receipt")
def receipt(session_id: int, db: OrmSession = Depends(get_db)):
    receipt = db.scalar(select(Receipt).where(Receipt.session_id == session_id))
    if receipt is None:
        raise HTTPException(404, "No receipt yet")
    return receipt_json(receipt)


@router.get("/sessions/{session_id}/events")
def events(session_id: int, limit: int = 20, db: OrmSession = Depends(get_db)):
    rows = db.scalars(
        select(TelemetryEvent)
        .where(TelemetryEvent.session_id == session_id)
        .order_by(TelemetryEvent.id.desc())
        .limit(limit)
    ).all()
    return [
        {
            "event_id": r.event_id,
            "litres": round(r.litres_ml / 1000, 2),
            "flow_lpm": round(r.flow_lpm, 1),
            "source": r.source,
            "at": _iso(r.at),
        }
        for r in rows
    ]


# --------------------------------------------------------------------------- controller
@router.post("/telemetry")
def telemetry(body: TelemetryBody, db: OrmSession = Depends(get_db)):
    session = db.get(RunSession, body.session_id)
    if session is None:
        raise HTTPException(404, "No such session")
    committed, delivered = commit_telemetry(
        db, session, body.event_id, body.litres_ml, body.flow_lpm, body.source
    )
    return {
        "committed": committed,
        "duplicate": not committed,
        "delivered_ml": delivered,
    }


# --------------------------------------------------------------------------- owner
@router.get("/owner/summary")
def owner_summary(owner: User = Depends(require_owner), db: OrmSession = Depends(get_db)):
    pumps = db.scalars(select(Pump).where(Pump.owner_id == owner.id).order_by(Pump.id)).all()
    receipts = db.scalars(
        select(Receipt).join(Pump, Pump.id == Receipt.pump_id).where(Pump.owner_id == owner.id)
        .order_by(Receipt.id.desc()).limit(12)
    ).all()
    total_litres_ml = sum(r.delivered_ml for r in receipts)
    total_charged = sum(r.charged_paise for r in receipts)
    faults = [r for r in receipts if r.fault_code]
    active = db.scalars(
        select(RunSession).where(RunSession.status.in_(("pending", "running", "stopping")))
    ).all()
    return {
        "pumps": [pump_json(p, db) for p in pumps],
        "active_sessions": [session_json(s, db) for s in active if s.pump_id in {p.id for p in pumps}],
        "recent_receipts": [receipt_json(r) for r in receipts],
        "totals": {
            "litres": round(total_litres_ml / 1000, 2),
            "revenue_paise": total_charged,
            "sessions": len(receipts),
            "faults": len(faults),
        },
        "ledger": [
            {
                "id": e.id,
                "kind": e.kind,
                "amount_paise": e.amount_paise,
                "balance_after": e.balance_after,
                "note": e.note,
                "at": _iso(e.created_at),
            }
            for e in db.scalars(select(LedgerEntry).order_by(LedgerEntry.id.desc()).limit(12)).all()
        ],
    }


@router.post("/owner/pumps/{pump_id}/fault")
def inject_fault(pump_id: int, body: FaultBody, owner: User = Depends(require_owner), db: OrmSession = Depends(get_db)):
    pump = db.get(Pump, pump_id)
    if pump is None or pump.owner_id != owner.id:
        raise HTTPException(404, "No such pump on your account")
    try:
        plan = schedule_fault(db, pump, body.kind, body.after_seconds)
    except FlowFairError as exc:
        _fail(exc)
    return {"pump_id": pump_id, "fault_plan": plan}


@router.post("/owner/pumps/{pump_id}/clear-fault")
def clear_fault_route(pump_id: int, owner: User = Depends(require_owner), db: OrmSession = Depends(get_db)):
    pump = db.get(Pump, pump_id)
    if pump is None or pump.owner_id != owner.id:
        raise HTTPException(404, "No such pump on your account")
    clear_fault(db, pump)
    return {"pump_id": pump_id, "fault_plan": {}}


@router.post("/demo/reset")
def demo_reset(db: OrmSession = Depends(get_db)):
    if not settings.demo_mode:
        raise HTTPException(403, "Demo reset is disabled")
    for model in (TelemetryEvent, Receipt, LedgerEntry, RunSession):
        db.query(model).delete()
    for pump in db.scalars(select(Pump)).all():
        pump.status = "idle"
        pump.fault_plan = json.dumps({})
        pump.last_seen_at = None
    balances = [50000, 35000, 20000]
    farmers = db.scalars(select(User).where(User.role == "farmer").order_by(User.id)).all()
    for index, user in enumerate(farmers):
        user.wallet_paise = balances[index] if index < len(balances) else 25000
    db.commit()
    return {"reset": True}
