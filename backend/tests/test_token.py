import datetime as dt

from conftest import SessionLocal, login


def _book(client, headers, litres=50):
    return client.post("/api/sessions", json={"pump_id": 1, "litres": litres}, headers=headers).json()


def test_wrong_token_is_refused(client):
    farmer = login(client, 1)
    booked = _book(client, farmer)
    res = client.post(f"/api/sessions/{booked['id']}/unlock", json={"token": "000000"}, headers=farmer)
    assert res.status_code == 403
    assert res.json()["detail"]["code"] == "bad_token"


def test_token_works_once(client):
    farmer = login(client, 1)
    booked = _book(client, farmer)
    first = client.post(f"/api/sessions/{booked['id']}/unlock", json={"token": booked["token"]}, headers=farmer)
    assert first.status_code == 200
    second = client.post(f"/api/sessions/{booked['id']}/unlock", json={"token": booked["token"]}, headers=farmer)
    assert second.status_code == 409
    assert second.json()["detail"]["code"] == "already_unlocked"


def test_expired_token_releases_the_credit(client):
    farmer = login(client, 1)
    booked = _book(client, farmer, litres=100)

    from app.models import Session as RunSession

    with SessionLocal() as db:
        row = db.get(RunSession, booked["id"])
        row.token_expires_at = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)
        db.commit()

    res = client.post(f"/api/sessions/{booked['id']}/unlock", json={"token": booked["token"]}, headers=farmer)
    assert res.status_code == 410
    me = client.get("/api/me", headers=farmer).json()
    assert me["wallet_paise"] == 50000


def test_another_farmer_cannot_drive_your_session(client):
    farmer = login(client, 1)
    other = login(client, 2)
    booked = _book(client, farmer)
    res = client.post(f"/api/sessions/{booked['id']}/unlock", json={"token": booked["token"]}, headers=other)
    assert res.status_code == 403
