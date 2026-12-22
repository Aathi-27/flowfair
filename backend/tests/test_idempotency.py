from conftest import login, rewind, tick


def _running_session(client, headers, litres=100):
    booked = client.post("/api/sessions", json={"pump_id": 1, "litres": litres}, headers=headers).json()
    client.post(f"/api/sessions/{booked['id']}/unlock", json={"token": booked["token"]}, headers=headers)
    return booked


def test_duplicate_telemetry_is_ignored(client):
    farmer = login(client, 1)
    booked = _running_session(client, farmer)

    first = client.post(
        "/api/telemetry",
        json={"session_id": booked["id"], "event_id": "evt-1", "litres_ml": 5000, "flow_lpm": 42},
    )
    assert first.status_code == 200
    assert first.json() == {"committed": True, "duplicate": False, "delivered_ml": 5000}

    again = client.post(
        "/api/telemetry",
        json={"session_id": booked["id"], "event_id": "evt-1", "litres_ml": 5000, "flow_lpm": 42},
    )
    assert again.status_code == 200
    assert again.json() == {"committed": False, "duplicate": True, "delivered_ml": 5000}

    live = client.get(f"/api/sessions/{booked['id']}").json()
    assert live["delivered_litres"] == 5.0


def test_a_delayed_event_cannot_roll_the_meter_backwards(client):
    farmer = login(client, 1)
    booked = _running_session(client, farmer)
    client.post("/api/telemetry", json={"session_id": booked["id"], "event_id": "a", "litres_ml": 9000})
    client.post("/api/telemetry", json={"session_id": booked["id"], "event_id": "b", "litres_ml": 3000})
    live = client.get(f"/api/sessions/{booked['id']}").json()
    assert live["delivered_litres"] == 9.0


def test_settlement_is_idempotent(client):
    farmer = login(client, 1)
    booked = _running_session(client, farmer)
    client.post("/api/telemetry", json={"session_id": booked["id"], "event_id": "x1", "litres_ml": 10_000})
    client.post(f"/api/sessions/{booked['id']}/stop", headers=farmer)
    tick(client)
    first = client.get(f"/api/sessions/{booked['id']}").json()["receipt"]

    tick(client)  # nothing left to do; must not charge twice
    second = client.get(f"/api/sessions/{booked['id']}/receipt").json()
    assert first["id"] == second["id"]
    assert second["charged_paise"] == 450

    me = client.get("/api/me", headers=farmer).json()
    assert me["wallet_paise"] == 50000 - 450
