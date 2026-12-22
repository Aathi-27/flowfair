# Round 2 submission, staged

Ready to paste into the Unstop Round 2 submission form. **Nothing here has been submitted.** The submission
is a name-bearing entry for the entrant, so it goes in only on his word.

Round 2 window: 22 Dec 00:00 IST to 24 Dec 00:00 IST. Round 3: 25-28 Dec.

## Fields

| Field | Value |
| --- | --- |
| Project title | FlowFair: metered, pay-per-litre irrigation |
| Team / entrant | aathithyaarasus (solo) |
| GitHub repository | https://github.com/Aathi-27/flowfair |
| Hosted prototype | https://flowfair.onrender.com |
| Demo video | https://github.com/Aathi-27/flowfair/releases/download/v0.2-round2-demo/flowfair-demo.mp4 (37 s, silent, recorded on the hosted build) |
| Documentation | In the repo: `README.md`, `docs/ARCHITECTURE.md`, `docs/API.md`, `docs/DISCLOSURE.md`, `docs/DEMO.md` |
| Setup instructions | `README.md` section "Run it locally" (uvicorn or docker compose) |

## Short description (about 90 words)

FlowFair retrofits a shared irrigation pump with a litre meter and a one-time pump token, so a farmer pays for
the water that reaches the field instead of the owner's clock. A farmer books litres, the credit is held, a
one-time QR token unlocks that pump only, and the controller meters the flow. Settlement charges the litres
delivered and returns the unused hold; a dry run trips the pump and bills only what flowed before the trip.
Every reading carries an event id, so a duplicate delivery cannot double-charge. The prototype includes a
farmer app, an owner dashboard, a ledger and receipts, with 22 automated tests.

## Disclosure line to include with the submission

The pump, flow sensor and faults are simulated in software, and payment runs on a test-credit ledger. No
hardware is claimed and no real money moves.

## What the judges can try in two minutes

1. Open the hosted link, press "Open the farmer app".
2. Pick Borewell 1, choose 100 L, authorise. Note the hold of Rs 45.00 and the token.
3. Press "Simulate the scan at the pump" and watch litres count up.
4. Press "Stop the pump". The receipt charges only the litres delivered and returns the rest.
5. Switch to the owner dashboard, start another session on Borewell 2, and press "Trip a dry run".
6. Watch the session close as a fault with a partial charge, and the ledger record it.

## Before submitting, confirm

- [ ] `https://flowfair.onrender.com/api/health` answers 200 (free tier sleeps; the first hit can take ~30 s).
- [ ] The video link opens without a sign-in.
- [ ] The repository is public and the README matches what the video shows.
- [ ] The disclosure line is in the submission text, not only in the repo.
