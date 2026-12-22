# Demo script (three minutes)

Record against the hosted URL, on a 1360x900 viewport, with the browser at 100%. Reset the demo first
(`POST /api/demo/reset`) so the numbers are clean.

| Time | On screen | Say |
| --- | --- | --- |
| 0:00 | Overview page | "A shared irrigation pump is billed by the owner's clock. A weak bore or a dry run costs the same as a full flow. FlowFair bills the litres the meter counted." |
| 0:20 | Open the farmer app, pick Borewell 1, 100 litres | "The farmer books litres, not hours. The credit for those litres is held before anything starts: forty-five rupees for a hundred litres at forty-five paise." |
| 0:40 | Press authorise, token appears | "The pump is now locked to this farmer, and a one-time token unlocks it. Ten minutes to use it, one use only." |
| 1:00 | Press simulate the scan | "On a real install the controller scans this QR. Here the button stands in for the scanner." |
| 1:10 | Live session, litres climbing, telemetry list | "The controller publishes a reading every second with an event id. The API commits each one once, so a duplicate or delayed message cannot count the same water twice." |
| 1:40 | Press stop the pump | "The farmer stops. Settlement runs on the litres delivered, not the amount authorised." |
| 1:55 | Receipt | "Three point six seven litres delivered, one rupee sixty-five charged, forty-three rupees thirty-five returned in the same transaction. A receipt is written exactly once." |
| 2:15 | Owner dashboard, second session with a dry run | "Now the fault case. Same booking, and the owner arms a dry run. The pump trips, and only the water that flowed before the trip is billed." |
| 2:45 | Receipt with the fault, ledger | "That is the difference from hourly rental: a dry run costs the farmer almost nothing, and the owner finally has a record of why the motor stopped." |
| 3:00 | Close on the overview | "The pump, the sensor and the faults are simulated in software, and payment runs on a test-credit ledger. No hardware and no real money are claimed." |

## Shot list for the recording

1. `01-landing` overview
2. `02-farmer` pump and quantity selection
3. `03-token` QR and code
4. `04-live` meter running with telemetry rows
5. `05-receipt` settled receipt
6. `06-owner` dashboard with the ledger
7. `07-fault` a session ended by a dry run

## After recording

- Upload to YouTube as unlisted (or attach the MP4 to the submission if Unstop takes a file).
- Add the link to the README and to the submission notes.
- Confirm the hosted URL answers `/api/health` on the morning of the 23rd before submitting.
