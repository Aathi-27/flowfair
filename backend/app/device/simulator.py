"""In-process device simulator.

Used when no MQTT broker is configured (and as the fallback when the broker is
unreachable). One tick per second per running session, the same event contract
the MQTT controller uses.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import logging

from sqlalchemy import select

from ..models import Pump, Session, utcnow
from ..services import commit_telemetry, settle_session
from . import physics

log = logging.getLogger("flowfair.simulator")


def _aware(value: dt.datetime | None) -> dt.datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=dt.timezone.utc)
    return value


class DeviceSimulator:
    def __init__(self, session_factory, tick_seconds: float = 1.0):
        self.session_factory = session_factory
        self.tick_seconds = tick_seconds
        self.last_tick: dt.datetime | None = None
        self.ticks = 0

    def tick(self) -> dict:
        """Advance every running session by one interval."""
        stats = {"sessions": 0, "committed": 0, "settled": 0}
        db = self.session_factory()
        try:
            sessions = db.scalars(
                select(Session).where(Session.status.in_(("running", "stopping")))
            ).all()
            for session in sessions:
                stats["sessions"] += 1
                pump = db.get(Pump, session.pump_id)
                now = utcnow()
                started = _aware(session.started_at) or now
                last = _aware(session.last_tick_at) or started
                dt_s = max((now - last).total_seconds(), 0.0)
                elapsed = (now - started).total_seconds()
                plan = physics.parse_plan(pump.fault_plan)

                fault = physics.fault_due(plan, elapsed)
                if fault:
                    # The controller keeps metering until the trip, so bill the
                    # water that flowed before the fault, not the whole tick.
                    fault_at = float(plan.get(f"{fault}_at_s", elapsed))
                    ran_s = max(min(fault_at, elapsed) - (elapsed - dt_s), 0.0)
                    rate = physics.flow_lpm(pump.flow_lpm, plan)
                    trip_ml = min(session.delivered_ml + physics.ml_for(ran_s, rate), session.requested_litres * 1000)
                    session.tick_index += 1
                    commit_telemetry(db, session, f"s{session.id}-f{session.tick_index}", trip_ml, rate, "simulator")
                    session = db.get(Session, session.id)
                    settle_session(db, session, "fault", fault)
                    pump.fault_plan = "{}"
                    db.commit()
                    stats["settled"] += 1
                    continue

                if session.status == "stopping":
                    settle_session(db, session, "stopped")
                    stats["settled"] += 1
                    continue

                rate = physics.flow_lpm(pump.flow_lpm, plan)
                target_ml = session.requested_litres * 1000
                new_ml = min(session.delivered_ml + physics.ml_for(dt_s, rate), target_ml)
                session.tick_index += 1
                event_id = f"s{session.id}-t{session.tick_index}"
                committed, delivered = commit_telemetry(db, session, event_id, new_ml, rate, "simulator")
                session = db.get(Session, session.id)
                session.last_tick_at = now
                pump.last_seen_at = now
                if committed:
                    stats["committed"] += 1
                if delivered >= target_ml:
                    settle_session(db, session, "completed")
                    stats["settled"] += 1
                else:
                    db.commit()
        except Exception:  # keep the loop alive; log and carry on
            log.exception("simulator tick failed")
            db.rollback()
        finally:
            db.close()
        self.last_tick = utcnow()
        self.ticks += 1
        return stats

    async def run_forever(self) -> None:
        log.info("device simulator started, tick=%ss", self.tick_seconds)
        while True:
            self.tick()
            await asyncio.sleep(self.tick_seconds)
