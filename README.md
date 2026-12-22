# FlowFair

**Metered, pay-per-litre irrigation for shared pumps.**
Baloon National Hackathon 2.0 · Round 2 working prototype · Aathithya Arasu S (solo entry).

A shared irrigation pump is billed by the owner's clock, never by the litre: a weak bore or a dry run
costs the same as a full flow. FlowFair retrofits the pump with a litre meter and a one-time pump token,
then settles the bill on the litres the meter actually counted.

Live demo: **https://flowfair.onrender.com**  
Demo video (37 s, silent, recorded on the hosted build): **https://flowfair.onrender.com/media/flowfair-demo.mp4** · [download copy](https://github.com/Aathi-27/flowfair/releases/download/v0.2-round2-demo/flowfair-demo.mp4)

## What is simulated, and what is real

This is a prototype, and it says so on every screen.

| Part | Status |
| --- | --- |
| Pump, starter, flow sensor, water source, faults | **Simulated in software.** No hardware is claimed and none is connected. |
| Payment | **Test-credit ledger.** Balances are seeded play money. No UPI, card or real rupee moves. |
| Session lifecycle, one-time token, session lock, telemetry, idempotency, settlement, receipts | **Real code, real database rows, covered by the test suite.** |

Hardware simulation is allowed by the Round 2 rules with disclosure; this file, the app footer and the
demo video all carry that disclosure.

## What works end to end

1. **Book litres.** A farmer picks a pump and a quantity. Credit for those litres is held on the ledger
   before anything starts, and the pump is locked to that one session.
2. **One-time pump token.** A six-digit token (shown as a QR) unlocks that pump for that session only.
   Wrong token, reused token and expired token are all refused; an expired token releases the hold in full.
3. **Metering.** The controller publishes telemetry with a unique event id every second. The API commits
   readings idempotently: a duplicate or delayed delivery cannot count the same water twice, and the meter
   can never run backwards.
4. **Fault handling.** A dry run trips the pump and settles on the litres delivered before the trip. A weak
   flow bills at the reduced flow. Neither charges the full authorised amount.
5. **Settlement and receipt.** The farmer is charged `litres delivered x rate`, capped at the hold. The
   unused hold is returned in the same transaction and a receipt is written exactly once.
6. **Owner dashboard.** Litres settled, revenue, sessions, faults, live session per pump, recent receipts
   and the test-credit ledger.

## Stack

- **API** FastAPI, SQLAlchemy 2, PostgreSQL (Neon) in production, SQLite for local runs and tests
- **Farmer app / owner dashboard** React 18 + Vite, served by the same FastAPI process
- **Device** Python simulator (`app/device/simulator.py`) with a one-second tick; the same physics module is
  used by the MQTT controller path
- **Auth** HS256 JWT issued by a demo sign-in (no passwords in the prototype)
- **Tests** pytest + FastAPI TestClient, 22 tests covering the money path

## Run it locally

```bash
# API + built frontend
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/uvicorn app.main:app --reload --port 8000     # http://127.0.0.1:8000

# frontend with hot reload (separate terminal)
cd frontend
npm install
npm run dev                                              # http://127.0.0.1:5173, proxies /api to :8000
```

Or the whole thing in a container:

```bash
docker compose up --build                                # http://127.0.0.1:8000
```

## Tests

```bash
cd backend && .venv/bin/python -m pytest -q
```

The suite covers the settlement arithmetic, a full session, the pump lock, credit hold and release, the
duplicate-telemetry guarantee, settlement idempotency, dry run and weak flow faults, and the token rules.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Liveness, pump count, whether MQTT is on |
| GET | `/api/demo/users` | Seeded demo accounts |
| POST | `/api/auth/demo` | Issue a JWT for a demo user |
| GET | `/api/pumps` | Pumps with rate, flow, status, active session |
| POST | `/api/sessions` | Book litres, hold credit, mint a pump token |
| POST | `/api/sessions/{id}/unlock` | Authenticate the token and start metering |
| POST | `/api/sessions/{id}/stop` | Ask the controller to stop and settle |
| POST | `/api/sessions/{id}/cancel` | Cancel an unstarted booking, release the hold |
| GET | `/api/sessions/{id}` | Live state: litres, charge so far, receipt |
| GET | `/api/sessions/{id}/events` | Recent telemetry with event ids |
| POST | `/api/telemetry` | Controller reading; duplicate event ids are ignored |
| GET | `/api/owner/summary` | Owner dashboard data |
| POST | `/api/owner/pumps/{id}/fault` | Arm a dry run, no-flow or weak-flow fault |
| POST | `/api/demo/reset` | Reset the demo data |

## Repository layout

```
backend/app/         FastAPI app, models, settlement rules, device simulator
backend/tests/       pytest suite
frontend/            React 18 + Vite farmer app and owner dashboard
docs/                architecture, API, disclosure, demo script
Dockerfile           multi-stage build used by the hosted demo
```

## Attribution

Concept icons and technology marks are the project's own SVG. No third-party code is vendored except the
dependencies listed in `backend/requirements.txt` and `frontend/package.json` (FastAPI, SQLAlchemy, React,
Vite, qrcode), all under their own open-source licences.
