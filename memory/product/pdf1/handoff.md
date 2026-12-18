# PDF1 handoff

Builder notes for P24 (plan_master.md). Read requirement.md and journeys.md first.

## Design
- API in `backend/pdf1.py` under `/api/spec/…/pdfs` and `/api/spec/pdfs/…`; worker `backend/pdf1_worker.py` runs as a separate process (`nice 10`), spawned by the API when a job is queued, and at boot for any queued job or a running job whose heartbeat is stale.
- `pdf_jobs`: place (like spec_items), name, pages, size, sha256, `pdf_path` (Object Storage), status queued|running|done|failed, `page` progress, counts, `expires_at` (+30 days).
- `pdf_candidates`: job_id, page, kind embedded|page, w/h, phash, `paths` {original, card, thumb}, status candidate|filtered|added, `reason` when filtered, `crop` (fractions), `item_id` when added.
- Filters run after extraction: small (<300 px short side) → near-duplicate (pHash Hamming ≤ 6 within kind) → repeats on more than 30% of pages (and at least 2) = logo/header.
- Add uses spec1.create_item, so an added picture is a normal SPEC1 item with `origin` {pdf_job, pdf_name, page} and a "From X p. N" label.
- No new packages: PyMuPDF (fitz), Pillow, numpy.
