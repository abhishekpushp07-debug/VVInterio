# FIX1 — Studio trust fixes (Phase 13 of the "perfect" programme)

Phase version: phase-13 (fix1). Plan: /app/memory/product/plan_perfect.md → 13. Evidence: /app/memory/product/audit1/findings.md (F1, F2, F3, F18) with screenshots in audit1/shots/. Builds on MOD1, PAT1, PROD1, PDF2, paid_ai.py and the global toast component. Product rules: overview.md.

## Goal
Studio work on Veena Vatika models becomes obvious and trustworthy:
- the Owner always sees what is saved and what is still missing, at the top of the page, in plain words;
- a model can be marked ready;
- every item can be edited, archived or deleted;
- PDFs are read better;
- AI is visible and controllable;
- every notification is readable in light and dark mode.

## Decisions (CTO)
- **Minimums become advice, not blockers:**
  - "Mark ready" works when the essentials exist: ≥1 space, plus a walkthrough or gallery.
  - The 3-pattern / 10-product minimums show as an amber "Still to add" list.
  - The model is then "Ready (2 gaps)".
- **Status words:** "In progress" (was "Draft") → "Ready". The Owner can move it back to "In progress".
- **"Still to add" banner:** a banner at the top of every model page, and the same list on tower/flat pages for that model. Its lines read like:
  - "Living room: add 1 more pattern"
  - "Living room · Sofa: add 7 more products"
  - "Add a 2D plan"

  Each line has a "Go" button that scrolls to and highlights that spot.
- Suggested space chips start as outlines and turn solid only when added. The header count always matches the solid chips.
- A "Saved ✓ <time>" pill shows after every autosave; on failure it shows "Not saved — Retry".
- Pattern and product rows show visible **Edit · Archive · Delete** (not only behind ⓘ).
  - Delete = soft delete with "Deleted · Undo" (10 s), restorable from Archive for 30 days.
  - A delete is refused if the item is hearted by a family or is inside a confirmed version: "Used by 2 families — archive instead".
- Model Delete ignores the model's own source flat. Archive is preferred when families use it.
- **PDF reader improvements (free, deterministic):**
  - split scanned pages into product crops;
  - drop whole-page pictures on text-only pages;
  - parse sizes (Ø18×H32, 120×60×75, cm/in/mm) and product codes;
  - name each product from its nearest caption;
  - show per-page "read / needs review" with "Re-read page".
- **PDF AI:**
  - every failure path shows a clear sentence: key budget low → "AI balance is low — Profile → Universal Key → Add balance"; model or provider error → "AI service error — try again"; cap reached; paused;
  - the cap counts only real successful spend;
  - a new switch `pdf2` (default ON, runs only on an explicit tap).
