# PDF1 handoff

Builder notes for P24 (plan_master.md). Read requirement.md and journeys.md first.

## Design
- API in `backend/pdf1.py` under `/api/spec/…/pdfs` and `/api/spec/pdfs/…`; worker `backend/pdf1_worker.py` runs as a separate process (`nice 10`), spawned by the API when a job is queued, and at boot for any queued job or a running job whose heartbeat is stale.
- `pdf_jobs`: place (like spec_items), name, pages, size, sha256, `pdf_path` (Object Storage), status queued|running|done|failed, `page` progress, counts, `expires_at` (+30 days).
- `pdf_candidates`: job_id, page, kind embedded|page, w/h, phash, `paths` {original, card, thumb}, status candidate|filtered|added, `reason` when filtered, `crop` (fractions), `item_id` when added.
- Filters run after extraction: small (<300 px short side) → near-duplicate (pHash Hamming ≤ 6 within kind) → repeats on more than 30% of pages (and at least 2) = logo/header.
- Add uses spec1.create_item, so an added picture is a normal SPEC1 item with `origin` {pdf_job, pdf_name, page} and a "From X p. N" label.
- No new packages: PyMuPDF (fitz), Pillow, numpy.

## Status (18 Dec, builder)
- PD1.1–PD1.6 are built (992ab6b, c3e70bb, 6c7ce21, 20e180e, db3575a). PD1.2 and PD1.3 share one commit because the worker calls the filters.
- To run: `pytest -n 0 e1_tests/test_tscheck_pdf1.py` (uses load.json), and `python scripts/pdf1_load.py` (about 2.5 min; makes its own tscheck society), then `python archive_residue.py`.
- The worker log is at /tmp/pdf1/worker.log. Jobs are resumed at boot (`pdf1.boot_resume`).
- Rights: reading the PDF list on a place and downloading the original are open to staff (REQ-1390). Upload, the review set, candidate images, crop and add are Owner/Designer only.
- Open: the Owner's real ~30 MB catalogue (Q-1381/1382 by eye).
- PD1.7 (a936d15) and PD1.8 (2396763) fix tester iterations 85 and 86: Unicode download names, atomic Add, worker spawn race (`ensure()`), Run again, 30-day purge at boot, cut-off Adds released at boot.
- Tester suites: `tests/test_pdf1_catalogue_public.py` (public URL, includes a 200 MB upload), `tests/test_pdf1_iter86_fixes.py`, and the probe `tests/pdf1_worker_window_probe.py 2.8 2.9 3.0 3.1`.
- Known limit: the object store has no delete, so the files of purged candidates stay in storage.
