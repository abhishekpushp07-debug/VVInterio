# SYNC1 handoff: Incremental Asset Sync (P37)

## Scope rule (Studio guidance, approved)
- The engine owns **only the asset library**: sources, manifest snapshots, checks, imports, versions, sha256-deduped blobs, and the per-collection media route.
- It never creates or changes assignments, Specific items, patterns / products, Present or tour links.
- Any linking from VV to synced assets happens later, only through explicit VV actions.
- Each source is configured per collection or site (Marine, Pearl, Olive, Neon…). Marine has nothing hard-coded beyond its source record.

## Built
- **Backend `backend/sync1.py`** (self-contained, Owner only, `/api/sync`).
- **Collections:**
  - `sync_sources`: collection, name, manifest_url, base_url, folders.
  - `sync_manifests`: snapshots by sha256 + revision.
  - `sync_checks`: the diff rows.
  - `sync_imports`: per-file results, counts, bytes, approver.
  - `sync_versions`: one per (collection, file, sha256), with v and current.
  - `sync_log`.
  - `exp_media` stays the **current-version pointer** that the media route reads (rows now carry `collection` and `version`).
- **Marine bootstrap:** Marine is source #1.
  - Its Kit 01 manifest (revision 2) is its snapshot; there's no hosted manifest URL yet (`manifest.json` returns 404 on the host).
  - Its 61 files are version 1 and the base is the chatgpt.site origin with the EXP6 folders.
  - Behaviour is unchanged.
- **Validation:** manifests must be kit schema v2, with the same collection, a unique safe name per file, bytes + sha256 + MIME, and fileCount / totalBytes consistent. A manifest always means the whole collection. Local files missing from it are **kept** and counted, never deleted.
- **Check for updates:**
  - The diff classes are new, updated (shows the next version number), unchanged, mismatch at source, and missing at source.
  - HEAD requests run in parallel, only for files that changed. The 61-file Marine diff takes 0.27 s in the browser (Must 5).
  - Nothing downloads.
- **Approve import** (background):
  - Every file is first deduped by sha256 against any stored version in any collection; a match is linked, not downloaded.
  - Otherwise it streams to disk with a running sha256, checks bytes + sha256, and uploads with `exp6.put_file` to `…/sync/blobs/<sha256>`.
  - A file becomes current only after it verifies. A failure keeps the current version and records the reason; the other files carry on.
  - Rerunning with no change downloads 0 (Q-1780).
- **Restore** makes an older version current and logs it.
- **Report B export:** `GET /api/sync/imports/{id}/report.md`.
- **Media route:** `exp6.serve(collection, file)`. Marine keeps `/api/exp/media/marine/<file>` exactly; other collections use `/api/exp/media/<collection>/<file>` (MIME, Range 206, ETag / 304, long cache).
- **Frontend:** `src/pages/studio/AssetSync.jsx`, at Studio → **Asset sync** (`/studio/asset-sync`, Owner-only nav). It has source cards, Check for updates, the diff with filter chips, Approve import with progress, versions with Restore, the import log and Report B download.

## Evidence
- **Tests:** `e1_tests/test_tscheck_sync1.py` 5/5, using a local fake manifest server (no external calls).
  - 3 new → 2 stored + 1 linked to the Marine file with the same bytes (same object path).
  - A rerun downloads 0.
  - v2 becomes current, v1 is kept, and Restore v1 works.
  - Same-length wrong bytes fail at verify with the current version kept; a length difference shows as mismatch at source.
  - Report B and the log show counts, bytes, failures and the approver.
  - Owner only; http sources are refused; Marine stays 61 stored files.
- **Regressions:** EXP6, PDF2 and PROD1 suites all pass (30 tests in the combined run).

## Not done / next
- Recovery descriptors (like the 1080p one) are not part of the generic engine yet; `exp6.run_six` remains for Marine's 1080p.
- Hosted manifest for Marine: when Studio publishes one, set its URL on the Marine source (in the database) and Check for updates reads it.
