# API

Base URL: the hosted app origin. All endpoints are under `/api`. Interactive docs at `/docs`.

Auth: `POST /api/auth/demo` returns a JWT. Send it as `Authorization: Bearer <token>`. The demo has no
passwords; pick a seeded account.

## Public

| Method | Path | Body | Returns |
| --- | --- | --- | --- |
| GET | `/api/health` | - | `{ok, app, version, pumps, mqtt_enabled, demo_mode, time}` |
| GET | `/api/demo/users` | - | Seeded accounts with role and balance |
| POST | `/api/auth/demo` | `{user_id}` | `{token, user}` |
| GET | `/api/pumps` | - | Pumps with rate, flow, status, active session id |

## Farmer

| Method | Path | Body | Notes |
| --- | --- | --- | --- |
| POST | `/api/sessions` | `{pump_id, litres}` | Holds `litres x rate`, locks the pump, returns the session plus the one-time `token` |
| POST | `/api/sessions/{id}/unlock` | `{token}` | Starts metering. 403 wrong token, 409 reused, 410 expired (hold released) |
| POST | `/api/sessions/{id}/stop` | - | Asks the controller to stop; the next tick settles |
| POST | `/api/sessions/{id}/cancel` | - | Only before the pump starts; releases the hold in full |
| GET | `/api/sessions/{id}` | - | Live state: delivered litres, charge so far, receipt when settled |
| GET | `/api/sessions/{id}/events` | - | Recent telemetry rows with event ids |
| GET | `/api/sessions/{id}/receipt` | - | The receipt, once settled |
| GET | `/api/me` | - | Profile, balance and the last ten sessions |

## Controller

| Method | Path | Body | Notes |
| --- | --- | --- | --- |
| POST | `/api/telemetry` | `{session_id, event_id, litres_ml, flow_lpm, source}` | Commits a reading. A duplicate `event_id` returns `{committed: false, duplicate: true}` and changes nothing |

## Owner

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/api/owner/summary` | Pumps, active sessions, recent receipts, totals, ledger |
| POST | `/api/owner/pumps/{id}/fault` | `{kind: dry_run|no_flow|weak_flow, after_seconds}` |
| POST | `/api/owner/pumps/{id}/clear-fault` | Disarms a fault plan |

## Demo

| Method | Path | Notes |
| --- | --- | --- |
| POST | `/api/demo/reset` | Clears sessions, receipts, telemetry and the ledger, restores seeded balances |

## Error shape

Business-rule failures return a 4xx with a stable code:

```json
{"detail": {"code": "insufficient_credit", "message": "Not enough test credit. This booking holds Rs 45.00, your balance is Rs 20.00"}}
```

Codes used: `litres_out_of_range`, `pump_busy`, `insufficient_credit`, `bad_token`, `already_unlocked`,
`already_settled`, `token_expired`, `not_running`, `no_running_session`, `bad_fault`.
