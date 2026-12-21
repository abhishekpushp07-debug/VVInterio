# MEET3: Confirm always works, vibe Keep toggle, PDF moved to the family profile (Phase 34)

Phase version: phase-34 (meet3). Plan: plan_vibe.md → 34. Product: overview.md (F-87, F-88, F-89).
Source: Owner live feedback on b2bpe.com after the 21 Dec evening deploy. Owner gave full CTO authority: "don't ask, take the decisions".

## Goal
- In the meeting, the family can always confirm. Nothing has to be selected first.
- Vibe products are reviewed with one clear Keep toggle.
- No PDF is made or shown in the presentation. The staff make the PDF later (24–72 h) from the family profile. They then use it to prepare new walkthroughs and assets.

## Owner intent (CTO decisions on Owner authority)
- **Confirm never needs a selection.** No hearts, no model and "nothing chosen" all still confirm. The version freezes whatever exists, even if that is empty.
  - This applies to every family kind: VV flats, older families, and new non-VV families.
- **Confirm only freezes a version (vN).** It never builds a book or PDF, and never writes a PDF file.
- **Two buttons, one action.**
  - Summary gets one glowing primary button, "Final confirmation".
  - Heart's "Confirm" does the same thing.
- **Summary, per room: one "Products from the vibe" section.**
  - The label is written once, as the section header. It is no longer repeated under every product.
  - Each vibe product has a toggle, "Keep", which is ON by default (= accept). OFF shows "Rejected".
  - The toggle uses the existing room-plan skip store (`card1_vibe_skips`, `/roomplan/{sid}/skip` and `/tick`). Toggling back is the Undo.
  - Hearted products and the family's own picks are NOT in this section. They keep their place.
- **No PDF in the presentation.** Heart, Summary, the versions list in the meeting, the book draft and the TV show none of the following:
  - "Create PDF", "Download PDF" or "Share PDF";
  - version PDF links;
  - a book-PDF build.
  - The on-screen Summary itself stays.
  - All of this sits behind the Owner switch "PDF in meeting", default OFF. Turning it ON restores today's behaviour exactly.
- **Family profile: "Confirmed selections" card.** It appears on the Families profile and on the Veena Vatika family profile, and replaces the VV "Books" list. Each version shows:
  - vN, the date (IST), who confirmed it, and the counts;
  - one of: "PDF not made yet" / "Making PDF…" / "PDF ready".
  - Buttons: **Create PDF** → **Download PDF**, and **Make again**. Make again creates a new revision (r2…) and keeps the old revisions.
- **Create PDF** builds the PDF from the **frozen snapshot** of that version, never from today's live choices.
  - It uses today's book/PDF builder with its fallbacks (rich → simple → no pictures).
  - It runs as a background job with progress, and storage is Supabase-first.
  - Roles: Owner, Consultant and Designer can create. Others with profile access see the status and can download a ready PDF.
- **After Final confirmation, the staff can see it.**
  - The family profile shows "Ready for PDF".
  - The Families list shows a chip, "PDF to make", until a PDF exists. (interpreted)
- **Older confirmed versions keep their existing PDFs byte-identical**, shown as "PDF ready". Share links that already exist keep working.

## Golden rules
- Existing versions, PDFs, hearts, vibe skips, notes/remarks, room plans and share links are unchanged. Version numbering continues from the last one.
- Confirm is idempotent: a double tap or two devices create one version.
- 0 paid AI calls in tests. The PDF build makes the same calls it made before (it follows the existing switches), and tests use doubles.
- Small, reversible pockets. Snapshot before, diff after. Nothing else in the meeting changes.

## Pockets
0. Resume preview background jobs: delete `jobs_pause` in preview, keep the disk guard on, and leave the HJ collector OFF.
   - Read-only trace of the 2 heart records missing since the VB2 snapshot: which family each belongs to, and whether it is a test fixture or real.
   - If they are real, restore them from the snapshot with an audit entry. Report the result either way.
   - Take the snapshot: versions (pre5 + selreview), PDF SHAs, hearts, skips, notes, room plans.
