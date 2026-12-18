# PDF2 journeys

- id: JRN-1320
  steps: Owner drops a 100-page test catalogue (text index page + product pages with names and sizes) on a model's Living room with "Sort into categories".
  expected: Background progress by page; review opens grouped by page with image-only cards.
- id: JRN-1321
  steps: Look at suggestions.
  expected: Cards carry suggested category (e.g. Sofa from the index "Sofas 12–18"), name and size from page words; logos/repeats/tiny images are filtered.
- id: JRN-1322
  steps: Select by suggestion "Sofa", fix one name, crop one, tap "Add 14 as products".
  expected: 14 products in Sofa with "catalogue.pdf · p.13" etc.; duplicates skipped; 100 limit message if passed.
- id: JRN-1323
  steps: Drop a PDF on a space's patterns and add 3.
  expected: Added as patterns, 10-pattern limit respected.
- id: JRN-1324
  steps: On a scanned (no-text) PDF tap "Improve with AI".
  expected: Estimate shown first; nothing runs until "Run"; after run, AI chips appear; ledger shows this PDF's dollars ≤ $0.50.
- id: JRN-1325
  steps: Force a low cap in test config (or simulate) so the next call would pass $0.50.
  expected: "Stopped at $0.50 for this PDF"; partial suggestions kept. (tests use a mocked AI — never real calls)
- id: JRN-1326
  steps: Use a catalogue page showing "₹ 45,000".
  expected: No price stored on any product.
- id: JRN-1327
  steps: Consultant opens the model; then check a PDF1 Specific-picture upload on a tower.
  expected: No PDF/AI tools for Consultant; PDF1 flow still works as before.
