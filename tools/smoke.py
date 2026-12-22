#!/usr/bin/env python3
"""End-to-end smoke test against a running FlowFair instance."""
import json
import sys
import time
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://flowfair.onrender.com").rstrip("/")


def call(method, path, payload=None, token=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=90) as res:
        body = res.read().decode()
        return json.loads(body) if body else {}


def main():
    health = call("GET", "/api/health")
    print("health:", health)

    call("POST", "/api/demo/reset")
    users = call("GET", "/api/demo/users")
    farmer = next(u for u in users if u["role"] == "farmer")
    owner = next(u for u in users if u["role"] == "owner")
    ftok = call("POST", "/api/auth/demo", {"user_id": farmer["id"]})["token"]
    otok = call("POST", "/api/auth/demo", {"user_id": owner["id"]})["token"]

    booked = call("POST", "/api/sessions", {"pump_id": 1, "litres": 60}, ftok)
    print("booked: session", booked["id"], "hold", booked["hold_paise"], "token", booked["token"])
    started = call("POST", f"/api/sessions/{booked['id']}/unlock", {"token": booked["token"]}, ftok)
    print("started:", started["status"])

    time.sleep(8)
    live = call("GET", f"/api/sessions/{booked['id']}")
    print("live:", live["status"], live["delivered_litres"], "L, charge", live["charge_so_far_paise"])

    call("POST", f"/api/sessions/{booked['id']}/stop", None, ftok)
    time.sleep(3)
    done = call("GET", f"/api/sessions/{booked['id']}")
    receipt = done["receipt"]
    print("settled:", done["status"], json.dumps(receipt))

    assert done["status"] == "settled", done["status"]
    assert receipt["charged_paise"] + receipt["refunded_paise"] == receipt["hold_paise"]
    assert receipt["charged_paise"] < receipt["hold_paise"]
    assert receipt["delivered_litres"] > 0

    me = call("GET", "/api/me", None, ftok)
    print("wallet after:", me["wallet_paise"], "(started", farmer["wallet_paise"], ")")
    assert me["wallet_paise"] == farmer["wallet_paise"] - receipt["charged_paise"]

    # fault path
    booked2 = call("POST", "/api/sessions", {"pump_id": 2, "litres": 40}, ftok)
    call("POST", f"/api/sessions/{booked2['id']}/unlock", {"token": booked2["token"]}, ftok)
    time.sleep(3)
    call("POST", "/api/owner/pumps/2/fault", {"kind": "dry_run", "after_seconds": 3}, otok)
    time.sleep(6)
    faulted = call("GET", f"/api/sessions/{booked2['id']}")
    print("fault session:", faulted["status"], faulted["end_reason"], faulted["fault_code"],
          faulted["delivered_litres"], "L charged", faulted["receipt"]["charged_paise"] if faulted["receipt"] else None)
    assert faulted["status"] == "settled"
    assert faulted["fault_code"] == "dry_run"

    summary = call("GET", "/api/owner/summary", None, otok)
    print("owner totals:", summary["totals"])
    print("SMOKE OK")


if __name__ == "__main__":
    main()
