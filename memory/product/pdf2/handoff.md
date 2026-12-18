# PDF2 handoff — Catalogues into products / patterns + Improve with AI (P36)

## Built
- **Backend `backend/pdf2.py`** (self-contained) reuses PDF1's pieces:
  - `pdf_jobs`, with `place_kind: "vv_model"` and a `pdf2` block `{model_id, target patterns|products|sort, space_id, cat_id, ai}`.
  - `pdf1.inspect` limits (≤ 200 MB, ≤ 300 pages, password / damaged refusals), the niced worker, the filters, `pdf_candidates`, and `/api/spec-pdf/candidates/{id}/thumb|crop`.
- **Changes to older code:**
  - `pdf1_worker.py` gained one named hook: for `pdf2` jobs, after the candidates are stored, `pdf2_text.run(db, j, doc, cands)`.
  - `prod1.add_pictures` and `pat1.add_items` now take (name, bytes, extra) as well as uploads, and return per-input `slots`.
  - PROD1 and PAT1 Undo now reopen any PDF pictures they added.
  - Logs now carry `model_id`, so the model page lists and undoes its own changes.
- **`backend/pdf2_text.py`**: the free processor. It reads:
  - page words with prices removed (₹ / Rs / INR / MRP / Price / grouped amounts);
  - index and contents pages ("Sofas …… 3–17" → Sofa for p.3–17);
  - the page heading, as a fallback category;
  - the caption nearest each picture, as its name;
  - sizes such as `W 2100 × D 900 × H 850 mm`, `210 × 90 × 85 cm`, `72 × 36 in` → cm.
  - It stores `pdf2_pages` and `candidate.pdf2`.
- **`backend/pdf2_ai.py`**: Improve with AI.
  - **Model:** `claude-opus-5-5` (Opus 5.5, listed in the Emergent LLM skill), via emergentintegrations on `EMERGENT_LLM_KEY`.
  - **Input:** text-first in batches of 12 pages. Only pages without usable text send their page thumbnails, at most 512 px and 4 per call.
  - **Estimate:** Opus 5.5 list price ($4 / M input, $20 / M output) × 1.15.
  - **Cap:** before each call, if spent + that call's estimate would pass $0.50, it stops with "Stopped at $0.50 for this PDF" and keeps the suggestions so far.
  - **Ledger:** `ai_calls` kind `pdf_ai`, with `cost_usd` and `job_id`.
  - **Test safety:** the real call refuses when VV_TESTS=1. conftest also blocks `/api/vv/pdfs/*/ai/run` and fails the run if a non-mock `pdf_ai` row appears.
- **APIs** (under `/api/vv`, Owner / Designer only): `POST|GET /models/{mid}/pdfs`, `GET /pdfs/{jid}`, `PATCH /pdfs/candidates/{cid}`, `POST /pdfs/{jid}/assign` (`use_ai` accepts AI chips), `POST /pdfs/{jid}/add`, `GET /pdfs/{jid}/ai` (estimate only), `POST /pdfs/{jid}/ai/run`.
- **Add:**
  - Missing categories are created in the space.
  - Duplicates give "Already in <Category / Space>".
  - Limits give "Sofa already has 100 products" and "Kitchen already has 10 patterns".
  - Every item keeps `from_pdf` "file.pdf · p.N". Prices are never stored.
- **Frontend in `src/pages/vv/`:**
  - `pdfDrop.jsx`: `PdfDrop` (click or drag a PDF), plus `ModelPdfs`, the model page's "Catalogue PDFs" list.
  - `VvPdf.jsx`: the review page, route `/vv/pdfs/:jid`.
  - `pdfParts.jsx`: cards, edit dialog, category input, AI panel.
- **Drop targets:**
  - each space's Patterns ("From PDF");
  - each product category's header ("From PDF");
  - a space's products: "Sort a PDF into categories".
- **Product and pattern sheets** show "From <pdf> · p.N".

## Evidence
- **Tests:** `e1_tests/test_tscheck_pdf2.py` 9/9, using a real worker on a 14-page generated catalogue and the AI with a fake caller only. VV suites together 52/52. PDF1 suites 26/26.
- **100-page fixture:** read in 36 s; 190 pictures; 102 filtered (the logo on every page plus near-duplicates); the index gives the right category for all 190 (Q-1751 Must 60 %); review opens in 1.8 s; AI estimate "About $0.22", 8 calls (Q-1752 Must ≤ 0.50).
- **iteration_98** (frontend E2E, Run never pressed): about 15 of 17 checks passed. It found:
  - the PDF origin was missing from the sheet;
  - Undo left pictures marked "Added";
  - no busy state on Add;
  - a blank page for view-only roles;
  - a sticky toolbar on mobile;
  - near-invisible range inputs;
  - poor contrast when hovering the selected chip.
  - All of these are fixed and self-checked by test and screenshot.
  - Left as is: the PDF1 crop dialog's blue Save button (a shared PDF1 component).
- **Real Opus 5.5 call:** **not made** (no spend). The live AI path is unverified until the owner taps Run once.

## Fixture
- `cd /app/backend && python e1_tests/uitest_pdf2_fixture.py` (about 1 min) writes `/tmp/pdf2_fixture/vv_test_catalogue.pdf` (100 pages) and `vv_scanned.pdf`. It queues the catalogue on Living room · Sort into categories and prints the review URL.
- `--no-upload` skips the queuing; `--drop` removes everything.
- The generator alone: `python e1_tests/pdf2_catalogue.py <dir>`.
