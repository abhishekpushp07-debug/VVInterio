# SYNC1 — Incremental Asset Sync

Version: sync1 (20 Dec 2026). Side phase after Phase 5 of [../plan_present2.md](../plan_present2.md) (section "Side phase SYNC1"). Builds on EXP6/EXP6b (Marine importer `backend/exp6.py`, media route `/api/exp/media/marine/<file>`, kit manifest v2, descriptor `Marine-1080p.source.json`).

## Goal
The Owner points VV at a collection's manifest (Marine, Pearl, Olive…), sees exactly what is new, updated, unchanged or wrong, taps Approve, and VV imports only verified new or updated files — no more ZIP handoffs.

## Owner's / Studio's words (20 Dec)
- Studio: "Emergent manifest automatically padhega aur sirf nayi ya updated files import karega … SHA-256 ke aadhaar pe duplicates rokna, naye versions pehchanna aur verified imports … aapko baar-baar ZIP dene ki zaroorat nahi padegi. Kewal approval dena hoga."
- Owner: "Tum CTO ho, dhyan rakhna. Use your brilliance."

## Decisions (root, as CTO)
- Generalise EXP6's importer into one sync engine for any collection; Marine becomes its first source with no behaviour change (61/61 stays 61/61).
- Source = an HTTPS manifest URL (kit manifest schema v2; optional recovery descriptors like the 1080p one). Files are fetched server-side from the manifest's base. Owner-only.
- Nothing downloads until the Owner taps "Approve import" on the diff. Versions: a changed sha256 for the same stable variant ID = new version; old version kept and restorable; current switches only after verification.
- Never overwrite a mismatch; never treat a subset/descriptor as a replacement manifest; dedupe by sha256 across collections (store once, reference many).
- Media served through one route per collection (`/api/exp/media/<collection>/<file>`) with MIME, Range, ETag (existing Marine URLs keep working).
- Production unchanged until deploy.

## Functional requirements
- REQ-1780 [event] When the Owner adds a source (name + manifest URL), the system shall fetch and validate the manifest and show its revision and counts.
- REQ-1781 [event] When the Owner taps "Check for updates", the system shall show a diff: new, updated (new version), unchanged, mismatch at source, missing at source — with bytes.
- REQ-1782 [event] When the Owner taps "Approve import", the system shall download only new and updated files in the background, verify bytes and sha256, and make each current only after it verifies.
- REQ-1783 [unwanted] If a file fails verification, then the system shall keep the current version, mark it failed with the reason, and continue with the others.
- REQ-1784 [always] Identical files (same sha256) shall be stored once and shared across collections.
- REQ-1785 [event] When the Owner restores an older version, the system shall make it current and log it.
- REQ-1786 [always] Every check and import shall be logged with counts, bytes, failures and who approved; a Report B export shall be available per import.
- REQ-1787 [always] Existing Marine media URLs, Present, tour links and production settings shall stay unchanged.

## Quality
```
Q-1780 Tag: Sync.Idempotent
       Scale: files downloaded by a second import with no source change
       Meter: import log
       Must: 0
       Plan: 0
Q-1781 Tag: Sync.Integrity
       Scale: current files whose sha256 differs from their manifest entry
       Meter: verification sweep
       Must: 0
       Plan: 0
Q-1782 Tag: Diff.Speed
       Scale: seconds to show the diff for a 61-file manifest
       Meter: browser timing
       Must: 5
       Plan: 2 (estimate)
```
