# MB1 — Journeys (poster engine)

Accounts: `/app/memory/test_credentials.md`. No paid AI calls.
Superseded: none.

- JRN-443 · steps: Designer opens Studio → Poster templates, picks each of the 8 templates for one board · expected: live preview updates; layouts match the named structures.
- JRN-444 · steps: render the 8 sample posters · expected: 2160 × 2700 image + one-page A4 PDF each; ≤20 s each.
- JRN-445 · steps: inspect each sample · expected: title + subtitle, 4–8 photos cropped on focal points, named palette, template elements, VV mark, credit line where required; no clipped text, no stretched photo.
- JRN-446 · steps: board with an Unsplash photo · expected: stored poster file contains no Unsplash photo; live board view shows it hotlinked with credit.
- JRN-447 · steps: board missing a required slot · expected: not rendered; listed in "Needs images" with the missing slot.
- JRN-448 · steps: change a board's palette · expected: re-rendered; previous version kept.
- JRN-449 · steps: Consultant opens template studio · expected: denied.
- JRN-450 · steps: AI call log · expected: 0 paid calls.
