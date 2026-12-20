# VVC2 — Present from inside Veena Vatika (Phase 15)

Phase version: phase-15 (vvc2). Plan: /app/memory/product/plan_perfect.md → 15. Builds on VVC1 (Customers, profile, flats; reuses the family engine), PRE1–PRE5/CARD1 Present 2.0, TV pairing, BOOK1/PRE5 versions and share, visits. Product rules: overview.md.

## Goal
From a VV customer profile, staff run the whole meeting for the right flat without leaving the Veena Vatika module: present, pair the TV, see meeting history, hearts, book versions and share, and book visits.

## Decisions (CTO)
- **"Present" on the profile:**
  - With one flat, it opens that flat.
  - With several flats, a flat chooser appears ("Olive 116 · Model 116" / "Pearl 202 · Model P").
  - The meeting is always created for the chosen VV flat, so content resolves flat → model → tower → project. It must never show another flat's content (e.g. Marine 2 BHK).
- **Meeting shell inside VV:**
  - A red VV top bar: "Veena Vatika · <family> · <tower flat>", plus a "Back to profile" button.
  - The Present chapters inside it are unchanged.
  - Ending the meeting returns to the profile.
- **TV pairing from the profile:** "Pair TV" shows the code/QR, reusing the existing pairing.
- **Profile sections:**
  - Meetings: date, staff, flat, duration, chapters reached.
  - Hearts summary by room (read from selections).
  - Book versions (download PDF), the share link (create/copy/revoke) and visits (book / reschedule / cancel, reusing visits).
  - Next step: a date plus a note, shown on the Customers list as "Due today".
- **Old routes:** a family-section Present link of a VV family redirects into the VV meeting shell.
- **Tower dashboard:** VV → Towers shows per tower: customers, presented, confirmed.
- **CSV export of customers** (Owner/Sales Manager): no phones for other roles, no prices.
- **Carry-overs:**
  - the chip overlapping the page title in Present;
  - "View only" shown twice on the tower header;
  - FIX1 thumbnail Edit/Archive/Delete buttons → 44 px;
  - Live Helper button overlapping a chip at 390 px;
  - profile title clipped at 390 px;
  - attachments open in an in-app viewer (image/PDF), not a new tab;
  - a malformed walkthrough link is refused with a clear message instead of being saved.

## Functional requirements
- REQ-2094 [event] When staff tap "Present" on a profile with one flat, the system shall open the meeting for that VV flat inside the VV shell.
- REQ-2095 [event] When the family has several flats, the system shall first ask which flat to present.
- REQ-2096 [always] The meeting shall show only content resolved for the chosen flat (flat → model → tower → project).
- REQ-2097 [always] The meeting shell shall show "Veena Vatika · <family> · <tower flat>" with "Back to profile".
- REQ-2098 [event] When the meeting ends or Back is tapped, the system shall return to the same profile.
- REQ-2099 [event] When staff tap "Pair TV" on the profile, the system shall show the pairing code/QR for that meeting.
- REQ-2100 [always] The profile shall list meetings with date, staff, flat, duration and the furthest chapter reached.
- REQ-2101 [always] The profile shall show a hearts summary by room for each connected flat.
- REQ-2102 [always] The profile shall list book versions with PDF download, and the share link with create/copy/revoke.
- REQ-2103 [event] When staff book, reschedule or cancel a visit from the profile, the system shall use the existing visits engine and update the stage to "Visit booked" on booking.
- REQ-2104 [event] When staff set a next-step date, the Customers list shall show "Due today" / "Overdue" chips on that date.
- REQ-2105 [event] When an old family Present link of a VV family is opened, the system shall redirect into the VV meeting shell.
- REQ-2106 [always] VV → Towers shall show customers, presented and confirmed counts per tower.
- REQ-2107 [event] When the Owner or a Sales Manager exports Customers, the system shall download a CSV without prices.
- REQ-2108 [always] Attachments shall open in an in-app viewer (image zoom, PDF pages) without a new tab.
- REQ-2109 [unwanted] If a walkthrough link is malformed, then the system shall refuse to save it with "This link doesn't look right — check it starts with https://".
- REQ-2110 [always] Tap targets shall be ≥ 44 px (incl. FIX1 thumbnail buttons), with no overlaps (chip/title, Live Helper) and no clipped titles at 390 px.
- REQ-2111 [always] Non-VV families' Present, TV, book and share shall work exactly as before.

## Quality
Q-1914 Tag: Meet.Correct  Scale: meetings from VV profiles showing content of a different flat/tower  Meter: API + UI check on 3 flats on 3 models  Must: 0  Plan: 0
Q-1915 Tag: Meet.Speed  Scale: ms from "Present" tap to Welcome visible  Meter: browser timing, 5 trials  Must: ≤ 2000  Plan: ≤ 900
Q-1916 Tag: Meet.Inside  Scale: navigations to main-app pages or new tabs during a VV meeting  Meter: browser URL log  Must: 0  Plan: 0
Q-1917 Tag: Profile.Clarity  Scale: seconds for staff to find the last meeting, the hearts and the latest book of a family  Meter: human  Must: ≤ 20  Plan: ≤ 8
Q-1918 Tag: Device.Fit  Scale: overlaps / targets < 44 px / clipped titles at 390 and 1024  Meter: screenshots  Must: 0  Plan: 0
