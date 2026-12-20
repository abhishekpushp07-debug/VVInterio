# After deploy (production, b2bpe.com) — checks for the Owner

1. **Sign in as mani@vvinterio.com** with the Owner password you saved. The greeting says "Manishankar"; Studio → Team lists Manishankar as Owner. The old `owner@vvinterio.test` login no longer works in production (it was renamed in place, so your ideas, settings and history stay with you).
2. Open **/api/health** — 200. Studio home loads; Veena Vatika shows its towers and 528 flats.
3. **Gallery → Import from link** once for each real model (VV1 / GAL1). Production never fetches local/loopback links, whatever `GAL1_ALLOW_LOOPBACK` says (that switch only works on the preview host).
4. Present one VV flat on the TV: Welcome → InDesign → Inspiration → Heart → draft book opens. Home Jewels stays hidden until you approve jewels.
5. Studio → Settings → AI: every paid switch is Off unless you turned it on. Nothing paid runs at start-up.
6. **Fresh start** (Studio setup → Fresh start, Owner only), when you want production to start from zero:
   - Check the ticks: Customers & families (meetings, books and money come with it), Demo / test entries, and every test or demo society. Veena Vatika (real one) is locked as Kept; staff accounts are not ticked unless you tick them.
   - The "Kept" box lists what is never touched: Veena Vatika's flats, models and assets, all libraries (flat types and designs, fit cards, looks, boards, pictures, Inspiration / WoA, Home Jewels, Marine and pattern items), settings, and every stored file. Societies whose flat types feed InDesign are kept as hidden design-library holders — only their towers, flats and families go.
   - Type **FRESH START** and press Start fresh. A restore point is saved first; progress shows on the page.
7. **Restore** (only if needed, within 30 days): on the same page, type **RESTORE** on the last run card. Old entries come back without overwriting anything you created since; the result counts show per list.
8. After a Fresh start no seed or importer brings demo data back on restart. Add your first real customer from Veena Vatika → Add customer.
