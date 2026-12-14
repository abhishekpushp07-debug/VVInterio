# Cycle 5 — Journeys (plan phases 10–12)

Accounts: `/app/memory/test_credentials.md`. Earlier journeys remain valid. Use Green Meadows C-1102 (3 BHK Type C) unless stated.

## Family arrival
- JRN-185 · steps: as Consultant tap New family; enter "Mehta family", mobile 98765 43210, city Pune, Green Meadows → Tower C → 1102; save · expected: family selection "FS-2026-…" opens with C-1102 profile attached (3 BHK Type C, 1,450 sq ft, all areas).
- JRN-186 · steps: enter mobile 12345 · expected: "Enter a valid 10-digit mobile number".
- JRN-187 · steps: start another New family with 98765 43210 · expected: "Open existing family" offered before creating.
- JRN-188 · steps: add members Rohan (Father, decision maker), Priya (Mother, decision maker), Aarav (Son); map Aarav → Kids bedroom · expected: saved; room shows "Aarav".
- JRN-189 · steps: mark Balcony deferred; mark the Living sofa retained · expected: Balcony shows deferred; Living sofa shows "Yours (retained)".
- JRN-190 · steps: set budget band, move-in month, likes/dislikes, Hindi preference, source Walk-in; link calculator estimate EST-2026-… · expected: all saved; budget band hidden from presentation.
- JRN-191 · steps: open Families list · expected: search by "Mehta", last 4 "3210" and "C-1102" find it; status chip New; phones masked.
- JRN-192 · steps: open the family timeline · expected: creation, members, room changes each with actor and IST time.
- JRN-193 · steps: add a second flat (Aranya B-502) to the Mehta family · expected: two selections under one family.
- JRN-194 · steps: archive a test family · expected: gone from default list; found under Archived.

## Present mode & TV
- JRN-195 · steps: on the Mehta selection tap Present · expected: full-screen light presentation; chapters Welcome · Your flat · InDesign · Customise · Mood boards · Review; unbuilt chapters show "Coming next"; no prices or staff tools.
- JRN-196 · steps: Welcome chapter · expected: "Mehta family" and "Green Meadows · C-1102 · 3 BHK Type C"; welcome film plays inside the page on click.
- JRN-197 · steps: Your flat chapter · expected: every area with type and size; Balcony deferred; retained sofa shown.
- JRN-198 · steps: tap Show on TV; in a second browser open /tv and enter the code · expected: TV shows the same chapter.
- JRN-199 · steps: change chapter and room on the tablet 10 times · expected: TV follows each within 1 s.
- JRN-200 · steps: enter a wrong code on /tv; wait past 10 minutes with an unused code and try it · expected: "This code has expired — ask your designer for a new one".
- JRN-201 · steps: take the TV offline 10 s, then online · expected: last screen stays; follows again within 5 s.
- JRN-202 · steps: inspect the TV page (DOM + network) · expected: no prices, budget band, notes or internal fields.
- JRN-203 · steps: toggle Show prices on the tablet · expected: indicative prices appear (labelled GST extra) on tablet and TV; off again hides them.
- JRN-204 · steps: swipe and arrow keys; use room rail · expected: navigation works on both.
- JRN-205 · steps: close and reopen Present · expected: resumes at the last chapter.
- JRN-206 · steps: End TV session · expected: TV returns to pairing screen.
- JRN-207 · steps: present on a phone (390 px) without TV · expected: usable full-screen presentation.
- JRN-208 · steps: end the meeting · expected: summary screen; timeline records duration and chapters seen.
- JRN-209 · steps: view every chapter at 1920×1080 · expected: images sharp, not stretched; text-reveal titles; reduced-motion disables animation.

## Films (YouTube)
- JRN-210 · steps: as Owner paste a YouTube watch link, a youtu.be link and a shorts link · expected: each added with fetched title and thumbnail.
- JRN-211 · steps: paste a non-YouTube URL and a private/removed video link · expected: "This video can't be played here — set it to Unlisted or Public with embedding allowed".
- JRN-212 · steps: open Films page before clicking play · expected: no YouTube player loaded; click → plays inside the ERP via youtube-nocookie.
- JRN-213 · steps: tag a film to Modern · Graphite Line and set it featured; set another as welcome film · expected: shows on the style page; welcome film plays in the Welcome chapter.
- JRN-214 · steps: open Connect YouTube channel without credentials configured · expected: "Connect YouTube — needs the owner's Google login setup"; link-paste still works.
- JRN-215 · steps: as Consultant try to add or archive a film (API) · expected: 403.
- JRN-216 · steps: play a film twice · expected: play count rises by 2.
