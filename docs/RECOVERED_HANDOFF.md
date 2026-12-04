# One recovered handoff

A fictional school pickup changes. The household needs to make a new arrangement. A message reaching a staging inbox and a person making that arrangement are two separate events. This demonstration follows one source through both local components.

Run from a checkout with Python 3.10 or later and IANA time-zone data.

```sh
python tools/household_handoff.py
python tools/check_household_handoff.py
```

| Interruption | Result after reopening the stores |
|---|---|
| The consumer stops before the local write | The next delivery stages one candidate and acknowledges it once. |
| The consumer stops after the local write and before acknowledgment | The next delivery reuses the staged candidate. One receipt and one acknowledgment remain. |

The demo reads the delivered source and simulates a reviewer explicitly selecting it as a household candidate. The bridge has no production writer into household state. Acceptance opens the obligation. Reopening the household after logging the transport report still shows it open. A user report completes it and a deliberate undo reopens it. All input, credentials, and states are synthetic. The single-process fixture blocks network socket connections and sends. The receipt reports the observed attempt count. The second command checks both interruption positions and rejects a swapped interruption, an acknowledgment missing from the gateway, and a prematurely closed household obligation, in normal and optimized Python.

## Day mode and older work

Household-wide Simplify applies to the due instant expressed in the household's calendar zone. A routine's own zone still determines its scheduled time. Earlier installations default to America/Chicago. Select the calendar for new modes with:

```sh
cd components/household
python -m jarvis.cli --state /path/to/private-state init --timezone America/Los_Angeles
```

A queued selection retains its tap time and the calendar where it was made. Changing the household zone keeps earlier selections on their original calendar days. When two selected days overlap, the later tap wins even if the earlier one synchronizes last. Completed occurrences retain the steps the person reported.

Open routines are ordered by due time. **Show more routines** makes the remaining cards reachable with a keyboard. **Show earlier captures** makes older inbox entries actionable. The optional browser trial starts the actual local HTTP server using temporary SQLite state and an invented household. It requires Playwright and an installed Chromium executable. From the repository root:

```sh
python tools/browser_acceptance.py --chromium /path/to/chromium
```

At 390 × 844 the December 4 test opened 13 routines and 21 captures, saved an action from the oldest capture, and reopened it. At the Chicago–Los Angeles date boundary the banner and recorded completion both used the minimum pace.

## What the device still has to show

The browser trial did not send a handset notification. Use the [field calibration](FIELD_CALIBRATION.md) for earlier observations. For a consenting operator's phone trial, create paired noncritical manual and background reminders with identical lead time, account, timezone and permissions. Alternate the order across two days. Record the creation and due times, provider response, actual display time, whether seen or dismissed and the separately reported completion. Keep missed displays in the denominator. Deliberately dismiss one reminder and confirm its task remains open. Until observed, device delivery and workload improvement remain open questions.
