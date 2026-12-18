# REL1 audit results — 18 Dec 2026 (preview)

Scripts: `backend/scripts/rel1_indexes.py`, `backend/scripts/rel1_audits.py lightness|privacy|roles|probe|load|ai-snap|ai-diff`. Load fixture: `backend/e1_tests/uitest_rel1_fixture.py` (dropped at the end).

| Audit | Result |
|---|---|
| Indexes (REQ-1977) | 12 hot queries are all IXSCAN, 0 COLLSCAN (selections by family/flat, versions, VV items by owner/kind · cat · link_of · only_units, categories, store_files env/time, copy batches, flats by model, sessions, TV links). The indexes are created at every boot (`rel1.ensure_indexes`) |
| Lightness (REQ-1978) | 0 duplicated stored files among live assets. On the 528-flat fixture, 1,650 linked items added 0 new stored bytes. 10 store rows belong to assets of fixtures dropped earlier (record only, no live asset) |
| Privacy (REQ-1979) | 22 responses checked: TV state, share, share book, Present, Inspiration (Pattern/Specific), Inspirational, WoA, hub, selections, version, version PDF (text), 5 InDesign card tabs, public site endpoints. 0 prices, 0 other families' ids, 0 flat codes on TV/share, 0 secret values. Fix made: VV share pages showed "Marine · 101"; they now show the tower only, and the share-book cover shows "project · tower" |
| Roles (REQ-1980) | `audit_roles.md`: 807 route-methods with their guards. Public non-GET routes are token links, enquiries, page views, TV claim and webhooks only. Probe: 756 requests, every guarded write route refused signed-out callers (401) and a role outside its list (403). 0 failures |
| Paid AI (REQ-1981) | Ledger diff around the full suite (e1_tests + tests): **0** new paid calls |
| Speed (REQ-1974/1975, 1024 px, preview dev build, warm p75 of 5) | Welcome 327 · Your home 298 · InDesign 101 · Inspiration 48 · Pattern 264 · Specific 232 · Inspirational 314 · WoA 514 · Choose items 198 · Summary 133 ms (all ≤ 1.0 s). API p75 on the 528-flat fixture (50 calls each): pack 54 · inspo 61 · hub 114 · copy preview 101 · coverage 71 · TV state 71 ms (all ≤ 800 ms) |
| Weight (REQ-1976) | WoA first screen with cold cache: 48 card-variant images, 716 KB (≤ 2.5 MB). More rows mount 4 at a time as you scroll. The viewer opens the large copy, then swaps in the original once it has loaded (shown 963 px of 1,020 px, never upscaled) |
