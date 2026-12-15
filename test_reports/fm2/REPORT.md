# FM2 — Flat-specific options curation (Dec 15 2026)

Independent test: /app/test_reports/iteration_54.json. New tests/test_fm2_curation.py (15) + FIT1 + FM1b + FM1 = 68/68 pass with -n 0. All fm2 UI testids work. The tester found 2 real bugs (HIGH, MEDIUM); both fixed and re-verified (below).

## Built (/studio/fit/{flat type})
- **Choose from library** per option. Filters: room, level, size band, furniture type, colour. Paged with "Show more pictures". Mismatches warn but never block (wrong room / larger room / different furniture type). Picking sets the option's picture and toasts "also used in N rooms like this". The choice is stored per option id, so every room within ±4″ shares it. Meetings show it at once (source "database"); a choice beats the automatic match.
- **Manual review of dropped VV pictures** (no paid judge).
  - Approve shows the picture at once in meetings as "VV visualisation". Reject keeps it out.
  - Verdicts can be flipped; "Use this one" makes an approved VV picture the option's own picture.
  - Owner and Designer can review, using an editor-only thumbnail route. Sales gets 403.
- **The 22 ENG0 judge-passed VV pictures are approved by hand** (judge.manual = true).
- **Pin / Hide / ↑ ↓** per option for this flat type. Hidden options leave the meeting but stay visible to staff.
- **Undo** for the last pin / hide / order / Made-for change.
- **Made for your flat:** the Owner picks up to 3 designs per level and a cover picture per design for this flat type. The meeting uses these picks (note "Chosen for your flat by your designer") and the cover; otherwise it keeps the fit ranking.
- **Caption + private staff note** per option. The caption shows to the family. The note never appears in the meeting fit JSON or the TV state (verified).
- **Per-option history** (who / when / what) with Undo; unchanged fields leave no history.
- **Tag fixes** on picture cards (e.g. ceiling_type → "slat wall"). A new carded_at re-runs the group fill, so matching uses the fixed tag.
- **Most needed pictures:** empty options across all flat types, ranked by the real flats and meetings they serve, with their kit codes.
- **Render kit ZIP** per flat type: README + per empty option prompt.txt, to-scale sketch.png, grey-box greybox.png and kit code K+6 hex.
- **Bulk drop** by kit code anywhere in the file name (e.g. kitchen_K5C1A6E_v1.jpg). Pictures land as "waiting for your review". Files without a known code, or too large, are listed with the reason.
- **Coverage %** per flat type and per project. OWNER-3BHK: 21.5% (28 of 130 options; 17 VV). It rises as the Owner chooses library pictures or approves new drops. The ≥40% plan target is not reached yet: it needs about 24 library choices by the Owner.

## FM1b minors closed
- Archive a flat → Undo brings back its own flat-only plans (moved with the trash record).
- Your flat returns 404 for a flat that is not one of the family's flats or shown in its meetings.
- Hub "Use as 2D plan" toast has an **Undo** that restores the previous plan; the tester restored d9f3d4ec1a1c with it.

## Fixed after the tester
- HIGH: bulk drop read "kitchen" as a kit code. It now matches hex codes only and tries every match against the kit list.
- MEDIUM: Undo after a caption-only save undid an empty note change. Unchanged fields are now skipped, and the UI sends only changed fields.
- Designer thumbnails, VV re-review, the layout Undo button, library paging and the deduped Most-needed list are now in place; plural and grammar fixes made. The level filter now matches the level shown on the card.

## Shipping + deploy proof
- The production pack (v2) adds `fit_cur` and `fit_flat` for OWNER-3BHK, add-only by id. Staff notes and history stay in preview. Today there is no curation to ship: every test change was undone. The approved ENG0 pictures already ship.
- Double boot (scripts/double_boot.py) on an empty scratch DB:
  - 2 servers concurrently: health 1.0 s / 1.0 s, 0 tracebacks, 0 duplicate ids.
  - 2nd boot: 0 tracebacks, changed nothing.
- Fixed a pre-existing boot.py bug: an asyncio Task was being stored in boot_meta, raising a traceback at the end of every boot.

## Unchanged
- FIT1 toggles, chosen designs, active looks, prices hidden in meetings.
- Frozen PDFs hash-identical (tester).
- Zero paid AI.

## Evidence
- fit_bar_1440.jpg
- option_tools_1440.jpg
- choose_dialog_1440.jpg
