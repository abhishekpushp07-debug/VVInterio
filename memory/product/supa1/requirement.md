# SUPA1 — Supabase Storage for assets

Version: supa1 (20 Dec 2026). Side phase after Phase 6 of [../plan_present2.md](../plan_present2.md). Builds on SYNC1 (asset library, versions, sha256 dedupe, media route `/api/exp/media/<collection>/<file>`) and the VV module uploads (patterns, products, PDF images, plans) which today use Emergent Object Storage.

## Goal
Assets are saved in the owner's own Supabase Storage, served fast, verified by sha256, without breaking a single existing link or file.

## Owner's words
- "2 secret keys add kar do: SUPABASE_URL aur SUPABASE_SERVICE_ROLE_KEY." (20 Dec)
- "Use it for saving assets." (20 Dec)

## Decisions (root, as CTO)
- One storage adapter with two backends: `emergent` (today) and `supabase` (new). Every file record stores where it lives (`store: emergent|supabase`, bucket, path, sha256); reads follow the record, so old files keep working.
- Supabase becomes the default for NEW asset writes: SYNC1 asset library imports, VV module uploads (patterns, products, PDF-added pictures, model plans) and walkthrough media. Older areas (Specific pictures, boards, books, PDFs of families) keep writing to Emergent until moved in a later pocket. (interpreted)
- Existing Marine library (61 files, 184,382,924 bytes) is mirrored to Supabase by sha256, verified, then reads switch to Supabase; the Emergent copy stays as fallback (Emergent has no delete API anyway). Nothing is ever deleted.
- Bucket `vv-assets` (private). Delivery: VV's existing media routes stay the public URL; they answer with a short-lived Supabase signed URL redirect (or stream when Range/ETag behaviour requires it), so Range, MIME and privacy rules hold and links never change. The service-role key stays on the backend only, never in the browser, never logged.
- Large files: resumable uploads; if the Supabase plan's per-file limit refuses a file (e.g. the 84 MB 1080p film on a 50 MB limit), keep it on Emergent and list it in the report — never split or re-encode.
- A health check shows "Supabase connected · bucket ok · free space"; if Supabase is unreachable, writes fall back to Emergent and reads use the Emergent copy where one exists, with a warning in Studio.
- Production uses the same keys after the next deploy; nothing changes in production before that.
- Tests never write to the real bucket except a tiny `tscheck/` prefix that is cleaned up.

## Functional requirements
- REQ-1820 [always] Every stored asset file record shall say which store holds it, with bucket, path, size and sha256.
- REQ-1821 [always] New SYNC1 imports and VV module uploads shall be written to Supabase Storage.
- REQ-1822 [event] When the Owner runs "Mirror to Supabase" on a collection, the system shall copy each file once, verify size and sha256, and switch reads only for verified files.
- REQ-1823 [always] Existing media and file URLs shall keep working unchanged, with Range, MIME and ETag behaviour as before.
- REQ-1824 [unwanted] If Supabase refuses or is unreachable, then the system shall keep or write the file on Emergent, mark it, and show the reason in Studio.
- REQ-1825 [always] The service-role key shall be used only on the backend and never sent to a browser or printed in logs.
- REQ-1826 [always] No file shall be deleted from either store by this phase.
- REQ-1827 [event] When the Owner opens Studio → Asset sync, a storage panel shall show connection status, bucket and usage per store.

## Quality
```
Q-1820 Tag: Integrity
       Scale: files whose Supabase copy differs from its sha256
       Meter: verification sweep
       Must: 0
       Plan: 0
Q-1821 Tag: Delivery.Speed
       Scale: ms to first byte for a 1 MB image via the media route (median, 20 calls)
       Meter: curl timing
       Must: 600
       Plan: 250 (estimate)
Q-1822 Tag: Links.Broken
       Scale: existing asset/media URLs that stop working after the phase
       Meter: crawl of all known media URLs before/after
       Must: 0
       Plan: 0
```
