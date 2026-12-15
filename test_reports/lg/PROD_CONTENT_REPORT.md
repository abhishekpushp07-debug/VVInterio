# Production content + no-film welcome + cleanup (Dec 15 2026)

## (c) Staff-made studio items: none qualify, so none ship
- The preview has 398 library items that are not in the seed bundle. All of them were checked:
  - 341 are named TEST / tscheck, or sit in TEST categories. This includes "Fluted wall" (Test Feature Wall) and "Oak writing desk" (TEST P2 Office Desks), both created by test accounts.
  - 55 are unnamed drafts made by test accounts.
  - 1 is withdrawn: the concept sofa "Modern Swing-Over Reversible Chaise Sofa".
- **That leaves 0 real, non-test, non-demo studio items, so nothing was added to the pack.**

## (d) OWNER-3BHK in the production flat-type library
- New add-only pack `backend/seed_data/production_pack.json.gz` (224 kB, insert by id only). It is imported at boot by `prod_pack.import_pack`, after the pictures pack and before looks / fit are built. It contains:
  - OWNER-3BHK with no project (`site_id: null`, shows "First used in: Flat-type library"), no flats and no families. Its revision, 2D plan file and plan asset come with it.
  - Its 22 judge-passed VV visualisation pictures (`eng0_pictures`).
  - **FIT1 picture cards (1,873):** 1,851 for the pictures-pack pictures + 22 VV cards.
    - **A gap I found:** these cards were never shipped. A fresh production database would have shown empty "Fits my rooms" options.
- `fit.owner_rooms` now also recognises the library copy (`owner_plan: true`). Fitted options keep the Owner's real doors and windows (`plan-own-*` groups), so the VV pictures attach to them.
- At boot it gets 72 HOT1 looks and fitted options automatically.

## (e) Welcome and Your flat with zero films
- With no welcome film, the Welcome chapter now shows the studio's own website photos at full strength (one large, two small, in a pearl frame). Below them are three glass steps: Your flat · Your style · Your selection. This works on the TV too, at the larger TV sizes.
- **About the placeholder:** "A short film will play here" no longer exists anywhere in the code (I checked), so there was nothing to remove. Your flat with no films shows only its plans and rooms.
- Proof, with films stubbed to none: `nofilm_welcome_1440.jpg` and `nofilm_welcome_390.jpg` show 3 photos, no film player and 0 errors.

## (f) React warning
- `fetchpriority` → `fetchPriority` (`site/SiteShell.jsx`).

## (g) Tester residue archived to Recently deleted (restorable)
- Archived:
  - 22 tscheck societies, with their 48 towers, 336 floors, 1,296 flats and 86 flat types
  - 2 tscheck library types
  - 93 tscheck items and 5 tscheck boards
  - flat B-5401 and its floor in MAS1 Proof (tower card now reads "floors 5")
- 14 tscheck staff accounts were revoked.
- All tscheck families were already archived.
- Script: `backend/scripts/archive_tscheck.py`. Running it again now finds 0.

## Double boot on an empty database, re-run: two more race bugs found and fixed
- **Race 1:** the replica that lost the bundle lock went straight on to its own content packs. The bundle then skipped any collection that was already non-empty. Result: 41 sample flat types and about 4,600 assets were missing.
  - **This also means the LG-C proof was incomplete:** it never compared assets.
  - Fixed: the losing replica now waits for the bundle import to finish (it waited 2 s). Bundle collections with ids are also inserted by id.
- **Race 2:** both replicas created the Owner account at once, which hit a duplicate e-mail, and room styles in the designs step also collided. Both replicas then logged "step failed" (the data itself was fine).
  - Fixed: Owner account creation is an upsert, and the packs ignore duplicate ids that the other replica already inserted.
- Final proof, after the fixes:
  - Two fresh-venv replicas on an empty database: **health 200 on both in about 2 s**.
  - **0 boot errors**; all 22 steps ok on both replicas.
  - **0 documents missing** compared with the bundle and both packs.
  - **0 duplicates** by id, code, key or e-mail, and 0 duplicate looks or revisions.
  - Counts: 42 flat types (41 samples + OWNER-3BHK), 3,024 looks, 1,851 pictures, 6,266 assets, 1,873 fit cards, 22 VV pictures, 42 fitted flat types, 1 user, 0 families, 0 films.
  - A second boot of both replicas changed **no collection** and finished in 1.5 s.
  - `/api/openapi.json` returns 200.
- On the run used for the second-boot comparison, I stopped the first-boot servers at 180 s, before their boot had finished, which caused one error on each. The final counts above come from that same database. The earlier full run under the same code finished with 0 errors.

## Tests
- `test_mas1`, `test_pres1`, `fit1` and `fit1_retest`: all pass.
  - The `fit1` tests that pointed at archived tester types now skip, and the flat-type count expects ≥42.
- `lg_smoke`: frozen PDF byte-identical, 0 page errors.
- No AI calls.
