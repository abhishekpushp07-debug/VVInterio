# Cycle 7 — Journeys (plan phases 16–18)

Accounts: `/app/memory/test_credentials.md`. Earlier journeys remain valid. Use a fresh test family on Green Meadows C-1102 with a chosen style, 2 swaps, 1 extra, retained Sofa, deferred Balcony.
Superseded: the cycle 5/6 expectation that the Mood boards and Review chapters show "Coming next" — they are now real.

## Mood boards
- JRN-256 · steps: Present → Mood boards · expected: 60 boards; category and 6 colour-collection filters narrow the gallery.
- JRN-257 · steps: open a board · expected: 5 colour roles each with name + hex; material direction; swatches; products in these tones; suitable rooms.
- JRN-258 · steps: open summary before any change · expected: every in-scope room shows the style's anchor board, "Inherited".
- JRN-259 · steps: assign a board to Master bedroom; type remark "calm, warm, linen" · expected: Master bedroom "Custom" with remark; others "Inherited"; persists after reload.
- JRN-260 · steps: "Use for whole flat" on another board · expected: all in-scope rooms get it; Balcony (deferred) excluded.
- JRN-261 · steps: undo the last assignment · expected: previous board restored; history shows both.
- JRN-262 · steps: tick 3 boards to compare, then a 4th · expected: 3 side by side; 4th → "Compare up to 3 boards".
- JRN-263 · steps: Request samples on 2 swatches · expected: sample list shows both.
- JRN-264 · steps: paired TV while on a board · expected: TV shows the board; no remarks in TV page or state.
- JRN-265 · steps: See products on a board · expected: Customise opens filtered to that board's tones.
- JRN-266 · steps: Designer hides a board in use by the family · expected: gone from gallery; still on the family's room.
- JRN-267 · steps: Designer adds a new board and approves it for Modern · expected: appears in gallery under Modern.

## Price analysis
- JRN-268 · steps: Show prices → Review price analysis · expected: total low–high range with "GST extra"; per-room and per-category subtotals; change vs base style.
- JRN-269 · steps: compare with hand calculation for the fixture · expected: totals equal exactly; swap = −style item + chosen item; extra added; retained Sofa 0; Balcony absent.
- JRN-270 · steps: make one more swap · expected: analysis updates (engine) within 0.8 s.
- JRN-271 · steps: generate narrative · expected: short text naming only items and amounts in the breakdown.
- JRN-272 · steps: force AI failure (test hook) · expected: "Detailed explanation unavailable — numbers are final"; numbers unchanged.
- JRN-273 · steps: price same product twice · expected: second time no new AI call in the log.
- JRN-274 · steps: Estimator opens review queue; overrides a low-confidence band · expected: band locked; Classify catalogue skips it; override in audit log.
- JRN-275 · steps: Estimator starts Classify catalogue · expected: progress shown; unbanded count falls.
- JRN-276 · steps: Consultant/family views · expected: no supplier cost, confidence or internal fields; Estimator view shows bands, confidence, source; rate-book version shown.

## Review & Selection PDF
- JRN-277 · steps: open Review · expected: flat details, chosen style with pictures, favourites by room and category, boards with remarks, remarks box, price analysis.
- JRN-278 · steps: type 8 lines in remarks · expected: "Keep remarks to 7 lines"; 6 lines including Hindi "रसोई में ज़्यादा स्टोरेज" saves.
- JRN-279 · steps: Confirm selection · expected: reference "SEL-2026-…-v1"; status Confirmed; timeline entry; "Next step: book site measurement".
- JRN-280 · steps: download PDF · expected: A4 with cover, flat details, style pictures, favourites by category, per-room mood words, remarks, GST-exclusive range, disclaimer, QR + reference, signature area; Hindi renders.
- JRN-281 · steps: confirm with empty remarks (second family) · expected: PDF shows ruled blank lines.
- JRN-282 · steps: reopen v1 PDF three times · expected: identical hash.
- JRN-283 · steps: scan PDF text · expected: no supplier cost, internal fields, staff notes or budget band.
- JRN-284 · steps: change a swap, confirm again · expected: v2 created; v1 unchanged; v2 has changes-only appendix.
- JRN-285 · steps: Share · expected: expiring link opens PDF logged out; WhatsApp text in test outbox.
- JRN-286 · steps: Review and PDF at 768px and 360px · expected: no horizontal overflow; images sharp, not stretched.