1. Confirm without a selection on every family kind (remove the `nothing_chosen` and `no_model` blocks). Show the Confirm button in Heart for every family.
2. Confirm freezes only, with no PDF build. Fast and idempotent. Clear errors with a Ref.
3. Summary "Products from the vibe" section with the Keep toggle (default ON). Remove the per-product vibe captions in Summary.
4. Summary "Final confirmation" button, with its toast and the Confirmed state.
5. "PDF in meeting" Owner switch (default OFF). Hide every PDF control or link in Heart, Summary, the meeting versions list, the book draft and the TV.
6. Family profile "Confirmed selections" card (Families + VV profile), covering both version stores.
7. Create PDF background job from the frozen snapshot: progress, Download, Make again (revisions), failure with a Ref and Retry.
8. "Ready for PDF" badge on the profile and "PDF to make" chip on the Families list.
9. Layouts at 1280/1024/390, plus screenshots.
10. Tests (throwaway DB/fixtures, paid AI doubled) + snapshot diff + `meet3/tester_facts.md`.

## Functional requirements
- REQ-2500 [event] When staff tap Confirm in Heart with nothing selected, the system shall create version vN and show "Confirmed vN".
- REQ-2501 [unwanted] If the family has no model or no hearts, then the system shall still create the version (no "heart a look or items first" error).
- REQ-2502 [event] When a version is confirmed in the meeting, the system shall not build or store any PDF.
- REQ-2503 [unwanted] If Confirm is tapped twice or from two devices, then the system shall create exactly one new version.
- REQ-2504 [always] The Summary shall show, per room, one section headed "Products from the vibe" listing that room's vibe products.
- REQ-2505 [always] Each vibe product in that section shall have a "Keep" toggle that is ON by default.
- REQ-2506 [event] When staff switch a vibe product's Keep toggle OFF, the system shall mark it "Rejected" and drop it from the room plan.
- REQ-2507 [event] When staff switch it back ON, the system shall restore the product to the room plan.
- REQ-2508 [always] The Summary shall not repeat a "From your vibe" / "From the vibe" caption under each product.
- REQ-2509 [event] When staff tap "Final confirmation" in Summary, the system shall freeze version vN the same way as Heart's Confirm.
- REQ-2510 [state] While the Owner switch "PDF in meeting" is OFF, the presentation (Heart, Summary, the versions list, the book draft, TV) shall show no PDF create, download, share or link control.
- REQ-2511 [optional] Where "PDF in meeting" is ON, the system shall restore the previous in-meeting PDF behaviour.
- REQ-2512 [always] The family profile (Families and Veena Vatika) shall list every confirmed version with its PDF status.
- REQ-2513 [event] When staff tap "Create PDF" on a version, the system shall build the PDF from that version's frozen snapshot and show "PDF ready" with Download.
- REQ-2514 [unwanted] If the PDF build fails, then the system shall show "Couldn't make the PDF · Ref …" with Retry and leave the version unchanged.
- REQ-2515 [event] When staff tap "Make again", the system shall create a new PDF revision and keep the earlier revisions downloadable.
- REQ-2516 [always] Versions confirmed before MEET3 shall keep their existing PDFs byte-identical.
- REQ-2517 [state] While a confirmed version has no PDF, the Families list shall show the chip "PDF to make" on that family. (interpreted)
- REQ-2518 [unwanted] If a user without the Owner, Consultant or Designer role opens the card, then the system shall hide "Create PDF". (interpreted)

## Quality
```
Q-2500  Tag: MEET3.ConfirmSpeed
        Scale: seconds from tapping Confirm to the "Confirmed vN" toast
        Meter: browser timing, 10 trials on fixture families
        Must: ≤3 s
        Plan: ≤1 s
Q-2501  Tag: MEET3.ConfirmWorks
        Scale: % of Confirm attempts that succeed across family kinds (nothing chosen, VV no model, older, new)
        Meter: API + browser, every fixture kind
        Must: 100%
        Plan: 100%
Q-2502  Tag: MEET3.Kept
        Scale: changed old versions / PDF SHAs / hearts / skips / notes / share links
        Meter: snapshot diff
        Must: 0
        Plan: 0
Q-2503  Tag: MEET3.PdfFree
        Scale: PDF controls visible in the presentation while the switch is OFF
        Meter: browser scan of Heart, Summary, the versions list, the book draft and TV at 1280/390
        Must: 0
        Plan: 0
Q-2504  Tag: MEET3.PdfJob
        Scale: seconds from Create PDF to "PDF ready" for a typical 3 BHK fixture
        Meter: API timing, 3 trials
        Must: ≤120 s
        Plan: ≤45 s (estimate)
Q-2505  Tag: MEET3.Clarity
        Scale: Owner can tell kept vs rejected vibe products at a glance in Summary
        Meter: human
        Must: yes
        Plan: yes
Q-2506  Tag: MEET3.Layout
        Scale: overlapping or clipped elements in the Summary vibe section and the profile card at 1280/1024/390
        Meter: browser screenshots
        Must: 0
        Plan: 0
```
