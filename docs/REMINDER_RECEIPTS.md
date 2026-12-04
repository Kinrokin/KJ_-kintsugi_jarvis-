# Reading a reminder's history

A delayed worker can create a cue after its scheduled time. A provider can return after the browser has already reported that it displayed a reminder. The local operator can now recover those events separately after a restart.

```sh
cd components/household
python scripts/runtime_operator.py --config /path/to/your/private-config.json reminder-receipts
```

The command reads the 25 most recently queued device reminders. Each row includes the local reminder ID, queue time, expiry, attempted dispatch time and summary status. The `observations` map can hold these independent records.

| Observation | Meaning |
|---|---|
| `due` | Scheduled time for that cue, including a prior snooze. |
| `cue_created` | When the worker or foreground application actually offered the cue. |
| `PUSH_ACCEPTED`, `PUSH_REJECTED`, `ENDPOINT_EXPIRED`, `UNKNOWN_DELIVERY` | When the send operation returned to the host. A lost response leaves the delivery result uncertain. |
| `displayed` | The host received the browser's first report that its notification display call succeeded. |
| `display_failed` | The host received a report that the display call failed. A later successful display can still have its own record. |
| `opened` | The host received the browser's first notification-click report. |

Repeating a receipt preserves its original observation time. Actual handset display, noticing the cue and completing the underlying task each require separate evidence. A person can finish or reopen an ordinary task through its household controls. Click and display reports never change the obligation.

An absent browser phase is unknown. A device may be offline, the operating system may suppress delivery, or a receipt may be lost. Historical databases retain their original summary status and times. Independent phases that the older application discarded stay unknown. The operator command omits subscription endpoints, receipt tokens, household titles and source messages.

## Reproduction

Run the normal repository tests. For the additional browser check, run `python tools/reminder_browser_acceptance.py --chromium PATH-TO-CHROMIUM` in an environment with Python Playwright. It uses a temporary browser profile, localhost HTTP and SQLite with invented reminders. The provider's response and push input are controlled. The actual service worker, browser notification API and HTTP receipt handler run. Browsers which disallow notifications in headless mode exercise the display-failure path and explicitly report the unexercised positive case.

FIELD-014 concerns background-created provider tasks on the intended phone. The Household Web Push path is separate. Both need matched foreground/background device observations if they are to support a handset claim. No provider-account setup or external message is required for the local tests.
