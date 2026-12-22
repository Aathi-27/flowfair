# Disclosure

FlowFair is a prototype built for the Baloon National Hackathon 2.0 Round 2. The Round 2 rules allow
hardware simulations with proper disclosure, and this is that disclosure. It is repeated in the app footer,
in the README and in the demo video.

## Simulated

- **The pump, the starter and the motor.** No physical device is connected. A software simulator in the API
  process advances the meter once a second.
- **The flow sensor.** Litres are computed from a configured flow rate (42 L/min on Borewell 1, 26 L/min on
  Borewell 2), not measured from water.
- **The water source and its faults.** Dry runs, no-flow events and weak flow are armed from the owner
  dashboard and simulated on a timer.
- **Payment.** Every rupee in the app is test credit seeded in the database. There is no UPI, card, wallet or
  bank connection, and no real money moves at any point. "Credit held", "charged" and "returned" are ledger
  entries against those seeded balances.
- **Sign-in.** There are no passwords. The demo issues a token for a seeded account so a judge can move
  between the farmer app and the owner dashboard in one click.

## Real

- The session lifecycle, the credit hold, the one-time pump token and its expiry, the exclusive pump lock,
  the telemetry commit path with unique event ids, the fault-aware settlement, the receipts and the ledger
  are real code against a real database, and are covered by 22 automated tests.
- The hosted demo runs the same build as the repository: FastAPI, PostgreSQL and the React app.

## Attribution

- FastAPI, SQLAlchemy, Uvicorn, Pydantic (MIT / BSD), React and Vite (MIT), `qrcode` (MIT).
- No third-party code is vendored into the repository. All UI marks are drawn in the project's own SVG.

## Known limits

- One pump, one farmer at a time is enforced by a database index; there is no queue for the next farmer.
- The meter is time-based. A real flow sensor would publish pulses, and the same event contract would carry
  them without a change to the settlement code.
- The device loop runs inside the web process, so the service runs a single worker.
- A 15-minute idle spin-down on the free host means the first request after a quiet period can take about
  half a minute while the service wakes.
