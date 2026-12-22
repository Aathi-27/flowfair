"""Seed data for the demo: two pumps, three farmers, one owner."""
from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession

from .models import Pump, User


def seed(db: OrmSession) -> None:
    if db.scalar(select(User).limit(1)) is not None:
        return

    owner = User(
        name="Selvaraj M",
        role="owner",
        phone="+91 98400 11223",
        village="Kallanai, Thanjavur",
        wallet_paise=0,
    )
    farmers = [
        User(name="Ravi K", role="farmer", phone="+91 90031 44512", village="Kallanai, Thanjavur", wallet_paise=50000),
        User(name="Meena S", role="farmer", phone="+91 94440 87120", village="Kallanai, Thanjavur", wallet_paise=35000),
        User(name="Arun P", role="farmer", phone="+91 97910 22118", village="Alangudi, Thanjavur", wallet_paise=20000),
    ]
    db.add_all(farmers)
    db.flush()
    db.add(owner)
    db.flush()

    pumps = [
        Pump(
            owner_id=owner.id,
            name="Borewell 1",
            village="Kallanai, Thanjavur",
            rate_paise_per_litre=45,
            flow_lpm=42.0,
            status="idle",
            fault_plan=json.dumps({}),
        ),
        Pump(
            owner_id=owner.id,
            name="Borewell 2",
            village="Alangudi, Thanjavur",
            rate_paise_per_litre=38,
            flow_lpm=26.0,
            status="idle",
            fault_plan=json.dumps({}),
        ),
    ]
    db.add_all(pumps)
    db.commit()