- **AI switches & spend screen** at Studio → Settings → AI (Owner only): each paid feature with ON/OFF, cap, spend this month, and the last 20 calls (time, feature, result, cost). The Home Jewels `hj` switch is included.
- **3D plans:** GLB/GLTF upload allowed (≤ 50 MB), alongside images/PDF.
- **Notifications:** one toast style with strong contrast:
  - light mode: dark text (#1f1f1f-ish) on a light solid surface with a visible border/shadow;
  - dark mode: light text on a dark solid surface;
  - icon colours by type (success / warning / error);
  - WCAG AA contrast ≥ 4.5:1;
  - toasts never use transparent/white-on-white.
- Housekeeping: remove the 180 "TEST tscheck…" families missed by the sweep (preview only, test data only).

## Functional requirements
- REQ-2040 [always] Every model page shall show a "Still to add" banner at the top listing each missing item in plain words.
- REQ-2041 [event] When the user taps "Go" on a banner line, the system shall scroll to that spot and highlight it for 2 s.
- REQ-2042 [state] While nothing is missing, the banner shall read "All set ✓".
- REQ-2043 [always] Tower and flat pages shall show the model's status and its gap count with a link to the banner.
- REQ-2044 [event] When the Owner or a Designer taps "Mark ready" and the essentials exist, the system shall set the model "Ready" and list the remaining gaps as advice.
- REQ-2045 [unwanted] If an essential is missing, then "Mark ready" shall show exactly which essential to add.
- REQ-2046 [event] When the Owner taps "Back to In progress", the system shall return the model to "In progress".
- REQ-2047 [always] Suggested space chips shall render as outlines until added, and the "Spaces <n>" count shall equal the added spaces.
- REQ-2048 [event] When an autosave succeeds, the page shall show "Saved ✓ <time>".
- REQ-2049 [unwanted] If an autosave fails, then the page shall show "Not saved — Retry" and keep the typed value.
- REQ-2050 [always] Every pattern and product row shall show Edit, Archive and Delete buttons.
- REQ-2051 [event] When the user deletes an item, the system shall soft-delete it with "Deleted · Undo" and keep it restorable for 30 days.
- REQ-2052 [unwanted] If the item is hearted by a family or is in a confirmed version, then Delete shall refuse with "Used by <n> families — archive instead".
- REQ-2053 [always] Model Delete shall ignore the model's own source flat when checking "in use".
- REQ-2054 [always] The PDF reader shall split scanned pages into product crops.
- REQ-2055 [always] The PDF reader shall not add whole-page pictures from text-only pages.
- REQ-2056 [always] The PDF reader shall parse sizes (Ø×H, W×D×H with cm/in/mm) and product codes into product fields.
- REQ-2057 [always] The PDF reader shall name each product from its nearest caption.
- REQ-2058 [event] When the user taps "Re-read page", the system shall re-read only that page.
- REQ-2059 [unwanted] If a PDF AI call fails, then the panel shall show a specific plain sentence for that cause.
- REQ-2060 [always] The PDF AI cap shall count only successful real spend.
- REQ-2061 [state] While the `pdf2` switch is OFF, "Improve with AI" shall show "AI is switched off by the Owner" and make no call.
- REQ-2062 [event] When the Owner opens Studio → Settings → AI, the system shall list each paid feature with switch, cap, month spend and the last 20 calls.
- REQ-2063 [unwanted] If a non-Owner opens the AI screen, then the system shall return 403 and hide it.
- REQ-2064 [always] The 3D plan upload shall accept GLB/GLTF files up to 50 MB.
- REQ-2065 [always] Every toast and notification shall meet ≥ 4.5:1 text contrast in light and dark mode.
- REQ-2066 [always] Toasts shall use a solid surface: light surface + dark text in light mode, dark surface + light text in dark mode.
- REQ-2067 [always] The 180 missed test families shall be removed from preview without touching real families.
- REQ-2068 [always] Present, Copy and the customer flows shall work for models "In progress" and "Ready".

### PDF power-up (Owner addendum: "pdf processor ko aur powerful karo, image recognise kare, complicated PDF bhi")
- **Three tiers:**
  - **(1) Free, always:**
    - text layer;
    - OCR for scanned or image-only pages (local Tesseract, English + Hindi);
    - layout detection that splits a page into product blocks (whitespace/contour);
    - caption ↔ image matching;
    - size/code/material parsing;
    - a free category guess (keywords, plus a local image classifier if one is already installed).
  - **(2) AI vision, only on an explicit tap of "Improve with AI":** each page image is read by a vision model, which returns every product with:
    - a crop box, name, category, size, material/finish, code;
    - a confidence score.

    Bulk pages use Gemini 3 Flash vision (cheap). Pages that stay low-confidence escalate to Claude Opus 5.5 (the Owner's named model). The cap stays at $0.50 per PDF and shows its estimate before the run.
  - **(3) Review:** a confidence colour per product, a "Needs review" filter, side-by-side page vs extracted products, drag to fix a crop box, and Undo.
- REQ-2069 [always] The free tier shall OCR scanned/image-only pages and extract product blocks from them.
- REQ-2070 [always] The free tier shall split multi-product pages into one crop per product with its caption.
- REQ-2071 [event] When the user taps "Improve with AI", the system shall show the estimated cost, then read each page image with vision and return products with crop box, name, category, size, material, code and confidence.
- REQ-2072 [unwanted] If a page stays below 0.6 confidence after Gemini 3 Flash, then the system shall retry that page with Claude Opus 5.5 within the $0.50 cap.
- REQ-2073 [always] The review screen shall show each page beside its extracted products, with confidence colours, a "Needs review" filter, crop-box adjust and Undo.
- REQ-2074 [always] Tests shall use a mocked vision client and never make a paid call.
- Q-1907 Tag: PDF.Complex  Scale: products found on a complex fixture (scanned + collage + multi-column + rotated)  Meter: answer key  Must: free ≥ 75%, with AI ≥ 95%  Plan: free ≥ 85%, with AI ≥ 98%
- Q-1908 Tag: PDF.AICost  Scale: $ per 100-page PDF with AI  Meter: ledger  Must: ≤ 0.50  Plan: ≤ 0.15

## Quality
Q-1900 Tag: Gap.Clarity  Scale: seconds for the Owner to say what's missing on a model and reach it  Meter: human  Must: ≤ 15  Plan: ≤ 5
Q-1901 Tag: Toast.Contrast  Scale: min text contrast ratio of toasts in light and dark mode  Meter: computed from styles  Must: ≥ 4.5  Plan: ≥ 7
Q-1902 Tag: PDF.Recall  Scale: products found / products in the test catalogue (incl. scanned pages)  Meter: fixture with known answer  Must: ≥ 90%  Plan: ≥ 97%
Q-1903 Tag: PDF.Sizes  Scale: sizes/codes parsed correctly on the fixture  Meter: compare to answer key  Must: ≥ 85%  Plan: ≥ 95%
Q-1904 Tag: Save.Trust  Scale: edits lost after autosave shows "Saved ✓"  Meter: reload checks, 20 edits  Must: 0  Plan: 0
Q-1905 Tag: Delete.Safety  Scale: hearted/confirmed items deletable  Meter: API tests  Must: 0  Plan: 0
Q-1906 Tag: AI.Visibility  Scale: paid features missing from the AI screen  Meter: compare to paid_ai.FEATURES + pdf2 + hj  Must: 0  Plan: 0
