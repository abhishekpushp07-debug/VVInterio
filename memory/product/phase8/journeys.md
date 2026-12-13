# Cycle 8 — Journeys (brand kit, editorial boards, premium PDF)

Accounts: `/app/memory/test_credentials.md`. Earlier journeys remain valid (cycle 7 PDF journeys JRN-280–284 still hold for content; their look is now template v2 for new versions).
Superseded: none (frozen pre-cycle-8 PDFs keep their old look by design).

## Brand kit
- JRN-287 · steps: Owner opens Brand; fill studio details · expected: saved; preview shows the interim gold "VV INTERIO" monogram on ivory and on maroon.
- JRN-288 · steps: upload a 300 px PNG, then a .jpg · expected: "Upload an SVG, or a PNG at least 512 px wide" both times.
- JRN-289 · steps: upload a valid SVG logo · expected: preview shows it on light and maroon; Consultant cannot open Brand (403).
- JRN-290 · steps: open Present Welcome, paired TV, a calculator estimate PDF, a favourites share page, a new Selection PDF · expected: active logo on all 5.
- JRN-291 · steps: reopen a Selection PDF frozen before the logo change · expected: identical SHA-256; old logo/look unchanged.

## Editorial boards
- JRN-292 · steps: Mood boards chapter → Editorial filter · expected: ≥24 editorial boards incl. Scandinavian, Japandi, Wabi-Sabi, Luxury New Deco, Industrial, Modern Monochrome, Maroon & Gold Heritage.
- JRN-293 · steps: open "Luxury New Deco" · expected: collage with title + script subtitle, hero, flat-lay, 5–6 palette chips with names + hex, materials & finishes, furniture direction, lighting, feature wall, decor accents, mood words.
- JRN-294 · steps: inspect any board image · expected: label "AI concept — VV Interio"; not stretched; none matches an owner reference file.
- JRN-295 · steps: Designer approves / rejects a board image; Consultant tries · expected: approval saved; Consultant denied.
- JRN-296 · steps: force a generation failure (test hook) · expected: image shows "Pending generation" + Retry; rest of the board still renders.
- JRN-297 · steps: open each InDesign style · expected: each of the 15 shows its linked editorial board; old anchor board still present.
- JRN-298 · steps: assign editorial board "Wabi-Sabi" to the whole flat, "Maroon & Gold Heritage" to Master bedroom with mood words · expected: saved, "Inherited"/"Custom" as before; TV shows collage without mood words.
- JRN-299 · steps: Print board card · expected: one-page A4 PDF, maroon/gold frame, board content, logo.

## Premium Selection PDF v2
- JRN-300 · steps: confirm the family from JRN-298, download PDF · expected: maroon full-bleed cover, gold logo + hairlines, family name, "Green Meadows · C-1102 · 3 BHK Type C", reference; template v2 recorded.
- JRN-301 · steps: inspect inner pages · expected: ivory pages, maroon headings, gold rules; Wabi-Sabi palette strip in section headers and its material tiles as dividers.
- JRN-302 · steps: Master bedroom page · expected: Maroon & Gold Heritage accent, not Wabi-Sabi.
- JRN-303 · steps: board pages · expected: one editorial page each for Wabi-Sabi and Maroon & Gold Heritage, each listing its rooms + mood words.
- JRN-304 · steps: content check · expected: flat details, style pictures, favourites by category, "GST extra" range, disclaimer, remarks (Hindi renders), QR, signatures — all present.
- JRN-305 · steps: family with no board chosen → confirm · expected: PDF themed from the chosen style's editorial board.
- JRN-306 · steps: PDF text scan · expected: no supplier cost, internal fields, staff notes or budget band.
- JRN-307 · steps: reopen v2 PDF 3 times; reopen the cycle-7 demo SEL-2026-00201-v3 · expected: each identical SHA-256.
- JRN-308 · steps: render pages to PNG · expected: no stretched or upscaled images, no clipped text; contrast passes AA.
