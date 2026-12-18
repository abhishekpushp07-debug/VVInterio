# SUPA2 — Supabase uploads trial (7 days) + "where files landed"

Phase version: supa2 (builds on SUPA1 c9815a9; see /app/memory/product/supa1/requirement.md and overview.md)

## Goal
Turn on "New uploads to Supabase" in preview as a 7-day trial and give the Owner a clear view of where every new file landed (Supabase vs Emergent) and why.

## Decisions (CTO)
- Region stays **us-east-1** (new project pjmqdgsylfsnjfrmohhc). Media is streamed through our server, which reaches Supabase via the US (Chicago edge), so a US project is the right neighbour. The Mumbai move is NOT built (out of scope).
- No existing asset is copied. Mirror stays OFF. No deploy/republish (user publishes).
- Trial state is stored in the environment's own database, so production stays OFF after any republish until an Owner starts a trial there.

## Functional requirements
- REQ-1828 [event] When the Owner taps "Start 7-day trial" in Studio → Asset sync → Storage, the system shall turn the new-uploads switch ON with an end time exactly 7 days later.
- REQ-1829 [unwanted] If the Supabase connection check fails at start, then the system shall refuse to start with "Supabase not reachable — trial not started".
- REQ-1830 [state] While the trial runs, the storage panel shall show "Trial on · ends <date, time IST> · <n> days left".
- REQ-1831 [event] When the trial end time passes, the system shall switch new uploads back to Emergent automatically.
- REQ-1832 [event] When the trial has ended, the panel shall show "Trial ended" with "Keep Supabase on" and "Keep off" buttons.
- REQ-1833 [event] When the Owner taps "Stop trial now", the system shall switch new uploads back to Emergent at once.
- REQ-1834 [always] The system shall keep every Supabase file readable after the trial ends.
- REQ-1835 [always] The system shall keep an Emergent backup copy of every file saved to Supabase.
- REQ-1836 [always] The panel shall show a "Where files landed" list of every file saved since the trial started, newest first.
- REQ-1837 [always] Each row shall show file name, type (Pattern, Product, PDF picture, Plan, Plan thumbnail, Sync import), project/tower/model, size, landed on (Supabase · Emergent fallback · Emergent – over 50 MB), reason for any fallback, time IST, and "Backup ✓".
- REQ-1838 [always] The panel shall show totals: files and MB on Supabase, on Emergent fallback, over the limit.
- REQ-1839 [optional] Where the Owner filters by landed-on or type, the list shall show only matching rows with the count.
- REQ-1840 [event] When the Owner taps "Check trial files", the system shall verify each Supabase file's size and sha256 against its record and show "<n>/<n> OK" or the failing file names.
- REQ-1841 [unwanted] If a Supabase copy fails the check, then the system shall serve that file from its Emergent backup and mark the row "Served from backup".
- REQ-1842 [event] When the Owner taps "Download CSV", the system shall download the full list as a CSV.
- REQ-1843 [always] The system shall save new files in Supabase under an environment folder (`preview/` or `live/`) so preview and production files never mix (interpreted).
- REQ-1844 [always] Only the Owner shall see the trial controls and the list; other roles get 403.
- REQ-1845 [unwanted] If a test fixture is dropped, then the system shall delete only that fixture's Supabase files and records.
- REQ-1846 [always] The service-role key shall never appear in any response, page or log.
- REQ-1847 [event] When the build is verified, the builder shall start the 7-day trial in preview (interpreted).

## Quality
Q-1828 Tag: Upload.Speed  Scale: seconds from tap to image shown for a 5 MB image  Meter: builder timing, 5 trials  Must: ≤ 6 s  Plan: ≤ 3 s
Q-1829 Tag: Upload.Safety  Scale: uploads lost (no readable copy anywhere)  Meter: Check trial files + fallback test  Must: 0  Plan: 0
Q-1830 Tag: Media.Display  Scale: Supabase-stored images shown at original quality (no recompression, no stretch)  Meter: sha256 match on read, visual check  Must: 100%  Plan: 100%
Q-1831 Tag: Panel.Speed  Scale: ms to render "Where files landed" with 500 rows  Meter: browser timing, 3 trials  Must: ≤ 1500 ms  Plan: ≤ 600 ms
Q-1832 Tag: Panel.Clarity  Scale: seconds for Owner to answer "how many files are on Supabase?"  Meter: human  Must: ≤ 10 s  Plan: ≤ 3 s
Q-1833 Tag: Access.Exposure  Scale: non-Owner requests that return trial data  Meter: API tests per role  Must: 0  Plan: 0
Q-1834 Tag: Panel.Mobile  Scale: horizontal scroll / clipped text at 390 px width  Meter: browser screenshot  Must: none  Plan: none
