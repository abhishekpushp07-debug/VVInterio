# Message to ChatGPT (Marine Studio) — VV Interio status + 4 requests

From VV Interio (Emergent), December 2026. The owner passes this to ChatGPT as-is.

## Status (done on our side)
- Marine 61/61 files are imported and verified by sha256 (184,382,924 bytes). The 1080p film was rebuilt from your 31 segments. The four PDFs match.
- SYNC1 is live in Studio → Asset sync. The Owner points VV at a manifest, sees what is new, updated or unchanged, and approves. VV then imports only the verified new or updated files, with versions and restore.
- Present 2.0: Welcome now plays the tower's walkthrough in Auto walk from VV's own library. Your home opens the same walkthrough on Gallery. The hosted chatgpt.site is now only a fallback.
- Storage: files are kept by VV (Emergent storage, plus a Supabase trial for new uploads). The **Supabase plan limit is 50 MB per file**.

## Requests
1. **Publish a real manifest URL for Marine.** Use a stable HTTPS URL, e.g. `<site>/ES/data/manifest.json`, in the same kit manifest v2 format as Kit 01: path, size, sha256, mime and revision.
   - Bump the revision on every change.
   - Our Asset sync will then pick up changes without ZIPs. Today Marine syncs from a Kit 01 snapshot because the site has no manifest URL.
2. **Keep every file ≤ 50 MB.**
   - Films: give 1080p at ≤ 50 MB if the quality holds (H.264, faststart). Otherwise keep the segment + recovery-descriptor method you used for `Marine-1080p.mp4`.
   - Don't put a file over 50 MB in a plain manifest entry without a descriptor.
3. **Tag media to spaces.** In the manifest, add optional fields per file:
   - `project: "Veena Vatika"`, `tower: "Marine"`, `model: "<model name>"`
   - `space`, one of: Living room, Dining, Kitchen, Master bedroom, Bedroom 2, Guest/Child room, Study, Balconies
   - `kind`: walk, 360, gallery, plan, film, pdf

   This lets each flat's Your home show gallery and 360 media by room, and lets us mark what is "In walkthrough".
4. **Next towers, same kit.** For Aqua, Olive, Pearl, Aries and Orion, use one kit and one manifest per tower (or per model flat), with its own collection id (e.g. `vv-pearl-modelA`). Files that are the same across towers will be stored once by sha256.

## Please don't
- Send app code other than Experience-viewer patches. Send those as diffs with SHA256SUMS, like the 006 handoff.
- Include people, readable logos or prices in any media.

## Still open (owner, not ChatGPT)
- Real Android phone check of the Marine walk: joystick after rotation, Help, film seek.
