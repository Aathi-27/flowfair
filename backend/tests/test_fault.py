from conftest import login, rewind, tick


def test_dry_run_trips_the_pump_and_charges_only_delivered_litres(client):
    owner = login(client, 4)
    farmer = login(client, 1)
    booked = client.post("/api/sessions", json={"pump_id": 1, "litres": 100}, headers=farmer).json()
    client.post(f"/api/sessions/{booked['id']}/unlock", json={"token": booked["token"]}, headers=farmer)

    armed = client.post("/api/owner/pumps/1/fault", json={"kind": "dry_run", "after_seconds": 5}, headers=owner)
    assert armed.status_code == 200, armed.text

    rewind(booked["id"], 10)
    tick(client)

    done = client.get(f"/api/sessions/{booked['id']}").json()
    assert done["status"] == "settled"
    assert done["end_reason"] == "fault"
    assert done["fault_code"] == "dry_run"
    receipt = done["receipt"]
    assert 0 < receipt["charged_paise"] < receipt["hold_paise"]
    assert receipt["refunded_paise"] == receipt["hold_paise"] - receipt["charged_paise"]

    pump = [p for p in client.get("/api/pumps").json() if p["id"] == 1][0]
    assert pump["status"] == "idle"


def test_weak_flow_bills_less_than_a_full_flow(client):
    owner = login(client, 4)
    farmer = login(client, 1)
    booked = client.post("/api/sessions", json={"pump_id": 1, "litres": 100}, headers=farmer).json()
    client.post(f"/api/sessions/{booked['id']}/unlock", json={"token": booked["token"]}, headers=farmer)

    client.post("/api/owner/pumps/1/fault", json={"kind": "weak_flow"}, headers=owner)
    rewind(booked["id"], 30)
    tick(client)

    weak = client.get(f"/api/sessions/{booked['id']}").json()
    client.post(f"/api/sessions/{booked['id']}/stop", headers=farmer)
    tick(client)
    weak = client.get(f"/api/sessions/{booked['id']}").json()

    # 30 s at 35% of 42 L/min is about 7.4 L, well under the 21 L a full flow gives.
    assert weak["delivered_litres"] < 10
    assert weak["receipt"]["charged_paise"] < 450


def test_fault_with_no_running_session_is_refused(client):
    owner = login(client, 4)
    res = client.post("/api/owner/pumps/1/fault", json={"kind": "dry_run"}, headers=owner)
    assert res.status_code == 409


def test_farmer_cannot_inject_a_fault(client):
    farmer = login(client, 1)
    res = client.post("/api/owner/pumps/1/fault", json={"kind": "dry_run"}, headers=farmer)
    assert res.status_code == 403
