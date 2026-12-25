# CONF2 · Confirm must always work (Owner live report, 24 Dec 2026)

Version: conf2-v1. Context: [overview.md](../overview.md) F-99. Earlier rules: MEET3 (confirm freezes a version, no PDF; works with nothing chosen; VV family without a flat sees "Add the family's flat to confirm").

Owner (after deploy to vvinterio.com): "Presentation module me selection ke baad Confirm nahi ho raha — na heart page se, na last summary wale se."

## Goal
Confirm on the Heart page and Final confirmation on the Summary always either confirm the version or tell the consultant exactly what to do — never a dead, missing or silent button.

## Functional requirements
- REQ-2770 [event] When Confirm (Heart page, header or bottom) is tapped, the system shall freeze a new confirmed version and show "Confirmed · version N".
- REQ-2771 [event] When Final confirmation (Summary) is tapped and the sheet is accepted, the system shall freeze a new confirmed version and show "Confirmed · version N".
- REQ-2772 [always] The system shall confirm for a legacy family, a VV family with a flat and model, and a VV family with a flat but no model.
- REQ-2773 [always] The system shall confirm when the hearts include Home Jewels, AI concept pictures (incl. ids like gap:<id>), CONT1-hidden pictures, Vibe Board looks, WoA items, Inspirational pictures, custom items and Keep-OFF products.
- REQ-2774 [unwanted] If confirming cannot happen (no flat linked, no family on the meeting, role not allowed, session ended, network/server error), then the system shall show the reason in plain words with one action button (e.g. "Link the family's flat", "Retry", "Sign in again") instead of hiding or silently disabling the button.
- REQ-2775 [state] While the latest version is already confirmed and nothing has changed, the system shall show "Confirmed · version N · nothing new to confirm" next to a visibly disabled button.
- REQ-2776 [event] When anything changes after a confirmation (heart, Keep toggle, note, room plan, vibe), the system shall enable Confirm again for version N+1.
- REQ-2777 [unwanted] If a confirm request fails on the server, then the system shall log it with a Ref, show "Couldn't confirm · Ref <x> · Retry", and keep every selection unchanged.
- REQ-2778 [event] When a version is confirmed, the system shall show it in the family profile's Confirmed selections (Create PDF available) within 5 s.
- REQ-2779 [always] The system shall use one shared confirm path for Heart and Summary so both behave identically. (interpreted)

## Quality requirements
Q-2770  Tag: Confirm.Reliability
        Scale: % of confirm taps across the REQ-2772/2773 fixture matrix that end in a new version or a plain-words reason
        Meter: browser test over every fixture case, Heart + Summary
        Must: 100 %
        Plan: 100 %
Q-2771  Tag: Confirm.Speed
        Scale: s from tap to "Confirmed · version N" (fixture with ~60 hearts)
        Meter: browser timing, 3 trials
        Must: 5 (estimate)
        Plan: 2
Q-2772  Tag: Trust.NoLoss
        Scale: hearts/selections/notes changed by a confirm or failed confirm
        Meter: before/after snapshot
        Must: 0
        Plan: 0
