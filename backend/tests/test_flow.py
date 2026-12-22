import datetime as dt

from conftest import login, rewind, tick


def book(client, headers, pump_id=1, litres=100):
    res = client.post("/api/sessions", json={"pump_id": pump_id, "litres": litres}, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


def test_full_session_bills_only_delivered_litres(client):
    farmer = login(client, 1)
    booked = book(client, farmer, litres=100)
    assert booked["hold_paise"] == 4500
    assert booked["wallet_paise"] == 45500  # 500.00 - 45.00 held

    started = client.post(
        f"/api/sessions/{booked['id']}/unlock", json={"token": booked["token"]}, headers=farmer
    )
    assert started.status_code == 200, started.text
    assert started.json()["status"] == "running"

    rewind(booked["id"], 30)  # 30 s at 42 L/min = 21 L
    tick(client)

    live = client.get(f"/api/sessions/{booked['id']}").json()
    assert live["status"] == "running"
    assert 20.0 <= live["delivered_litres"] <= 22.0

    client.post(f"/api/sessions/{booked['id']}/stop", headers=farmer)
    tick(client)

    done = client.get(f"/api/sessions/{booked['id']}").json()
    assert done["status"] == "settled"
    receipt = done["receipt"]
    assert receipt["charged_paise"] == receipt["hold_paise"] - receipt["refunded_paise"]
    assert receipt["charged_paise"] < 4500
    assert receipt["end_reason"] == "stopped"

    me = client.get("/api/me", headers=farmer).json()
    assert me["wallet_paise"] == 50000 - receipt["charged_paise"]

    pump = [p for p in client.get("/api/pumps").json() if p["id"] == 1][0]
    assert pump["status"] == "idle"


def test_completed_session_stops_at_the_requested_litres(client):
    farmer = login(client, 1)
    booked = book(client, farmer, litres=20)
    client.post(f"/api/sessions/{booked['id']}/unlock", json={"token": booked["token"]}, headers=farmer)
    rewind(booked["id"], 120)  # far more than 20 L at 42 L/min
    tick(client)
    done = client.get(f"/api/sessions/{booked['id']}").json()
    assert done["status"] == "settled"
    assert done["end_reason"] == "completed"
    assert done["delivered_litres"] == 20.0
    assert done["receipt"]["charged_paise"] == 900  # 20 L * 45 paise


def test_pump_is_locked_to_one_session(client):
    farmer = login(client, 1)
    other = login(client, 2)
    book(client, farmer, litres=50)
    res = client.post("/api/sessions", json={"pump_id": 1, "litres": 50}, headers=other)
    assert res.status_code == 409
    assert res.json()["detail"]["code"] == "pump_busy"


def test_credit_is_held_and_released_on_cancel(client):
    farmer = login(client, 1)
    booked = book(client, farmer, litres=100)
    assert client.get("/api/me", headers=farmer).json()["wallet_paise"] == 45500
    res = client.post(f"/api/sessions/{booked['id']}/cancel", headers=farmer)
    assert res.status_code == 200
    assert client.get("/api/me", headers=farmer).json()["wallet_paise"] == 50000
    pump = [p for p in client.get("/api/pumps").json() if p["id"] == 1][0]
    assert pump["status"] == "idle"


def test_booking_more_than_the_wallet_is_refused(client):
    farmer = login(client, 3)  # Rs 200 credit
    res = client.post("/api/sessions", json={"pump_id": 1, "litres": 5000}, headers=farmer)
    assert res.status_code == 402
    assert res.json()["detail"]["code"] == "insufficient_credit"
