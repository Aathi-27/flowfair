"""Pump physics shared by the in-process simulator and the MQTT controller.

The pump, the flow sensor and every fault are simulated. Nothing here talks to
hardware; a real controller publishes the same readings on the same topics.
"""
from __future__ import annotations

import json


def parse_plan(raw: str | None) -> dict:
    if not raw:
        return {}
    try:
        plan = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    return plan if isinstance(plan, dict) else {}


def flow_lpm(base_flow: float, plan: dict) -> float:
    factor = float(plan.get("flow_factor", 1.0) or 1.0)
    return max(base_flow * factor, 0.0)


def ml_for(elapsed_seconds: float, litres_per_minute: float) -> int:
    if elapsed_seconds <= 0 or litres_per_minute <= 0:
        return 0
    return int(elapsed_seconds * (litres_per_minute / 60.0) * 1000)


def fault_due(plan: dict, elapsed_seconds: float) -> str | None:
    """Which fault, if any, has come due at this point in the session."""
    dry = plan.get("dry_run_at_s")
    if dry is not None and elapsed_seconds >= float(dry):
        return "dry_run"
    no_flow = plan.get("no_flow_at_s")
    if no_flow is not None and elapsed_seconds >= float(no_flow):
        return "no_flow"
    return None
