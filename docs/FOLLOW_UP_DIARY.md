# Did the reminders help?

[Open the follow-up diary](https://kinrokin.github.io/Kinrokin/field-observation/). It works in a phone or desktop browser. To use it offline, download [field-observation.html](../site/field-observation.html) and open the saved file in a browser that supports local storage. Keep using the same browser and address, or move the diary with its backup. No sign-in, household server or installed JARVIS code is needed to record observations. The participant must have actual access to JARVIS to observe its use.

## What counts

Before the first full day, the operator chooses the calendar, task list or both that they ordinarily rely on. The scope is ordinary, noncritical household follow-ups with an agreed deadline. Count each once in that deadline’s day. An agreed change of deadline before the old deadline moves the item. A snooze or a late completion leaves it on the original day. Include due items with no cue. Keeping important reminders available takes precedence over any trial comparison.

The first 15 full local calendar days cover the usual routine. The next 15 are the JARVIS period. Record the actual workflow each day, including mixed use. For a baseline if JARVIS is already in use, record that exposure. Comparisons across the two periods describe what happened; their workload or circumstances may differ. The enrollment time zone stays fixed across travel and daylight-saving changes.

After a day ends, reconcile the chosen source and enter the number due. Record completion, cues and manual corrections separately. A reminder seen twice counts as one due follow-up with repeated cues. A follow-up completed late is a missed deadline, even if someone noticed a cue and manually recovered it. Unknown classifications stay in the denominator and widen the reported range. Without a completed day’s census, its denominator is unknown. Explicit zero-due days count as reviewed. Optional minutes or interruptions left blank stay unknown, including on zero-due days.

Each open diary represents one self-report. An operator can stop at any time and record their choice about future use. That answer is an intention at close. After the next seven full days, the same closed diary permits a single optional retrospective report. It records days JARVIS was actually used, days of confirmed non-use, unknown days, and whether use was self-initiated or prompted. The original decision stays on record. An absent follow-up, seven unknown days and seven observed days of non-use mean different things. Earlier backups lacking a post-trial field retain their original report until the operator explicitly records a follow-up. The browser sends no prompts. A physical phone banner, independent verification and a commercial outcome each require their own evidence. Individual browser display or provider-acceptance receipts are distinct from the operator’s report of what they actually noticed.

## Keep a copy or share totals

The diary stores counts and dates on this device. Browser storage can be cleared. Choose **Download private backup** periodically. Restore that JSON file into an empty diary before continuing on another browser. Clear the old copy only after confirming the new copy opens correctly. One operator should use one current copy at a time.

**Download aggregate report** includes study dates, the source and relationship the operator selected, counts for each phase, days without observations, and the end decision. Daily rows and update times are confined to the private backup. Neither file contains names, reminder text, household tasks or account credentials. Nothing is sent automatically. To share results, the participant chooses which aggregate file to release and who may receive it.

## Current evidence

The earlier [field calibration](FIELD_CALIBRATION.md) records interactive notices the operator saw and background notices they missed. It supplies no total number of due follow-ups over a fixed observation interval. The [device receipt guide](REMINDER_RECEIPTS.md) covers software events and a limited recent queue. Neither source supplies a completed before-and-after household measurement. An unused diary contains no observations.

For a reproducible browser check, install Python Playwright and Chromium in your test environment, then run `python tools/check_follow_up_diary.py --chromium /path/to/chromium` from the repository. It works with the network disabled and invented follow-ups.
